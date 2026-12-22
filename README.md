<div align="center">
  <img src="ui/public/icon.png" width="76" alt="toBili 图标" />
  <h1>toBili</h1>
  <p><strong>把散落在动态里的抽奖，整理成看得清、跟得上的奖品清单。</strong></p>
  <p>B 站抽奖活动管理工具 · 本机多账号 · Windows / macOS</p>
  <p>
    <a href="https://github.com/menyuhe/toBili/releases/latest">下载桌面版</a> ·
    <a href="docs/public/GUIDE.md">使用指南</a> ·
    <a href="docs/public/MAC.md">Mac 安装</a> ·
    <a href="docs/public/CHANGELOG.md">更新记录</a> ·
    <a href="https://github.com/menyuhe/toBili/issues">反馈问题</a>
  </p>
  <img alt="AGPL-3.0-or-later" src="https://img.shields.io/badge/license-AGPL--3.0--or--later-2063AE?style=flat-square" />
  <img alt="Python 3.12+" src="https://img.shields.io/badge/Python-3.12%2B-176B68?style=flat-square" />
  <img alt="Windows / macOS" src="https://img.shields.io/badge/desktop-Windows%20%7C%20macOS-2063AE?style=flat-square" />
</div>

<br>

![toBili 0.2.37 运营中心](docs/public/media/overview.png)

刷到活动、记下截止时间、切换账号、回头找开奖公告——事情不复杂，分散在不同页面里却很容易漏。toBili 把这些步骤放到同一个本机工作台：**先挑奖品，再安排参与，最后核验和收尾。**

话题和 UP 合集由本机账号共用；参与历史、消息标记与任务计划各自保存。你可以只用它整理活动，也可以为自己的账号开启定时任务。

## 下载与开始

