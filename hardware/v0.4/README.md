# Body v0.6

![Looking ahead, turned with a wave, picking up a 40 mm block](../../docs/images/waist.png)

New in v0.6: the cover has places for two microphones and three movement sensors, and slots that bring air to the dust sensor. Only `base_cover` has changed. The sensors are held with hot glue; the dust sensor stands on foam tape on the main plate, its openings towards the side slots.

New in v0.5:

- **More ground clearance:** 29 mm instead of 17 mm under the body, 21 mm under the fork of the rear wheel.
- **Bigger wheels:** 94 mm with deep, staggered lugs, and a 58 mm omni wheel at the back instead of a small swivel caster.
- **Folding charging feet.** They come down only for the dock. In v0.42 they hung 8 mm above the floor and caught on a 12 mm door sill.

New in v0.41:

- **It turns at the waist.** The phone and both arms turn together, 90 degrees to each side, while the wheels stay where they are.
- **It holds almost any phone.** Four slim corner clamps, one bolt each, from 138 x 66 mm to 174 x 84 mm.

| File | Purpose |
|---|---|
| `base.py` | Lower body: wheels, battery, waist bearing |
| `turret.py` | Upper body: floor, shell, neck |
| `head.py` | Phone holder |
| `arms.py` | Arms and their poses |
| `model.py` | The assembled robot with simplified bought parts and masses |
| `check.py` | Collisions in every movement, servo loads, balance; also builds the scene for the pictures |
| `check_assembly.py` | Contact with the bearing, room to insert the servos and cables, access for the screwdriver |
| `sdf.py`, `render.py` | Modelling helpers, Blender pictures |

