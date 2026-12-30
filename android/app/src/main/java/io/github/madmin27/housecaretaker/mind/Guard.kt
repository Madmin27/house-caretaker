package io.github.madmin27.housecaretaker.mind

/** What happens after the robot was woken and had a look. From free to expensive. */
enum class Step { SLEEP, LISTEN, ASK, TELL, THINK }

/** What the phone itself saw in the first seconds after waking up. */
data class Sight(val person: Boolean = false, val near: Boolean = false, val moving: Boolean = false, val dark: Boolean = false) {
    override fun toString() = (if (person) if (near) "a person close by" else "a person" else if (moving) "something moves, no person" else "nobody") + if (dark) ", dark" else ""
}

/** Most things that wake the robot are ordinary life. Only what the phone cannot explain goes to Claude. */
object Triage {
    /** These are worth a thought whatever the camera shows. */
    fun obvious(w: Wake) = w.urgent || w == Wake.FAULT || w == Wake.TIMER

    /** [away]: the owner said that nobody is at home. */
    fun decide(w: Wake, s: Sight, away: Boolean): Step = when {
        obvious(w) -> Step.THINK
        away && s.person -> Step.TELL                                        // tell first, think afterwards
        away -> if (s.dark && !s.moving && w == Wake.SOUND) Step.TELL else Step.ASK
        s.person -> if (w == Wake.SOUND && s.near) Step.LISTEN else Step.SLEEP      // somebody clapped or called, or people are simply at home
        s.dark -> Step.SLEEP
        w == Wake.SOUND -> Step.ASK                                          // a bang, and nobody there
        else -> Step.SLEEP                                                   // the cat, the curtain
    }
}

/** Keeps part of the day's money for what matters: routine may use three fifths of it. */
object Share { fun allowed(w: Wake, spent: Double, limit: Int) = spent < if (w.urgent) limit.toDouble() else limit * .6 }
