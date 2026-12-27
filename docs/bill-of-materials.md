# Bill of materials (v0.3 draft)

| Part | Qty | Notes |
|---|---|---|
| JGA25-370 gear motor, 12 V, ~130 rpm, **with encoder** | 2 | Ratio about 1:46.8 |
| Wheel coupler, 4 mm shaft to 12 mm hex, short, with set screw | 2 | Measure on arrival |
| MG996R servo | 1 | Head tilt |
| ESP32-S3-DevKitC-1 N16R8 | 1 | |
| DRV8871 motor driver | 2 | Instead of a TB6612FNG, for voltage headroom on a full battery |
| VL53L0X distance sensor | 3 | |
| 6-axis IMU module | 1 | |
| LiFePO4 4S pack, 26650 cells, 3.2 Ah, with 10 A BMS | 1 | About 104 x 65 x 27 mm; add a 10 A fuse |
| LiFePO4 4S charger module, 20 V input, 1 A | 1 | For the Roborock dock |
| 12 V to 5 V converter, at least 3 A continuous | 1 | Must be resized once the arm servos are chosen |
| Swivel caster, 40 mm, with plate | 1 | Total height 54 mm at most |
| WS2812 LED strip, 144 per metre | 11 LEDs | Five per light bar, one behind the chest light |
| Rocker switch, 19 x 13 mm opening | 1 | |
| DC socket for charging, 8 mm hole | 1 | |

## Screws

| Screw | Qty | For |
|---|---|---|
| M3 x 16 for plastic | 4 | Tub, plate and torso |
| M3 x 12 for plastic | 16 | Plate 2, neck 4, fenders 4, battery door 2, head 4 |
| M3 x 6 machine screw | 4 | Motors |
| M4 x 25, washer, locking nut | 2 | Shoulders |
| M4 x 20, washer, locking nut | 2 | Elbows |
| M4 x 12, nut | 4 | Caster |

## Small electronics

47 kΩ, 10 kΩ, 100 kΩ, 18 kΩ and 330 Ω resistors, 100 nF and 470 µF capacitors, 10 A fuse with holder; see [wiring](wiring.md).

The arms have no servos yet; they are posed by hand.
