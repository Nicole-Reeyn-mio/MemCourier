"""Encode the original transparent idle frame as a multi-resolution Windows ICO."""
from pathlib import Path
import struct

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage

ROOT = Path(__file__).resolve().parents[1]
SIZES = (16, 24, 32, 48, 64, 96, 128, 256)


def main():
    source = QImage(str(ROOT / "src/memcourier/pet/assets/skins/purple/idle.png"))
    if source.isNull() or source.width() != source.height():
        raise ValueError("Expected a square idle frame")
    directory = bytearray(struct.pack("<HHH", 0, 1, len(SIZES)))
    pixels = bytearray()
    for size in SIZES:
        image = source.scaledToWidth(size, Qt.SmoothTransformation)
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        if not image.save(buf, "PNG"):
            raise OSError("Cannot encode icon")
        data = bytes(buf.data())
        directory.extend(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0,
                                     1, 32, len(data), 6 + 16 * len(SIZES) + len(pixels)))
        pixels.extend(data)
    (ROOT / "scripts/MemCourier.ico").write_bytes(directory + pixels)


if __name__ == "__main__":
    main()
