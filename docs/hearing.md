# Hearing

The app recognises two things by signal processing on the phone. Nothing is recorded or sent.

- **Alarm:** a clean, steady tone between 2.4 and 4.5 kHz, beeping or continuous, for at least 2.6 s within 10 s.
- **Crying:** bright sound with a pitch of about 310-570 Hz in at least three bursts within 15 s.

**Both are experimental.** Measured with short real recordings from [ESC-50](https://github.com/karolpiczak/ESC-50), each repeated for 20 s:

| Recordings | Alarm reported | Crying reported |
|---|---|---|
| Crying baby (40) | 0 | **20** |
| Alarm clocks of all kinds, bells included (40) | **15** | 0 |
| Cats (40) | 0 | 9, wrong |
| Car horns (16) | 0 | 8, wrong |
| Sirens (16) | 0 | 2, wrong |
| Laughing (40) | 0 | 2, wrong |
| Vacuum cleaners and washing machines (80) | 2, wrong | 0 |
| Creaking doors (16) | 0 | 1, wrong |
| Speech (19) | 0 | 0 |
| Dogs, birds, water, rain, footsteps, snoring, coughing and others (272) | 0 | 0 |

So half of the crying clips are missed, and a cat can sound like a baby. The set has no real smoke alarms; only synthetic beep patterns were tested.
Try your own alarm with its test button before you rely on anything, and never use this instead of a smoke detector or a baby monitor.

A trained model that runs offline would do better, for crying above all. That is a possible next step.

The recordings are licensed CC BY-NC and are not part of this repository.
