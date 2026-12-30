"""Checks against .vws files written by ZBrush 2026.1 (document 2160 x 3840).

Each fixture was made by setting a known transform with set_transform(), pressing a
button in Document > ZAppLink Properties and then Save Views.

Run: python -m unittest discover tests
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from vws_format import OPPOSITE, SLOT_NAMES, View, read_vws, store, write_vws  # noqa: E402

DOC_W, DOC_H = 2160.0, 3840.0
DATA = os.path.join(HERE, "data")

# Transform (from get_transform) active when each button was pressed for all_slots.vws.
ALL_SLOTS_PRESSED = {
    "Left": [216.0, 3456.0, 0.0, 100.0, 100.0, 100.0, 10.000000953674316, 20.0, 29.9981689453125],
    "Top": [648.0, 2688.0, 0.0, 200.0, 200.0, 200.0, 12.000000953674316, 21.999998092651367, 31.9976806640625],
    "Custom1": [1080.0, 1920.0, 0.0, 300.0, 300.0, 300.0, 14.000001907348633, 23.999998092651367, 33.9971923828125],
    "Custom2": [1296.0, 1536.0, 0.0, 350.0, 350.0, 350.0, 15.0, 25.000001907348633, 34.9969482421875],
}
FRONT_PRESSED = [432.0, 960.0, 0.0, 120.0, 120.0, 120.0, 5.0, 7.0, 8.998]
BACK_PRESSED = [1080.0, 1728.0, 0.0, 200.0, 200.0, 200.0, 6.0, 8.0, 9.998]


def path(name):
    return os.path.join(DATA, name)


class VwsFormatTest(unittest.TestCase):
    def assertViewEqual(self, a, b, places=3):
        for x, y in zip((*a.pos, *a.scale, *a.rot, a.flag), (*b.pos, *b.scale, *b.rot, b.flag)):
            self.assertAlmostEqual(x, y, places=places)

    def test_slot_names(self):
        self.assertEqual(SLOT_NAMES, ["Front", "Back", "Right", "Left", "Top", "Bottom", "Custom1", "Custom2"])

    def test_pressed_view_lands_in_named_slot(self):
        views = read_vws(path("all_slots.vws"))
        for name, transform in ALL_SLOTS_PRESSED.items():
            slot = SLOT_NAMES.index(name)
            expected = View.from_transform(transform, DOC_W, DOC_H)
            self.assertViewEqual(views[slot], expected)

    def test_paired_slots_hold_opposite_view(self):
        views = read_vws(path("all_slots.vws"))
        for name in ("Left", "Top"):
            slot = SLOT_NAMES.index(name)
            self.assertViewEqual(views[OPPOSITE[slot]], views[slot].opposite())

    def test_front_and_back(self):
        front_file = read_vws(path("front_stored.vws"))
        front = View.from_transform(FRONT_PRESSED, DOC_W, DOC_H)
        self.assertViewEqual(front_file[0], front)
        self.assertViewEqual(front_file[1], front.opposite())
        self.assertFalse(any(v.stored for v in front_file[2:]))

        back_file = read_vws(path("back_stored.vws"))
        back = View.from_transform(BACK_PRESSED, DOC_W, DOC_H)
        self.assertViewEqual(back_file[1], back)
        self.assertViewEqual(back_file[0], back.opposite())

    def test_scale_is_divided_by_document_width(self):
        views = read_vws(path("front_stored.vws"))
        self.assertAlmostEqual(views[0].scale[0] * DOC_W, 120.0, places=3)

    def test_transform_round_trip(self):
        view = View.from_transform(FRONT_PRESSED, DOC_W, DOC_H)
        for got, want in zip(view.to_transform(DOC_W, DOC_H), FRONT_PRESSED):
            self.assertAlmostEqual(got, want, places=3)

    def test_store_matches_zbrush(self):
        views = [View() for _ in range(8)]
        store(views, 0, View.from_transform(FRONT_PRESSED, DOC_W, DOC_H))
        for got, want in zip(views, read_vws(path("front_stored.vws"))):
            self.assertViewEqual(got, want)

    def test_byte_round_trip(self):
        for name in os.listdir(DATA):
            with open(path(name), "rb") as f:
                original = f.read()
            with tempfile.TemporaryDirectory() as tmp:
                out = os.path.join(tmp, "out.vws")
                write_vws(out, read_vws(path(name)))
                with open(out, "rb") as f:
                    self.assertEqual(f.read(), original, name)


if __name__ == "__main__":
    unittest.main()
