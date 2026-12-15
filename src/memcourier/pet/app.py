"""Windows GUI entry point; diagnostics must also work under pythonw.exe."""

import sys

from ..config import ConfigError
from ..migration import prepare_machine


def main() -> int:
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication, QMessageBox
        from .fonts import register_fonts
        from .widget import Pet
    except ImportError as error:
        message = ('桌宠需要 PySide6。请在安装 MemCourier 的 Python 环境执行：\n'
                   'python -m pip install "memcourier[pet]"\n'
                   f'导入失败：{error.name}')
        if sys.stderr is not None:
            print(message, file=sys.stderr)
        elif sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, "MemCourier", 0x30)
        return 1
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication([sys.argv[0]])
    app.setApplicationName("MemCourier")
    app.setQuitOnLastWindowClosed(False)
    if sys.argv[1:] == ["--self-test"]:
        from .diagnostics import run
        return run()
    try:
        prepare_machine()
    except (ConfigError, OSError) as exc:
        message = str(exc) if isinstance(exc, ConfigError) else "无法迁移本机配置，请检查目录权限。"
        QMessageBox.warning(None, "MemCourier", message)
        return 1
    register_fonts()
    pet = Pet()
    pet.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
