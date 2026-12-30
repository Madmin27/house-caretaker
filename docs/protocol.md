# Bluetooth messages

The board is a Bluetooth LE peripheral named `House Caretaker`. One phone at a time. Numbers are little-endian.
The same definitions are in `firmware/lib/core/protocol.h` and `android/.../link/Protocol.kt`.

| | UUID | Access |
|---|---|---|
| Service | `7a1e0001-5c3b-4e0a-9d42-6f1c8b2d9e10` | |
| Command | `7a1e0002-…` | write, only after pairing |
| State | `7a1e0003-…` | read and notify (10 per second; once a minute and on changes during a rest), only after pairing |
| Heard | `7a1e0004-…` | read, and notify when the board notices something; only after pairing |

**Pairing:** each board makes its own six-digit code at the first start and prints it on the USB serial port (115200 baud).
Holding the BOOT button for five seconds forgets all phones and makes a new code.

## Commands (phone to board)

Every command is `op, seq, data…`. The board reports the last `seq` it has accepted. Malformed commands are ignored.

| Op | Name | Data | Notes |
|---|---|---|---|
| 1 | Drive | `i16` mm/s, `i16` mrad/s (left is positive) | Repeat at least every 0.5 s, or the robot stops |
| 2 | Stop | | |
| 3 | Head | `i8` degrees, up is positive | Limited to -10…+30 |
| 4 | Light | `u8` mode (0 automatic, 1 solid, 2 breathe, 3 alarm), `u8` r, g, b | |
| 5 | Move | `i16` mm, `i16` tenths of a degree | Exactly one of them not zero; at most 1000 mm, -300 mm or 180° |
| 6 | Clear fault | | |
| 7 | Arm | `u8` side (0 left, 1 right), `u8` pose (0 rest, 1 lift, 2 reach, 3 drop, 4 raise) | Finds its way through the checked moves |
| 8 | Hand | `u8` side, `u8` percent open | Not in the rest pose |
| 9 | Waist | `i8` degrees, positive to the left | -88…+88, refused while an arm is down |
| 10 | Upper body | `u8` 0 off, 1 on, 2 park | On: only after a person has put the arms into the rest position |
| 12 | Dock | `u8` 1 back onto the dock, 0 leave it | Backs up at 5 cm/s, at most 36 cm, until the feet feel a voltage. The feet swing down first and fold away before the robot leaves. The app first places the robot with its back to the dock |
| 13 | Rest | | The phone goes to sleep. Motors, distance sensors and parked arms go off, messages become rare. Every other command ends the rest |
| 11 | Keep alive | | Send at least every 0.5 s when nothing else is sent; after 1 s of silence every movement stops |

Left and right are the robot's own.

### Rules for the waist and the arms

- They move only while the wheels stand still. The robot drives only with the arms at rest and the waist straight, or slowly (0.10 m/s) with the arms lifted.
- An arm goes down only when the waist is turned 5 to 88 degrees towards its own side, one arm at a time.
- Stop, a lost link, leaning more than 8 degrees or both stair sensors without a floor: everything stops and holds. After 60 s the servos are let go.
- Tipped over or a fault: servos off at once. Battery low: only back towards rest. Battery empty or charging: hold for 2 s, then off.
- Without the IMU the upper body stays off.

## State (board to phone), 20 bytes

| Byte | Type | Meaning |
|---|---|---|
| 0 | u8 | Protocol version, 4 |
| 1 | u8 | Last accepted `seq` |
| 2 | u16 | Flags, below |
| 4 | u16 | Battery, mV (0 = not measured) |
| 6 | u8 | Battery, % (rough) |
| 7 | i8 | Head, degrees |
| 8 | u16 | Distance ahead, mm (8190 or more = clear, 65535 = no reading) |
| 10, 12 | u16 | Left and right floor sensor, mm |
| 14 | i16 | Speed, mm/s |
| 16 | i16 | Turning, mrad/s |
| 18 | u8 | Move: 0 idle, 1 running, 2 done, 3 aborted |
| 19 | u8 | Fault: 0 none, 1 wheel stuck, 2 encoder wrong, 3 tipped over |

Flags, from bit 0: obstacle stop, obstacle slow, drop ahead, sensor fault, battery low, battery empty, charging, driving,
reverse limit, drive command timed out, IMU present, battery not measured,
upper body ready, upper body moving, upper body parked, last upper body command refused.

## Heard (board to phone), 9 bytes

| Byte | Type | Meaning |
|---|---|---|
| 0 | u8 | 0 nothing yet, 1 alarm, 2 crying, 3 the microphone is dead, 4 a sudden sound, 5 movement, 6 a lot of dust in the air |
| 1 | u8 | Number of the event, 1 to 255; changes with every new event |
| 2 | u8 | 1 when the ears of the board are working |
| 3 | u16 | Seconds since then |
| 5 | i16 | Direction in degrees, positive to the robot's left; 0x7FFF = unknown. Sounds: -90 to 90, and from behind they look the same as from the front. Movement: 0, 90, -90 or 180 |
| 7 | u16 | Fine dust (PM2.5) in micrograms per cubic metre; 0xFFFF = no sensor |

The board listens without the phone. After an alarm it blinks red by itself until it gets a Light command.
