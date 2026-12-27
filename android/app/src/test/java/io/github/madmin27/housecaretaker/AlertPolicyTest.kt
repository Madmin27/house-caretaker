package io.github.madmin27.housecaretaker

import io.github.madmin27.housecaretaker.watch.*
import org.junit.Assert.*
import org.junit.Test

class AlertPolicyTest {
    @Test fun repeatsAreHeldBack() {
        val p = AlertPolicy()
        assertTrue(p.shouldSend(Alert.CRYING, 0)); assertFalse(p.shouldSend(Alert.CRYING, 60_000)); assertTrue(p.shouldSend(Alert.CRYING, 180_000))
        assertTrue(p.shouldSend(Alert.ALARM_SOUND, 60_000))
    }

    @Test fun missingRobotIsReportedOnce() {
        val p = AlertPolicy(1000)
        assertFalse(p.robotMissing(false, 0)); assertFalse(p.robotMissing(false, 5000))      // never connected
        assertFalse(p.robotMissing(true, 6000)); assertFalse(p.robotMissing(false, 7000)); assertFalse(p.robotMissing(false, 7900))
        assertTrue(p.robotMissing(false, 8000)); assertFalse(p.robotMissing(false, 9000))
        assertFalse(p.robotMissing(true, 10000))
    }
}
