# Changelog

## 0.6.0 · First public release / 首个公开版本

### Installation and distribution

- Renamed MemSync to **MemCourier**. The Python package is `memcourier`. Run `memcourier` or `memc` for the CLI, and `memcourier-pet` for the desktop app.
- Added a portable Windows x64 ZIP with a multi-size app icon, the Python runtime, Qt, both skins, four sound effects and license notices.
- Windows installs PySide6 by default. Other platforms can opt in with `memcourier[pet]`. The desktop app now explains how to install missing Qt dependencies.
- Unified resource lookup across source, wheel and portable builds. Bubble text falls back from YouYuan to Microsoft YaHei UI and then the system font.

### Compatibility and migration

- Kept the Schema 1 patch format, revision algorithm, snapshot names and backup behavior. The previous client and the new one share the project write lock while the old configuration remains.
- The first migration copies local registrations, preferences, skin frames and fonts, preserving the originals. Conflicting files stop the migration. Use `memc init --dry-run` before upgrading a project with `memc init`.
- 新版保留原有项目记忆、版本校验、快照文件名与备份机制。请先退出旧桌宠，再按[迁移指南](docs/GUIDE_ZH.md#旧版迁移)升级已有项目。

### Documentation and release checks

- Added [English](README.md) and [Chinese](README_ZH.md) quick starts, a [workflow diagram](docs/WORKFLOW.md), sample screenshots and the [release guide](docs/RELEASING.md).
- Added entry point, migration, packaging and font fallback tests. The Windows release workflow checks the wheel in a clean environment and exercises the extracted app in two path layouts.

## 0.1.0–0.5.0 · Internal versions / 内部版本

- Introduced project initialization, a shared Markdown state file, snapshots and privacy checks.
- Added JSON patch previews, local backups and stale-revision detection.
- Added the desktop pet, two five-frame skins, four sounds, project management and the Gemini Skill handoff.
- 内部版本逐步加入本地记忆、快照导出、补丁回写、冲突检查，以及桌宠接入向导与 Skill 交接页。
