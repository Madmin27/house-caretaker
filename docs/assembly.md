# Assembly and first start

Not tried on real parts yet. If something does not fit, please open an issue.

![Exploded view](images/exploded.png)

## Body

1. **Motors** into the tub from above, gearbox face against the side wall, two M3 x 6 machine screws each from the outside.
2. **Sensors** into the tub: two VL53L0X behind the angled front face looking down, one in the middle looking ahead. Light strips behind the two bars.
3. **Caster** under the main plate with four M4 x 12 screws. The robot must stand level: add `caster_shim` parts if the caster is shorter than 54 mm.
4. **Boards** on the main plate: motor drivers, 5 V converter and ESP32 at the front, charger at the back. Cable ties go through the slots.
5. **Upper body, on the table.** Waist servo onto `turret_floor`, shaft down through the hub, four M3 x 8 into the ears. The two 6 V converters go beside it, the servo driver behind it.
   **Shoulder servos** into `turret_shell` from the inside, four M3 x 10 and nuts each. Lower the shell onto the floor, four M3 x 12 from below. These four screws cannot be reached later.
6. **Waist bearing.** Screw the round horn into the middle of `base_cover`. Lay `waist_keeper` into the opening from above, it rests on the three arms. Press the bearing into its seat and fix it with `waist_ring` (four M3 x 8 countersunk).
7. **Upper body onto the cover.** Turn the waist servo to its middle. Lead the waist cables down through the hub, then push the hub into the bearing, looking straight ahead, until the shaft sits in the horn.
   From below, between the arms: lift the keeper and screw it to the hub (three M2.5 x 10), then fit the horn screw.
8. **Fenders** with two M3 x 12 screws each from inside the cover.
9. **Cover, plate and tub** together: four M3 x 16 from below, two M3 x 12 at the back.
10. **Neck** on the shell with four M3 x 12 screws, tilt servo in the neck.
11. **Battery** upright through the opening in the bottom, then the door with two M3 x 12.
12. **Arms.** Turn every servo to its middle before fitting a horn.
   Elbow servo into the upper arm, hand servo into the hand, both with their own screws. Fit the inner side of the hand on the upper arm first, then the elbow plate with its horn from the outside (two M3 x 8).
   Push the soft pads onto the fingers, then fit both fingers so that the pads just touch when closed. Last, the upper arm on the shoulder horn.
13. **Wheels** on the hex couplers.
14. **Phone holder** on the tilt servo horn and the pivot screw. Set the four clamps to your phone with the nuts loose, push them against its corners, then tighten by hand. See [`hardware/v0.4`](../hardware/v0.4#phone-holder).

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
