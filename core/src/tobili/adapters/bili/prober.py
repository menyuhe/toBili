"""三态探测。

这个文件是整个项目里最需要小心的地方。每一次返回 `ABSENT` 都意味着下游会真的
发出一个写请求；所以下列情况才允许返回 `ABSENT`：

- 关系接口明确说 `attribute` 为 0 或 4（没有关注对方）
- 动态详情明确说 `liked == false`
- 翻自己的动态流时，**已经翻到了比活动更早的动态**，仍然没看到转发
- 同一轮从首页查到末页，已核对全部不同评论，且没有本人评论

其余一律 `UNKNOWN`。宁可少做一次，也不重复做一次。
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ...domain.action import ActionKind
from ...domain.errors import Fault, MissingCredential, RemoteError
from ...domain.probe import ProbeState
from . import codes, endpoints
from .http import Wire
from .parser import epoch_of, like_status
from .reader import DynamicReader, _next_cursor

_COMMENT_PAGES = 3
_FULL_SCAN_LIMIT = 200
_FULL_SCAN_PAGES = 12
_FEED_PAGE_SIZE = 20
_MAX_COMMENT_PAGES = 100
_MAX_COMMENT_SEARCHES = 200


def _comment_id(value: object) -> str:
    text = str(value)
    return text.lstrip("0") if text.isascii() and text.isdecimal() else ""


@dataclass
class _CommentSearch:
    """Saved pages are only useful for locating a positive match."""

    cursor: int | str = 0
    visited: set[int | str] = field(default_factory=set)
    ids: set[str] = field(default_factory=set)


class BiliProber:
    def __init__(self, transport: Wire, reader: DynamicReader) -> None:
        self._transport = transport
        self._reader = reader
        self._uid = ""
        self.last_reason = ""
        from .history_probe import ShareHistory

        self._shares = ShareHistory()
        self._comments: dict[tuple[str, str, int], _CommentSearch] = {}

    def whoami(self) -> str:
        if not self._uid:
            self._uid = self._reader.profile().uid
        return self._uid

    def did(self, action: ActionKind, *, dyn_id: str, payload: Mapping[str, str]) -> ProbeState:
        self.last_reason = ""
        try:
            result = self._route(action, dyn_id=dyn_id, payload=payload)
            if result is ProbeState.UNKNOWN and not self.last_reason:
                self.last_reason = "平台未返回完整的参与状态，请在原动态核对"
            return result
        except MissingCredential:
            raise
        except RemoteError as exc:
            if exc.fault in (
                Fault.AUTH,
                Fault.RISK,
                Fault.RATE_LIMIT,
                Fault.NETWORK,
                Fault.TIMEOUT,
            ):
                raise
            self.last_reason = f"查询参与状态失败（{exc.fault.value}），未重复发送"
            return ProbeState.UNKNOWN

    def _route(self, action: ActionKind, *, dyn_id: str, payload: Mapping[str, str]) -> ProbeState:
        if action is ActionKind.FOLLOW:
            return self._following(payload.get("up_uid", ""))
        if action is ActionKind.LIKE:
            return self._liked(dyn_id)
        if action is ActionKind.SHARE:
            return self._shared(dyn_id, _as_epoch(payload.get("published_at")))
        if action is ActionKind.COMMENT:
            return self._commented(dyn_id, payload)
        if action is ActionKind.RESERVE:
            return self._reserved(dyn_id)
        if action is ActionKind.FAVORITE:
            from .interaction_state import favorite_state

            state = favorite_state(self._transport, dyn_id)
            return (
                ProbeState.UNKNOWN
                if state is None
                else ProbeState.PRESENT
                if state
                else ProbeState.ABSENT
            )
        if action is ActionKind.UNFOLLOW:
            return _invert(self._following(payload.get("up_uid", "")))
        if action is ActionKind.DELETE_DYN:
            return self._deleted(dyn_id)
        # 未实现的动作保持未知。
        return ProbeState.UNKNOWN

    # ---- 关注 ----
    def _following(self, up_uid: str) -> ProbeState:
        if not up_uid:
            return ProbeState.UNKNOWN
        payload = self._transport.fetch(
            endpoints.RELATION,
            query={"fid": up_uid},
            referer=f"https://space.bilibili.com/{up_uid}",
        )
        codes.ensure_ok(payload, what="读取关注关系")
        data = payload.get("data")
        if not isinstance(data, Mapping):
            return ProbeState.UNKNOWN
        attribute = data.get("attribute")
        if not isinstance(attribute, int):
            return ProbeState.UNKNOWN
        if isinstance(attribute, bool):
            return ProbeState.UNKNOWN
        if attribute in (2, 6):
            return ProbeState.PRESENT
        if attribute in (0, 4):
            return ProbeState.ABSENT
        self.last_reason = "关注关系不可用（可能已拉黑），请在 B 站核对"
        return ProbeState.UNKNOWN

    # ---- 点赞 ----
    def _liked(self, dyn_id: str) -> ProbeState:
        item = self._reader.raw_detail(dyn_id)
        status = like_status(item)
        if status is None:
            return ProbeState.UNKNOWN
        return ProbeState.PRESENT if status else ProbeState.ABSENT

    # ---- 转发 ----
    def _shared(self, dyn_id: str, since_epoch: float | None) -> ProbeState:
        uid = self.whoami()
        if not uid:
            return ProbeState.UNKNOWN
        state, self.last_reason = self._shares.check(self._transport, uid, dyn_id, since_epoch)
        return state

    # ---- 评论 ----
    def _commented(self, dyn_id: str, payload: Mapping[str, str]) -> ProbeState:
        uid = _comment_id(self.whoami())
        if not uid:
            return ProbeState.UNKNOWN
        rid = payload.get("rid") or dyn_id
        comment_type = int(payload.get("comment_type") or 17)
        key = (uid, rid, comment_type)
        previous = self._comments.pop(key, None)
        search = _CommentSearch()
        budget = _COMMENT_PAGES
        cursor = 0
        total = None
        for page in range(_FULL_SCAN_PAGES):
            answer = self._reader._reply_page(
                rid=rid,
                comment_type=comment_type,
                cursor=cursor,
                page_size=_FEED_PAGE_SIZE,
                referer=endpoints.dyn_referer(dyn_id),
                resign=True,
                strict=True,
                mode=2,
            )
            data = answer.get("data") if isinstance(answer, Mapping) else None
            if not isinstance(data, Mapping):
                return self._review_comment("签名评论查询未成功")
            count = _reply_total(answer)
            pagination = data.get("cursor", {})
            if not isinstance(pagination, dict):
                return self._review_comment("评论分页信息异常")
            replies = data.get("replies")
            if (
                "replies" in data
                and replies is None
                and count == 0
                and pagination.get("is_end") is True
            ):
                replies = []
            if not isinstance(replies, list):
                return self._review_comment("评论列表缺失")
            # A pinned match is sufficient to stop; pins never inflate coverage.
            upper = data.get("upper")
            pinned = data.get("top_replies")
            pins = list(pinned) if isinstance(pinned, list) else []
            if isinstance(upper, Mapping):
                pins.append(upper.get("top"))
            if any(
                isinstance(r, Mapping) and _comment_id(r.get("mid")) == uid for r in replies + pins
            ):
                return ProbeState.PRESENT
            if count is None:
                return self._review_comment("评论总数不明确")
            if page == 0:
                total = count
                # Extend the window only if a fresh scan can reasonably finish.
                if previous:
                    search = previous
                elif len(replies) >= _FEED_PAGE_SIZE // 2 and total <= _FULL_SCAN_LIMIT:
                    budget = _FULL_SCAN_PAGES
            elif count != total:
                return self._review_comment("核查期间评论总数发生变化")

            current = {
                str(r.get("rpid_str") or r.get("rpid")).lstrip("0")
                for r in replies
                if isinstance(r, Mapping)
                and (r.get("rpid_str") or r.get("rpid"))
                and _comment_id(r.get("mid"))
            }
            if len(current) != len(replies):
                return self._review_comment(f"共 {total} 条评论，编号重复或作者信息不完整")
            if page and not current.difference(search.ids):
                return self._review_comment("评论翻页没有新记录")
            search.visited.add(cursor)
            search.ids.update(current)
            seen = len(search.ids)
            progress = f"已核对 {seen}/{total} 条评论"
            following = _next_cursor(pagination)
            if following is None:
                ended = pagination.get("is_end") is True or not any(
                    name in pagination for name in ("is_end", "next", "pagination_reply")
                )
                if (
                    previous is None
                    and ended
                    and seen == total
                    and all(_comment_id(i) for i in search.ids)
                ):
                    return ProbeState.ABSENT
                return self._review_comment(f"{progress}，单轮核查不完整")
            if seen >= total or not current:
                return self._review_comment(f"{progress}，分页与总数不一致")
            cursor = search.cursor if page == 0 and previous else following
            if cursor in search.visited or len(search.visited) >= _MAX_COMMENT_PAGES:
                return self._review_comment(f"{progress}，无法继续翻页")
            if page + 1 >= budget:
                break

        if len(self._comments) >= _MAX_COMMENT_SEARCHES:
            self._comments.pop(next(iter(self._comments)))
        search.cursor = cursor
        self._comments[key] = search
        self.last_reason = f"评论历史核查中：{progress}，下轮继续查找本人评论"
        return ProbeState.UNKNOWN

    def _review_comment(self, reason: str) -> ProbeState:
        # Terminal reviews must not trigger the queue's automatic history recheck.
        self.last_reason = f"{reason}，未发送评论，请到原动态人工核对"
        return ProbeState.UNKNOWN

    # ---- 预约 ----
    def _reserved(self, dyn_id: str) -> ProbeState:
        item = self._reader.raw_detail(dyn_id)
        state = _reserve_state(item)
        if state is None:
            return ProbeState.UNKNOWN
        return ProbeState.PRESENT if state else ProbeState.ABSENT

    # ---- 删除动态 ----
    def _deleted(self, dyn_id: str) -> ProbeState:
        """这条动态还在不在。

        `ABSENT` 表示"还在，可以删"，`PRESENT` 表示"已经没了"。语义和别的动作
        相反，是因为这里问的不是"我做过没有"，而是"目标还在不在"。

        只有拿到明确的"不存在"码才敢说 `PRESENT`。风控、网络、结构变化一律
        `UNKNOWN` —— 把"查不到"当成"已经删了"，会让人误以为清理完成了。
        """
        payload = self._transport.fetch(
            endpoints.DYN_DETAIL,
            query={"id": dyn_id},
            referer=endpoints.dyn_referer(dyn_id),
        )
        code = codes.code_of(payload)
        if code == codes.OK:
            item = (payload.get("data") or {}).get("item")
            return ProbeState.ABSENT if isinstance(item, Mapping) else ProbeState.UNKNOWN
        if codes.is_gone(code):
            return ProbeState.PRESENT
        return ProbeState.UNKNOWN


def _invert(state: ProbeState) -> ProbeState:
    """把"是否关注"翻译成"是否已取关"。UNKNOWN 保持 UNKNOWN。"""
    if state is ProbeState.PRESENT:
        return ProbeState.ABSENT
    if state is ProbeState.ABSENT:
        return ProbeState.PRESENT
    return ProbeState.UNKNOWN


def _as_epoch(text: str | None) -> float | None:
    return epoch_of(text)


def _pub_epoch(item: Mapping[str, Any]) -> float | None:
    modules = item.get("modules")
    if not isinstance(modules, Mapping):
        return None
    author = modules.get("module_author")
    if not isinstance(author, Mapping):
        return None
    # 这里同样要认字符串时间戳，否则"翻到更早的动态"这条边界永不成立。
    return epoch_of(author.get("pub_ts"))


def _reply_total(payload: Mapping[str, Any]) -> int | None:
    data = payload.get("data")
    if not isinstance(data, Mapping):
        return None
    for key in ("cursor", "page"):
        part = data.get(key)
        if isinstance(part, Mapping):
            for name in ("all_count", "count", "acount"):
                if name in part:
                    value = part[name]
                    return value if type(value) is int and value >= 0 else None
    return None


def _reserve_state(item: Mapping[str, Any]) -> bool | None:
    """预约按钮是否已点亮。字段不稳定，取不到就返回 None。"""
    modules = item.get("modules")
    if not isinstance(modules, Mapping):
        return None
    dynamic = modules.get("module_dynamic")
    if not isinstance(dynamic, Mapping):
        return None
    for holder in (dynamic.get("additional"), dynamic.get("major"), dynamic):
        if not isinstance(holder, Mapping):
            continue
        reserve = holder.get("reserve")
        if not isinstance(reserve, Mapping):
            continue
        button = reserve.get("button")
        if isinstance(button, Mapping):
            status = button.get("status")
            if status in (1, 2) and not isinstance(status, bool):
                return status == 2
        status = reserve.get("button_status")
        if isinstance(status, bool):
            return status
        if status in (1, 2):
            return status == 2
    # reserve.state describes the reservation/event, not whether this account joined.
    return None
