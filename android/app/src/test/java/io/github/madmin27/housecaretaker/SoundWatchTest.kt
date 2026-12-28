package io.github.madmin27.housecaretaker

import io.github.madmin27.housecaretaker.hearing.*
import java.util.Random
import kotlin.math.PI
import kotlin.math.sin
import org.junit.Assert.*
import org.junit.Test

/** Synthetic signals only. The real model and results with recordings are in docs/hearing.md. */
class SoundWatchTest {
    private val rate = SoundWatch.RATE
    private val random = Random(1)

    private fun heard(seconds: Int, noise: Double = .003, model: SoundModel = SoundModel { FloatArray(521) }, f: (Double) -> Double): Set<Sound> {
        val out = mutableSetOf<Sound>()
        val w = SoundWatch(model) { out += it }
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
    /** A model that hears [kind] in the given seconds. */
    private fun hears(kind: Int, score: Float, vararg seconds: Int): SoundModel { var n = 0; return SoundModel { FloatArray(521).also { if (n++ in seconds) it[kind] = score } } }
    private val hum = { t: Double -> .2 * harmonic(100.0, t, 20) }

    @Test fun cryingThreeTimes() = assertEquals(setOf(Sound.CRYING), heard(20, model = hears(SoundModel.BABY_CRY, .8f, 2, 5, 9), f = hum))
    @Test fun oneSqueakIsNotCrying() = assertTrue(heard(20, model = hears(SoundModel.BABY_CRY, .9f, 4, 5), f = hum).isEmpty())
    @Test fun unsureIsNotCrying() = assertTrue(heard(20, model = hears(SoundModel.CRYING, .35f, 1, 2, 3, 4, 5, 6), f = hum).isEmpty())
    @Test fun smokeAlarmByTheModel() = assertEquals(setOf(Sound.ALARM), heard(20, model = hears(SoundModel.SMOKE_ALARM, .5f, 2, 4, 6, 8), f = hum))
    @Test fun oldCriesAreForgotten() = assertTrue(heard(60, model = hears(SoundModel.BABY_CRY, .8f, 1, 25, 50), f = hum).isEmpty())
    @Test fun deadMicrophoneIsReported() = assertEquals(setOf(Sound.MICROPHONE_SILENT), heard(70, 0.0) { 0.0 })
}
