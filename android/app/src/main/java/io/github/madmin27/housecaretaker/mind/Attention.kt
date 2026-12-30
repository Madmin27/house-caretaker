package io.github.madmin27.housecaretaker.mind

import kotlin.math.abs

enum class Wake(val pause: Long, val urgent: Boolean = false) {
    SPEECH(0, true), ALARM(120, true), CRYING(120, true), SMOKE(300, true), FAULT(120), PERSON(600), MOTION(60), SOUND(30), CARRIED(120), TIMER(0)
}

/** Decides when something is worth a thought. Looking is free, but it wakes the phone; thinking costs money, see [Triage]. Times in seconds. */
class Attention {
    private val last = mutableMapOf<Wake, Long>()
    private var any = Long.MIN_VALUE / 2

    @Synchronized fun worth(w: Wake, now: Long): Boolean {
        if (!w.urgent && now - any < 15) return false
        if (now - (last[w] ?: (Long.MIN_VALUE / 2)) < w.pause) return false
        last[w] = now; any = now
        return true
    }

    /** Call when a thought ends: what the robot saw in the meantime is not news. */
    @Synchronized fun rested(now: Long) { any = now }
}

enum class Zone { LEFT, MIDDLE, RIGHT }

/** Finds movement in small grey pictures while the robot itself stands still. A lamp switched on or a cloud does not count. */
class Motion(private val w: Int = 32, private val h: Int = 24) {
    private var background: FloatArray? = null
    private var seen = 0
    private var zone: Zone? = null

    fun reset() { background = null; seen = 0 }

    /** [grey]: w*h values 0..255. Returns where something moves, once it does so in three pictures in a row. */
    fun feed(grey: FloatArray): Zone? {
        val b = background
        if (b == null) { background = grey.copyOf(); return null }
        var shift = 0f
        for (i in grey.indices) shift += grey[i] - b[i]
        shift /= grey.size                                               // everything got brighter or darker together
        val columns = IntArray(3); var n = 0
        for (i in grey.indices) {
            if (abs(grey[i] - b[i] - shift) > 18) { n++; columns[(i % w) * 3 / w]++ }
            b[i] += (grey[i] - b[i]) * .15f
        }
        if (n < w * h / 60 || n > w * h * 6 / 10) { seen = 0; return null }
        zone = Zone.entries[columns.indices.maxBy { columns[it] }]
        return if (++seen >= 3) zone else null
    }
}
