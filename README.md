# MemCourier 🐾

> **Ultra-lightweight · Ultra-token-saving · Ultra-cute ✨**

**A memory sync tool that lets web Gemini, Codex, and Antigravity share the same project memory (with a customizable chibi Gemini desktop pet)**

**[简体中文](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/README_ZH.md)** · [Windows x64 ZIP](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/download/v0.6.0/MemCourier-v0.6.0-win64.zip) · [PyPI](https://pypi.org/project/memcourier/) · [How it works](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/WORKFLOW.md)

[![PyPI](https://img.shields.io/pypi/v/memcourier.svg)](https://pypi.org/project/memcourier/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/LICENSE)
[![Tests and release](https://github.com/Nicole-Reeyn-mio/MemCourier/actions/workflows/release.yml/badge.svg)](https://github.com/Nicole-Reeyn-mio/MemCourier/actions/workflows/release.yml)

![Two MemCourier skins showing a greeting, a successful update and a revision conflict](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-bubbles-dark.png)

## Why You'll Love It

Pick up the same project in another AI session without pasting the whole chat—and with zero extra API fees!

1. **Ultra-lightweight**: No servers, no heavy plugins. **Codex and Antigravity share one local Markdown file** (`.ai/STATE.md`) inside your project.
2. **Ultra-token-saving**: Send Gemini a distilled snapshot, review its proposed incremental JSON patch, then decide what goes back into your project.
3. **Ultra-cute**: A bouncy **chibi Gemini desktop pet** lives on your screen—drag to move, right-click to switch skins, double-click to preview a patch, and customize skins or fonts anytime!

```text
Codex / Antigravity  <-->  .ai/STATE.md
                                |
                         pet or CLI snapshot
                                v
                     Clipboard or Drive  -->  Gemini
                                                 |
.ai/STATE.md  <--  review + revision check  <--  JSON patch
```

---

## 3-Minute Quick Start (Recommended: Windows Desktop Pet)

### Step 1: Download & Summon Your Pet

* **Windows Portable (no Python required)**:
  Download [MemCourier-v0.6.0-win64.zip](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/download/v0.6.0/MemCourier-v0.6.0-win64.zip) → extract the **entire folder** → double-click `MemCourier.exe`.
* **Python Users (Python 3.11+, CLI + Desktop Pet)**:
  ```shell
  pip install memcourier
  memcourier-pet   # Summon the pet (Windows includes Qt dependencies automatically)
  ```

### Step 2: Enroll Your First Project

1. **Right-click the pet** → choose **接入新项目…** (Add project).
2. Select your project root and check the suggested ID. **Uncheck Drive publishing to stay local** (leaving it checked exports the first snapshot right away).

![Enroll new project dialog](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-enroll.png)
*Select your project folder to automatically initialize `.ai/STATE.md`*

3. On the **Gemini Skill Handoff** screen, copy the Skill instructions with one click and paste them into web Gemini along with your snapshot. You're connected!

![Gemini Skill handoff screen](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-connected.png)
*One-click copy to teach web Gemini how to read snapshots and return JSON patches*

### Step 3: Daily Workflow (The 3-Step Loop)

1. **Build locally**: Code as usual in Codex or Antigravity—ask them to read and update `.ai/STATE.md` across sessions.
2. **Send to Gemini**: Whenever you want to brainstorm with web Gemini, share a fresh snapshot via the pet menu or `memc copy`.
3. **Double-click to preview & write back**: Ask Gemini for a JSON patch and copy it → **double-click the pet to preview the diff** → confirm to automatically back up the previous state and write it back!

![Local patch preview showing the project, revisions and proposed additions](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-preview.png)
*Stale revisions are automatically rejected, and a backup is saved to `.ai/backups/` before writing*

> *Note: The desktop UI, CLI messages, and bundled templates are currently in Chinese.*

---

## Pet Interactions & Multi-Project Switching

* **Bouncy Companion**: Drag to move, click/double-click/triple-click for animations and 4 `boing` sound effects, right-click to switch between two built-in 10-frame skins (or load your own custom skins and fonts in Settings).
* **Multi-Project Manager**: Right-click to open the project manager and jump between multiple enrolled projects effortlessly.

![Manage enrolled projects](https://raw.githubusercontent.com/Nicole-Reeyn-mio/MemCourier/v0.6.0/docs/pet-projects.png)

---

## CLI Cheat Sheet (Optional for Developers)

Run these at the root of your project using `memcourier` or its short alias `memc` (clipboard commands are Windows-only):

```shell
memc init --project demo-app            # Initialize project memory and config
memc status                             # Check project ID and current revision
memc copy                               # Copy the latest snapshot to clipboard
memc apply --file patch.json --dry-run  # Preview a JSON patch; drop --dry-run to apply
```

---

## FAQ

<details>
<summary><b>Why might Windows show a SmartScreen warning?</b></summary>

This build is unsigned. Download it from [Releases](https://github.com/Nicole-Reeyn-mio/MemCourier/releases/tag/v0.6.0) and verify the hash against `SHA256SUMS.txt` before clicking **More info → Run anyway**:

```powershell
Get-FileHash .\MemCourier-v0.6.0-win64.zip -Algorithm SHA256
```
</details>

<details>
<summary><b>How do I use a synced folder (e.g., Google Drive)?</b></summary>

Choose an existing folder such as `~/AI-Sync` in the pet wizard. For CLI setup, set `[defaults].export_dir` to an absolute path in `~/.config/memcourier/config.toml` and set `publish = true` in the project table. Run `memc export --dry-run`, then `memc export` to output `<project>.snapshot.txt`.
</details>

<details>
<summary><b>What leaves my computer?</b></summary>

You choose when to share a snapshot. It contains only project state and version metadata. Built-in checks catch common credential patterns, though you should still review snapshots for private details before sharing.
</details>

<details>
<summary><b>Does it work on macOS / Linux?</b></summary>

The CLI works cross-platform. On non-Windows platforms, run `pip install "memcourier[pet]"` to enable the Qt desktop pet.
</details>

<details>
<summary><b>Upgrading from MemSync 0.5?</b></summary>

Exit the old pet first. The new client copies your local settings while keeping the originals. In each project, preview `memc init --dry-run` before running `memc init` to migrate safely.
</details>

---

[Workflow diagram](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/WORKFLOW.md) · [Detailed guide in Chinese](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/docs/GUIDE_ZH.md) · [Changelog](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/CHANGELOG.md) · [Report an issue](https://github.com/Nicole-Reeyn-mio/MemCourier/issues)

MemCourier is [MIT licensed](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/LICENSE). The pet artwork and sounds come from [Antigravity Observer](https://github.com/yunjuanyunshu114-byte/antigravity-observer). See [third-party notices](https://github.com/Nicole-Reeyn-mio/MemCourier/blob/v0.6.0/THIRD_PARTY_LICENSES.md).