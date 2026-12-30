# /// script
# dependencies = []
# ///
"""Read/write ZBrush ZAppLink views files (.vws).

Format: 8 slots x 10 little-endian float32 (40 bytes each), no header, 320 bytes.

  slot floats: posX, posY, posZ, scaleX, scaleY, scaleZ, rotX, rotY, rotZ, flag
    posX/posY  canvas position as a fraction of document width/height (0.5 = centre)
    posZ       depth (0.0 in every file seen; units not confirmed)
    scale*     ZBrush transform scale divided by the document width
    rot*       Euler angles in degrees, wrapped to (-180, 180] (as TransformGet)
    flag       1.0 = slot stored, all ten floats 0.0 = empty slot

  Slot order, verified in ZBrush 2026.1 by storing a view with each button in
  Document > ZAppLink Properties and saving:
    0 Front  1 Back  2 Right  3 Left  4 Top  5 Bottom  6 Custom1  7 Custom2

  Front/Back, Right/Left and Top/Bottom are pairs: storing one also stores the
  other with the same position and scale and rotation (rotX, rotY+180, rotZ+180).
  The two custom slots are independent.

Usage: uv run vws_format.py file.vws [file2.vws ...]
"""
import struct
import sys
from dataclasses import dataclass

SLOT_COUNT = 8
SLOT_FMT = "<10f"
SLOT_SIZE = struct.calcsize(SLOT_FMT)  # 40
FILE_SIZE = SLOT_COUNT * SLOT_SIZE  # 320
SLOT_NAMES = ["Front", "Back", "Right", "Left", "Top", "Bottom", "Custom1", "Custom2"]
# Labels of the matching buttons in Document > ZAppLink Properties.
ZBRUSH_BUTTONS = ["Front", "Back", "Rght", "Left", "Top", "Botm", "Cust1", "Cust2"]
# Slot that ZBrush fills automatically when a slot is stored (custom slots have none).
OPPOSITE = {0: 1, 1: 0, 2: 3, 3: 2, 4: 5, 5: 4}


def wrap_degrees(angle: float) -> float:
    """Wrap an angle to (-180, 180], as ZBrush stores rotations."""
    angle = (angle + 180.0) % 360.0 - 180.0
    return 180.0 if angle == -180.0 else angle


@dataclass
class View:
    pos: tuple = (0.0, 0.0, 0.0)
    scale: tuple = (0.0, 0.0, 0.0)
    rot: tuple = (0.0, 0.0, 0.0)
    flag: float = 0.0

    @property
    def stored(self) -> bool:
        return self.flag != 0.0

    @classmethod
    def from_transform(cls, transform, doc_w: float, doc_h: float) -> "View":
        """Build a stored view from ZBrush's 9-value transform.

        `transform` is what zbrush.commands.get_transform() (ZScript TransformGet)
        returns: posX, posY, posZ, scaleX, scaleY, scaleZ, rotX, rotY, rotZ.
        """
        px, py, pz, sx, sy, sz, rx, ry, rz = transform
        return cls(
            pos=(px / doc_w, py / doc_h, pz),
            scale=(sx / doc_w, sy / doc_w, sz / doc_w),
            rot=(rx, ry, rz),
            flag=1.0,
        )

    def to_transform(self, doc_w: float, doc_h: float) -> list:
        """The 9-value ZBrush transform for this view (for set_transform)."""
        return [
            self.pos[0] * doc_w, self.pos[1] * doc_h, self.pos[2],
            self.scale[0] * doc_w, self.scale[1] * doc_w, self.scale[2] * doc_w,
            *self.rot,
        ]

    def opposite(self) -> "View":
        """The paired view ZBrush writes alongside this one."""
        rx, ry, rz = self.rot
        return View(self.pos, self.scale, (rx, wrap_degrees(ry + 180.0), wrap_degrees(rz + 180.0)), self.flag)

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


def store(views: list, slot: int, view: View) -> None:
    """Store `view` in `slot` the way ZBrush does, filling the paired slot too."""
    views[slot] = view
    if slot in OPPOSITE:
        views[OPPOSITE[slot]] = view.opposite()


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
