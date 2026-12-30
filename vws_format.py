# /// script
# dependencies = []
# ///
"""Read/write ZBrush ZAppLink views files (.vws).

Format (reverse engineered from 38 sample files, all exactly 320 bytes):
  8 slots x 10 little-endian float32 (40 bytes each), no header.

  slot floats: posX, posY, posZ, scaleX, scaleY, scaleZ, rotX, rotY, rotZ, flag
    posX/posY  canvas position as a fraction of document width/height (0.5 = centre)
    posZ       depth, unnormalised (same units as ZBrush's Transform zPos)
    scale*     uniform scale, normalised to the document (exact divisor unconfirmed)
    rot*       Euler angles in degrees, wrapped to (-180, 180] (as TransformGet)
    flag       1.0 = slot stored, all ten floats 0.0 = empty slot

  Slots come in pairs: when one view is stored, its opposite is written
  alongside it as (rotX, rotY+180, rotZ+180). Slot names below are a best guess
  based on that pairing and the ZAppLink Properties buttons.

Usage: uv run vws_format.py file.vws [file2.vws ...]
"""
import struct
import sys
from dataclasses import dataclass

SLOT_COUNT = 8
SLOT_FMT = "<10f"
SLOT_SIZE = struct.calcsize(SLOT_FMT)  # 40
FILE_SIZE = SLOT_COUNT * SLOT_SIZE  # 320
SLOT_NAMES = ["Front", "Back", "Left", "Right", "Top", "Bottom", "Custom1", "Custom2"]


@dataclass
class View:
    pos: tuple = (0.0, 0.0, 0.0)
    scale: tuple = (0.0, 0.0, 0.0)
    rot: tuple = (0.0, 0.0, 0.0)
    flag: float = 0.0

    @property
    def stored(self) -> bool:
        return self.flag != 0.0

    def to_pixels(self, doc_w: int, doc_h: int) -> tuple:
        """Canvas position in pixels, for comparing with ZBrush's TransformGet."""
        return (self.pos[0] * doc_w, self.pos[1] * doc_h, self.pos[2])


def read_vws(path: str) -> list:
    with open(path, "rb") as f:
        data = f.read()
    if len(data) != FILE_SIZE:
        raise ValueError(f"{path}: expected {FILE_SIZE} bytes, got {len(data)}")
    views = []
    for i in range(SLOT_COUNT):
        v = struct.unpack_from(SLOT_FMT, data, i * SLOT_SIZE)
        views.append(View(v[0:3], v[3:6], v[6:9], v[9]))
    return views


def write_vws(path: str, views: list) -> None:
    if len(views) != SLOT_COUNT:
        raise ValueError(f"need exactly {SLOT_COUNT} views")
    out = b"".join(struct.pack(SLOT_FMT, *v.pos, *v.scale, *v.rot, v.flag) for v in views)
    with open(path, "wb") as f:
        f.write(out)


def main() -> None:
    for path in sys.argv[1:]:
        print(path)
        for name, v in zip(SLOT_NAMES, read_vws(path)):
            if not v.stored:
                continue
            p, s, r = v.pos, v.scale[0], v.rot
            print(
                f"  {name:8} pos=({p[0]:.4f}, {p[1]:.4f}, {p[2]:.2f})  "
                f"scale={s:.4f}  rot=({r[0]:.3f}, {r[1]:.3f}, {r[2]:.3f})"
            )


if __name__ == "__main__":
    main()
