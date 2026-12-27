# Body v0.3 (blue)

![Printable parts, assembled](../../docs/images/printable.png)

| File | Purpose |
|---|---|
| `head.py`, `body.py` | The parts with real dimensions. They write `stl/`. |
| `check_body.py` | Checks that nothing collides, that the head can move, and how stable the robot is. |
| `sdf.py` | Small signed-distance modelling helpers. |
| `concept.py` | Appearance model of the future robot. Not for printing. |
| `build_concept.py`, `head_scene.py`, `render.py` | Produce the pictures in `docs/images`. |

**Nothing has been printed yet.** Everything below is checked in CAD only. Print the head first.

## Printing the body

PETG, 0.2 mm layers, 4 walls, 20 % infill unless noted. The files are already in print orientation and fit a 200 x 200 mm bed.

| STL | Qty | Size (mm) | Colour and notes |
|---|---|---|---|
| `body_tub` | 1 | 144 x 110 x 34 | Black. Supports in the front openings only |
| `body_battery_door` | 1 | 134 x 42 x 5 | Black |
| `body_main_plate` | 1 | 144 x 178 x 9 | Black |
| `body_torso` | 1 | 149 x 178 x 56 | Blue. Printed upside down, supports under the sloping top |
| `body_neck` | 1 | 68 x 37 x 74 | Black, 40 % infill |
| `body_fender_right`, `_left` | 1 + 1 | 49 x 95 x 45 | Blue. Supports under the mounting block |
| `wheel_rim` | 2 | 74 x 74 x 22 | Grey, 40 % infill |
| `wheel_tire_TPU` | 2 | 80 x 80 x 22 | **TPU 95A**, 3 walls, 15 % infill |
| `caster_shim` | 2 | 40 x 40 x 2 | Only if the caster is too short |
| `light_bar`, `chest_light` | 2 + 1 | 39 x 7 x 4, 25 x 25 x 4 | Clear or translucent |
| `arm_upper`, `arm_forearm` | 2 + 2 | 75 x 25 x 12, 92 x 28 x 12 | Blue, white. Posed by hand, no motors |

About 800 g of plastic for the whole robot. Assembly: [docs/assembly.md](../../docs/assembly.md).

## Checked in CAD

- No collisions between parts, motors, servo, battery (104 x 27 x 66 mm, standing), boards and the swinging caster.
- The head moves from -10 to +30 degrees freely.
- Estimated weight 2.0 kg, 68 % of it on the driven wheels. It would tip forwards at 0.39 g; the firmware brakes at 0.15 g.
- The floor sensors look 71 mm ahead of the axle. In simulation the robot stops with the axle 25-37 mm before the edge.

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
python head.py && python body.py    # write stl/
python check_body.py                # fit, head travel, balance

pip install bpy                     # Blender as a module, for the pictures
python build_concept.py concept
python render.py m=concept floor=dark color=blue o=$PWD/robot.png
python head_scene.py exploded
python render.py m=head_scene smooth=1 o=$PWD/head.png
python check_body.py scene          # or: scene exploded
python render.py m=robot_scene smooth=0 floor=dark az=-32 el=13 d=9.6 hz=1.05 o=$PWD/printable.png
```
