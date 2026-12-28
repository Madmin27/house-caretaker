package io.github.madmin27.housecaretaker

import android.content.Context
import android.content.res.Configuration
import android.os.SystemClock
import io.github.madmin27.housecaretaker.link.*
import io.github.madmin27.housecaretaker.voice.*
import io.github.madmin27.housecaretaker.watch.*
import java.text.SimpleDateFormat
import java.util.Date
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.first

enum class Mood { HAPPY, LISTENING, THINKING, ALERT, WORRIED }

/** Brings the parts together: what was heard, what the robot does, whom to tell. */
class Caretaker(private val context: Context) {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    val settings = Settings(context)
    val link = RobotLink(context, scope)
    val speaker = Speaker(context)
    val notifier = Notifier(context)
    val photos = Photos(context)
    private val voice = VoiceInput(context)
    private val policy = AlertPolicy()

    private val _mood = MutableStateFlow(Mood.HAPPY)
    private val _caption = MutableStateFlow("")
    val mood: StateFlow<Mood> = _mood
    val caption: StateFlow<String> = _caption

    /** True while speech recognition needs the microphone. */
    @Volatile var microphoneNeeded = false
        private set
    private var talk: Job? = null
    private var calm: Job? = null
    private var lastHeartbeat = SystemClock.elapsedRealtime()

    init {
        scope.launch { while (true) { delay(5000); check() } }
        scope.launch {                                                          // the board has ears of its own
            var last = 0
            link.heard.collect { h ->
                if (h == null || h.number == last) return@collect
                last = h.number
                if (h.secondsAgo > 600) return@collect
                when (h.sound) {
                    BoardSound.ALARM -> alert(Alert.ALARM_SOUND)
                    BoardSound.CRYING -> if (settings.options.value.watch) alert(Alert.CRYING)
                    BoardSound.MICROPHONE_SILENT, BoardSound.NOTHING -> Unit
                }
            }
        }
    }

    /** A text in the language chosen for the robot. */
    fun text(id: Int, vararg args: Any): String {
        val o = settings.options.value
        val c = context.createConfigurationContext(Configuration(context.resources.configuration).apply { setLocale(o.locale) })
        return c.getString(id, *args)
    }

    private fun say(t: String) { _caption.value = t; speaker.say(t, settings.options.value.locale) }
    private fun say(id: Int, vararg args: Any) = say(text(id, *args))

    // ---------------------------------------------------------------- talking
    /** Stops the wheels, the waist and the arms at once. */
    fun stop() { link.drive(null); link.send(Command.Stop) }

    fun listen() {
        val s = link.state.value
        if (s != null && (s.move == MoveState.RUNNING || s.upperMoving)) { stop(); talk?.cancel(); return say(R.string.say_ok) }   // a tap on the face stops a movement
        if (talk?.isActive == true) return
        talk = scope.launch {
            speaker.quiet()
            microphoneNeeded = true
            _mood.value = Mood.LISTENING
            _caption.value = text(R.string.listening)
            val o = settings.options.value
            val heard = try {
                delay(200)                                              // time for WatchService to let go of the microphone
                withTimeoutOrNull(20_000) { voice.listen(o.locale, o.onlineSpeech) } ?: Heard.Nothing
            } finally { microphoneNeeded = false }
            _mood.value = Mood.THINKING
            when (heard) {
                Heard.Nothing -> say(R.string.say_no_speech)
                Heard.Unavailable -> say(R.string.say_speech_error)
                is Heard.Words -> {
                    val r = heard.options.firstNotNullOfOrNull { Commands.parse(it, o.turkish) }
                    if (r == null) say(R.string.say_not_understood) else answer(r)
                }
            }
            if (_mood.value == Mood.THINKING) _mood.value = Mood.HAPPY
        }
    }

    private suspend fun answer(r: Request) {
        when (r) {
            Request.Stop -> { link.send(Command.Stop); say(R.string.say_ok) }
            is Request.Go -> move(Command.Go(r.mm))
            is Request.Turn -> move(Command.Turn(r.degrees))
            is Request.Look -> body(Command.Head(r.degrees))
            is Request.Light -> body(if (r.on) Command.Light(LightMode.SOLID, 255, 190, 110) else Command.Light(LightMode.AUTO))
            Request.Photo -> say(if (photos.take() != null) R.string.say_photo else R.string.say_photo_failed)
            Request.Battery -> {
                val s = link.state.value
                when {
                    s == null -> say(R.string.say_not_connected)
                    s.batteryUnknown -> say(R.string.battery_unknown)
                    else -> say(R.string.say_battery, s.batteryPercent)
                }
            }
            Request.Time -> say(R.string.say_time, SimpleDateFormat("HH:mm", settings.options.value.locale).format(Date()))
            Request.Hello -> say(R.string.say_hello)
            Request.Help -> say(R.string.say_help)
            is Request.Watch -> { watch(r.on); say(if (settings.options.value.watch) R.string.say_watch_on else R.string.say_watch_off) }
        }
    }

