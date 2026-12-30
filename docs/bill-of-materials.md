# Bill of materials (v0.6 draft)

| Part | Qty | Notes |
|---|---|---|
| JGA25-370 gear motor, 12 V, ~130 rpm, **with encoder** | 2 | Ratio about 1:46.8 |
| Wheel coupler, 4 mm shaft to 12 mm hex, short, with set screw | 2 | Measure on arrival |
| MG996R servo, **180° version**, with 20.5 mm round horn | 4 | Waist, phone tilt, two shoulders. Some are sold with only 90° or 120° of travel |
| Ball bearing 6810-2RS, 50 x 65 x 7 mm | 1 | Waist |
| MG90S servo, metal gears, **180° version** (not 360°), with two-arm horn | 4 | Elbows and hands. The elbow needs 125° |
| 12 V to 6 V converter, 5 A (XL4015 type) | 2 | For the servos, one per side. At most 54 x 23 x 18 mm each. **Set to 5.8 V before mounting** |
| 12 V to 5 V USB module, 2 A | 1 | Charges the phone. At most 45 x 22 x 14 mm, in the lower body |
| PCA9685 servo driver board | 1 | 62.5 x 25.4 mm, without upright headers |
| Servo extension lead, 15 cm | 4 | Elbow and hand servos |
| Servo tester | 1 | To centre the servos before mounting |
| ESP32-S3-DevKitC-1 N16R8 | 1 | |
| DRV8871 motor driver | 2 | Instead of a TB6612FNG, for voltage headroom on a full battery |
| VL53L0X distance sensor, 25 x 11 mm board, holes 20 mm apart | 3 | Front, and one in front of each wheel |
| 6-axis IMU module | 1 | |
| LiFePO4 4S pack, 26650 cells, 3.2 Ah, with 10 A BMS | 1 | About 104 x 65 x 27 mm; add a 10 A fuse |
| LiFePO4 4S charger module, 20 V input, 1 A, 14.2 V | 1 | At most 48 x 19 x 12 mm. For the Roborock dock |
| 12 V to 5 V converter, at least 3 A continuous | 1 | Board and lights |
| Omni wheel, 58 mm, double row, 26 mm wide, 12 mm bore | 1 | Rear wheel. Often sold as "58 mm plastic omni wheel, NXT compatible" |
| MG90S servo, 180° version | 2 | Folding charging feet, besides the four for the arms |
| INMP441 microphone module (I2S), round, 14 mm | 2 | The ears of the board, left and right. Without them the phone cannot sleep |
| AM312 movement sensor (mini PIR), 10 mm lens | 3 | Left, right, behind. Optional |
| PMSA003I fine dust sensor, 38 x 35 x 12 mm, with cable adapter | 1 | Optional, about 40 dollars. At I2C address 0x12 |
| 2N7000 transistor | 1 | Puts the dust sensor to sleep |
| Nickel or brass strip, 10 x 0.3 mm, 50 mm long | 2 | Charging pads |
| Bridge rectifier made of 4 x SS54 | 1 | Behind the charging pads, so their polarity does not matter |
| M3 x 12, nut | 4 | Rear wheel fork |
| M3 x 10 for plastic | 4 | Pods of the charging feet |
| M5 x 45 bolt, locking nut, 2 washers | 1 | Axle of the rear wheel |
| WS2812 LED strip, 144 per metre | 11 LEDs | Five per light bar, one behind the chest light |
| Rocker switch, 19 x 13 mm opening, rated **10 A DC** | 1 | The usual 6 A 250 V AC rating is not enough |
| DC socket for charging, 8 mm hole | 1 | |

## Screws

| Screw | Qty | For |
|---|---|---|
| M3 x 16 for plastic | 4 | Tub, plate and cover |
| M3 x 16 hex bolt, washer, knurled nut | 4 | Phone clamps |
| M3 x 8 countersunk, for plastic | 4 | Waist ring |
| M2.5 x 10 countersunk, for plastic | 3 | Waist keeper |
| M3 x 12 for plastic, button head | 12 | Plate 2, neck 4, battery door 2, upper body 4 |
| M3 x 16 for plastic | 4 | Fenders |
| M3 x 8 for plastic | 4 | Waist servo |
| M3 x 6 machine screw | 4 | Motors |
| M3 x 10, nut, washer | 12 | Shoulder servos 8, tilt servo 4 |
| M4 x 16, locking nut, washer | 1 | Pivot of the phone holder |
| 2 x 8 self-tapping | 16 | Round servo horns, four each |
| M3 x 8 for plastic | 4 | Elbow plates |
| M3 x 12 for plastic, washer | 2 | Pivot of the second finger |
| Screws from the servo bags | | Horns, elbow and hand servos |

## Small electronics

47 kΩ, 10 kΩ, 100 kΩ, 18 kΩ and 330 Ω resistors, 2.2 kΩ and 2 x 33 kΩ (R_ILIM) resistors, 100 nF capacitor, 2 x 1000 µF 16 V, 2 x SS54 Schottky diodes, 10 A and 2 A fuses with holders, XT30 and JST-XH 6 connectors; see [wiring](wiring.md).
