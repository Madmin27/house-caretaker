# Senses, sleep and thinking

The phone is the expensive part: awake with its camera it needs about 4 W, and every question to Claude costs money.
The board needs a fraction of that and never tires. So the board keeps watch, and the phone sleeps until there is a reason.

## Three steps, from free to expensive

| Step | Who | What happens | Cost |
|---|---|---|---|
| 1. Notice | Board, always on | Sound and its direction, movement, dust, somebody in front, battery, being tipped over | ~1.2 W, no money |
| 2. Look | Phone, 6 to 30 s | Wakes up, turns towards the event, recognises people and things by itself | ~6 W while awake, no money |
| 3. Think | Claude | First one picture and one line ("calm" or "look"). Only if that is not enough: the full loop of looking, moving and looking again | about 0.01 cents, then 0.1 to 5 cents |

What goes how far:

| Event | Somebody at home | "Nobody home" is on |
|---|---|---|
| Movement or sound, and the phone sees a person | Sleeps on. If the person is close after a sound, it listens for words | Message with a picture to the owner at once, then Claude |
| A loud sound, nobody there | One-picture question | One-picture question; in the dark a message |
| Movement, nobody there | Sleeps on (cat, curtain) | One-picture question |
| Alarm, crying, a lot of dust | Message at once, then Claude | The same |
| Somebody speaks to it | Short commands on the phone, everything else Claude | The same |

- An alarm never waits for the camera, for Claude or for the internet to think: the message goes out first.
- Routine may use 60 % of the money of the day. The rest is kept for alarms and for people who speak to it.
- During a conversation everything sent before is read from the cache at a tenth of the price. Ten steps of tidying up cost about 5 cents instead of 10.
- **The phone sleeps only while the board is connected and its ears work.** If the connection breaks, the phone stays awake and listens by itself.

## A day in numbers

From [`simulation/day.py`](../simulation/day.py): 40 wake-ups, 6 one-picture questions, 2 tidy-ups of 10 steps, 4 short conversations, one hour with people around, 9 minutes of driving. **Estimated, not measured.**

| | Battery | On one charge | Claude |
|---|---|---|---|
| Always awake, a thought every minute | 149 Wh a day | 5 h about 5 dollars a day |
| Always awake, thinks when needed | 149 Wh a day | 5 h | about 10 cents a day |
| **Sleeps, looks first, then thinks** | **37 Wh a day** | **22 h** | **about 10 cents a day** |

The largest consumer during the rest is likely to be the servos: they draw current even without a signal. A switch in front of the two 6 V converters would save up to about 0.5 W. Measure first.

## Sensors of the body

| Sensor | Used for | While the phone sleeps |
|---|---|---|
| 2 microphones (INMP441), left and right | Smoke alarm, crying, sudden sounds; the direction from the difference in time | On |
| 3 heat movement sensors (AM312): left, right, behind | People and animals. Only while the robot stands still | On, almost no power |
| Laser distance, front (VL53L0X) | Obstacles while driving; somebody steps in front of the robot during the rest | Two short looks per second |
| 2 laser distance sensors, down | Stairs | Off |
| Fine dust (PMSA003I) | Smoke and fumes near the floor. **Not a smoke detector** | 45 s every five minutes; always after an alarm |
| Gyroscope and tilt (MPU-6050) | Straight driving, angle of a turn, tipping over | On |
| Wheel encoders | Distance, stuck wheel | Off, nothing moves |
| Battery and charging voltage | Going home in time | On |

A sound from the front and one from behind arrive in the same way at two ears: 30 degrees can also be 150. The robot looks to the front first.

## Sensors of the phone

| Sensor | Used for |
|---|---|
| Front camera | Movement, 80 kinds of things and people (EfficientDet-Lite0, on the phone), pictures for Claude. Open only while the phone is awake |
| Microphone | Speech. Also alarm and crying whenever the board cannot listen |
| Gyroscope and accelerometer | Heading together with the wheels; the exact angle of the camera, so that a point in the picture becomes a place on the floor; bumps |
| Light | Day or night. When it is dark and it matters, the screen turns white and lights the room |
| Proximity | **Works asleep:** a hand in front of the face wakes the robot and it listens |
| Significant motion | **Works asleep:** somebody carries the robot away |
| Temperature of the phone | Recognition runs less often when it gets hot |
| Screen, loudspeaker, Wi-Fi | Face, voice, messages |

Not used, on purpose: the compass (motors and speaker disturb it), GPS (no reception indoors), the back camera and the flash (covered by the holder), faces (it never tries to find out who somebody is).

## What would help most next

1. A small heat camera (AMG8833, 8 x 8 points) beside the phone: a stove that was left on, somebody on the floor in the dark. The normal camera sees neither. **Its place is kept free:** address 0x69 on the bus of the upper body, a plug at the servo board, and a small bracket under one of the knurled nuts of the phone holder, so that it tilts with the head. The bracket is drawn when the module has been bought and measured.
2. Water sensors under the washing machine and the sinks, by radio. The robot cannot smell water; it only sees it when it looks there.
3. A wake word on the board. Today it is a clap, a hand in front of the face or a tap.

## How it thinks

Claude gets the picture, a short report of all senses and the tools in [`tools.json`](../android/app/src/main/assets/mind/tools.json): look, go, go to a point, pick up, put down, take a sharp picture, say, ask, tell the owner, remember, rest. After every movement it sees the result and decides again. Its instructions are in [`prompt.txt`](../android/app/src/main/assets/mind/prompt.txt).

- Three models, from cheap to strong. **Haiku** answers one-picture questions and talks. **Sonnet** takes over when an exact point in the picture is needed (driving to a thing, picking up), when there is danger, or when nobody is at home. **Opus** only when asked for help with a hard problem.
- An API key is needed. An app may not log in with a Claude subscription, but [Max, Ultra and Team plans include monthly API credits](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers) that work with a key of the linked Console organization.
- The board keeps the last word: stairs, obstacles, a stuck wheel and the arms are checked there, whatever Claude wants.
- [Film of a simulated run](images/mind.mp4): woken by a falling ball, it puts the ball into a box at the second try, finds a puddle and tells the owner. The falling ball and the direction of its sound are staged. Claude Opus 5.6 chose every step and saw only the robot's camera. The steps were passed on by hand; the app's own connection to Claude has not been tried yet.

## Privacy

- The mind is **off** until the owner switches it on and enters his own API key. The key is stored encrypted on the phone.
- When it is on, pictures of the home and what is said to the robot go to Anthropic in the USA, but only in step 3. Steps 1 and 2 stay in the house. Tell everybody who lives there and guests.
- Do not run it where strangers' names, addresses or documents are in view.
- A green dot on the face shows that the camera is open.

## Setting up the phone

- Screen lock: none. Always-on display: off. Screen timeout: the shortest.
- Allow the app to run without battery limits when it asks.
- Switch on *Keep watch*; the sleep belongs to it.
