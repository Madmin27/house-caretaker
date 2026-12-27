# House Caretaker

A small home robot that uses an old Android phone (Samsung Galaxy S9) as its brain, face, camera and microphone.

![Concept render](docs/images/robot.png)

The goal is a robot that drives around the house, listens, takes a look, and tells you when something is wrong:
a crying baby, a smoke alarm, food left on the stove, a water leak. See the [roadmap](docs/roadmap.md).

> **Early stage.** The picture is a concept render. Nothing has been printed or assembled yet.
> This robot is not a safety device and does not replace certified smoke, gas or CO detectors.

## Status

| Folder | Contents | Status |
|---|---|---|
| [`hardware/v0.3`](hardware/v0.3) | Armoured body with arms | Look approved. Head ready for a test print; chassis and arms not designed yet |
| [`firmware`](firmware) | ESP32-S3 motor, servo and sensor controller | Not started |
| [`android`](android) | Phone app | Imported base code, builds in CI. Landscape layout and Turkish support still to do |
| [`docs`](docs) | [Roadmap](docs/roadmap.md), [bill of materials](docs/bill-of-materials.md), [power and charging](docs/power-and-charging.md) | Draft |
| [`hardware/archive/v0.2`](hardware/archive/v0.2) | Previous body | Superseded, do not print |

## The head

![Head, assembled and exploded](docs/images/head.png)

The only printable part so far. Files and settings: [`hardware/v0.3`](hardware/v0.3).

## Android app

Every change under `android/` builds a debug APK in GitHub Actions. Open the latest **Build APK** run
and download the `robot-apk` artifact (you need to be signed in to GitHub).

## Contributing

Issues and pull requests are welcome, in English please. Never commit API keys, passwords or personal data.

## Licence

The code in `android/` comes from [AYproject/XIAO-Robot-Lab](https://github.com/AYproject/XIAO-Robot-Lab)
under the Apache License 2.0; see [`android/UPSTREAM.md`](android/UPSTREAM.md).
No licence has been chosen yet for the rest of the repository.
