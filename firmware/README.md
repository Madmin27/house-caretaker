# Firmware (ESP32-S3)

| File | Contents |
|---|---|
| `lib/core/robot.h` | Every decision: speed control, safety, moves, battery. No hardware access, so it can be tested on a computer |
| `lib/core/protocol.h` | [Bluetooth messages](../docs/protocol.md) |
| `src/main.cpp` | Motors, encoders, sensors, lights and Bluetooth |
| `src/pins.h` | [Wiring](../docs/wiring.md) and calibration |
| `test/test_core.cpp` | Tests with a simulated robot |

```sh
g++ -std=c++17 -I lib/core test/test_core.cpp -o /tmp/test_core && /tmp/test_core
pip install platformio
pio run -t upload && pio device monitor
```

## Safety rules on the board

The phone cannot switch these off.

- No forward driving when a floor sensor sees a drop or no floor, when anything is closer than 15 cm, or when one of the three distance sensors stops answering.
- At most 0.25 m/s, slower from 40 cm before an obstacle.
- Reversing at most 0.10 m/s and 30 cm, because there is no sensor at the back.
- Stops when the phone is silent for 0.5 s or disconnects, when a wheel is stuck, an encoder disagrees with its motor, the robot is tipped, the charger is connected or the battery is below 11.6 V. Switches itself off below 10.8 V.
- A watchdog restarts the board when the control loop hangs.
