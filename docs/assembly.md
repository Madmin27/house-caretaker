# Assembly and first start

Not tried on real parts yet. If something does not fit, please open an issue.

![Exploded view](images/exploded.png)

Left and right are the robot's own. In the part names too.

## Before you start

1. **Set the voltages** with a multimeter and nothing connected: both servo converters 5.8 V, ESP32 converter 5.2 V, charger 14.2 V. Fix the trimmers with a drop of varnish. A wrong setting destroys the servos or the ESP32, and the converters cannot be reached later.
2. **Measure one MG996R**: from the outer face of its ears to the front of the case. The drawings use 7.7 mm (`TOP` in `turret.py`). If yours differs by more than 0.5 mm, change it and rebuild the files before printing.
3. **Try every servo** on a servo tester: it must travel 180 degrees. Leave it in its middle.

## Body

1. **Motors** into the tub from above, gearbox face against the side wall, two M3 x 6 machine screws each from the outside.
2. **Sensors**: one VL53L0X in the middle of the tub looking ahead, one in the pocket on the nose of each fender looking down. Their cables go through the holes at the front corners of the cover. Light strips behind the two bars.
3. **Rear wheel.** Push `rear_bush` into the 12 mm bore of the omni wheel; it must sit tight (a turn of tape helps) and turn easily on the M5 bolt. Bolt the wheel into `rear_fork`, locking nut hand-tight, then the fork under the main plate with four M3 x 12 and nuts.
   **Charging feet.** Lay a nickel strip across the pad of each foot, push its ends through the two slots and solder a thin, very flexible wire on top. Screw the servo into `foot_pod` from the inner side. With a servo tester at 1000 µs (left) and 2000 µs (right) fit the foot pointing forwards, level. Lead both cables up through the plate, then two M3 x 10 from above into each pod.
4. **Boards** on the main plate: motor drivers, 5 V converter and ESP32 at the front, USB module for the phone in the middle, charger at the back. Cable ties go through the slots.
5. **Upper body, on the table.** Waist servo onto `turret_floor`, shaft down through the hub, four M3 x 8 into the ears. The two 6 V converters go beside it, the servo driver behind it.
   **Shoulder servos** into `turret_shell` from the inside, four M3 x 10 and nuts each. Lower the shell onto the floor, four M3 x 12 from below. These four screws cannot be reached later.
6. **Waist bearing.** Screw the round horn into the middle of `base_cover`. Lay `waist_keeper` into the opening from above, it rests on the three arms. Press the bearing into its seat and fix it with `waist_ring` (four M3 x 8 countersunk).
7. **Upper body onto the cover.** Turn the waist servo to its middle. Lead the waist cables down through the hub on the left side (+x in the drawings), away from the spokes and tied above and below, then push the hub into the bearing, looking straight ahead, until the shaft sits in the horn.
   From below, between the arms: lift the keeper and screw it to the hub (three M2.5 x 10). The upper body must now rest on the bearing and turn freely. Tighten the horn screw last.
8. **Fenders** with two M3 x 16 screws each from inside the cover.
9. **Cover, plate and tub** together: four M3 x 16 from below, two M3 x 12 at the back.
10. **Neck** on the shell with four M3 x 12 screws, tilt servo in the neck.
11. **Battery** upright through the opening in the bottom, then the door with two M3 x 12.
12. **Arms.** Fit the horns with the servos in their middle and the arm like this: waist straight, upper arm level, forearm about 17 degrees above the line of the upper arm, fingers parallel.
   Elbow servo into the upper arm, hand servo into the hand, both with their own screws. Fit the inner side of the hand on the upper arm first, then the elbow plate with its horn from the outside (two M3 x 8).
   Push the soft pads onto the fingers, then fit both fingers so that the pads just touch when closed. Last, the upper arm on the shoulder horn.
13. **Wheels** on the hex couplers.
14. **Phone holder** on the tilt servo horn and the pivot screw. Set the four clamps to your phone with the nuts loose, push them against its corners, then tighten by hand. Fill the depth with soft foam that is 1 mm thicker than the gap, or the camera shakes. See [`hardware/v0.4`](../hardware/v0.4#phone-holder).

## First start, in this order

Keep a hand on the switch.

1. **USB only, battery out.** Flash the firmware and open the serial monitor (115200). Every five seconds it prints the sensors. Hold a hand in front of each sensor and check that the right number changes. Note the pairing code.
2. **Battery in, wheels off the floor.** Compare the printed battery voltage with a multimeter.
3. **Pair the phone,** open *Drive test* and push the pad forwards. Both wheels must turn forwards.
   - A wheel runs backwards: change `…_MOTOR_REVERSED` in `pins.h`.
   - The app reports *A wheel turns the wrong way*: change `…_ENCODER_REVERSED`.
4. **Head.** Move the slider. Wrong direction: make `SERVO_US_PER_DEG` negative. Not straight at 0: adjust `SERVO_CENTRE_US`.
5. **On the floor.** Read the two floor sensors. The firmware expects about 77 mm, treats more than 125 mm as a drop (`cliffMm` in `robot.h`) and less than 25 mm as a covered sensor. Repeat on your darkest floor and on carpet.
6. **Obstacles.** Drive towards a box: it must slow down and stop 11-19 cm away.
7. **Stairs.** First try the edge of a low step with somebody ready to catch the robot, slowly and from several directions.

8. **Turning.** Say "turn 180 degrees" and measure. If it turns too little, raise `track` in `robot.h` by the same percentage (the simulation suggests about 6 %).
9. **Charging feet.** Hold the robot up and send *Dock*: both feet must swing straight down, and fold away level when you send *leave*. Correct `FOOT_FOLDED_US` in `pins.h`. If a foot turns the wrong way, change the sign in `FOOT_US_PER_DEG`.
10. **Ears.** Every minute the serial monitor prints how long the sound model takes. Clap: it must change from *quiet* to *listening*. If it hears a crying recording only from very near, lower `MICROPHONE_SHIFT` by one. Then clap on the left side of the robot: the monitor must print a bearing above 30. If it is below -30, set `MICROPHONES_SWAPPED`.
11. **Movement and dust.** Keep still for ten seconds, then wave beside and behind the robot: *noticed: 5* with bearing 90, -90 or 180. The small fan of the dust sensor runs for 45 s after a start and then every five minutes.
12. **Sleep.** Switch on *Keep watch*, leave the robot alone for two minutes: the lights breathe slowly and the screen goes dark. Clap: it must wake up. Then switch Bluetooth of the phone off during a sleep: after a moment the phone must listen by itself (*the phone listens* in the log).
11. **Waist and arms, on a table, nobody within reach.** Put both arms into the rest position by hand: upper arms level and forwards, forearms up, hands closed, waist straight. Only then switch the upper body on. The servos start one group after the other, and each one jumps the last few degrees. Calibrate `UPPER_ZERO_US` one servo at a time.

## What it cannot see

- **Behind it.** It reverses at most 30 cm, and gets that distance back by driving forwards. It can still back off a stair.
- **A drop beside a wheel** when it drives almost parallel to an edge. Up to 70 degrees it stops in time in the simulation.
- **Thin legs, glass and overhanging furniture.** There is one narrow sensor in front.

Close off stairs when nobody is watching.
