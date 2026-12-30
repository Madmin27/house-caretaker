package io.github.madmin27.housecaretaker.mind

import android.content.Context
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.os.BatteryManager
import android.os.SystemClock
import kotlin.math.abs
import kotlin.math.asin
import kotlin.math.atan2
import kotlin.math.sqrt

/** The phone's own sensors. The phone lies on its long side, screen to the front. */
class Senses(private val context: Context) : SensorEventListener {
    private val manager = context.getSystemService(SensorManager::class.java)
    private val g = FloatArray(3)                               // slow gravity, phone axes
    @Volatile var yaw: Double? = null; private set              // radians, positive to the robot's left
    @Volatile var lux: Float? = null; private set
    @Volatile var pressure: Float? = null; private set
    @Volatile private var bumpAt = 0L
    @Volatile var eyeAtRight = true                              // which end of the phone carries the front camera; set from the screen rotation

    fun start() {
        for (t in intArrayOf(Sensor.TYPE_GAME_ROTATION_VECTOR, Sensor.TYPE_ACCELEROMETER)) manager?.getDefaultSensor(t)?.let { manager.registerListener(this, it, SensorManager.SENSOR_DELAY_GAME) }
        for (t in intArrayOf(Sensor.TYPE_LIGHT, Sensor.TYPE_PRESSURE)) manager?.getDefaultSensor(t)?.let { manager.registerListener(this, it, SensorManager.SENSOR_DELAY_NORMAL) }
    }
    fun stop() { manager?.unregisterListener(this); yaw = null }

    override fun onAccuracyChanged(s: Sensor?, a: Int) = Unit
    override fun onSensorChanged(e: SensorEvent) {
        when (e.sensor.type) {
            Sensor.TYPE_LIGHT -> lux = e.values[0]
            Sensor.TYPE_PRESSURE -> pressure = e.values[0]
            Sensor.TYPE_ACCELEROMETER -> {
                var jump = 0f
                for (i in 0..2) { jump += abs(e.values[i] - g[i]); g[i] += (e.values[i] - g[i]) * (if (g[2] == 0f && g[0] == 0f) 1f else .04f) }
                if (jump > 9f) bumpAt = SystemClock.elapsedRealtime()
            }
            Sensor.TYPE_GAME_ROTATION_VECTOR -> {
                val r = FloatArray(9); SensorManager.getRotationMatrixFromVector(r, e.values)
                yaw = atan2(r[5].toDouble(), r[2].toDouble())       // where the screen looks, seen from above, counterclockwise
            }
        }
    }

    /** Angle of the camera above the horizon, and its roll with the left side up, in degrees. */
    fun pitch(): Double { val n = sqrt(g[0] * g[0] + g[1] * g[1] + g[2] * g[2]).coerceAtLeast(1f); return Math.toDegrees(asin((g[2] / n).toDouble().coerceIn(-1.0, 1.0))) }
    fun roll(): Double { val up = if (eyeAtRight) g[0] else -g[0]; val side = if (eyeAtRight) g[1] else -g[1]; return Math.toDegrees(atan2(-side.toDouble(), up.toDouble())) }
    fun bumped(withinMs: Long) = SystemClock.elapsedRealtime() - bumpAt < withinMs && bumpAt != 0L
    fun phoneBattery(): Int = context.getSystemService(BatteryManager::class.java)?.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY) ?: -1
}
