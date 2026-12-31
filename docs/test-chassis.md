# Test chassis

Try the driving, the sensors, the sleep and the phone on a bought acrylic chassis before anything is printed. Its yellow motors are not used:
two Waveshare ST3215-HS bus servos turn the wheels, and later move into the printed robot.

> The software runs against simulated servos and starts in an emulator. **Nobody has tried this on real parts yet.** Measure at every step.

## Parts

| Part | Notes |
|---|---|
| ESP32-S3-DevKitC-1 N16R8 | |
| 2 × ST3215-HS servo | 6 to 12 V |
| 2WD acrylic chassis, caster | 66 mm wheels |
| 2 × 18650 cells, 10 A or more, holder | |
| BMS 2S 4 A, charger 2S 8.4 V (USB-C) | The charger does not balance: measure both cells once a month |
| 5 A fuse with holder, switch | |
| MP1584 converter, fixed 5 V | |
| 3 × VL53L0X, MPU-6050, 2 × INMP441 | |
| Breadboard, jumper wires, 2 × 1 kΩ, 10 kΩ, 47 kΩ | 0.5 mm² wire for everything that feeds the servos |

Two servo brackets and two wheel adapters have to be printed. They are not drawn yet.

## Wiring

Both pictures are made by [`make_test_chassis.py`](make_test_chassis.py) from the pin list of the firmware.

<img src="images/test-chassis-power.svg" width="400" alt="Battery, BMS, charger, fuse, switch, servos and converter"> <img src="images/test-chassis-signals.svg" width="400" alt="Pins of the ESP32 and what they are connected to">

- Never plug in USB while the 5 V wire of the MP1584 is on the pin *5V*.
- The red rail carries 3.3 V for the sensors, nothing else. Servo current does not go through the breadboard.
- L/R of the left microphone to ground, of the right one to 3.3 V.
- The data wire of the servos goes to pin 17 and to pin 18, through 1 kΩ each. The order of the wires in the servo plug has to be checked on the real part.
- The board's own light is on pin 48, or 38 on version 1.1 of the board (`PIN_LEDS` in `pins.h`).

## Order

1. **Board alone, on USB.** Download `robot-firmware` from the newest **Build firmware** run, open [esptool-js](https://espressif.github.io/esptool-js/) in Chrome and write `chassis-first-time.bin` to address `0x0`. This erases the settings. Later updates: `chassis-update-0x10000.bin` to `0x10000`, which keeps them.
2. **Setup page.** Join the Wi-Fi *Caretaker-Setup*, password `caretaker`, and open `http://192.168.4.1`. The page is in English or Turkish.
3. **Sensors one by one**, still on USB. Take USB out while you change wires.
4. **Battery** with the cells taken out while you solder. Then measure: each cell 3.4 to 4.2 V, both within 0.1 V, P− to P+ 6.8 to 8.4 V. A BMS that shows 0 V wakes up when the charger is connected for a moment.
5. **MP1584**: 4.8 to 5.2 V before the ESP32 is connected. Middle of the 47 kΩ and 10 kΩ: 1.2 to 1.5 V.
6. **Servos one at a time.** Both come with the number 1. Plug in the left one alone and press *This is the LEFT one*, then the right one alone. Only then both.
7. **Wheels off the floor**: turn, correct the direction, measure. **On the floor**: measure the floor. Until then the robot does not drive forward.
8. *Finish*, note the pairing code, and connect the phone app.

Hold BOOT for two seconds to come back to the setup page; the settings stay.

## How it differs from the printed robot

- At most 0.12 m/s, because two cells leave little voltage in reserve. Warning at 7.0 V, no driving below 6.7 V, off below 6.4 V. Switch it off by hand then: the sleeping board and the servos still draw a little.
- No waist, arms, tilting head, charging feet, movement or dust sensors. The board refuses those commands.
- The app still calculates distances in the camera picture with the measures of the printed robot. Do not trust Claude's "drive to that spot" on the chassis yet.
- The servos run as plain motors (mode 2) and report their position, so speed control, stall detection and all [safety rules](../firmware/README.md#safety-rules-on-the-board) are the ones of the printed robot. If a servo stops answering, both are switched off after about 0.1 s.
- A servo keeps its last command when the board dies or the data wire breaks. The watchdog restarts a hanging board within about a second and the first thing it does is to stop the servos; against a broken wire only the switch helps.
