# Wiring

Not built yet: treat this as a plan and measure before you connect. The pins are set in `firmware/src/pins.h`.

## Power

```
battery + ── 10 A fuse ── switch ──┬── DRV8871 (left)   VM
(4S LiFePO4                        ├── DRV8871 (right)  VM
 with BMS)                         ├── (through the waist) ── 2 × 12 V → 6 V converter, 5 A ── servos, 1000 µF each
                                   └── 12 V → 5 V converter, 3 A ──┬── ESP32-S3  5V pin
                                                                   └── WS2812 LEDs
charge socket 20 V ── LiFePO4 charger (14.4-14.6 V, 1 A) ── battery (through the BMS)
```

- All grounds are connected together.
- One converter feeds the right arm and the waist servo, the other the left arm and the tilt servo.
- Through the hub of the waist: battery + and ground (1 mm²), 3.3 V, SDA, SCL and the tilt servo signal (thin, very flexible). Leave a loose loop of about 60 mm; it twists by 90° each way.
- Never connect the 20 V input, or a dock, straight to the battery.
- Do not feed the ESP32 board from USB and from the converter at the same time.
- Set the DRV8871 current limit to about 2 A (R_ILIM 33 kΩ; see the data sheet of your module).

## ESP32-S3-DevKitC-1 pins

| GPIO | Goes to | Notes |
|---|---|---|
| 1 | Battery voltage | Divider: 47 kΩ from battery +, 10 kΩ to ground, 100 nF across the 10 kΩ |
| 2 | Charger connected | Divider from the 20 V input: 100 kΩ, 18 kΩ to ground |
| 4, 5 | Left DRV8871 IN1, IN2 | |
| 6, 7 | Right DRV8871 IN1, IN2 | |
| 8 | Tilt servo signal | |
| 10, 11 | SDA, SCL | Three VL53L0X, the IMU and the PCA9685 (0x40), all on 3.3 V |
| 12, 13, 14 | XSHUT front, left floor, right floor | |
| 15, 16 | Left encoder A, B | Encoder supply 3.3 V |
| 17, 18 | Right encoder A, B | Encoder supply 3.3 V |
| 21 | WS2812 data | 330 Ω in series; a 74AHCT125 as 3.3 → 5 V shifter if the colours flicker |

LED order: five in the right light bar, one behind the chest light, five in the left bar.
The IMU (MPU-6050 or register-compatible, address 0x68) lies flat, chip side up. Without it the robot still drives, but does not notice being tipped over.

## Servo driver (PCA9685), planned, not in the firmware yet

| Channel | Servo |
|---|---|
| 0 | Waist |
| 1, 2, 3 | Right shoulder, elbow, hand |
| 4, 5, 6 | Left shoulder, elbow, hand |

Feed the servos from the 6 V converters, not through the thin tracks of the board.
