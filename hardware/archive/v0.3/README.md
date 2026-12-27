# Body v0.3 (superseded)

Replaced by [v0.4](../../v0.4), which turns at the waist and holds almost any phone. Never printed. The documents in `docs/` describe v0.4.

![Printable parts, assembled](images/printable.png)

| File | Purpose |
|---|---|
| `head.py`, `body.py`, `arms.py` | The parts with real dimensions. They write `stl/`. |
| `check_body.py` | Checks that nothing collides, that the head and arms can move, the load on the arm servos, and how stable the robot is. |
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
| `arm_upper_right`, `_left` | 1 + 1 | 118 x 32 x 59 | Blue. Supports under the arm |
| `arm_hand_right`, `_left` | 1 + 1 | 73 x 45 x 29 | White. Supports |
| `arm_elbow_plate_right`, `_left` | 1 + 1 | 37 x 27 x 5 | Blue |
| `arm_finger_driven_right`, `_left` | 1 + 1 | 74 x 28 x 30 | Black, 5 walls for the gear teeth. Supports |
| `arm_finger_follower_right`, `_left` | 1 + 1 | 74 x 28 x 30 | Black, 5 walls for the gear teeth. Supports |
| `arm_pad_TPU` | 4 | 37 x 28 x 10 | **TPU 95A**, pushed onto the fingers |

About 1 kg of plastic for the whole robot. Assembly: [docs/assembly.md](../../../docs/assembly.md).

## Checked in CAD

- No collisions between parts, motors, servo, battery (104 x 27 x 66 mm, standing), boards and the swinging caster.
- The head moves from -10 to +30 degrees freely.
- Estimated weight 2.4 kg, 70 % of it on the driven wheels. It would tip forwards at 0.37 g with the arms at rest and at 0.27 g with both arms out and a toy in each; the firmware brakes at 0.15 g.
- The floor sensors look 71 mm ahead of the axle. In simulation the robot stops with the axle 25-37 mm before the edge.

## Arms

![Waving, grabbing and lifting a 40 mm block](images/arms.png)

Each arm has three servos: shoulder (MG996R, inside the torso), elbow and hand (MG90S). Two geared fingers with soft pads open and close together.

| | |
|---|---|
| Toy size and weight | up to 40 mm and 50 g |
| Hand opening | 45 mm at the grip, 57 mm at the tips |
| Lowest point when reaching | 6 mm above the floor, 50 mm ahead of the body |
| Drop height | 111 mm under the fingers, for a low box standing on the floor |
| Shoulder load, arm stretched | 2.3 kgf.cm of about 9 |
| Elbow load, arm stretched | 0.85 kgf.cm of about 1.8 |
| Width over the arms | about 300 mm, 327 mm with the hands open |

- The arms move up, down and forwards, not sideways. The robot turns to aim, and drops toys into a box on the floor. There is no basket on the body.
- Only the moves listed in `ROUTES` in `check_body.py` are checked. The hand must be closed when it passes the head.
- Gear teeth and elbows can pinch. Keep children's fingers away.
- **The firmware does not move the arms yet.**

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
python head.py && python body.py && python arms.py    # write stl/
python check_body.py                # fit, head and arm travel, balance

pip install bpy                     # Blender as a module, for the pictures
python build_concept.py concept
python render.py m=concept floor=dark color=blue o=$PWD/robot.png
python head_scene.py exploded
python render.py m=head_scene smooth=1 o=$PWD/head.png
python check_body.py scene          # or: scene exploded, scene right=wave left=grab_big
python render.py m=robot_scene smooth=0 floor=dark az=-32 el=13 d=9.6 hz=1.05 o=$PWD/printable.png
```
