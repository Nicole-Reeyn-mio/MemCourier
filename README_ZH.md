# MemCourier — 在 Gemini、Codex 与 Antigravity 之间交接项目记忆

**[English](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/README.md)** · [下载 Windows 免安装版](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/download/v0.6.0/MemCourier-v0.6.0-win64.zip) · [PyPI](https://pypi.org/project/memcourier/) · [中文使用手册](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/GUIDE_ZH.md)

[![PyPI](https://img.shields.io/pypi/v/memcourier.svg)](https://pypi.org/project/memcourier/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/LICENSE)
[![Tests and release](https://github.com/Nicole-Reeyn-mio/MemCourier/actions/workflows/release.yml/badge.svg)](https://github.com/Nicole-Reeyn-mio/MemCourier/actions/workflows/release.yml)

换个 AI 接着做项目，不用重贴整段聊天。**Codex 和 Antigravity 共用一份本地 Markdown 记录。** 你把当前进度交给 Gemini，等它提出修改后，在桌宠或命令行里逐条核对，再决定是否写回。

![两套桌宠皮肤展示轻戳提示、回写成功和版本冲突](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-bubbles-dark.png)

## 选一种方式开始

### Windows 免安装版

1. 下载 [MemCourier-v0.6.0-win64.zip](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/download/v0.6.0/MemCourier-v0.6.0-win64.zip)，解压整个压缩包，保留 `_internal` 文件夹，双击 `MemCourier.exe`。无需安装 Python。
2. 右键桌宠，选择 **接入新项目…**，选中项目根目录，核对项目代号。**只想在本机使用时，取消勾选 Drive 发布。** 保持勾选会在完成接入时立即生成首份快照。
3. 在[接入完成页](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-connected.png)复制 Gemini Skill 指令，前往 Gemini 粘贴。可以关联云端快照，也可以通过桌宠的「项目快捷操作」复制快照并粘贴到对话中。

拖动桌宠可以移动位置，右键能切换皮肤和调节音量，双击打开回写预览。

![用接入向导选择示例项目和 AI-Sync 文件夹](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-enroll.png)

### Python 命令行

需要 Python 3.11 或更高版本。在新项目根目录执行以下命令，把 `demo-app` 换成本机唯一的项目代号。

```shell
pip install memcourier
memcourier --help
memc init --project demo-app
memc status
```

`memc` 是 `memcourier` 的短命令。Windows 默认安装桌宠，运行 `memcourier-pet` 即可启动。其他平台可用 `pip install "memcourier[pet]"` 安装 Qt 依赖。命令行剪贴板操作仅支持 Windows。

## 第一次交接

```text
Codex / Antigravity  <-->  .ai/STATE.md
                               |
                         桌宠或 CLI 生成快照
                               v
                        剪贴板或 Drive  -->  Gemini
                                             |
本地备份与写回  <--  核对差异和版本  <--  JSON 补丁
```

1. **记下一项决定。** 在 `.ai/STATE.md` 的「已确认决策」下添加一条记录，保留八个固定标题。下次切换本地助手时，让它先读这份文件。
2. **核对版本。** 在 Windows 执行 `memc copy`，把快照和 [Skill 模板](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/src/memcourier/templates/GEMINI_SKILL.md)交给 Gemini。请它报告项目代号、版本号和下一步，与 `memc status` 对照。
3. **预览回写。** 请 Gemini 生成 JSON 补丁，保存为 `patch.json`。先运行预览命令。

```shell
memc apply --file patch.json --dry-run
```

确认差异后再执行 `memc apply --file patch.json`。这条命令会立即写入。版本过期时操作会停止。有实际改动时，程序先把原文件备份到 `.ai/backups/`。写回后由你决定何时再次导出。

![核对项目、版本变化和逐项差异后确认回写](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-preview.png)

## 常见问题

**怎么配置同步目录？** 在向导中选择已存在的同步文件夹，例如 `~/AI-Sync`。命令行初始化默认关闭发布。要启用它，请在 `~/.config/memcourier/config.toml` 的 `[defaults]` 下填入 `export_dir` 的实际绝对路径，在已有项目表中设置 `publish = true`。先运行 `memc export --dry-run`，确认后运行 `memc export`。网盘客户端负责上传 `<项目代号>.snapshot.txt`，请在 Gemini 端核对版本。

**会分享哪些内容？** 快照包含项目状态正文和版本等元数据。分享前请自行核对敏感路径、个人信息和业务内容。程序能识别部分常见凭据，无法判断所有隐私信息。

**Windows 弹出 SmartScreen 提示怎么办？** 此版本未做代码签名。请从[官方发布页](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/tag/v0.6.0)下载，用 `Get-FileHash .\MemCourier-v0.6.0-win64.zip -Algorithm SHA256` 对照同一发布页的 `SHA256SUMS.txt`。来源不明或摘要不符时请停止运行。

**如何从 0.5 升级？** 先退出旧桌宠。新版会复制本机配置并保留原件。进入各项目执行 `memc init --dry-run`，核对后再运行 `memc init`。遇到新旧配置冲突请先备份并核对，详见[旧版迁移](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/GUIDE_ZH.md#旧版迁移)。

[工作流程图](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/WORKFLOW.md) · [完整手册](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/GUIDE_ZH.md) · [更新记录](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/CHANGELOG.md) · [反馈问题](https://github.com/Nicole-Reeyn-mio/MemCourier/issues)

MemCourier 采用 [MIT 许可证](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/LICENSE)。桌宠贴图和音效来自 [Antigravity Observer](https://github.com/yunjuanyunshu114-byte/antigravity-observer)，详见[第三方授权声明](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/THIRD_PARTY_LICENSES.md)。
