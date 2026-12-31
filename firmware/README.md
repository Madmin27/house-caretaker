# Firmware (ESP32-S3)

| File | Contents |
|---|---|
| `lib/core/robot.h` | Every decision: speed control, safety, moves, battery. No hardware access, so it can be tested on a computer |
| `lib/core/upper.h` | Waist and arms: allowed moves, interlocks, speeds |
| `lib/core/protocol.h` | [Bluetooth messages](../docs/protocol.md) |
| `lib/core/ears.h` | Hearing: from samples to the input of the sound model, and from its answers to events |
| `src/listen.cpp` | Microphone and Google's sound model, see [hearing](../docs/hearing.md) |
| `models/` | The model, 4 MB, Apache 2.0 |
| `lib/core/busservo.h`, `probe.h`, `bench.h` | [Test chassis](../docs/test-chassis.md): bus servos as wheels, measuring them, the setup page's logic |
| `src/setup.cpp`, `page.h` | Test chassis: servo wire and setup page |
| `src/main.cpp` | Motors, encoders, sensors, lights and Bluetooth |
| `src/pins.h` | [Wiring](../docs/wiring.md) and calibration |
| `test/` | Tests with a simulated robot and synthetic sounds |

```sh
g++ -std=c++17 -I lib/core test/test_core.cpp -o /tmp/test_core && /tmp/test_core
g++ -std=c++17 -O2 -I lib/core test/test_ears.cpp -o /tmp/test_ears && /tmp/test_ears
g++ -std=c++17 -I lib/core test/test_servos.cpp -o /tmp/test_servos && /tmp/test_servos
pip install platformio                                  # the first build fetches TensorFlow Lite Micro
pio run -t upload && pio device monitor
```

## Safety rules on the board

The phone cannot switch these off.

- No forward driving when a stair sensor sees a drop, no floor or something covering it, when anything is closer than 15 cm, or when one of the three distance sensors stops answering.
- At most 0.25 m/s, slower from 40 cm before an obstacle.
- Reversing at most 0.10 m/s and 30 cm, because there is no sensor at the back.
- Driving stops after 0.5 s without a new command; every movement stops after 1 s without any message, or when the phone disconnects. It also stops when a wheel is stuck, an encoder disagrees with its motor, the robot is tipped, the charger is connected or the battery is below 11.6 V. Switches itself off below 10.8 V.
- Waist and arms move only while the wheels stand still, along moves checked for collisions. The full list is in the [protocol](../docs/protocol.md#rules-for-the-waist-and-the-arms).
- The charging feet are folded before the wheels turn. The sound model runs on the other core with the lowest priority and has no access to the motors.
- A watchdog restarts the board when the control loop hangs.