| Windows | Mac · Apple 芯片 | Mac · Intel |
|:---:|:---:|:---:|
| [下载 EXE](https://github.com/menyuhe/toBili/releases/latest/download/toBili.exe) | [下载 arm64 ZIP](https://github.com/menyuhe/toBili/releases/latest/download/toBili-macOS-arm64.zip) | [下载 x86_64 ZIP](https://github.com/menyuhe/toBili/releases/latest/download/toBili-macOS-x86_64.zip) |

[全部安装包、源码与 SHA256 校验值](https://github.com/menyuhe/toBili/releases/latest)

1. **启动并登录。** Windows 将 EXE 放进独立文件夹；Mac 解压后放进「应用程序」。扫码添加自己的账号，新账号默认不开启自动任务。
2. **找到感兴趣的奖品。** 在「活动中心 → 订阅源」添加话题、UP 合集，或读取[公开奖品目录](https://tobili.4wdo.cn/public/)。筛选活动、校对资料，再加入待参与。
3. **按自己的节奏安排。** 顶栏「定时任务」设置当前账号的功能、周期与范围；到「挂机运作」查看各账号的进度和下一次执行时间。

Windows 需要 WebView2 Runtime。任务只在程序运行、电脑联网时执行；持续挂机可使用 `toBili.exe --tray`。详细安装、升级和数据位置见[使用指南](docs/public/GUIDE.md)。

## 从一份清单，到一轮完整流程

![挑选奖品、加入队列、设置排期与查看账号状态](docs/public/media/workflow.gif)

*截图与动图摄自 0.2.37 开源版。画面中的账号、奖品和关注分组均为演示数据。*

| 想解决的问题 | toBili 怎么做 |
|:---:|:---:|
| 奖品信息埋在长篇动态里 | 简明奖品名、数量与截止时间放在列表中，点击标题查看原动态 |
| 互动抽奖和预约抽奖容易混淆 | 优先读取官方组件中的奖品、时间、状态和条件，模型按需补充正文与图片 |
| 账号多，不清楚哪个正在跑 | 每个账号单独显示当前事项、下一事项、倒计时和登录状态 |
| 不知道订阅到底更新了什么 | 话题、合集、识别、参与和核验日志分别记录具体进度 |
| 有活动失败，怕挡住后面的 | 单条业务问题保留原因；能继续的任务接着处理，未知发送结果先核查 |
| 到了开奖时间，还要回头翻动态 | 开奖核验结合官方组件、公告与消息；可人工校对结论 |
| 历史转发越来越多 | 先查看清理清单与核验依据，再执行删除；到期不会直接当成未中奖 |

## 0.2.39 评论历史核查

只要求转发、正文明确无需评论的活动会跳过评论核查和发送。活动要求转评、留言或口令时，仍会核对本人评论。

评论数不超过 200 条时，程序会尝试在一轮内查完。更大的评论区会分轮继续查找本人评论。只有当轮从首页核对到末页、数量一致且没有本人评论时，才会进入后续发送检查。跨轮累计查完不能证明没有评论过。

旧的「评论历史核查中」记录会按原排期分批复核。若平台返回的记录不全或翻页停滞，程序会停止自动重试。请在「待参与 → 待处理」点击奖品打开原动态，确认已完成后可移出待参与。

## 0.2.38 清理暂停与恢复

风控触发后，该账号的清理暂停，其他排期继续运行。可在账号卡查看原因并恢复；恢复时会核对近期风控和未读消息。自动清理每次最多删除一条。参与写入及上一次删除尝试后至少等待 5 分钟。

![账号卡上的清理暂停提示与恢复入口](docs/public/media/cleanup-paused.png)

## 0.2.37 更新了什么

**在「挂机运作」管理通用任务。** 话题更新、UP 合集更新和本机活动库整理由本机账号共用。来源卡会显示下次执行时间；到期遇到账号正忙或等待登录，也能看到原因。

**从账号卡进入个人任务。** 点「任务设置」调整这个账号的参与范围、每轮上限、开奖核验或未中奖转发清理。停止个人任务后，通用排期继续运行。

**按 UID 核对关注分组。** 打开账号卡上的「关注分组」，可以看见分组名称和人数。输入 UP 主 UID，就能查到这个账号把对方放进了哪个分组。

![在挂机运作查看通用排期，并按 UID 核对关注分组](docs/public/media/standby-groups.gif)

开启「清理未中奖转发」后，程序只清理本账号已确认未中奖的本人转发。取关还要核对关注来源和相关活动；已分组、特别关注、中奖或结果待核实的关注都会保留。

[查看完整更新记录](docs/public/CHANGELOG.md)

<details>
<summary><strong>展开界面图集：奖品、订阅、排期、账号与深色主题</strong></summary>

### 奖品列表：先看想要什么，再决定参加哪个

![发现奖品与截止时间](docs/public/media/discover.png)

### 订阅源：话题与合集分开管理，本机账号共用

![话题与 UP 合集订阅](docs/public/media/sources.png)

### 定时任务：按账号设置周期、数量与参与范围

![定时任务设置](docs/public/media/schedule.png)

### 挂机运作：当前状态、登录检查和下一事项

![多账号状态与排期](docs/public/media/accounts.png)

### 运行记录：追到具体来源和具体步骤

![分类运行日志](docs/public/media/activity.png)

### 深色主题：沿用同样的布局，记住你的选择

![深色运营中心](docs/public/media/dark.png)

</details>

## 用之前，几个常见问题

**必须配置大模型吗？** 不是。官方互动与预约组件优先提供结构化信息；你也可以人工修改奖品和时间。需要识别正文、图片或生成参与文案时，再配置自己的兼容模型接口。模型识别不是对奖品或开奖时间的保证。

**已经参与过的，会不会再发一次？** 程序会查参与账本与平台状态；已成功或结果未知的转发、评论不会盲目重发。历史核查没完成的条目会显示待处理，不应把“整轮运行结束”理解成“每条活动全部完成”。

**为什么开着任务，却没有新增参与？** 可能没有符合条件的活动、达到每小时上限、正在冷却，或账号需要重新登录。先看「挂机运作」和最新参与日志，不必反复点击参与一次。具体状态与处理方式见[登录与任务排查](docs/public/GUIDE.md#登录与任务排查)。

**更新后需要重新建账号吗？** 同一系列版本升级保留原数据：Windows 退出后替换原文件夹里的 EXE，保留 `data/`；Mac 覆盖原应用，保留 Application Support 中的数据。跨电脑复制凭据可能需要重新扫码。从历史旧实现迁移请先看[迁移说明](docs/public/MIGRATION.md)。

## 数据与运行方式

- **账号与历史留在本机。** Windows 用当前系统用户的 DPAPI 加密凭据，Mac 用登录钥匙串保管加密密钥。
- **公开目录匿名只读。** 获取奖品、原动态、公开 UP 信息和修订，不上传账号、参与记录或私信；目录不可用时仍可使用自己的订阅源。
- **模型服务由你选择。** 配置模型后，待识别正文、图片或参与文案上下文会发给对应服务。模型密钥保存在本机保险库。
- **时间可以校对。** 明确开奖时间优先；估算日期不是官方确认时间。手动修订会保留，详细规则见[时间与资料校对](docs/public/GUIDE.md#时间与资料校对)。
- **执行按本机账号串行。** 本机锁不协调另一台电脑；不要让多台设备同时为同一账号执行参与任务。接口变化、网络与平台限制仍可能影响运行。

## 从源码运行

需要 Python 3.12+、uv、Node.js 20+。

```bash
git clone https://github.com/menyuhe/toBili.git
cd toBili
uv sync --locked
cd ui
npm ci
npm run build
cd ..
uv run tobili serve --port 8848
```

浏览器打开 `http://127.0.0.1:8848`。Windows 与 macOS 共用界面和业务代码。

[构建与验证](docs/public/GUIDE.md#验证与参与开发) · [Mac 原生构建](docs/public/MAC.md) · [项目结构](PROJECT.md) · [反馈与协作](https://github.com/menyuhe/toBili/issues)

## 项目说明

当前实现使用 **AGPL-3.0-or-later**，见 [LICENSE](LICENSE)。历史版本与许可证保留在原标签中。toBili 是非官方工具，与哔哩哔哩无隶属关系。
