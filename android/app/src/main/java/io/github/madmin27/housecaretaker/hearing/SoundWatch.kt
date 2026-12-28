package io.github.madmin27.housecaretaker.hearing

import kotlin.math.abs
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.min

enum class Sound { ALARM, CRYING, MICROPHONE_SILENT }

/** Scores from 0 to 1 for kinds of sound, numbered as in Google's YAMNet. */
fun interface SoundModel {
    fun scores(samples: FloatArray): FloatArray

    companion object {
        const val SAMPLES = 15600                  // 0.975 s
        const val CRYING = 19
        const val BABY_CRY = 20
        const val SMOKE_ALARM = 393
        const val FIRE_ALARM = 394
    }
}

/**
 * Listens for alarms and a crying baby. No recordings are kept and nothing leaves the phone.
 * Experimental. It misses sounds and gives false alarms, see docs/hearing.md for measured numbers.
 * The board follows the same rules in firmware/lib/core/ears.h.
 */
class SoundWatch(private val model: SoundModel, private val onSound: (Sound) -> Unit) {
    companion object {
        const val RATE = 16000
        const val FRAME = 1024
        const val HOP = 512
        const val HOP_S = HOP.toFloat() / RATE
        private const val HZ = RATE.toFloat() / FRAME
        private const val ALARM_WINDOW = 312       // frames, 10 s
        private const val MODEL_WINDOW = 20        // about 20 s
        private fun bin(hz: Float) = (hz / HZ + .5f).toInt()
    }

    private val spectrum = Spectrum(FRAME)
    private val buffer = FloatArray(FRAME)
    private var filled = 0
    private var frame = 0L

    /** 0..1, for the face. */
    @Volatile var level = 0f
        private set

    fun feed(samples: ShortArray, count: Int = samples.size) {
        for (i in 0 until count) {
            second[secondFilled++] = samples[i] / 32768f
            if (secondFilled == second.size) { askModel(); secondFilled = 0 }
            buffer[filled++] = samples[i] / 32768f
            if (filled == FRAME) {
                analyse()
                System.arraycopy(buffer, HOP, buffer, 0, FRAME - HOP)
                filled = FRAME - HOP
            }
        }
    }

    // ---- shared per-frame values
    private var silentFrames = 0

    private fun analyse() {
        frame++
        var peak = 0f
        var sum = 0f
        for (v in buffer) { peak = max(peak, abs(v)); sum += v * v }
        silentFrames = if (peak == 0f) silentFrames + 1 else 0
        if (silentFrames == (60 / HOP_S).toInt()) onSound(Sound.MICROPHONE_SILENT)
        val db = 10 * log10(sum / FRAME + 1e-10f)
        level = ((db + 60) / 50).coerceIn(0f, 1f)
        val p = spectrum.compute(buffer)
        alarm(p, db)
    }

    // ---- alarm: a loud, clean, steady tone between 2.4 and 4.5 kHz, beeping or continuous
    private val beep = FloatArray(ALARM_WINDOW)     // frequency of the tone in each frame, 0 = none
    private var alarmQuietUntil = 0L

    private fun alarm(p: FloatArray, db: Float) {
        var best = bin(2400f)
        for (i in best..bin(4500f)) if (p[i] > p[best]) best = i
        var total = 1e-9f
        for (i in bin(300f)..bin(7500f)) total += p[i]
        var tone = 0f
        for (i in best - 2..best + 2) tone += p[i]
        val clean = tone / total > .55f && db > -48f
        beep[(frame % ALARM_WINDOW).toInt()] = if (clean) best * HZ else 0f
        if (!clean || frame < alarmQuietUntil) return
        val f = best * HZ
        var same = 0
        var first = 0
        for (k in 0 until min(frame, ALARM_WINDOW.toLong()).toInt()) {
            if (abs(beep[((frame - k) % ALARM_WINDOW).toInt()] - f) <= 1.5f * HZ) { same++; first = k }
        }
        if (same * HOP_S >= 2.6f && first * HOP_S >= 6f) {
            alarmQuietUntil = frame + (30 / HOP_S).toLong()
            onSound(Sound.ALARM)
        }
    }

    // ---- what the model says about each second of sound
    private val second = FloatArray(SoundModel.SAMPLES)
    private var secondFilled = 0
    private var cries = 0                           // one bit per second
    private var smoke = 0
    private var cryPause = 0
    private var smokePause = 0

    private fun askModel() {
        val loud = second.any { abs(it) > .002f }   // otherwise there is nothing to recognise: save the battery
        val s = if (loud) model.scores(second) else null
        fun score(a: Int, b: Int) = if (s == null) 0f else max(s[a], s[b])
        val all = (1 shl MODEL_WINDOW) - 1
        cries = (cries shl 1 or if (score(SoundModel.CRYING, SoundModel.BABY_CRY) > .4f) 1 else 0) and all
        smoke = (smoke shl 1 or if (score(SoundModel.SMOKE_ALARM, SoundModel.FIRE_ALARM) > .2f) 1 else 0) and all
        if (cryPause > 0) cryPause-- else if (cries.countOneBits() >= 3) { cryPause = 30; onSound(Sound.CRYING) }
        if (smokePause > 0) smokePause-- else if (smoke.countOneBits() >= 4) { smokePause = 30; onSound(Sound.ALARM) }
    }
}
