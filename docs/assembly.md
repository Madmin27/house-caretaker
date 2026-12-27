# Assembly and first start

Not tried on real parts yet. If something does not fit, please open an issue.

![Exploded view](images/exploded.png)

## Body

1. **Motors** into the tub from above, gearbox face against the side wall, two M3 x 6 machine screws each from the outside.
2. **Sensors** into the tub: two VL53L0X behind the angled front face looking down, one in the middle looking ahead. Light strips behind the two bars.
3. **Caster** under the main plate with four M4 x 12 screws. The robot must stand level: add `caster_shim` parts if the caster is shorter than 54 mm.
4. **Boards** on the main plate: ESP32 behind the battery opening, motor drivers and 5 V converter at the front, charger at the back. Cable ties go through the slots.
5. **Neck** on the torso with four M3 x 12 screws, servo in the neck. Centre the servo before you fit the horn (it goes to the middle when the board starts).
6. **Fenders** with two M3 x 12 screws each from inside the torso. **Arms** with M4 screws and locking nuts, tight enough to hold their pose. They are moved by hand.
7. **Torso, plate and tub** together: four M3 x 16 from below, two M3 x 12 at the back.
8. **Battery** upright through the opening in the bottom, then the door with two M3 x 12.
9. **Wheels** on the hex couplers. **Head** on the servo horn and the pivot screw, see [`hardware/v0.3`](../hardware/v0.3).

## First start, in this order

Keep a hand on the switch.

1. **USB only, battery out.** Flash the firmware and open the serial monitor (115200). Every five seconds it prints the sensors. Hold a hand in front of each sensor and check that the right number changes. Note the pairing code.
2. **Battery in, wheels off the floor.** Compare the printed battery voltage with a multimeter.
3. **Pair the phone,** open *Drive test* and push the pad forwards. Both wheels must turn forwards.
   - A wheel runs backwards: change `…_MOTOR_REVERSED` in `pins.h`.
   - The app reports *A wheel turns the wrong way*: change `…_ENCODER_REVERSED`.
4. **Head.** Move the slider. Wrong direction: make `SERVO_US_PER_DEG` negative. Not straight at 0: adjust `SERVO_CENTRE_US`.
5. **On the floor.** Read the two floor sensors. The firmware expects about 46 mm and treats more than 90 mm as a drop (`cliffMm` in `robot.h`). Repeat on your darkest floor and on carpet.
6. **Obstacles.** Drive towards a box: it must slow down and stop 11-19 cm away.
7. **Stairs.** First try the edge of a low step with somebody ready to catch the robot, slowly and from several directions.

## What it cannot see

- **Behind it.** It reverses at most 30 cm, and gets that distance back by driving forwards. It can still back off a stair.
- **A drop beside a wheel** when it drives almost parallel to an edge.
- **Thin legs, glass and overhanging furniture.** There is one narrow sensor in front.

Close off stairs when nobody is watching.
