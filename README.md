# zbrush-vws

Read and write ZBrush ZAppLink views files (`.vws`), the files written by
**Document > ZAppLink Properties > Save Views**.

The format is undocumented. The description below was reverse engineered from
38 real files. All of them decode cleanly, and reading then writing a file
gives back the same bytes.

## Usage

Needs only Python 3.8+ and the standard library.

```sh
python vws_format.py MyProject_VIEWS.vws
# or
uv run vws_format.py MyProject_VIEWS.vws
```

```
MyProject_VIEWS.vws
  Front    pos=(0.4590, 0.6892, 0.00)  scale=0.5669  rot=(-0.001, -0.001, -0.001)
  Back     pos=(0.4430, 0.5661, 0.00)  scale=0.1702  rot=(0.000, 180.000, 179.977)
```

From Python:

```python
from vws_format import read_vws, write_vws

views = read_vws("MyProject_VIEWS.vws")    # always 8 View objects
front = views[0]
print(front.stored, front.pos, front.scale, front.rot)

views[0].rot = (0.0, 45.0, 0.0)
write_vws("MyProject_VIEWS.vws", views)
```

## File format

The file is always **320 bytes**, with no header. It holds **8 slots**, and each
slot is **10 little-endian float32 values** (40 bytes).

| Float | Meaning |
|---|---|
| 0–1 | X/Y canvas position as a fraction of document width/height (0.5 = centre) |
| 2 | Z position (depth), not normalised |
| 3–5 | Scale X/Y/Z (always equal in the samples), normalised to the document |
| 6–8 | Rotation X/Y/Z, Euler degrees, wrapped to (-180, 180] |
| 9 | Flag: `1.0` = slot stored. An empty slot is all zeros. |

Slots come in pairs: 0/1, 2/3, 4/5, 6/7. When a view is stored, the opposite
view is usually written next to it with the same position and scale and a
rotation of `(rx, ry ± 180, rz + 180)`.

### Not yet confirmed

- **Slot names.** The code labels the slots Front, Back, Left, Right, Top,
  Bottom, Custom1, Custom2. This is a guess based on the pairing and on ±90°
  rotations in slots 2/3. It has not been checked against ZBrush.
- **Scale units.** Scale is a document-relative value, but it is not known
  whether it is divided by the width, the height, or something else.
- **Z units.** These are assumed to be the same raw units as ZBrush's
  `TransformGet` Z position.

Corrections and more sample files are welcome. Please open an issue or a pull request.

## License

MIT
