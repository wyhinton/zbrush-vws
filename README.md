# zbrush-vws

Read and write ZBrush ZAppLink views files (`.vws`), the files written by
**Document > ZAppLink Properties > Save Views**.

The format is undocumented. The description below was reverse engineered from
38 real files and then checked against ZBrush 2026.1. All of them decode
cleanly, and reading then writing a file gives back the same bytes.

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

# Store a view from a ZBrush transform, filling its paired slot like ZBrush does
from vws_format import View, store, SLOT_NAMES
transform = [1080, 1920, 0, 400, 400, 400, 0, 90, 0]   # get_transform() output
store(views, SLOT_NAMES.index("Left"), View.from_transform(transform, 2160, 3840))
```

## File format

The file is always **320 bytes**, with no header. It holds **8 slots**, and each
slot is **10 little-endian float32 values** (40 bytes).

| Float | Meaning |
|---|---|
| 0–1 | X/Y canvas position as a fraction of document width/height (0.5 = centre) |
| 2 | Z position (depth). 0.0 in every file seen so far |
| 3–5 | Scale X/Y/Z: ZBrush's transform scale divided by the document **width** |
| 6–8 | Rotation X/Y/Z, Euler degrees, wrapped to (-180, 180] |
| 9 | Flag: `1.0` = slot stored. An empty slot is all zeros. |

Position, scale and rotation map directly onto ZBrush's transform
(`zbrush.commands.get_transform()` / ZScript `TransformGet`), so
`View.from_transform()` and `View.to_transform()` convert both ways.

### Slots

Verified in ZBrush 2026.1 by storing a known transform with each button in
**Document > ZAppLink Properties** and saving:

| Slot | View | ZBrush button | Pair |
|---|---|---|---|
| 0 | Front | Front | 1 |
| 1 | Back | Back | 0 |
| 2 | Right | Rght | 3 |
| 3 | Left | Left | 2 |
| 4 | Top | Top | 5 |
| 5 | Bottom | Botm | 4 |
| 6 | Custom 1 | Cust1 | none |
| 7 | Custom 2 | Cust2 | none |

Storing a Front/Back, Right/Left or Top/Bottom view also stores its pair, with
the same position and scale and a rotation of `(rx, ry + 180, rz + 180)`.
`store()` does the same. The custom slots are independent.

Behaviour of the buttons, for anyone scripting them:

- The clickable button is `Document:ZAppLink Properties:<Name>:<Name>`
  (for example `...:Front:Front`). `...:<Name>` on its own reads 1 when the slot
  is stored and 0 when it is empty.
- Clicking an empty slot stores the current view. Clicking a stored slot moves
  the camera to it.
- **Load Views** replaces all 8 slots, so loading an all-zero file clears them.
- **Save Views** and **Load Views** always open a file dialog. They ignore
  `set_next_filename` / `FileNameSetNext`.

`tests/data` holds files written by ZBrush during these checks, and
`tests/test_vws_format.py` checks the module against them:

```sh
python -m unittest discover tests
```

### Not confirmed

- **Z position.** ZBrush's `set_transform` does not change Z, so it could not be
  tested. It is assumed to be stored unchanged.
- **Landscape documents.** The checks used a portrait 2160 x 3840 document, so
  "divided by the width" has not been told apart from "divided by the shorter
  side".

Corrections and more sample files are welcome. Please open an issue or a pull request.

## License

MIT
