"""Local project operations shared by the menu and the preview dialog."""

from pathlib import Path

from .. import clipboard, publish
from ..config import ConfigError, config_path, repo_path
from ..paths import check_path
from ..registry import read_registry, registered_projects
from ..snapshot import Snapshot


def registrations() -> bytes:
    return read_registry() or b""


def names() -> list[str]:
    return [entry.name for entry in registered_projects(registrations())]


def _system_open(path: Path) -> bool:
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices

    return QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def open_path(folder: Path, *, state=False):
    if not check_path(folder, directory=True):
        raise ConfigError("找不到文件夹，可能已移动或删除。请核对路径。")
    path = folder
    if state:
        path = folder / ".ai/STATE.md"
        if not check_path(path.parent, directory=True) or not check_path(path):
            raise ConfigError("找不到 .ai/STATE.md，请检查文件是否已移动或删除。")
    if not _system_open(path):
        raise ConfigError("无法打开路径，请检查系统默认应用和访问权限。")


def open_registered(name: str, state=False):
    open_path(repo_path(registrations(), name), state=state)


def load(name: str, expected_root: Path | None = None) -> tuple[Path, Snapshot]:
    path = repo_path(registrations(), name)
    if not check_path(path, directory=True):
        raise ConfigError("未找到项目目录，请核对 repo_path。")
    root = path.resolve(strict=True)
    if expected_root is not None and root != expected_root:
        raise ConfigError("项目路径已变化，请重新核对。")
    state = Snapshot.load(root)
    if state.project.name != name:
        raise ConfigError("登记的项目与本地配置不匹配。")
    return root, state


def status(name: str) -> str:
    root, state = load(name)
    config = publish.settings(config_path(), root, state)
    target = publish.target_path(config, state)
    if not config.publish:
        info = "发布已关闭"
    elif target is None:
        info = "未设置导出目录"
    else:
        info = publish.comparison(target, state)
    return (f"{name}  ·  {state.revision}\n{info}\n"
            f"下一步  {state.last_step[:120]}")


def copy(name: str) -> str:
    _, state = load(name)
    clipboard.write_text(state.render())
    return f"{name} 已复制到剪贴板\n版本 {state.revision}"


def export(name: str, expected_root: Path | None = None, expected_revision: str | None = None) -> str:
    root, state = load(name, expected_root)
    if expected_revision and state.revision != expected_revision:
        raise ConfigError("回写后状态又有变化，请先核对最新版本。")
    target = publish.plan(publish.settings(config_path(), root, state), state)
    publish.replace_snapshot(target, state.render().encode("utf-8"))
    return f"{name} 已写入同步目录\n版本 {state.revision}  ·  云端未验证"
