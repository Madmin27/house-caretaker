package io.github.madmin27.housecaretaker.hearing

import kotlin.math.abs
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.min

enum class Sound { ALARM, CRYING, MICROPHONE_SILENT }

/**
 * Listens for beeping alarms and a crying baby. Signal processing only: no recordings are kept and nothing leaves the phone.
 * Experimental. It misses sounds and gives false alarms, see docs/hearing.md for measured numbers.
 */
class SoundWatch(private val onSound: (Sound) -> Unit) {
    companion object {
        const val RATE = 16000
        const val FRAME = 1024
        const val HOP = 512
        const val HOP_S = HOP.toFloat() / RATE
        private const val HZ = RATE.toFloat() / FRAME
        private const val ALARM_WINDOW = 312       // frames, 10 s
        private const val CRY_WINDOW = 468         // frames, 15 s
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
        cry(p, db)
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

    // ---- crying: bright, voiced sound with a high pitch, in bursts of a third of a second to about five seconds
    private val voiced = BooleanArray(CRY_WINDOW)
    private var cryQuietUntil = 0L
    private val pitch = Spectrum(FRAME)
    private val symmetric = FloatArray(FRAME)

    /** Autocorrelation of the window itself, to undo its taper. */
    private val windowCorrelation = FloatArray(2 * 53 + 3).also { w ->
        val h = DoubleArray(FRAME) { 0.5 - 0.5 * kotlin.math.cos(2 * Math.PI * it / FRAME) }
        for (lag in w.indices) w[lag] = (0 until FRAME).sumOf { h[it] * h[(it + lag) % FRAME] }.toFloat()
        val zero = w[0]
        for (lag in w.indices) w[lag] /= zero
    }

    private fun cry(p: FloatArray, db: Float) {
        voiced[(frame % CRY_WINDOW).toInt()] = db > -45f && isCryLike(p)
        if (frame % 16 != 0L || frame < cryQuietUntil) return
        var bursts = 0
        var time = 0
        var run = 0
        var gap = 99
        for (k in 0 until min(frame, CRY_WINDOW.toLong()).toInt()) {
            if (voiced[((frame - k) % CRY_WINDOW).toInt()]) { run++; gap = 0 } else gap++
            if (gap == 4 || k == CRY_WINDOW - 1) {          // short holes do not end a burst
                if (run >= 8 && run * HOP_S <= 4.8f) { bursts++; time += run }
                run = 0
            }
        }
        if (bursts >= 3 && time * HOP_S >= 1.8f) {
            cryQuietUntil = frame + (30 / HOP_S).toLong()
            onSound(Sound.CRYING)
        }
    }

    private fun isCryLike(p: FloatArray): Boolean {
        var total = 1e-9f
        var bright = 0f
        var moment = 0f
        for (i in bin(100f)..bin(7500f)) {
            total += p[i]; moment += p[i] * i * HZ
            if (i * HZ in 1000f..4500f) bright += p[i]
        }
        if (bright / total < .15f || moment / total > 3000f) return false

        // autocorrelation of the 250-4000 Hz band = Fourier transform of its power spectrum
        symmetric.fill(0f)
        for (i in bin(250f)..bin(4000f)) { symmetric[i] = p[i]; symmetric[FRAME - i] = p[i] }
        val r = pitch.transform(symmetric)
        val zero = r[0] + 1e-9f
        fun corr(lag: Int) = r[lag] / zero / windowCorrelation[lag]
        var lag = 23                                        // 700 Hz
        for (k in 23..53) if (corr(k) > corr(lag)) lag = k
        val strength = corr(lag)
        val octaveBelow = max(corr(2 * lag - 1), max(corr(2 * lag), corr(2 * lag + 1)))
        if (strength < .8f || strength < octaveBelow - .05f || lag !in 28..51) return false      // 314-571 Hz
        val c = bin(RATE.toFloat() / lag)                   // the pitch itself must be there: a pure beep only looks periodic at this lag
        return (p[c - 1] + p[c] + p[c + 1]) / total > .002f
    }
}
