package io.github.madmin27.housecaretaker.mind

import kotlin.math.*
import org.json.JSONObject

/** Measures of the body in millimetres, from assets/mind/body.json. */
class Measures(j: JSONObject) {
    val waistBehind = j.getDouble("waistBehind"); val front = j.getDouble("front"); val tiltHeight = j.getDouble("tiltHeight")
    val cameraForward = j.getDouble("cameraForward"); val cameraSide = j.getDouble("cameraSide"); val cameraUp = j.getDouble("cameraUp")
    val gripForward = j.getDouble("gripForward"); val gripSide = j.getDouble("gripSide"); val dropForward = j.getDouble("dropForward"); val reachPan = j.getDouble("reachPan")
}

/** The camera while a picture was taken. Angles in degrees; [pitch] and [roll] are measured with gravity. */
data class View(val pan: Double, val tilt: Double, val pitch: Double, val roll: Double, val fovV: Double, val aspect: Double, val eyeAtRight: Boolean)

/** A place on the floor seen from the middle between the wheels: millimetres ahead and to the robot's left. */
data class Spot(val ahead: Double, val left: Double) {
    val distance get() = hypot(ahead, left)
    val bearing get() = Math.toDegrees(atan2(left, ahead))
}

data class Way(val turn: Double, val drive: Double)

/** From a point in the picture to a place on the floor, and from there to a movement. The same sums are in simulation/mind_world.py, where they were tried out. */
class Floor(private val m: Measures) {
    /** [x] and [y] run from 0 to 1. Null when the point is not on the floor. [height] of the thing in mm. */
    fun spot(x: Double, y: Double, v: View, height: Double = 0.0): Spot? {
        val p = Math.toRadians(v.pan); val t = Math.toRadians(v.tilt); val e = Math.toRadians(v.pitch); val f = Math.toRadians(v.roll)
        val k = tan(Math.toRadians(v.fovV / 2)); val r = (x - .5) * 2 * k * v.aspect; val u0 = (.5 - y) * 2 * k
        val left = -r * cos(f) - u0 * sin(f); val u = -r * sin(f) + u0 * cos(f)
        val ahead = cos(e) - u * sin(e); val up = sin(e) + u * cos(e)
        if (up > -.03) return null
        val d = (m.tiltHeight + m.cameraForward * sin(t) + m.cameraUp * cos(t) - height) / -up
        val a = m.cameraForward * cos(t) - m.cameraUp * sin(t) + d * ahead
        val b = (if (v.eyeAtRight) -m.cameraSide else m.cameraSide) + d * left
        return Spot(a * cos(p) - b * sin(p) - m.waistBehind, a * sin(p) + b * cos(p))
    }

    /** Where the hand is, seen from the wheels, when the waist is turned by [pan] towards the side of that hand. Left counts towards that side. */
    fun hand(pan: Double, forward: Double): Spot {
        val p = Math.toRadians(pan)
        return Spot(forward * cos(p) - m.gripSide * sin(p) - m.waistBehind, forward * sin(p) + m.gripSide * cos(p))
    }

    /** Turn first, then drive, so that [s] lies [ahead] and [beside] (positive to the left) of the wheels. */
    fun beside(s: Spot, ahead: Double, beside: Double): Way? {
        val d2 = s.ahead * s.ahead + s.left * s.left
        if (d2 < beside * beside + 1) return null
        val way = sqrt(d2 - beside * beside)
        return Way(Math.toDegrees(atan2(s.left, s.ahead) - atan2(beside, way)), way - ahead)
    }

    /** The waist angle that brings the hand over a line [beside] the robot. The waist does the fine aiming. */
    fun aim(beside: Double, forward: Double): Double {
        val r = hypot(forward, m.gripSide); val a0 = Math.toDegrees(atan2(forward, m.gripSide))
        return (a0 - Math.toDegrees(acos((beside / r).coerceIn(-1.0, 1.0)))).coerceIn(8.0, a0)
    }

    /** Where [s] is after the robot has moved: [x], [y] in mm and [turned] in radians, both seen from the old position. */
    fun moved(s: Spot, x: Double, y: Double, turned: Double): Spot {
        val a = s.ahead - x; val b = s.left - y
        return Spot(cos(turned) * a + sin(turned) * b, -sin(turned) * a + cos(turned) * b)
    }

    companion object {
        /** Opening of the hand in percent for a toy this wide: a little less, so that the servo presses without stalling hard. */
        fun opening(widthMm: Double): Int {
            val f = Math.toDegrees(asin(((widthMm / 2 - 3.5 - 13 + 5.1) / 42).coerceIn(-1.0, 1.0)))
            return ((f + 7) / 27 * 100).roundToInt().coerceIn(0, 100)
        }
    }
}

/** Dead reckoning: the way from the wheels, the direction from the phone's gyro. It drifts. */
class Place {
    var x = 0.0; private set               // metres ahead of the start
    var y = 0.0; private set               // metres to the left
    var heading = 0.0; private set         // radians, grows to the left without a jump at 180 degrees
    private var last: Double? = null

    /** [phoneYaw] in radians. While the waist turns, the phone turns but the robot does not. */
    @Synchronized fun update(speed: Double, dt: Double, phoneYaw: Double?, waistTurns: Boolean) {
        val b = last
        if (phoneYaw != null) { if (b != null && !waistTurns) heading += atan2(sin(phoneYaw - b), cos(phoneYaw - b)); last = phoneYaw }
        x += speed * dt * cos(heading); y += speed * dt * sin(heading)
    }
}
