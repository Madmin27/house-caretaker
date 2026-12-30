package io.github.madmin27.housecaretaker.watch

enum class Alert { ALARM_SOUND, CRYING, ROBOT_LOST, BATTERY_LOW, MICROPHONE_SILENT, ROBOT_FAULT, SMOKE }

/** Decides which events are worth a message, so that one crying spell does not send fifty of them. Times in milliseconds. */
class AlertPolicy(private val lostAfterMs: Long = 120_000) {
    private val lastSent = HashMap<Alert, Long>()
    private var linkedOnce = false
    private var lostSince = -1L

    private fun pause(a: Alert) = when (a) {
        Alert.ALARM_SOUND -> 60_000L
        Alert.CRYING -> 180_000L
        Alert.ROBOT_FAULT, Alert.SMOKE -> 300_000L
        Alert.ROBOT_LOST, Alert.BATTERY_LOW, Alert.MICROPHONE_SILENT -> 3_600_000L
    }

    fun shouldSend(a: Alert, now: Long): Boolean {
        val last = lastSent[a]
        if (last != null && now - last < pause(a)) return false
        lastSent[a] = now
        return true
    }

    /** Call regularly. Silence is reported too: true once when the robot has been gone for too long. */
    fun robotMissing(linked: Boolean, now: Long): Boolean {
        if (linked) { linkedOnce = true; lostSince = -1; return false }
        if (!linkedOnce) return false
        if (lostSince < 0) lostSince = now
        return now - lostSince >= lostAfterMs && shouldSend(Alert.ROBOT_LOST, now)
    }
}
