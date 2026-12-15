"""Fail the build on missing assets, a console subsystem or a placeholder icon."""
from pathlib import Path
from struct import unpack_from
import sys
from zipfile import ZipFile

import pefile

root = Path(__file__).resolve().parents[1]
source = root / "src"
with ZipFile(sys.argv[1]) as bundle:
    assert not bundle.testzip()
    for name in ("LICENSE", "THIRD_PARTY_LICENSES.md"):
        assert bundle.read(name) == (root / name).read_bytes()
    assert bundle.read("QUICKSTART.txt")
    paths = [p for p in (source / "memcourier").rglob("*") if p.suffix in (".png", ".wav", ".md")]
    assert len(paths) == 17
    for path in paths:
        assert bundle.read("_internal/" + path.relative_to(source).as_posix()) == path.read_bytes()
    assert not any(Path(p).name.startswith(("Qt6Quick", "Qt6Qml", "Qt6WebEngine", "Qt6Pdf"))
                   for p in bundle.namelist())
    for name in ("Python", "Qt", "LGPL-3.0-only", "GPL-3.0-only"):
        assert bundle.read(f"licenses/{name}.txt")
    exe = pefile.PE(data=bundle.read("MemCourier.exe"))
    assert exe.FILE_HEADER.Machine == 0x8664 and exe.OPTIONAL_HEADER.Subsystem == 2
    group = next(e for e in exe.DIRECTORY_ENTRY_RESOURCE.entries if e.id == 3)
    embedded = set()
    for entry in group.directory.entries:
        data = entry.directory.entries[0].data.struct
        embedded.add(exe.get_data(data.OffsetToData, data.Size))
    icon = (root / "scripts/MemCourier.ico").read_bytes()
    assert len(embedded) == unpack_from("<H", icon, 4)[0] == 8
    for i in range(8):
        size, offset = unpack_from("<II", icon, 14 + 16*i)
        assert icon[offset:offset+size] in embedded
    print("Verified AMD64 GUI, 8 embedded icon sizes, 17 resources and both licenses.")
