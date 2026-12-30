package io.github.madmin27.housecaretaker.watch

import android.annotation.SuppressLint
import android.content.Context
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.hardware.TriggerEvent
import android.hardware.TriggerEventListener
import android.os.PowerManager
import android.os.SystemClock
import android.util.Log
import io.github.madmin27.housecaretaker.Settings
import io.github.madmin27.housecaretaker.link.*
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.first

/**
 * The phone sleeps and the board keeps watch: microphones, movement, dust, battery. A message from the board wakes the phone.
 * The phone sleeps only while the board is connected and its ears work. Otherwise it stays awake and listens by itself.
 */
class Sleeper(private val context: Context, private val scope: CoroutineScope, private val settings: Settings, private val link: RobotLink, private val busy: () -> Boolean) {
    private val _awake = MutableStateFlow(true)
    val awake: StateFlow<Boolean> = _awake
    /** The board has taken over: the phone may let go of its microphone and its processor. */
    val boardWatches get() = !_awake.value && link.resting && link.status.value == LinkStatus.CONNECTED && link.heard.value?.listening == true

    /** A hand in front of the face, or somebody carries the robot, while it sleeps. */
    var waved: () -> Unit = {}
    var carried: () -> Unit = {}

    private val sensors = context.getSystemService(SensorManager::class.java)
    private val power = context.getSystemService(PowerManager::class.java)
    private var until = SystemClock.elapsedRealtime() + 120_000
    private var armsOn = false                                      // switch them on again after waking
    private var held = 0

    init { scope.launch { while (true) { delay(2000); if (_awake.value) { if (mayNap()) nap() }
        else if (!link.resting && link.status.value == LinkStatus.CONNECTED && !busy()) link.rest()      // the connection was lost for a while; until now the phone has listened by itself
    } } }

    private fun mayNap(): Boolean {
        val s = link.state.value; val o = settings.options.value
        return o.sleep && WatchService.running && s != null && link.status.value == LinkStatus.CONNECTED && link.heard.value?.listening == true && held == 0 && !busy() &&
            !s.driving && !s.upperMoving && s.move != MoveState.RUNNING && SystemClock.elapsedRealtime() > until
    }

    /** Not before [seconds] from now. */
    fun stay(seconds: Int) { until = maxOf(until, SystemClock.elapsedRealtime() + seconds * 1000L) }
    /** Stays awake while something important is under way, such as sending a message. */
    suspend fun <T> hold(work: suspend () -> T): T { held++; try { return work() } finally { held-- } }

    suspend fun nap(force: Boolean = false) {
        val s = link.state.value
        armsOn = s?.upperReady == true
        if (armsOn) { link.send(Command.UpperBody(Upper.PARK)); delay(300); withTimeoutOrNull(15_000) { link.state.first { it == null || !it.upperMoving } } }
        if (!force && (SystemClock.elapsedRealtime() < until || busy())) return            // something happened meanwhile
        _awake.value = false
        link.rest(); listenToHands(true)
        Log.i("Sleeper", "asleep, the board keeps watch")
    }

    /** Wakes phone and board. Safe to call at any time. */
    @SuppressLint("WakelockTimeout")
    fun rouse(seconds: Int) {
        stay(seconds)
        if (_awake.value) return
        _awake.value = true
        listenToHands(false); link.wake()
        @Suppress("DEPRECATION")                                                // still the only way to switch the screen on for an activity that is already there
        power.newWakeLock(PowerManager.SCREEN_BRIGHT_WAKE_LOCK or PowerManager.ACQUIRE_CAUSES_WAKEUP or PowerManager.ON_AFTER_RELEASE, "caretaker:rouse").acquire(8000)
        if (armsOn) scope.launch { delay(300); link.send(Command.UpperBody(Upper.ON)) }      // the arms were at rest when they were switched off
        Log.i("Sleeper", "awake")
    }

    // ---- two sensors of the phone work while it sleeps and cost next to nothing
    private var far = false
    private val hand = object : SensorEventListener {
        override fun onAccuracyChanged(s: Sensor?, a: Int) = Unit
        override fun onSensorChanged(e: SensorEvent) { val near = e.values[0] < minOf(e.sensor.maximumRange, 5f); if (near && far) waved(); far = !near }
    }
    private val lifted = object : TriggerEventListener() { override fun onTrigger(e: TriggerEvent?) { carried() } }
    private fun listenToHands(on: Boolean) {
        val s = sensors ?: return
        val p = s.getDefaultSensor(Sensor.TYPE_PROXIMITY, true); val m = s.getDefaultSensor(Sensor.TYPE_SIGNIFICANT_MOTION)
        far = false
        if (on) { p?.let { s.registerListener(hand, it, SensorManager.SENSOR_DELAY_NORMAL) }; m?.let { s.requestTriggerSensor(lifted, it) } }
        else { s.unregisterListener(hand); m?.let { s.cancelTriggerSensor(lifted, it) } }
    }
}
