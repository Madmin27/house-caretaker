# Wiring

Not built yet: treat this as a plan and measure before you connect. The pins are set in `firmware/src/pins.h`.

## Power

```
battery + ── 10 A fuse ── switch ──┬── DRV8871 (left)   VM
(4S LiFePO4                        ├── DRV8871 (right)  VM
 with BMS)                         ├── (through the waist) ── 2 × 12 V → 6 V converter, 5 A ── servos, 1000 µF each
                                   ├── (through the waist) ── 12 V → 5 V USB module, 2 A ── phone
                                   └── 12 V → 5 V converter, 3 A ──┬── Schottky SS54 ── ESP32-S3  5V pin
                                                                   └── WS2812 LEDs
charge socket 20 V ── SS54 ──┐
charging feet ── bridge of 4 x SS54 ──┴── LiFePO4 charger (14.2 V, 1 A) ── fuse 2 A ── battery (through the BMS)
```

- All grounds are connected together.
- One converter feeds the right arm and the waist servo, the other the left arm and the tilt servo.
- Through the hub of the waist: battery + and ground (1 mm² silicone, own sleeve, XT30), and six thin flexible wires (JST-XH 6): 3.3 V, ground, SDA, SCL, servos off, tilt servo signal. Keep the two groups apart. Leave a loose loop of about 60 mm; it twists by 90° each way.
- Never connect the 20 V input, or a dock, straight to the battery.
- The Schottky diode keeps USB power out of the converter and the lights. Even so, take the battery out while the board is on USB.
- Set the DRV8871 current limit to about 2 A (R_ILIM 33 kΩ; see the data sheet of your module).

## ESP32-S3-DevKitC-1 pins

| GPIO | Goes to | Notes |
|---|---|---|
| 1 | Battery voltage | Divider: 47 kΩ from battery +, 10 kΩ to ground, 100 nF across the 10 kΩ |
| 2 | Voltage of the charging feet and socket | Divider from the 20 V input: 100 kΩ, 18 kΩ to ground |
| 4, 5 | Left DRV8871 IN1, IN2 | |
| 6, 7 | Right DRV8871 IN1, IN2 | |
| 8 | Tilt servo signal | |
| 10, 11 | SDA, SCL | Three VL53L0X, the IMU and the PMSA003I. All on 3.3 V except the PMSA003I: **5 V** supply, its signals are 3.3 V |
| 41, 42 | SDA, SCL of the PCA9685 (0x40) | Its own bus: a fault in the waist cable must not blind the stair sensors |
| | *Kept free:* heat camera AMG8833 (0x69) on the bus of 41, 42 | Leave a 4-pin plug at the servo board: 3.3 V, ground, SDA, SCL |
| 9 | OE of the PCA9685 (servos off) | 2.2 kΩ from OE to 3.3 V **on the servo board**: a reset, a broken wire or a sleeping ESP32 then switches all servos off |
| 12, 13, 14 | XSHUT front, left stair, right stair | |
| 15, 16 | Left encoder A, B | Encoder supply 3.3 V |
| 17, 18 | Right encoder A, B | Encoder supply 3.3 V |
| 39, 40 | Left and right charging foot servo, signal | Servos on the 5 V of the lower body |
| 3, 19, 20 | AM312 movement sensors: left, right, behind | 3.3 V. 19 and 20 are the native USB pins: use the other USB socket (UART) for the computer |
| 46 | Gate of a 2N7000; source to ground, drain to SET of the PMSA003I | High = the dust sensor sleeps. No pull-up on this pin, it must be low at a start |
| 47, 48, 38 | Both INMP441: SCK, WS, SD in parallel | 3.3 V; L/R of the **left** one to ground, of the **right** one to 3.3 V. Some boards have their own RGB LED on 38 or 48: leave its solder bridge open |
| 35, 36, 37 | Nothing | Used by the PSRAM of the N16R8 |
| 21 | WS2812 data | 330 Ω in series; a 74AHCT125 as 3.3 → 5 V shifter if the colours flicker |

LED order: five in the right light bar, one behind the chest light, five in the left bar.
The IMU (MPU-6050 or register-compatible, address 0x68) lies flat, chip side up. Without it the robot still drives, but does not notice being tipped over.

## Servo driver (PCA9685)

Left and right are the robot's own.

| Channel | Servo |
|---|---|
| 0 | Waist |
| 1, 2, 3 | Left shoulder, elbow, hand |
| 4, 5, 6 | Right shoulder, elbow, hand |

- Buy or make it **without upright pin headers**: only 14 mm of height is free. Solder the wires flat.
- Feed the servos straight from the 6 V converters, not through the thin tracks of the board.
- Worst case with every servo stalled is about 6.4 A per converter and 12 A from the battery. The firmware therefore never drives and moves the upper body at the same time, and never turns the waist while an arm moves.
