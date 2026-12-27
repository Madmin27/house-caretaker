# Phone app

Kotlin and Jetpack Compose, Android 8 or later. English and Turkish.

- **Face:** tap it and speak. *Go forward 50 cm, turn left, look up, take a photo, how is the battery, start watching, stop.* In Turkish: *ileri git, sola dön, yukarı bak, fotoğraf çek, nöbete başla, dur.*
- **Keep watch:** [listens](../docs/hearing.md) for alarms and crying, and reports a lost robot, a low battery or a dead microphone.
- **Alerts** on this phone and, if you switch it on, on another phone through [ntfy](https://ntfy.sh).
- **Drive test:** a pad for trying the motors.

It understands fixed commands only; it does not hold conversations.

## Privacy

Works without internet. These are off until you switch them on, one by one: alerts through an ntfy server, photos with those alerts,
and online speech recognition. Photos stay in the app's own folder. Sound is analysed in memory and never stored.

## Building

```sh
gradle :app:testDebugUnitTest :app:assembleDebug      # Gradle 8.11, Java 17
./smoke-test.sh                                       # opens every screen on a connected emulator
```
