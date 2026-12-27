# Body v0.3: armoured design with arms (blue)

| File | Purpose |
|---|---|
| `concept.py` | Appearance model of the whole robot. Not mechanical, not for printing. |
| `head.py` | The head with real dimensions. Checks the fit and writes `stl/`. |
| `sdf.py` | Small signed-distance modelling helpers used by both. |
| `build_concept.py`, `head_scene.py`, `render.py` | Produce the pictures in `docs/images`. |

## Printing the head

| STL | Qty | Material and settings |
|---|---|---|
| `head_front_bezel` | 1 | Black PETG, 4 walls, 30 % infill |
| `head_rear_shell` | 1 | White PETG, 2 walls, 8 % gyroid (keep it light) |
| `head_ear` | 2 | Blue PETG, 3 walls, 10 % infill |
| `head_light_ring` | 2 | Clear or translucent PETG |

- Layer height 0.2 mm. The files are already in print orientation.
- Supports: phone pocket and pivot lugs of the rear shell, inner lip of the front bezel.
- Largest phone, case included: 156 x 76 x 13 mm. Take up the slack with soft foam.
- Seen from the front, the top edge of the phone is on the left.
- Assembly: four M3 x 12 screws for plastic, from the back. Do not exceed 14 mm, or they can come out of the front.
- Checked in CAD only. **Nothing has been printed yet.**

## Rebuilding

```sh
pip install numpy scikit-image trimesh manifold3d pymeshfix networkx
python head.py                      # fit checks and stl/

pip install bpy                     # Blender as a module, for the pictures
python build_concept.py concept
python render.py m=concept floor=dark color=blue o=$PWD/robot.png
python head_scene.py exploded
python render.py m=head_scene smooth=1 o=$PWD/head.png
```