**Nothing has been printed yet.** Everything below is checked in CAD and in the [simulation](../../simulation) only. Print the phone holder first, and measure your servos before the rest, see [assembly](../../docs/assembly.md#before-you-start).

Left and right are the robot's own, in the text and in the part names.

## Phone holder

- The phone lies on the front, held at its corners. Side buttons, the charging port and the front camera stay free on most phones.
- Each clamp has one M3 x 16 hex bolt with a knurled nut at the back. The bolt slides up and down in the cradle and sideways in the clamp, so one bolt sets both length and width.
- Print one set of clamps: `slim` for phones up to 10 mm thick, `case` for up to 13.4 mm with the case on.
- Stick 1 mm silicone tape inside the corners, and soft foam on the feet, 1 mm thicker than the gap that is left. Otherwise the phone rattles.

Fits by its published size, for example: Galaxy S7, S9 (with or without a case), Note 9, A12, Redmi Note 8, Huawei P20, Poco X3. Measure yours, case included.

## Waist

- Bearing 6810-2RS (50 x 65 x 7 mm), MG996R servo standing on the turning axis, cables through the hollow hub.
- The load is small: about 0.5 kgf.cm to start turning, of about 9.
- With the arms at rest, lifted or waving, the robot can turn the full 90 degrees to both sides.
- An arm may only go down to the floor on its own side, with the waist turned 5 to 88 degrees towards it. At 0 degrees only 2.6 mm are left to the fender. The firmware enforces this.

## Arms

| | |
|---|---|
| Balls and cylinders | up to 36-40 mm |
| Cubes | up to 28 mm in any position, 36 mm when they lie square to the hand |
| Weight | up to 50 g; 100 g worked in the simulation, 200 g slipped |
| Aiming error | up to about 5 mm sideways, 15 mm lengthways |
| Hand opening | 45 mm at the grip, 57 mm at the tips |
| Lowest point when reaching | 5 mm above the floor, 47 mm ahead of the body |
| Drop height | 142 mm under the fingers, into a box in front of or beside the robot |
| Shoulder load, arm stretched | 2.5 kgf.cm of about 9 (MG996R) |
| Elbow load, arm stretched | 0.85 kgf.cm of about 1.8 (MG90S) |

- Only the routes in `check.py` are checked. The hand must be closed when it passes the phone.
- Gear teeth, elbows and the gap at the waist can pinch. Keep children's fingers away.
- The firmware moves the waist and the arms, tried in the simulation only. The app has no buttons for them yet.

## Size and balance

308 mm wide over the arms, 235 mm high (hands down), about 2.6 kg, 63 % of it on the driven wheels.

| Situation | It would tip at |
|---|---|
| Arms at rest, looking ahead | 0.38 g forwards, 0.41 g sideways |
| Both arms stretched forwards, a toy in each | 0.31 g forwards |
| Turned 90 degrees, arms out, a toy in each | **0.16 g sideways** |

So the firmware lets it drive only with the waist straight and the arms at rest or lifted, and turns or picks up only while it stands still.

## Stair sensors

One sensor sits on the nose of each fender, straight ahead of its wheel, and sees the floor 82 mm ahead of the axle. In the simulation each wheel stops at least 19 mm before the edge, also when the robot meets it at an angle of up to 70 degrees. With the sensors in the middle of the body, as in v0.4, a wheel went 32 mm over the edge at 55 degrees.

## Sills and carpets

From the [simulation](../../simulation), with a tyre that grips well (friction 1.0):

| | Straight on | At 10 degrees | At 25 degrees |
|---|---|---|---|
| Sill up to 12 mm | crosses | crosses | crosses |
| Sill 15 mm | crosses | crosses | does not |
| Sill 18-20 mm | crosses, without reserve | not reliable | does not |
| Carpet, 12 mm | climbs on and off, turns, drives | | climbs on (20 degrees) |
| Deep pile, 18 mm | does not climb on | | does not |

- When it does not get over, it stands safely.
- **The tyre decides.** With friction 0.8 it still crosses 15 mm straight on at full speed, with 0.6 only 12 mm. Print it as soft as your printer allows; TPU 85A is better than 95A.
- Fringes, loose cables and hair in the rollers of the omni wheel are not simulated.

## Charging dock

![On the dock of a Roborock S5 Max](../../docs/images/dock.png)

The robot backs onto the dock of a Roborock S5 Max (CDZ11RR or CDZ12RR). Its rear wheel rolls into the channel of the dock. Two feet, each on an MG90S servo, swing down 90 degrees before it backs in, and their springy pads slide onto the contacts from above.

| Measured on the dock, from photographs, about ±2 mm | |
|---|---|
| Distance between the contacts | 80 mm |
| Top of the contacts above the floor | 14 mm |
| Contacts in front of the housing | 49 mm |
| Channel between them | 50 mm wide |

- In the simulation it charges when it arrives up to 9 mm off centre. From 30 cm away it must point at the dock within about 1 degree. It cannot steer onto the dock by itself yet; that needs infrared receivers at the back.
- **Not solved: switching the dock on.** Without a vacuum the contacts carry only 4.2 V, also when they are pressed down. The dock waits for something electrical from the vacuum before it gives 20 V.
- Folded, the feet are 35 mm above the floor, higher than the bottom of the body. The wheels wait until they are up.
- If the dock keeps waiting at 4 V, the robot notices that it has arrived and stays there, but reports no charging.

## Printing

PETG, 0.2 mm layers, 4 walls, 20 % infill unless noted. The files are already in print orientation and fit a 200 x 200 mm bed.
About 1.3 kg of plastic at most.

| STL | Qty | Size (mm) | Colour and notes |
|---|---|---|---|
| `base_tub` | 1 | 144 x 110 x 34 | Black. Supports in the front openings only |
| `base_battery_door` | 1 | 134 x 42 x 5 | Black |
| `base_main_plate` | 1 | 144 x 178 x 9 | Black |
| `base_cover` | 1 | 144 x 178 x 35 | Blue. Printed upside down, supports in the bearing seat |
| `waist_ring`, `waist_keeper` | 1 + 1 | 72 x 72 x 2, 55 x 55 x 3 | Black, 100 % infill |
| `turret_floor` | 1 | 144 x 100 x 18 | Black, 40 % infill. Supports under the plate |
| `turret_shell` | 1 | 144 x 100 x 29 | Blue. Printed upside down |
| `neck` | 1 | 68 x 59 x 78 | Black, 40 % infill |
| `head_cradle` | 1 | 135 x 62 x 37 | White |
| `head_clamp_…_right`, `_left` | 2 + 2 | 34 x 30 x 16 or 20 | Blue. `slim` or `case`, not both |
| `fender_right`, `_left` | 1 + 1 | 40 x 109 x 33 | Blue. Supports |
| `wheel_rim` | 2 | 80 x 80 x 22 | Grey, 40 % infill |
| `wheel_tire_TPU` | 2 | 94 x 94 x 22 | **TPU 85A**, or 95A if that is all there is. 3 walls, 10-15 % infill |
| `arm_upper_right`, `_left` | 1 + 1 | 127 x 32 x 59 | Blue. Supports under the arm |
| `arm_hand_right`, `_left` | 1 + 1 | 73 x 45 x 29 | White. Supports |
| `arm_elbow_plate_right`, `_left` | 1 + 1 | 37 x 27 x 5 | Blue |
| `arm_finger_driven_…`, `arm_finger_follower_…` | 2 + 2 | 74 x 28 x 30 | Black, 5 walls for the gear teeth. Supports |
| `arm_pad_TPU` | 4 | 37 x 28 x 10 | **TPU 95A**, pushed onto the fingers |
| `light_bar`, `chest_light` | 2 + 1 | 39 x 7 x 4, 25 x 25 x 4 | Clear or translucent |
| `rear_fork` | 1 | 56 x 34 x 45 | Black, 50 % infill. Printed upside down |
| `rear_bush` | 1 | 12 x 12 x 28 | 100 % infill |
| `foot_pod_left`, `_right` | 1 + 1 | 21 x 39 x 33 | Blue. Printed upside down, supports in the opening |
| `charge_foot_left`, `_right` | 1 + 1 | 43 x 18 x 20 | Black, standing on the flat side, 100 % infill |

Assembly: [docs/assembly.md](../../docs/assembly.md).

## Rebuilding

```sh
pip install numpy scikit-image trimesh manifold3d pymeshfix networkx
python base.py && python turret.py && python arms.py && python head.py    # write stl/
python check.py && python check_assembly.py                               # all checks

pip install bpy                                                           # Blender as a module, for the pictures
python check.py scene yaw=40 left=grab_big phone=147.7x68.7x8.5          # or: scene exploded
python render.py m=robot_scene smooth=0 az=20 el=18 d=11.5 hz=1.0 o=$PWD/robot.png
```
