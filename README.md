# MemCourier — Lightweight Memory Sync for Gemini, Codex & Antigravity

**[简体中文](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/README_ZH.md)** · [Windows x64 ZIP](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/download/v0.6.0/MemCourier-v0.6.0-win64.zip) · [PyPI](https://pypi.org/project/memcourier/) · [How it works](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/WORKFLOW.md)

[![PyPI](https://img.shields.io/pypi/v/memcourier.svg)](https://pypi.org/project/memcourier/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/LICENSE)
[![Tests and release](https://github.com/Nicole-Reeyn-mio/MemCourier/actions/workflows/release.yml/badge.svg)](https://github.com/Nicole-Reeyn-mio/MemCourier/actions/workflows/release.yml)

Pick up the same project in another AI session without pasting the whole chat. **Codex and Antigravity share one local Markdown file.** Send Gemini a snapshot, review its proposed changes, then decide what goes back into your project.

![Two MemCourier skins showing a greeting, a successful update and a revision conflict](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-bubbles-dark.png)

## Choose your starting point

### Windows desktop pet · no Python required

1. [Download MemCourier-v0.6.0-win64.zip](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/download/v0.6.0/MemCourier-v0.6.0-win64.zip), extract the **entire folder** and double-click `MemCourier.exe`.
2. Right-click the pet and choose **接入新项目…** (Add project). Select the project root and check the suggested ID. **Uncheck Drive publishing to stay local.** Leaving it checked writes the first snapshot when you finish.
3. On the [handoff screen](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-connected.png), copy the Gemini Skill instructions. Attach the synced snapshot in Gemini or paste a fresh copy from the pet’s project menu.

The desktop UI, CLI messages and bundled templates are in Chinese. Drag to move the pet, right-click to switch skins, or double-click to preview a patch.

### Python CLI · Python 3.11+

Run these commands at the root of a new project. Choose a unique project ID in place of `demo-app`.

```shell
pip install memcourier
memcourier --help
memc init --project demo-app
memc status
```

`memc` is the short form of `memcourier`. Windows installs the pet too. Run `memcourier-pet` to start it. On other platforms, run `pip install "memcourier[pet]"` for Qt support. Clipboard commands are Windows-only.

## Your first handoff

```text
Codex / Antigravity  <-->  .ai/STATE.md
                                |
                         pet or CLI snapshot
                                v
                     Clipboard or Drive  -->  Gemini
                                                 |
.ai/STATE.md  <--  review + revision check  <--  JSON patch
```

1. **Record a decision.** Add a bullet under `## 已确认决策` in `.ai/STATE.md`. Keep the eight section headings intact. Ask your local assistant to read this file at the start of the next session.
2. **Share the current version.** On Windows, run `memc copy` and paste the snapshot into Gemini with the [Skill template](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/src/memcourier/templates/GEMINI_SKILL.md). Ask Gemini to report the project ID, revision and next step. Compare them with `memc status`.
3. **Review a change.** Ask Gemini for a JSON patch and save it as `patch.json`. Preview it first.

```shell
memc apply --file patch.json --dry-run
```

If the diff looks right, run `memc apply --file patch.json`. This writes immediately. A stale revision stops the update. Before changing the file, MemCourier saves a backup in `.ai/backups/`. Share the updated snapshot separately when ready.

![Local patch preview showing the project, revisions and proposed additions](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-preview.png)

## FAQ

**How do I use a synced folder?** Choose an existing folder such as `~/AI-Sync` in the wizard. For CLI setup, set `[defaults].export_dir` to an absolute path in `~/.config/memcourier/config.toml` and set `publish = true` in the existing project table. CLI initialization leaves publishing off. Run `memc export --dry-run`, then `memc export`. Your sync client uploads `<project>.snapshot.txt`. Check the revision in Gemini after upload.

**What leaves my computer?** You choose when to share a snapshot. It contains the project state and version metadata. Review it for private details before sharing. The built-in checks catch common credential patterns but cannot identify every sensitive detail.

**Why might Windows show a SmartScreen warning?** This build is unsigned. Download it from [Releases](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/tag/v0.6.0) and compare `Get-FileHash .\MemCourier-v0.6.0-win64.zip -Algorithm SHA256` with the release’s `SHA256SUMS.txt`. If the hashes differ or the origin is unclear, stop.

**Upgrading from 0.5?** Exit the old pet first. The new client copies your local settings and keeps the originals. In each project, preview `memc init --dry-run` before running `memc init`. Resolve conflicting configurations before continuing.

[Workflow diagram](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/WORKFLOW.md) · [Detailed guide in Chinese](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/GUIDE_ZH.md) · [Changelog](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/CHANGELOG.md) · [Report an issue](https://github.com/Nicole-Reeyn-mio/MemCourier/issues)

MemCourier is [MIT licensed](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/LICENSE). The pet artwork and sounds come from [Antigravity Observer](https://github.com/yunjuanyunshu114-byte/antigravity-observer). See [third-party notices](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/THIRD_PARTY_LICENSES.md).