    private fun body(c: Command) { if (link.send(c) == null) say(R.string.say_not_connected) else say(R.string.say_ok) }

    private suspend fun move(c: Command) {
        val n = link.send(c) ?: return say(R.string.say_not_connected)
        say(R.string.say_ok)
        val s = withTimeoutOrNull(25_000) { link.state.first { it == null || it.seq == n && it.move != MoveState.RUNNING } }
        if (s?.move == MoveState.ABORTED) say(text(R.string.say_cannot) + ". " + (problem(s) ?: ""))
    }

    /** Why the robot does not move, in words, or null. */
    fun problem(s: RobotState): String? = when {
        s.fault == Fault.STALL -> text(R.string.fault_stall)
        s.fault == Fault.ENCODER -> text(R.string.fault_encoder)
        s.fault == Fault.TIPPED -> text(R.string.fault_tipped)
        s.fault == Fault.UNKNOWN -> text(R.string.fault_unknown)
        s.charging -> text(R.string.status_charging)
        s.batteryUnknown -> text(R.string.battery_unknown)
        s.batteryEmpty -> text(R.string.status_empty)
        s.sensorFault -> text(R.string.status_sensor)
        s.cliff -> text(R.string.status_cliff)
        s.obstacle -> text(R.string.status_obstacle)
        s.reverseLimit -> text(R.string.status_reverse)
        else -> null
    }

    // ---------------------------------------------------------------- keeping watch
    /** Call while the app is in front: Android does not let a background app start the microphone. */
    fun watch(on: Boolean) {
        if (!on) WatchService.stop(context)
        val works = on && WatchService.start(context)
        val before = settings.options.value.watch
        settings.update { it.copy(watch = works) }
        if (works && !before) {
            lastHeartbeat = SystemClock.elapsedRealtime()
            scope.launch { notifier.away(settings.options.value, text(R.string.alert_watch_started), false) }
        }
    }

    fun resumeWatch() { if (settings.options.value.watch && !WatchService.running) watch(true) }

    fun alert(a: Alert) { scope.launch { if (policy.shouldSend(a, SystemClock.elapsedRealtime())) tell(a) } }

    private suspend fun tell(a: Alert) {
        val t = when (a) {
            Alert.ALARM_SOUND -> text(R.string.alert_alarm)
            Alert.CRYING -> text(R.string.alert_crying)
            Alert.ROBOT_LOST -> text(R.string.alert_robot_lost)
            Alert.BATTERY_LOW -> text(R.string.alert_battery)
            Alert.MICROPHONE_SILENT -> text(R.string.alert_microphone)
            Alert.ROBOT_FAULT -> text(R.string.alert_fault, link.state.value?.let(::problem) ?: text(R.string.fault_unknown))
        }
        _mood.value = if (a == Alert.ALARM_SOUND) Mood.ALERT else Mood.WORRIED
        _caption.value = t
        if (a == Alert.ALARM_SOUND || a == Alert.CRYING) stop()                               // no driving, no noise near a baby
        when (a) {
            Alert.ALARM_SOUND -> link.send(Command.Light(LightMode.ALARM))
            Alert.CRYING -> link.send(Command.Light(LightMode.BREATHE, 255, 120, 40))
            else -> Unit
        }
        calm?.cancel()
        calm = scope.launch { delay(60_000); _mood.value = Mood.HAPPY; _caption.value = ""; link.send(Command.Light(LightMode.AUTO)) }
        notifier.here(10 + a.ordinal, t)
        val o = settings.options.value
        scope.launch {                                                                       // the words first, the picture after them
            val urgent = a == Alert.ALARM_SOUND || a == Alert.CRYING
            val since = SystemClock.elapsedRealtime()
            var sent = notifier.away(o, t, urgent)
            while (!sent && settings.options.value.pushReady && SystemClock.elapsedRealtime() - since < 6 * 3600_000L) {   // no internet: keep trying
                delay(45_000)
                sent = notifier.away(settings.options.value, text(R.string.alert_late, (SystemClock.elapsedRealtime() - since) / 60_000, t), urgent)
            }
        }
        if (o.pushPhoto && o.pushReady && (a == Alert.ALARM_SOUND || a == Alert.CRYING)) photos.take()?.let { notifier.away(o, t, false, it) }
    }

    private suspend fun check() {
        val now = SystemClock.elapsedRealtime()
        val o = settings.options.value
        if (!o.watch) return
        if (!WatchService.running) alert(Alert.MICROPHONE_SILENT)
        if (policy.robotMissing(link.status.value == LinkStatus.CONNECTED, now)) tell(Alert.ROBOT_LOST)
        val s = link.state.value
        if (s != null) {
            if (s.batteryLow && !s.charging) alert(Alert.BATTERY_LOW)
            if (s.fault != Fault.NONE) alert(Alert.ROBOT_FAULT)
        }
        if (o.heartbeat && now - lastHeartbeat > 6 * 3600_000L) {
            lastHeartbeat = now
            scope.launch { notifier.away(o, text(R.string.alert_still_watching), false) }
        }
    }
}
