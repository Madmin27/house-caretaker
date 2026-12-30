# Hearing

Two pairs of ears, independent of each other. Nothing is recorded or sent.

- **The phone** runs Google's [YAMNet](https://github.com/tensorflow/models/tree/master/research/audioset/yamnet), a model for 521 kinds of sound.
- **The board** runs the same model on the ESP32-S3, with two microphones of its own (INMP441). It keeps listening when the phone is off, busy or out of power, blinks red after an alarm and tells the phone when it is back. Without a phone it cannot send a message to anybody.

Rules, the same on both:

- **Crying:** the model says so (score above 0.4) in at least 3 of the last 20 seconds.
- **Alarm:** the model hears a smoke or fire alarm (above 0.2) in at least 4 of the last 20 seconds, or there is a clean, steady tone between 2.6 and 4.5 kHz for 2.6 s within 10 s. The board also asks that the model finds the tone at least a little like an alarm or a beep.

**Experimental.** Measured with short real recordings from [ESC-50](https://github.com/karolpiczak/ESC-50), each repeated for 20 s. "Before" is the signal processing used until v0.42, "now" is the code of the board, run on a computer:

| Recordings | Crying, before | Crying, now | Alarm, before | Alarm, now |
|---|---|---|---|---|
| Crying baby (40) | 20 | **38** | 0 | 0 |
| Alarm clocks of all kinds, bells included (40) | 0 | 0 | 15 | **18** |
| Cats (40) | 9, wrong | 4, wrong | 0 | 0 |
| Car horns (40) | 8 of 16, wrong | 0 | 0 | 0 |
| Creaking doors (40) | 1 of 16, wrong | 3, wrong | 0 | 0 |
| Laughing (40) | 2, wrong | 0 | 0 | 0 |
| Sirens (40) | 2 of 16, wrong | 0 | 0 | 1, wrong |
| Vacuum cleaners and washing machines (80) | 0 | 0 | 2, wrong | 0 |
| Crickets (40) | - | 0 | - | 4, wrong |

The thresholds were chosen with the same recordings, so expect it to do a little worse at home. These numbers were measured before the lower limit of the tone went from 2.4 to 2.6 kHz.

**Real alarms.** 70 recordings of real devices, measured with v0.5:

| Recordings | Reported as alarm |
|---|---|
| Household smoke detectors (3) | **3** |
| Building and evacuation alarms (13) | 7; most of the missed ones sound between 0.5 and 1.8 kHz |
| Spoken warnings (2) | 0 |
| Microwaves, ovens, egg timers (10) | 3, wrong |
| Kitchen timers (4) | 1, wrong |
| Alarm clocks (5) | 1, wrong |
| Other household sounds (25) | 0 |

Because of these false alarms the limit is now 2.6 kHz; not measured again yet. Low-pitched smoke detectors (520 Hz, for people who hear badly) are probably missed.

**Direction.** Simulated claps in a room with echoes: 42 of 45 within 15 degrees. A sound from behind looks like one from the front.

Try your own alarm with its test button before you rely on anything, and never use this instead of a smoke detector or a baby monitor.

Not measured yet: the real microphone, the noise of the robot's own motors, and the time the model needs on the board. Somebody who ported the same model reports about [half a second](https://huggingface.co/chayuto/yamnet-mel-int8-tflm) for one second of sound.

YAMNet is licensed under Apache 2.0, see [`firmware/models/NOTICE.md`](../firmware/models/NOTICE.md). The recordings are licensed CC BY-NC and are not part of this repository.
