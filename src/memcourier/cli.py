"""Command-line interface for MemCourier."""

import argparse
import os
import sys
from pathlib import Path

from . import clipboard, publish
from .apply import execute_apply, preview_apply
from .config import ConfigError
from .initialize import initialize
from .migration import prepare_machine
from .snapshot import Snapshot


def run() -> int:
    # Windows pipes otherwise inherit the local legacy code page.
    if os.name == "nt" and "PYTHONIOENCODING" not in os.environ:
        for stream in (sys.stdout, sys.stderr):
            if not stream.isatty() and hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8")
    return main()


def _warn(chars: int, limit: int) -> None:
    if chars > limit:
        print(f"提醒：状态正文共 {chars} 字，超过 {limit} 字，建议整理。原文已保留。", file=sys.stderr)


def _status(root: Path, state: Snapshot, machine: Path) -> None:
    print(f"project: {state.project.name}")
    print(f"revision: {state.revision}（前 6 位 {state.revision[:6]}）")
    print(f"STATE.md: {len(state.body)} 字符 / warn_chars: {state.project.warn_chars}")
    print(f"下一步（最后一条）: {state.last_step}")
    config = publish.settings(machine, root, state)
    target = publish.target_path(config, state)
    print(f"publish: {str(config.publish).lower()}")
    print(f"export_dir: {config.export_dir or '未配置'}")
    print(f"目标: {target or '未配置'}")
    if not config.publish:
        print("发布已关闭（publish = false），不检查目标文件。")
    elif target is None:
        print("未配置 export_dir，仍可使用 memcourier copy。")
    else:
        print(f"快照: {publish.comparison(target, state)}")


def _apply(args: argparse.Namespace, machine: Path) -> None:
    if args.file is not None:
        patch = args.file.read_bytes()
    elif args.clipboard:
        patch = clipboard.read_text()
    else:
        patch = getattr(sys.stdin, "buffer", sys.stdin).read()
    preview = preview_apply(patch, route=args.route, machine=machine)
    print(f"项目: {preview.project}\n仓库: {preview.root}")
    print(f"revision: {preview.old_revision} -> {preview.new_revision}")
    if preview.summary:
        print(f"摘要: {preview.summary!r}")
    for change in preview.changes:
        print(f"## {change.section} · {', '.join(change.actions)}")
        for line in change.diff:
            print(line.expandtabs().replace("\x1b", "\\x1b"))
    if args.dry_run:
        print("预览完成，未写入，未创建备份。")
    elif preview.changes:
        result = execute_apply(preview)
        print(f"备份位置: {result.backup}")
        print("已更新本地 STATE.md，未上传。按需运行 memcourier export。")
    if not preview.changes:
        print("无实际变更，未写入，未创建备份。")
    _warn(preview.chars, preview.warn_chars)


def _execute(args: argparse.Namespace) -> None:
    machine = prepare_machine(dry_run=getattr(args, "dry_run", False))
    if args.command == "apply":
        _apply(args, machine)
        return
    root = Path.cwd()
    if args.command == "init":
        result = initialize(root, machine, args.project, dry_run=args.dry_run)
        print(f"项目 {result.project}")
        if not result.actions:
            print("配置和模板已就绪，无需修改。")
        for action in result.actions:
            print(("预览 " if args.dry_run else "") + action)
        _warn(result.chars, result.warn_chars)
        return

    state = Snapshot.load(root)
    if args.command == "status":
        _status(root, state, machine)
    elif args.command == "copy":
        clipboard.write_text(state.render())
        print(f"已复制 {state.project.name} 快照，revision: {state.revision}")
    elif args.command == "export":
        config = publish.settings(machine, root, state)
        target = publish.plan(config, state)
        payload = state.render().encode("utf-8")
        if not args.dry_run:
            publish.replace_snapshot(target, payload)
        label = "预览（未写入）" if args.dry_run else "已写入本机快照（未验证云端）"
        print(f"{label}: {target}\n大小: {len(payload)} bytes\nrevision: {state.revision}")
    _warn(len(state.body), state.project.warn_chars)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="memcourier", description="MemCourier · 本地项目记忆与进度管理")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("pet", help="启动 MemCourier 桌宠")
    init = commands.add_parser("init", help="在当前项目根目录初始化状态文件与本机登记")
    init.add_argument("--project", metavar="ID", help="首次默认使用小写目录名，已有配置沿用原标识")
    init.add_argument("--dry-run", action="store_true", help="仅预览，不写入任何文件")
    commands.add_parser("status", help="核对当前状态、版本和本机快照")
    export = commands.add_parser("export", help="将状态快照写入已配置的同步目录")
    export.add_argument("--dry-run", action="store_true", help="检查发布条件，预览路径、大小和版本")
    commands.add_parser("copy", help="检查隐私并将快照复制到 Windows 剪贴板")
    apply = commands.add_parser("apply", help="校验补丁、备份并更新本地状态，不自动导出",
                                allow_abbrev=False)
    source = apply.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", type=Path, metavar="PATH", help="读取 UTF-8 补丁文件")
    source.add_argument("--clipboard", action="store_true", help="读取 Windows Unicode 剪贴板")
    source.add_argument("--stdin", action="store_true", help="从标准输入读取 UTF-8 补丁")
    apply.add_argument("--route", action="store_true", help="按 project 查找本机登记的 repo_path")
    apply.add_argument("--dry-run", action="store_true", help="仅预览差异，不备份或写入")
    args = parser.parse_args(argv)
    if args.command == "pet":
        from .pet.app import main as start_pet
        return start_pet()
    try:
        _execute(args)
    except ConfigError as exc:
        print(f"MemCourier {args.command} 失败：{exc}", file=sys.stderr)
        for note in getattr(exc, "__notes__", ()):
            print(note, file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"MemCourier {args.command} 失败：文件系统错误（{type(exc).__name__}），请检查路径、权限和文件占用。", file=sys.stderr)
        return 1
    return 0
