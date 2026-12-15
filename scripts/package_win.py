"""Package the GUI without optional Qt plugins and their private dependencies."""
from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile

import PySide6

app, target = map(Path, sys.argv[1:])
version = PySide6.__version__
# QPDF and the virtual keyboard plugin bring these DLLs back despite Python exclusions.
unused = re.compile(r"(qpdf|qtvirtualkeyboardplugin|Qt6(Pdf|Qml\w*|Quick\w*|VirtualKeyboard|OpenGL))\.dll", re.I)
license_file = next(p for p in Path(sys.base_prefix).glob("LICENSE*")
                    if p.name in ("LICENSE.txt", "LICENSE_PYTHON.txt", "LICENSE"))
with ZipFile(target, "x", compression=ZIP_DEFLATED, compresslevel=9) as archive:
    for path in sorted(app.rglob("*")):
        if path.is_file() and not unused.fullmatch(path.name):
            archive.write(path, path.relative_to(app).as_posix())
    archive.write(license_file, "licenses/Python.txt")
    for path in Path(__file__).with_name("licenses").glob("*.txt"):
        archive.write(path, f"licenses/{path.name}")
    archive.writestr("licenses/Qt.txt", f"""This program dynamically links Qt, PySide6 and Shiboken6 {version}.
Copyright The Qt Company Ltd and contributors. Distributed under LGPL v3.
See LGPL-3.0-only.txt and GPL-3.0-only.txt. DLLs in _internal may be replaced.
Qt source archives: https://download.qt.io/archive/qt/
Bindings: https://code.qt.io/cgit/pyside/pyside-setup.git/?h=v{version}
""")
