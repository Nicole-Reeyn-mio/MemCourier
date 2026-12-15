# How a handoff works · 项目记忆如何往返

[English overview](../README.md) · [中文快速上手](../README_ZH.md) · [中文手册](GUIDE_ZH.md)

```mermaid
flowchart TD
    C[Codex] <--> S[".ai/STATE.md"]
    A[Antigravity] <--> S
    S -->|Read current state| P["Desktop pet or CLI"]
    P -->|Copy| B["Clipboard snapshot"]
    P -->|Export| D["Local snapshot file"]
    D -->|Sync client| G["Google Drive"]
    B -->|Paste| M[Gemini]
    G -->|Attach| M
    M -->|Propose JSON patch| R["Preview in pet or CLI"]
    R --> V{"Project and revision match?"}
    V -->|No| X["Stop and request a fresh snapshot"]
    V -->|Yes| U["Review the diff"]
    U -->|Apply changes| K["Back up the previous state"]
    K -->|Write locally| S
```

The snapshot carries a revision of the project state. If a local assistant edits the file while Gemini is reviewing it, a patch based on the previous revision is rejected. Send the latest snapshot and ask for a new patch. A successful local write does not trigger an export.

例如，Gemini 正在讨论一份快照时，Codex 又更新了下一步。此时旧补丁会因版本不符而停止。请重新发送最新快照，让 Gemini 根据新版本生成补丁。确认写回后，是否再次导出由你决定。

## Files · 文件分工

| Path | Purpose | 用途 |
| --- | --- | --- |
| `.ai/STATE.md` | Local project memory | 本地项目记忆 |
| `.ai/memcourier.toml` | Project ID and warning threshold | 项目代号和字数提示阈值 |
| `AGENTS.md` | Handoff instructions | 本地助手交接规则 |
| `~/.config/memcourier/config.toml` | Machine-local registration and export settings | 本机登记和导出设置 |
| `<project>.snapshot.txt` | Shareable snapshot in the chosen folder | 同步目录中的快照 |
| `.ai/backups/` | Local backups before changes | 回写前的本地备份 |

[State template](../src/memcourier/templates/STATE.md) · [Gemini Skill](../src/memcourier/templates/GEMINI_SKILL.md)
