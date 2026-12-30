# Roadmap

Goal: a robot that moves around the house, listens, looks, and alerts your phone when something is wrong.

| Task | How it is detected | Where |
|---|---|---|
| Crying baby | Offline sound recognition on the phone and, separately, on the board | Robot |
| Smoke alarm sounding | The same | Robot |
| Smoke, fire | Certified smoke detector on the ceiling. The robot hears it, measures dust near the floor, goes and looks, and sends a picture | Ceiling + robot |
| Food left on the stove | Fixed temperature sensor facing the stove, plus a timer; the robot confirms | Kitchen + robot |
| Water leak | Water sensors on the floor (under the washing machine and sinks) | Fixed spots + robot |

## Rules

1. The robot is not a life-safety device. It does not replace certified smoke, gas and carbon monoxide detectors, an adult near the baby, or a baby monitor.
2. Fixed sensors raise the alarm on their own, even when the robot is off.
3. Alarm decisions never depend on the internet. It is used only for remote notifications.
4. Camera and audio recordings stay in the house by default. Anything sent to a cloud service is opt-in, one by one.
5. Silence does not mean all is well: a robot or sensor that stops reporting is reported too.

## Order of work

Steps 1 to 3 are written but not yet tried on a real robot.

1. A robot that drives and talks: body, firmware, app (English and Turkish)
2. Stopping at obstacles and stairs
3. Recognising a crying baby and alarm sounds, with phone notifications
4. Fixed sensors: water, stove temperature
5. Charging dock and returning to it (folding feet and backing in designed, tried in simulation; switching the dock on and finding it are open)
6. Turning at the waist to look around without driving (parts designed, firmware written, tried in simulation)
7. Useful arms: picking up small toys and putting them in a box (parts designed, firmware written, tried in simulation)
8. Sleeping, looking and thinking: the board watches, the phone wakes up, Claude decides (written, tried in simulation and on an emulator; see [senses](senses.md))
9. Learning the house: "go and check the kitchen"

## Waist and arms

The parts are designed and the firmware moves them in the [simulation](../simulation), see [`hardware/v0.4`](../hardware/v0.4#arms). Still to do:

- Finding a toy with the camera works in the [simulation](images/mind.mp4), not tried on a robot.
- A current sensor on the 6 V supplies, to notice a blocked arm.
- Keeping the arms off for a while after a baby has been heard. The app already stops every movement.
