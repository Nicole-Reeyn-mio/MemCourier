# MemCourier 🐾

> **极其轻量 · 极其省 Token · 极其可爱 ✨**

**让网页端 Gemini、Codex 和 Antigravity 共享同一份项目记忆的同步工具（附带 Q 版 Gemini 桌宠，可自定义）**

[English](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/README.md) · [下载 Windows 便携版](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/download/v0.6.0/MemCourier-v0.6.0-win64.zip) · [PyPI 主页](https://pypi.org/project/memcourier/) · [工作原理图](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/WORKFLOW.md)

[![PyPI](https://img.shields.io/pypi/v/memcourier.svg)](https://pypi.org/project/memcourier/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/LICENSE)
[![Tests and release](https://github.com/Nicole-Reeyn-mio/MemCourier/actions/workflows/release.yml/badge.svg)](https://github.com/Nicole-Reeyn-mio/MemCourier/actions/workflows/release.yml)

![双皮肤桌宠展示问候、更新成功与版本冲突提示](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-bubbles-dark.png)

## 为什么你会爱上它？

不用再把整段聊天记录反复贴来贴去，也不用花额外 API 钱！

1. **极其轻量**：不搭服务器、不装重型插件，只在你的项目里放一份纯文本记忆本（`.ai/STATE.md`），**Codex 和 Antigravity 自动共用它**。
2. **极其省 Token**：只把浓缩后的项目快照交给网页端 Gemini，聊完后核对它给出的增量 JSON 补丁，再决定是否安全写回本地。
3. **极其可爱**：桌面常驻一只软弹的 **Q 版 Gemini 桌宠**，支持拖拽移动、右键换皮肤、双击预览补丁，还自带 4 种 `boing` 音效，皮肤和字体都能随心自定义！

```text
Codex / Antigravity  <-->  .ai/STATE.md
                                |
                         桌宠或 CLI 生成快照
                                v
                     剪贴板 或 同步盘  -->  Gemini
                                              |
.ai/STATE.md  <--  差异预览 + 版本核对  <--  JSON 补丁
```

---

## 3 分钟快速上手（推荐：Windows 桌宠版）

### 第 1 步：下载并召唤桌宠

* **免安装便携版（Windows 推荐，无需 Python）**：
  下载 [MemCourier-v0.6.0-win64.zip](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/download/v0.6.0/MemCourier-v0.6.0-win64.zip) → **解压整个文件夹** → 双击运行 `MemCourier.exe`。
* **Python 用户（Python 3.11+，命令行 + 桌宠全都要）**：
  ```shell
  pip install memcourier
  memcourier-pet   # 召唤桌宠（Windows 安装时已自动附带桌宠依赖）
  ```

### 第 2 步：接入你的第一个项目

1. **右键点击桌宠** → 选择 **「接入新项目…」**。
2. 选中你的本地项目根目录，核对项目 ID。**只想在本机用剪贴板传话，请取消勾选「Drive 发布」**；勾选则会在完成时自动导出第一份同步快照。

![接入新项目弹窗](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-enroll.png)
*选择项目目录即可自动初始化 `.ai/STATE.md` 记忆本*

3. 接入完成后会弹出 **Gemini Skill 交接页**——一键复制里面的指令贴给网页端 Gemini，并把快照发给它，三端就正式打通啦！

![Gemini Skill 交接页](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-connected.png)
*一键复制 Skill 模板贴给网页端 Gemini，教它如何读取快照与输出更新补丁*

### 第 3 步：日常怎么用？（核心 3 步循环）

1. **本地干活**：照常在 Codex / Antigravity 里写代码，让它们在每次对话开始时读取 `.ai/STATE.md` 并维护进度。
2. **传给 Gemini**：需要找网页端 Gemini 聊方案时，通过桌宠菜单（或 `memc copy`）把最新快照发给它。
3. **双击预览并写回**：聊完后，让 Gemini 输出 JSON 更新补丁并复制 → **双击桌宠预览补丁** → 看清改动无误后点确认，即可自动备份旧记忆并安全写回！

![预览本地回写差异](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-preview.png)
*写回前强制核对版本号并弹窗展示差异；版本过期会自动拦截，写入前自动备份至 `.ai/backups/`*

---

## 桌宠玩法 & 多项目管理

* **自由互动**：拖拽移动位置、单击/双击/三连击彩蛋、右键切换「经典紫瞳 / 粉金异瞳」双皮肤（共 10 帧动画 + 4 种音效），也可在设置里换自己的皮肤与气泡字体。
* **多项目切换**：右键打开「管理已登记项目」，手头同时开几个项目都能一键切换。

![管理已登记项目](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-projects.png)

---

## 命令行速查（开发者可选）

在项目根目录可使用 `memcourier` 或短别名 `memc`（剪贴板命令仅支持 Windows）：

```shell
memc init --project demo-app          # 初始化项目记忆本与协作配置
memc status                           # 查看当前项目 ID 与记忆版本号
memc copy                             # 生成最新快照并复制到剪贴板
memc apply --file patch.json --dry-run # 先预览 JSON 补丁差异，确认无误去掉 --dry-run 即可写回
```

---

## 常见问题（FAQ）

<details>
<summary><b>双击 MemCourier.exe 时 Windows 弹出 SmartScreen 警告怎么办？</b></summary>

当前 Windows 便携版尚未购买商业代码签名证书，Windows 默认会拦截未签名程序。请从 [Releases 页面](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/tag/v0.6.0) 下载，并在 PowerShell 中运行以下命令，与发布页的 `SHA256SUMS.txt` 核对一致后再点击「更多信息 → 仍要运行」：

```powershell
Get-FileHash .\MemCourier-v0.6.0-win64.zip -Algorithm SHA256
```
</details>

<details>
<summary><b>如何配置同步盘（如 Google Drive）自动传快照？</b></summary>

在桌宠向导中直接选择本地已有的同步目录（如 `~/AI-Sync`）即可。若使用命令行配置，请在 `~/.config/memcourier/config.toml` 中设置 `[defaults].export_dir` 为绝对路径，并在对应项目下设置 `publish = true`，随后运行 `memc export --dry-run` 预览、确认无误后执行 `memc export` 导出 `<project>.snapshot.txt`。
</details>

<details>
<summary><b>哪些数据会离开我的电脑？隐私安全吗？</b></summary>

完全由你决定何时分享快照。快照仅包含项目进度与版本元数据；工具内置了常见凭据/密钥检测，但仍建议在分享前自行核对是否包含敏感信息。
</details>

<details>
<summary><b>macOS / Linux 可以用吗？</b></summary>

CLI 全平台通用；非 Windows 系统如需启用桌宠界面，请安装可选依赖：`pip install "memcourier[pet]"`。
</details>

<details>
<summary><b>从旧版 MemSync 0.5 升级怎么办？</b></summary>

请先退出旧版桌宠。新版会自动复制你的本地配置并保留原件；在各个项目根目录中先执行 `memc init --dry-run` 预览迁移，确认无冲突后再执行 `memc init` 即可无损升级。
</details>

---

[工作原理图](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/WORKFLOW.md) · [完整中文手册](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/GUIDE_ZH.md) · [更新日志](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/CHANGELOG.md) · [反馈问题](https://github.com/Nicole-Reeyn-mio/MemCourier/issues)

MemCourier 基于 [MIT License](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/LICENSE) 开源。桌宠美术与音效素材源自 [Antigravity Observer](https://github.com/yunjuanyunshu114-byte/antigravity-observer)，详见 [第三方授权声明](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/THIRD_PARTY_LICENSES.md)。