# House Caretaker

A small home robot that uses an old Android phone as its brain, face, camera and microphone.

![The robot, front and back](docs/images/robot.png)

The phone and the arms turn at the waist, and the holder fits almost any phone.
It drives around, over door sills and carpets, talks, stops at obstacles and stairs, listens for alarms and a crying baby, and sends a message
to your own phone. The board keeps watch while the phone sleeps; when something happens the phone wakes up and looks, and Claude decides what to do
when the phone cannot explain it. See [senses, sleep and thinking](docs/senses.md). Where it is going: see the [roadmap](docs/roadmap.md).

[<img src="docs/images/mind.jpg" width="540" alt="The robot picks up a ball; below, what its camera sees and what Claude thinks">](docs/images/mind.mp4)

[Watch the film of v0.6](docs/images/mind.mp4) (70 s, physics simulation): the phone sleeps, a ball falls off the table, the board hears it and wakes the phone. From there Claude chooses every step and sees only the robot's camera.

[![Older physics simulation](docs/images/simulation.webp)](docs/images/simulation.mp4)

[Older film](docs/images/simulation.mp4) (53 s): it picks up two toys, stops at the stairs and in front of the sofa. The movements come from the real firmware logic, the route is scripted.
[Second video](docs/images/floor.mp4) (39 s): a 15 mm door sill, a 12 mm carpet and the charging dock.

> **Nothing has been printed, wired or driven yet.** The body is checked in CAD, the firmware in a simulation, the app on an emulator.
> This robot is not a safety device. It does not replace certified smoke, gas or CO detectors, or a baby monitor.

## What is in the repository

| Folder | Contents | Status |
|---|---|---|
| [`hardware/v0.4`](hardware/v0.4) | Body with a turning waist, universal phone holder, wheels and motorised arms: 37 STL files and the scripts that make them | Parts fit in CAD; no test print yet |
| [`simulation`](simulation) | Physics simulation driven by the real firmware logic, with household scenarios | All scenarios pass |
| [`firmware`](firmware) | ESP32-S3 controller: motors, sensors, waist and arms, safety, Bluetooth | Builds, simulation tests pass; not run on a board yet |
| [`android`](android) | Phone app: face, voice commands (English and Turkish), watch, alerts, camera, sleep, and the mind (Claude) | Builds, runs on an emulator; not tried with a robot yet |
| [`docs`](docs) | [Senses, sleep and thinking](docs/senses.md), [parts to buy](docs/bill-of-materials.md), [wiring](docs/wiring.md), [assembly and first start](docs/assembly.md), [test chassis](docs/test-chassis.md), [power](docs/power-and-charging.md), [Bluetooth messages](docs/protocol.md), [hearing](docs/hearing.md), [roadmap](docs/roadmap.md) | |
| [`hardware/archive`](hardware/archive) | Previous bodies | Superseded, do not print |

Not there yet: finding the charging dock and switching it on, and the fixed water and stove sensors.

## Building one

0. Optional, and what we do first: try everything on a bought [test chassis](docs/test-chassis.md).
1. Buy the [parts](docs/bill-of-materials.md) and print one [phone holder](hardware/v0.4#phone-holder) first, to check your printer and your phone.
2. Print the rest, then follow [assembly and first start](docs/assembly.md) and [wiring](docs/wiring.md).
3. Download `robot-firmware` and `robot-apk` from the latest **Build firmware** and **Build APK** runs in GitHub Actions
   (you need to be signed in), or build them yourself.

## Contributing

Issues and pull requests are welcome, in English please. Never commit API keys, passwords or personal data.

## Credits and licence

Inspired by [AYproject/XIAO-Robot-Lab](https://github.com/AYproject/XIAO-Robot-Lab). The code here is our own.
No licence has been chosen yet. The sound model YAMNet and the picture model EfficientDet-Lite0 are Google's, Apache 2.0.
