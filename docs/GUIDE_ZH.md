# MemCourier 中文使用手册

[快速上手](../README_ZH.md) · [工作流程](WORKFLOW.md) · [发布与验收](RELEASING.md)

## 零命令行快速接入新项目（桌宠向导）

便携版解压后双击 `MemCourier.exe`，pip 用户运行 `memcourier-pet`。升级后请先从旧版右键菜单退出，再重新打开。首次安装见下方[安装与启动](#安装与启动)。

1. **右键小 Gemini → 接入新项目…**　浏览或粘贴项目文件夹路径。可使用中文、空格和 Emoji。检查系统建议的代号，纯中文目录默认建议 `project-1`，可以手动改名。代号必须在本机唯一。
2. **选择同步方式。** 默认勾选 Drive 发布。首次使用时选择已经存在的同步文件夹，例如 `~/AI-Sync`，确认该目录允许共享项目记忆。以后可直接沿用默认目录。点击「修改」会在提交后更新所有使用默认目录的项目。取消勾选即可仅接入本机，日后可通过剪贴板分享快照。
3. **核对后点击「一键初始化并生成快照」。** 已有项目显示「登记项目并生成快照」。程序先保存本机登记，再检查隐私并导出。成功后核对代号、目录与 12 位版本号。可以直接打开项目或快照目录。[查看完成页](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-connected.png)
4. **点击「一键复制 Gemini Skill 指令模板」。** 前往网页版 Gemini，新建或打开 Skill，按 `Ctrl+V` 粘贴。等待 Drive 上传后关联 `<项目代号>.snapshot.txt`。核对首条回复中的项目和版本。若版本落后，通过「项目快捷操作 → 复制快照到剪贴板」传递最新内容。

![接入新项目向导](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-enroll.png)

已有 `.ai/memcourier.toml` 时沿用并锁定原代号。只有 `.ai/STATE.md` 时补建项目配置。两种情况都保留原记忆和 `AGENTS.md`。项目配置存在但状态文件丢失时，请恢复原文件后再导出，防止空白模板替换旧快照。

隐私检查拦截时，向导显示行号、类别和脱敏片段。已完成的本机登记会保留，旧快照保持原样。修正 `STATE.md` 后在原窗口重试，或关闭窗口后通过「项目快捷操作」手动导出。成功写入同步目录仅代表本机文件已更新，云端版本仍需核对。

## 项目管理

右键选择 **管理已登记项目…**。列表会标红失效的目录。路径过长时，悬停可查看完整路径。

- **打开目录** 可直接进入所选项目。右键「项目快捷操作 → 项目名」还可用系统默认程序打开 `.ai/STATE.md`、查看状态、手动导出或复制快照。
- **开启 / 关闭 Drive 发布** 即时保存到本机。该开关只控制导出权限，日常修改与回写完成后仍由你决定何时导出。可通过「修改默认同步目录…」设置或更换默认目录，已有快照保留在原位置。单独配置过导出目录的项目继续优先使用自己的路径。
- **取消登记（移出列表）** 需二次确认，仅从本机 `config.toml` 移除选中项目。项目目录、记忆、规则、备份和 Drive 快照全部保留。项目搬家后，可先取消旧登记，再用向导选择新位置。

![管理已登记项目](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-projects.png)

## 小 Gemini 桌宠 · Windows 11

这是单独运行的透明悬浮窗口。它只在用户点击时读取剪贴板，不监听聊天记录，也不会在回写后自动导出。桌宠直接使用项目内的 Python 接口。没有安装 Qt 时，原来的五个 CLI 命令仍可使用。

### 安装与启动

项目目录里已经有 `.venv-pet` 时，直接双击 `.venv-pet\Scripts\memcourier-pet.exe`，或在 PowerShell 里执行下面最后一行。该入口使用 Windows GUI 子系统，不需要一直开着终端。没有自动设置开机启动。

```powershell
# 从源码首次安装时执行前三行。需要 Python 3.11+。
$base = 'python'
& $base -m venv .venv-pet
& .\.venv-pet\Scripts\python.exe -m pip install -e '.[pet,dev]'

# 日常启动
& .\.venv-pet\Scripts\memcourier-pet.exe
```

如果需要从控制台看启动诊断，执行 `.\.venv-pet\Scripts\memcourier.exe pet`。只使用安装包时，可以在 wheel 所在目录执行 `python -m pip install "memcourier-0.6.0-py3-none-any.whl[pet]"`。Windows 默认安装 PySide6，其他平台可选 `memcourier[pet]`。

### 鼠标和键盘

| 操作 | 行为 |
|---|---|
| 按住左键拖动 | 移动到任意显示器，松开时靠近左、右、下边缘会平滑贴边，左侧自动镜像 |
| 单击桌宠 | 剪贴板以 `{` 或代码围栏开头时，读取补丁并按项目预览。其他内容只触发轻戳动画 |
| 短时间三次独立轻戳 | 触发露齿笑彩蛋。两次点击被系统识别为双击时优先打开回写窗口 |
| 双击 / 托盘菜单 | 打开回写窗口，无可用补丁时可手动粘贴 |
| 右键 | 接入与管理项目、项目快捷操作、粘贴预览、切换皮肤、偏好、静音、隐藏到托盘或退出 |
| `Ctrl+V` / `Esc` | 在展开的 JSON 编辑框粘贴 / 关闭对话框。修改原文后要点击“重新预览” |
| 单击托盘图标 | 显示或隐藏桌宠。系统托盘不可用时不提供隐藏入口 |

没有注册全局键盘快捷键。提示气泡约 4 秒后收起，悬停暂停，默认鼠标穿透。外观设置可调整为 64–180 个逻辑像素、25%–100% 不透明度，也能关闭置顶、吸附、呼吸或穿透。

### 气泡、字体和音效

![暗色背景下的普通提示、回写成功与版本冲突气泡](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-bubbles-dark.png)

右键桌宠，选择 **外观与偏好设置 → 气泡与音效**。在深色预览区可立即看到字体和字号的变化，点击「保存偏好」后生效。选择「取消」会保留原有设置。[查看设置窗口](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-feedback.png)

- **气泡**采用约 96% 不透明的乳白底、深梅紫文字和薰衣草描边。成功时出现薄荷绿对勾，告警时出现玫红色感叹号。气泡随屏幕边缘调整位置，尾标指向桌宠，顶部空间不足时翻至下方。
- **字体**默认按幼圆、微软雅黑 UI 和系统默认无衬线字体的顺序匹配。可选择系统字体，或将自己的 `.ttf`、`.otf` 文件放在 `~/.config/memcourier/fonts/` 后重启桌宠。字体只在当前进程注册，安装包不附带字体。选定的字体不可用时采用默认匹配。字号可调范围为 10–18 pt。
- **音效**默认开启，音量为 70%。右键勾选「静音」立即停止并记住设置。设置页可以调节 0%–100% 音量，用「试听」听轻戳声。音量仅作用于桌宠，不会调节系统音量。
- **事件**轻戳对应按压和回弹两段音，三连戳与成功回写、复制、导出对应短铃音，版本冲突、隐私拦截等失败对应提醒音。正常等待确认时保持安静。新事件取消前一次未播放的回弹，避免连戳后积压。使用 PySide6 内置的 QtMultimedia，离屏、没有可用音频设备或加载失败时静默运行。

旧版 `pet.toml` 可直接使用。新字段如下，空字体名表示自动匹配。

```toml
bubble_font_family = ""
bubble_font_size = 13
sound_enabled = true
sound_volume = 0.7
```

### 第一次回写

1. 用桌宠向导接入项目，或在目标仓库运行 `memcourier init`。从 Gemini 复制完整 JSON。
2. 单击桌宠，核对项目、目录、旧版与新版、摘要和红绿差异。版本冲突或未登记时无法确认。隐私拦截只显示来源、行号和脱敏信息。
3. 点击“确认回写”。程序重新核对版本、备份原文件并原子更新。完成后会显示新版本和备份路径。窗口中的每次确认都只对已预览的内容生效。
4. 若 `publish = true`，可再手动点击“导出最新快照到 Drive”。此时会再次验证路径、版本与隐私。导出失败不回滚已经完成的本地回写。Drive 是否完成上传及 Skill 是否刷新，仍以实际读取结果为准。

### 皮肤和独立配置

经典紫瞳和粉金异瞳已随包内置。右键“切换皮肤”可直接切换。自定义时，把下列 5 个透明 PNG 放在 `~/.config/memcourier/skin/`，或从“外观与偏好设置”选择本机已有的皮肤目录并保存。重新选择即可重载，无需重启。建议 360 × 360 像素正方形，缺失或损坏的单帧自动显示四角星。

| 文件名 | 用途 |
|---|---|
| `idle.png` | 待机和轻微呼吸 |
| `eat.png` | 回写或项目操作进行中 |
| `grin.png` | 回写、导出或复制成功，三连戳 |
| `wait.png` | 等待确认或发生告警 |
| `xd.png` | 轻戳和按压回弹 |

桌宠把坐标、贴边、尺寸、不透明度、皮肤、开关和最近操作的项目名写入 `~/.config/memcourier/pet.toml`。不在其中存放补丁、剪贴板正文或凭据。损坏或缺失的偏好会回退到默认值。退出后移开这个文件可以重置外观，不会修改核心 `config.toml`。

### 开源参考与致谢

- [yunjuanyunshu114-byte/antigravity-observer](https://github.com/yunjuanyunshu114-byte/antigravity-observer) 提供两套五帧表情以及贴边、镜像、气泡交互参考。轻戳、成功和告警的音效素材与交互设计也来自该 MIT 项目。`boing_press.wav`、`boing_release.wav`、`combo_chime.wav` 和 `review_alert.wav` 直接取自 v1.3.0 的 `assets/sounds/`，按原始字节打包，未重采样。本包将用户提供的 v1.3.0 中 `assets/frames/` 和 `assets/skins/heterochromia/` 的透明 WebP 无缩放转存为 PNG，分别放在 `src/memcourier/pet/assets/skins/purple/` 和 `heterochromia/`。完整版权声明与 MIT 文本见 [THIRD_PARTY_LICENSES.md](../THIRD_PARTY_LICENSES.md)。
- [MeteorNOX/DeepSeek-Balance-Whale-Widget](https://github.com/MeteorNOX/DeepSeek-Balance-Whale-Widget) 是上游的交互参考，感谢其按压回弹、贴边和气泡设计思路。MemCourier 的实现独立于 IDE。

## 在本机直接使用

在 MemCourier 源码目录打开 PowerShell。已安装到本项目的 `.venv` 时，以下命令不需要激活环境，也不依赖 PATH 中的 `python.exe`。

```powershell
$memcourier = (Resolve-Path -LiteralPath '.\.venv\Scripts\memcourier.exe').Path
& $memcourier --help
& $memcourier init --help
& $memcourier init --project memcourier --dry-run
```

`init` 以 **当前工作目录** 为项目根，不向上寻找 Git 仓库。切换到目标项目后继续使用上面保存的绝对路径。以下命令以虚构的 `notes-demo` 为例，请为每个项目选用唯一标识。

```powershell
& $memcourier init --project notes-demo --dry-run
& $memcourier init --project notes-demo
& $memcourier init
```

第一行只预览文件清单，第二行写入，第三行应显示无需修改。首次未指定 `--project` 时尝试将目录名转为小写。中文或带空格的目录可直接指定 ASCII 标识。标识长度为 1 至 64，首字符为小写英文字母或数字，其余可再包含 `-`、`_`。Windows 保留名不能使用。后续沿用项目配置中的标识。

## 旧版迁移

先退出旧桌宠。首次启动新版桌宠或执行非预览命令时，程序会把 `~/.config/memsync/` 中的登记文件、桌宠偏好、皮肤 PNG 和字体复制到 `~/.config/memcourier/`，保留原件。迁移完成后只维护新目录，外部自定义皮肤目录仍沿用原路径。首次迁移发现同名文件内容不同时会停止，请先备份、核对并移走旧目录。

旧项目可以直接查看状态。在项目根目录运行 `memc init --dry-run` 预览，再运行 `memc init` 复制项目配置、更新交接标记。已有记忆、版本号和自定义交接内容会保留。桌宠接入已有项目时保留原交接规则。若 `.ai/memsync.toml` 与 `.ai/memcourier.toml` 内容不同，请先核对并备份旧文件，再将其移出 `.ai/`。升级完成后请只使用新版客户端。

## 文件分工

| 文件 | 首次初始化 | 后续运行 |
|---|---|---|
| `.ai/STATE.md` | 建立含 8 个固定章节的 Markdown | 已存在则保留原文，内容过长时提醒 |
| `.ai/memcourier.toml` | 设置项目标识和提醒阈值 | 保留已有值，拒绝冲突标识 |
| `AGENTS.md` | 追加带首尾标记的交接规则 | 已有完整标记时不改写，标记损坏时停止 |
| `~/.config/memcourier/config.toml` | 登记绝对路径，新建条目默认关闭发布 | 补齐缺失的 `repo_path`，保留其他条目与注释，不静默改绑 |

初始化不会填写开发成果。开始工作时请让本地 AI 根据真实项目维护「项目目标」「长期记忆」「已确认决策」「当前阶段」「最近完成」「当前阻塞」「下一步」「验证结果」。正文保持简短，不写入凭据或私密内容。

项目配置样例如下。省略 `warn_chars` 时默认 1500，设置为正整数即可更改，只提醒不截断。

```toml
schema_version = 1
project = "notes-demo"
warn_chars = 1500
```

## 配置 Drive 发布

本机文件位于 `~/.config/memcourier/config.toml`。Windows PowerShell 中可用 `$HOME\.config\memcourier\config.toml` 定位。保留 `init` 登记的实际 `repo_path`，只修改需要的配置。每个项目表只出现一次。下方 ~ 表示用户主目录，写入 TOML 时请替换为实际绝对路径。

```toml
[defaults]
export_dir = '~/AI-Sync'

[projects.notes-demo]
repo_path = '~/Projects/notes-demo'
publish = true
# export_dir = '~/Other-Dir'
```

- 项目表中的 `export_dir` 优先于 `[defaults].export_dir`。旧版只有项目表的配置仍然可用。路径应为绝对路径，建议在 TOML 中用单引号保留 Windows 反斜杠。
- 只有项目表的 `publish = true` 会允许发布。CLI 初始化默认关闭，桌宠向导按提交时的勾选状态保存。两处均未填目录时无法导出。`copy` 不依赖设备配置，无需开启发布。
- 发布前确认目标目录已经存在，且只用于存放允许共享的内容。程序不新建挂载盘或导出目录，不把仓库、配置、日志和备份放进网盘。

项目移动后，请先确认旧目录已经不再使用，再修改本机对应条目的 `repo_path`。不要把相同标识分给两份不同的工作副本。若已有项目表缺少路径，请使用标准的 `[projects.name]` 表头或直接补齐；遇到无法无损修改的 TOML 写法，初始化会停止。

## 日常使用

所有命令均在目标项目根目录运行。下文沿用前面定义的 `$memcourier` 绝对路径。已激活环境时也可直接输入 `memcourier`。

```powershell
& $memcourier status
& $memcourier export --dry-run
& $memcourier export
& $memcourier status
```

1. **核对本地状态。** `status` 显示项目、12 位版本及前 6 位、字符数与提醒阈值、「下一步」最后一条、发布开关、有效目录和目标文件。空章节显示“空”，疑似敏感的待办不回显。
2. **预览再发布。** `export --dry-run` 检查项目、发布开关、目录、目标文件、隐私和字符数，显示预计字节数及路径，不创建临时文件。实际写权限、同步锁和剩余空间只能在真正写入时最终确认。
3. **首次绑定。** 在 Gemini 的项目 Skill 中通过“从云端硬盘添加”绑定固定的 `<project>.snapshot.txt`。可使用 [Skill 指令模板](../src/memcourier/templates/GEMINI_SKILL.md)。不要手工编辑快照，下次会替换它。
4. **切换会话。** 让 Skill 重新报告项目、完整版本和最后一条待办。先比前 6 位，再核对项目、完整版本和正文。若未挂载、读到旧版或无法确认，执行下方命令，手动粘贴并指定以此版本为准。

```powershell
& $memcourier copy
```

`copy` 使用 Windows 自带的 Windows PowerShell 和 .NET Unicode 剪贴板。正文通过 UTF-8 标准输入传递，保留中文、Emoji 与 LF。成功时会替换当前剪贴板内容，请留意系统剪贴板历史及跨设备同步。

### 如何读懂 status

| 输出 | 含义与处理 |
|---|---|
| `synced` | 目标文件头中的项目和版本与本地一致。只比较头部，不验证云端上传、Skill 读取或文件正文完整性 |
| `outdated` | 版本不同，核实本地状态后重新导出 |
| `not exported` | 目标目录存在，快照尚未创建 |
| `unknown` | 文件头缺失、损坏或项目不符，先检查绑定和目录 |
| `unavailable` | 目录无法访问、目标类型异常或文件不可读。检查 Drive 客户端和权限 |
| 发布已关闭 / 未配置 | 检查设备上的项目表和默认目录。关闭时不访问目标文件 |

### 快照与隐私约定

`export` 和 `copy` 使用同一套渲染逻辑。状态文件以 UTF-8 读取，去掉开头可选的 BOM，将 CRLF 或 CR 变成 LF，保留其余正文及末尾换行。只对规范化正文的 UTF-8 字节计算 SHA-256，取前 12 位小写十六进制作为 `revision`。相同正文在不同项目中版本可相同，必须同时核对 `project`。时间戳含本地时区，随每次渲染变化。

```text
---
project: notes-demo
revision: <12 位小写十六进制>
exported_at: 2026-12-15T12:00:00+08:00
source: .ai/STATE.md
---

<规范化后的完整正文>
```

- 在创建临时文件或启动剪贴板进程前检查私钥头、常见 AI / Google / GitHub / AWS / Slack 凭据、长 Bearer Token 和明显的凭据赋值。报错只显示行号、分类和遮盖后的片段。先删除敏感内容再重试。隐私检查有能力边界，仍需人工核对私有路径、个人数据和业务机密。
- 预览、状态、复制与导出均支持 `warn_chars` 软提醒，超限不会截断，也不会改写原文。
- 实际导出先在目标同目录写入无 BOM 的 UTF-8、LF 文件，关闭后用 `os.replace` 替换固定文件。遇到 `PermissionError` 依次等待 0.2、0.5、1.0 秒，仍失败会清理本次临时文件并保留旧快照。固定路径有助于保留 Drive 绑定，实际文件 ID 与刷新延迟需要在目标客户端核对。

## 从 Gemini 回写本地

先将 [Gemini Skill 模板](../src/memcourier/templates/GEMINI_SKILL.md) 中的「写回 JSON 契约」更新到你的 Skill。请 Gemini 根据最新快照和已确认的决定生成更新块。先预览并核对项目、路径、版本与差异，再执行同一命令去掉 `--dry-run`。**不带该选项时立即执行，不另弹确认。** 如担心两次操作间剪贴板变化，优先使用已保存的补丁文件。

```powershell
# 在目标项目根目录执行，沿用上方的 $memcourier
& $memcourier apply --file '.\patch.json' --dry-run
& $memcourier apply --file '.\patch.json'
& $memcourier status
```

每次必须选一个来源。下列命令为互斥的替代示例，不要对同一补丁连续应用。`--stdin` 要求 UTF-8，避免在旧版 Windows PowerShell 中使用默认系统编码的文本管道。

```powershell
# 从任意目录使用项目登记路径
& $memcourier apply --clipboard --route --dry-run
& $memcourier apply --clipboard --route

# 用子作用域设置 UTF-8 管道编码
& {
    $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    Get-Content -LiteralPath '.\patch.json' -Encoding UTF8 -Raw | & $memcourier apply --stdin --dry-run
}
```

默认只作用于当前目录。`--route` 按 `project` 查询本机 `[projects.<项目名>].repo_path`，忽略当前工作目录，不接受补丁指定路径。找不到登记或目录、未初始化、项目名不符都会终止。`publish` 开关不影响回写。**apply 不写 Drive 快照，也不执行 export。** 用户可以检查新状态后另行执行 `memcourier export`。

### 契约示例与操作语义

示例项目和版本只作演示，必须使用实际快照的字段。允许裸 JSON 或被单个 JSON 代码块包裹的对象。重复键、额外字段、混杂说明文字均拒绝。版本字段 `schema_version` 必须是整数 1，只有字符串 `summary` 可以省略。

```json
{
  "schema_version": 1,
  "project": "test-demo",
  "base_revision": "a3f9c210e4b8",
  "summary": "补充已确认的验收计划",
  "operations": [
    {"section": "下一步", "action": "append", "items": ["验证中文和 Emoji 回写"]}
  ]
}
```

`operations` 至少一项，每项仅允许 `section`、`action`、`items`。章节名称必须与 [状态模板](../src/memcourier/templates/STATE.md) 中的 8 个二级标题之一完全一致。整个补丁按数组顺序计算，任一校验失败则不提交部分结果。条目是非空单行字符串，不能以 `#` 开头。写入时统一使用 `- ` 列表前缀。

| 操作 | 语义 |
|---|---|
| `append` | 非空列表，跳过现有或本次重复的条目 |
| `remove` | 非空列表，按条目正文精确匹配，保留仅部分相似的条目。缺少任何一项就终止 |
| `replace` | 重写该节的全部正文，未列出的内容会丢失。空数组清空该节 |

预览会检查完整候选正文和摘要是否含敏感信息。差异中已删除的敏感行也会遮盖。超出 `warn_chars` 时保留全文并提醒。预览不创建备份，不保证执行时磁盘空间或权限仍然可用。

### 备份、并发和恢复

- 有实际变化才备份。`.ai/backups/STATE.YYYYMMDD-HHMMSS.<旧版本>.md` 保留修改前的原始字节，含旧 BOM 和换行。重名时追加 `.01` 等序号。建议在目标项目 `.gitignore` 中加入 `.ai/backups/`。备份可能含历史敏感信息，请勿上传。
- 新状态用无 BOM 的 UTF-8 和 LF 写入同目录临时文件后原子替换。未涉及章节保留正文及排版。备份失败不改原文，替换失败保留备份并提示路径。
- MemCourier 实例之间使用文件锁。提交前重新核对路由、项目和版本，并在替换前再次检查原始字节。外部编辑器不受此锁约束，避免与本地 AI 同时写该文件。
- 版本冲突时先看 `status`，通过 `copy` 或重新导出把最新快照交给 Gemini 重新判断，不能直接篡改补丁版本。章节缺失或重复时对照模板人工修复。需要恢复时，先保留当前状态，再比较备份和现有文件，确认后恢复需要的内容并运行 `status`。

### 桌面端 Python 接口

```python
from pathlib import Path
from memcourier.apply import preview_apply, execute_apply, PrivacyBlocked, RevisionConflict
from memcourier.config import ConfigError

plan = preview_apply(Path("patch.json").read_bytes(), route=True)
# 向用户展示 plan.root、project、summary、old_revision、new_revision、changes 和 chars。
# 用户确认同一个预览后才调用 execute_apply(plan)，返回值的 backup 为备份路径或 None。
```

也可以用 `preview_apply(text, root=项目目录)` 指定本地项目。`RevisionConflict` 提供 `expected` 和 `current`，`PrivacyBlocked.findings` 只包含来源及脱敏信息。其他可处理错误使用 `ConfigError` 或系统 I/O 异常。预览对象在内存中持有输入，勿记录或持久化整份对象。执行接口会再次验证预览。

## 安装与验证

以下脚本使用 Python 3.11+ 创建隔离环境。仅开发测试需要 `pytest`。

```powershell
$base = 'python'
& $base -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -e '.[dev]'
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\memcourier.exe --help
```

从 wheel 安装到新的验证环境，运行命令行冒烟测试。脚本使用临时用户目录、含中文和 Emoji 的项目路径以及模拟同步目录，连续替换 5 次。剪贴板使用内存替身。测试不连接真实 Drive 或 Gemini。

```powershell
& .\.venv\Scripts\python.exe -m pip wheel . --no-deps --wheel-dir dist
& $base -m venv .venv-check-06
& .\.venv-check-06\Scripts\python.exe -m pip install dist/memcourier-0.6.0-py3-none-any.whl
& .\.venv-check-06\Scripts\python.exe tests\smoke_install.py

# 独立桌宠环境的离屏测试
& .\.venv-pet\Scripts\python.exe -m pytest tests/test_pet.py tests/test_feedback.py tests/test_project_dialogs.py -q
& .\.venv-pet\Scripts\python.exe tests\render_pet_preview.py
& .\.venv-pet\Scripts\python.exe tests\render_projects.py
```

## 项目结构

```text
pyproject.toml                  包信息、命令入口、测试依赖和模板分发
src/memcourier/
  cli.py                        核心命令与可选桌宠启动入口
  pet/                          独立 Qt 桌宠、窗口、项目操作、偏好及双皮肤
  apply.py                      预览与执行、版本复核、备份和原子替换
  protocol.py                   严格 JSON 契约解析
  state.py                      章节编辑与差异生成
  config.py                     TOML 解析、标识校验、设备登记
  registry.py                   本机登记、发布开关和默认目录的局部更新
  projects.py                   项目识别、接入、首次导出与 Skill 模板读取
  paths.py                      路径类型与链接检查
  snapshot.py                   正文规范化、版本、快照和待办
  privacy.py                    敏感信息检测和脱敏提示
  publish.py                    发布检查、快照比对、同目录替换与重试
  clipboard.py                  Windows Unicode 剪贴板
  initialize.py                 预检查、按文件替换和失败恢复
  templates/
    STATE.md                    项目状态模板
    AGENTS.md                   本地 AI 规则段
    GEMINI_SKILL.md             Gemini Skill 的交接指令模板
tests/
  test_init.py                  配置、文件完整性、故障和命令测试
  test_sync.py                  版本、配置、导出、隐私、故障测试
  test_clipboard.py             模拟剪贴板与真实 UTF-8 管道回环测试
  test_apply.py                 回写契约、路由、冲突和故障恢复
  test_pet.py                   可选 PySide6 组件离屏测试
  test_feedback.py              气泡对比度、字体、音效与旧版偏好回归
  test_projects.py              登记保真、冲突、回滚与模板验证
  test_project_dialogs.py       向导、管理、隐私重试和快捷操作的离屏测试
  test_distribution.py          入口、迁移与资源定位回归测试
  render_projects.py            在隔离环境生成五张脱敏界面截图
  render_pet_preview.py         以隔离目录重建暗色预览图与设置页截图
  smoke_install.py              独立安装后的命令行验证
```

## 出错后如何判断

| 现象 | 处理方法 |
|---|---|
| 找不到项目文件 | 在项目根目录运行，首次使用前先 `init` |
| 已登记到其他目录 | 核实 `repo_path`，避免同名项目相互覆盖 |
| `publish` 未启用或没有 `export_dir` | 按本机配置示例补齐或使用 `copy` |
| 导出目录不存在或不可写 | 确认虚拟盘已挂载、同步目录存在、当前账号可写 |
| 目标文件被占用 | 等待 Drive 释放文件或关闭占用程序，再次执行 `export` |
| 隐私检查拦截 | 检查提示行，删除敏感内容。不会自动改写源文件 |
| 剪贴板写入失败 | 检查本机 PowerShell 是否可用、当前是否为交互桌面、剪贴板是否被占用 |

- 退出码 0 表示成功或无需修改，1 表示配置或文件操作失败，2 表示命令参数错误。
- 初始化先检查输入与现有文件，再逐个写入同目录临时文件并替换。普通写入异常会尝试恢复已完成的更改。空目录可能保留。若回滚时发现外部编辑，会保留该编辑并提示人工核对。
- 初始化不是跨文件事务，进程强制终止或断电可能留下部分文件。请检查后重新执行 `init --dry-run`，确认差异后再运行 `init`。同一项目请轮流操作。
- 已有文件需采用 UTF-8，可带 BOM。无法解析的配置、损坏的标记、链接或目录联接会阻止初始化。工具不会自动重置已有文件。
