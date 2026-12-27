package io.github.madmin27.housecaretaker

import io.github.madmin27.housecaretaker.hearing.*
import java.util.Random
import kotlin.math.PI
import kotlin.math.sin
import org.junit.Assert.*
import org.junit.Test

/** Synthetic signals only. Results with real recordings are in docs/hearing.md. */
class SoundWatchTest {
    private val rate = SoundWatch.RATE
    private val random = Random(1)

    private fun heard(seconds: Int, noise: Double = .003, f: (Double) -> Double): Set<Sound> {
        val out = mutableSetOf<Sound>()
        val w = SoundWatch { out += it }
        val x = ShortArray(seconds * rate) { ((f(it.toDouble() / rate) + noise * random.nextGaussian()).coerceIn(-1.0, 1.0) * 32767).toInt().toShort() }
        for (i in x.indices step 1600) w.feed(x.copyOfRange(i, minOf(i + 1600, x.size)))
        return out
    }

    private fun tone(f: Double, t: Double) = sin(2 * PI * f * t)
    private fun harmonic(f: Double, t: Double, n: Int) = (1..n).sumOf { tone(f * it, t) / (1 + .3 * it) } / 3

    @Test fun smokeAlarmThreeBeeps() = assertEquals(setOf(Sound.ALARM), heard(20) { t -> val c = t % 4; if (c < 3 && c % 1 < .5) .2 * tone(3150.0, t) else 0.0 })
    @Test fun fastBeepingAlarm() = assertEquals(setOf(Sound.ALARM), heard(20, .02) { t -> if (t % .2 < .1) .2 * tone(3000.0, t) else 0.0 })
    @Test fun microwaveIsNotAnAlarm() = assertTrue(heard(20) { t -> if (t in 3.0..8.0 && t % 1 < .5) .2 * tone(2000.0, t) else 0.0 }.isEmpty())
    @Test fun shortBeepsAreNotAnAlarm() = assertTrue(heard(20) { t -> if (t in 3.0..6.0 && t % 1 < .3) .2 * tone(3000.0, t) else 0.0 }.isEmpty())
    @Test fun noiseIsNothing() = assertTrue(heard(30, .1) { 0.0 }.isEmpty())
    @Test fun humIsNothing() = assertTrue(heard(30) { t -> .2 * harmonic(100.0, t, 20) }.isEmpty())
    @Test fun cryLikeBursts() = assertEquals(setOf(Sound.CRYING), heard(20) { t -> val c = t % 1.5; if (c < 1.0) .3 * harmonic(450.0, t, 7) else 0.0 })
    @Test fun lowVoiceIsNotCrying() = assertTrue(heard(20) { t -> val c = t % 1.5; if (c < 1.0) .3 * harmonic(140.0, t, 20) else 0.0 }.isEmpty())
    @Test fun deadMicrophoneIsReported() = assertEquals(setOf(Sound.MICROPHONE_SILENT), heard(70, 0.0) { 0.0 })
}
