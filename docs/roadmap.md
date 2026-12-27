# Roadmap

Goal: a robot that moves around the house, listens, looks, and alerts your phone when something is wrong.

| Task | How it is detected | Where |
|---|---|---|
| Crying baby | Phone microphone, offline sound recognition | Robot |
| Smoke alarm sounding | Phone microphone, alarm sound recognition | Robot |
| Smoke, fire | Certified smoke detector; the robot drives over and looks | Ceiling + robot |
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
5. Charging dock and returning to it
6. Rotating camera on top (pan and tilt, two servos), to look around without moving
7. Useful arms: picking up small toys and putting them in a basket
8. Learning the house: "go and check the kitchen"

## Rotating camera

It must be light and high enough to see over the phone. Extra weight at the top reduces the tipping
margin, so stability has to be recalculated when it is added.

## Arm requirements for picking up toys

- Target: toys up to 50 g and 40 mm.
- The hand must reach the floor: the shoulder is ~106 mm up, so at least ~130 mm from shoulder to fingertip.
- A separate servo for the fingers, opening to at least 50 mm.
- A small basket on the body.
- Limited grip force and soft fingertips. The arms stay off when a baby is near.
