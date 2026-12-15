## MemCourier v0.6.0 · First public release / 首个公开版本

**Lightweight Memory Sync for Gemini, Codex & Antigravity**

Codex and Antigravity share one local Markdown file. Send Gemini a snapshot and review its proposed changes before writing them back. MemCourier rejects stale patches and backs up the previous state.

Codex 和 Antigravity 共用一份本地项目记忆。把快照交给 Gemini，核对差异后再写回。版本过期时会停止，有实际改动时先备份原文件。

### Get started · 快速开始

- **Windows x64** — Extract all of `MemCourier-v0.6.0-win64.zip` and open `MemCourier.exe`. 解压整个 ZIP，双击主程序，右键桌宠选择「接入新项目…」。只在本机使用时请取消勾选 Drive 发布。
- **Python 3.11+** — Run `pip install memcourier==0.6.0`, then `memc --help`. Windows 用户也可以运行 `memcourier-pet` 启动桌宠。

### Highlights · 主要功能

- Share snapshots through the Windows clipboard or a synced folder. 通过剪贴板或同步目录交接快照。
- Preview JSON patches and check revisions before applying changes. 写回前预览差异并核对版本。
- Switch between two skins with ten frames and four sounds. 双皮肤桌宠提供项目管理和 Gemini Skill 交接页。

**Upgrading from 0.5?** Exit the old pet first. 先退出旧桌宠，在项目根目录运行 `memc init --dry-run`，核对后执行 `memc init`。

The Windows build is unsigned. 请使用本页 `SHA256SUMS.txt` 核对下载文件。

[English](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/README.md) · [中文指南](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/README_ZH.md) · [Changelog](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/CHANGELOG.md) · [PyPI](https://pypi.org/project/memcourier/0.6.0/)
