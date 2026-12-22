from types import SimpleNamespace

import pytest

from tobili.adapters.bili.prober import BiliProber
from tobili.domain.action import ActionKind
from tobili.domain.probe import ProbeState
from tobili.usecases.pool import history_pending


def probe_for(read):
    calls = []

    def replies(**kw):
        calls.append(kw["cursor"])
        return {"data": read(kw["cursor"])}

    reader = SimpleNamespace(profile=lambda: SimpleNamespace(uid="123"), _reply_page=replies)
    return BiliProber(None, reader), calls


def page(start, total, owner=None):
    end = min(start + 20, total)
    return {
        "replies": [
            {"rpid": i, "mid": 123 if i == owner else 456} for i in range(start + 1, end + 1)
        ],
        "cursor": {"all_count": total, "next": end, "is_end": end == total},
    }


def check(probe):
    return probe.did(ActionKind.COMMENT, dyn_id="123456", payload={})


@pytest.mark.parametrize("owner, expected", [(None, ProbeState.ABSENT), (93, ProbeState.PRESENT)])
def test_five_complete_pages_are_checked_in_one_pass(owner, expected):
    probe, calls = probe_for(lambda start: page(start, 100, owner))
    assert check(probe) is expected
    assert calls == [0, 20, 40, 60, 80]


def test_resume_only_proves_presence_and_stops_at_the_last_page():
    probe, calls = probe_for(lambda start: page(start, 220))
    for _ in range(4):
        assert check(probe) is ProbeState.UNKNOWN
        assert history_pending(probe.last_reason)
    assert check(probe) is ProbeState.UNKNOWN
    assert calls[3:6] == [0, 60, 80] and calls[-1] == 200
    assert "人工核对" in probe.last_reason
    assert not history_pending(probe.last_reason)


def test_pinned_comment_is_positive_evidence_but_never_increases_coverage():
    data = page(0, 21)
    data["cursor"]["is_end"] = True
    data["upper"] = {"top": {"mid": 456, "rpid": 21}}
    probe, _ = probe_for(lambda start: data)
    assert check(probe) is ProbeState.UNKNOWN
    data["upper"]["top"]["mid"] = "123"
    assert check(probe) is ProbeState.PRESENT


@pytest.mark.parametrize(
    "field,value", [("mid", 0), ("mid", "00123"), ("rpid", -1), ("rpid", True)]
)
def test_invalid_identifiers_do_not_authorize_a_post(field, value):
    data = page(0, 1)
    data["replies"][0][field] = value
    probe, _ = probe_for(lambda start: data)
    assert check(probe) is not ProbeState.ABSENT


def test_long_threads_have_a_finite_automatic_search():
    probe, _ = probe_for(lambda start: page(start, 10000))
    for _ in range(51):
        assert check(probe) is ProbeState.UNKNOWN
        if not history_pending(probe.last_reason):
            break
    assert "人工核对" in probe.last_reason


@pytest.mark.parametrize("fault", ["duplicate", "changed", "partial", "loop", "more", "missing"])
def test_inconsistent_pages_cannot_allow_a_write_or_loop(fault):
    def read(start):
        data = page(start, 40)
        if fault == "duplicate":
            data["replies"][1] = data["replies"][0]
        if fault == "changed" and not start:
            data["cursor"]["all_count"] = 100
        if fault == "partial":
            data["cursor"]["is_end"] = True
        if fault == "loop":
            data["cursor"]["next"] = start
        if fault == "more":
            data["cursor"]["is_end"] = False
        if fault == "missing":
            return {"cursor": {"all_count": 0}}
        return data

    probe, _ = probe_for(read)
    assert check(probe) is ProbeState.UNKNOWN
    assert not history_pending(probe.last_reason)
    assert "人工核对" in probe.last_reason
