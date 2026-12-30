package io.github.madmin27.housecaretaker.mind

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Matrix
import android.media.ExifInterface
import android.os.SystemClock
import android.util.Log
import io.github.madmin27.housecaretaker.Photos
import io.github.madmin27.housecaretaker.Settings
import io.github.madmin27.housecaretaker.link.*
import io.github.madmin27.housecaretaker.voice.Speaker
import io.github.madmin27.housecaretaker.watch.Notifier
import io.github.madmin27.housecaretaker.watch.Sleeper
import java.io.ByteArrayOutputStream
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.first
import org.json.JSONArray
import org.json.JSONObject

/** Connects what the robot notices with the mind, and the mind with the body. Off until the owner switches it on and enters a key. */
class Thinker(
    private val context: Context, private val scope: CoroutineScope, private val settings: Settings, private val link: RobotLink,
    private val speaker: Speaker, private val photos: Photos, private val notifier: Notifier,
    private val hearWords: suspend () -> String?, private val called: () -> Unit, private val show: (busy: Boolean, caption: String?) -> Unit,
) : Household {
    private fun asset(n: String) = context.assets.open("mind/$n").use { it.readBytes().decodeToString() }
    val keys = Keys(context)
    val senses = Senses(context)
    val memory = Memory(File(context.filesDir, "memory.json")).apply { newStart() }
    private val place = Place()
    private val attention = Attention()
    private val budget = Budget({ SimpleDateFormat("yyyy-MM-dd", Locale.ROOT).format(Date()) }, settings::spent, settings::spent)
    val sleeper = Sleeper(context, scope, settings, link) { busy || speaker.speaking.value }
    @Volatile var eyes: Eyes? = null
    private val peek = asset("peek.txt")
    private val _lamp = MutableStateFlow(false)
    /** The screen should be as bright as it can: it is dark and the robot has to see. */
    val lamp: StateFlow<Boolean> = _lamp
    private val body = RobotBody(link, { eyes }, senses, memory, place, Measures(JSONObject(asset("body.json"))), this)
    private val mind = Mind(Claude(keys::read), body, budget, asset("prompt.txt"), JSONArray(asset("tools.json"))) { settings.options.value.mindCents }

    private val _log = MutableStateFlow(listOf<String>())
    private val _trouble = MutableStateFlow<Trouble?>(null)
    private val _overBudget = MutableStateFlow(false)
    val log: StateFlow<List<String>> = _log                      // newest first
    val trouble: StateFlow<Trouble?> = _trouble
    val overBudget: StateFlow<Boolean> = _overBudget
    val spentCents get() = budget.spent()
    val busy: Boolean get() = mind.busy || job?.isActive == true

    private var job: Job? = null
    private var next = Long.MAX_VALUE
    private var personAt = -1_000_000L
    private var followAt = 0L
    private var spokeAt = 0L
    @Volatile private var dust: Int? = null
    private fun now() = SystemClock.elapsedRealtime()

    /** The robot stands still: only then do camera and heat sensors tell who else is moving. */
    val still: Boolean get() { val s = link.state.value; return !mind.busy && (s == null || !s.driving && !s.upperMoving && s.move != MoveState.RUNNING) }
    private val ready get() = settings.options.value.mind && eyes?.open == true

    init {
        scope.launch(Dispatchers.Default) {
            var last = now()
            link.state.collect { s -> val t = now(); val dt = (t - last).coerceAtMost(500) / 1000.0; last = t; if (s != null) place.update(s.speedMmS / 1000.0, dt, senses.yaw, s.upperMoving) }
        }
        scope.launch { while (true) { delay(150); reflex() } }
        scope.launch { while (true) { delay(10_000); tick() } }
    }

    /** Also called with every sign of life from the board, because the timers of a sleeping phone stand still. */
    fun tick() { if (now() >= next) { next = Long.MAX_VALUE; wake(Wake.TIMER, "Nothing special happened. Your rest is over: look around, or rest again.") } }

    /** Free of charge: looks at people, and decides whether something is worth a thought. */
    private suspend fun reflex() {
        val g = eyes?.glance?.value ?: return
        if (!ready || busy || !sleeper.awake.value || now() - g.at > 1000) return
        val person = g.things.filter { it.name == "person" }.maxByOrNull { it.size }
        if (person != null) {
            val away = now() - personAt; personAt = now()
            sleeper.stay(45)                                                                    // stays awake while somebody is around
            if (away > 600_000 && wake(Wake.PERSON, "Somebody came into view after a while without people.")) return
            if (now() > followAt && link.state.value?.upperReady == true) { followAt = now() + 900; body.follow(person.x) }
        } else if (g.moving != null) {
            wake(Wake.MOTION, "Something moves in the ${g.moving.name.lowercase()} of your picture, and your phone does not recognise a person.")
        }
    }

    fun noticed(h: BoardHeard) {
        dust = h.dust
        val side = h.bearing?.let { b -> when { b > 100 || b < -100 -> "from behind you"; b > 25 -> "from your left"; b < -25 -> "from your right"; else -> "from straight ahead or straight behind" } }
        when (h.sound) {
            BoardSound.SOUND -> if (!speaker.speaking.value && now() - spokeAt > 2500) wake(Wake.SOUND, "You heard a sudden sound $side. Your waist has turned there if it could. A sound from behind can seem to come from in front.", h.bearing)
            BoardSound.MOTION -> wake(Wake.MOTION, "Your heat sensor noticed a person or an animal moving $side.", h.bearing)
            else -> Unit
        }
    }
    fun air(h: BoardHeard) { dust = h.dust }

    /** Something happened. Wakes the phone, has a look, and decides how far to go. Returns false when nothing will come of it. */
    fun wake(w: Wake, why: String, bearing: Int? = null): Boolean {
        val o = settings.options.value
        if (!o.mind) return false
        if (busy) {
            if (!w.urgent || w == Wake.SPEECH) return false
            mind.stop(); val old = job                              // danger comes first
            scope.launch { old?.join(); wake(w, why, bearing) }
            return true
        }
        if (w == Wake.SPEECH && (!keys.present || eyes?.open != true)) return false
        if (!attention.worth(w, now() / 1000)) return false
        next = Long.MAX_VALUE
        job = scope.launch {
            try {
                sleeper.rouse(if (w.urgent) 60 else 15)
                if (withTimeoutOrNull(8000) { while (eyes?.glance?.value?.let { it.at != 0L && now() - it.at < 1000 } != true) delay(100) } == null) { note("- woken, but the camera did not open"); if (!w.urgent) return@launch }
                val worry = w.urgent || o.away
                if (worry && w != Wake.SPEECH && dark()) light(true)
                if (bearing != null) { withTimeoutOrNull(6000) { if (link.state.value?.upperReady == false && o.mindDrives) link.state.first { it?.upperReady != false }; body.glanceTo(bearing) } }
                val seen = if (Triage.obvious(w)) Sight() else watch()
                val step = Triage.decide(w, seen, o.away)
                if (!Triage.obvious(w)) note("- woken by ${w.name.lowercase()}: $seen. " + when (step) { Step.SLEEP -> "Nothing to do"; Step.LISTEN -> "I listen"; Step.TELL -> "The owner must know"; Step.ASK -> "I ask Claude"; Step.THINK -> "I think" })
                Log.i("Thinker", "woken by $w, $step")
                when (step) {
                    Step.SLEEP -> Unit
                    Step.LISTEN -> scope.launch { job?.join(); called() }
                    Step.TELL -> { owner(w, seen); if (seen.person) think(w, "$why Nobody should be at home, but you see a person. The owner has just been told, with a picture. Watch, do not drive, and do not talk to the person unless the owner asks you to.") }
                    Step.ASK -> ask(w, why)?.let { think(w, "$why At first sight: $it") }
                    Step.THINK -> think(w, why)
                }
                if (next == Long.MAX_VALUE) plan(null)
            } catch (e: CancellationException) { throw e } catch (e: Exception) { Log.w("Thinker", "thought broken off", e); note("- ${e.javaClass.simpleName}") } finally {
                light(false); attention.rested(now() / 1000); show(false, null)
            }
        }
        return true
    }

    private fun plan(rest: Int?) { val c = settings.options.value.curious; if (c > 0) next = now() + maxOf(c, rest ?: c) * 60_000L }
    private fun dark() = (senses.lux ?: 100f) < 3
    private suspend fun light(on: Boolean) {
        if (_lamp.value == on) return
        _lamp.value = on; link.send(if (on) Command.Light(LightMode.SOLID, 255, 255, 255) else Command.Light(LightMode.AUTO))
        if (on) delay(1200)                                          // the camera adapts
    }

    /** Six seconds of the phone's own recognition. Costs nothing. */
    private suspend fun watch(): Sight {
        var person = 0; var near = false; var moving = false; var at = 0L; val end = now() + 6000
        while (now() < end && person < 3) {
            delay(150); val g = eyes?.glance?.value ?: break
            if (g.at == at) continue
            at = g.at; if (g.moving != null) moving = true
            g.things.filter { it.name == "person" }.maxByOrNull { it.size }?.let { person++; if (it.size > .12f) near = true }
        }
        if (person > 0) { personAt = now(); sleeper.stay(45) }
        return Sight(person > 1, near, moving, dark())
    }

    private suspend fun owner(w: Wake, seen: Sight) {
        val t = context.createConfigurationContext(android.content.res.Configuration(context.resources.configuration).apply { setLocale(settings.options.value.locale) })
            .getString(if (seen.person) io.github.madmin27.housecaretaker.R.string.alert_person else io.github.madmin27.housecaretaker.R.string.alert_noise)
        sleeper.hold { tellOwner(t, seen.person, seen.person) }
    }

    private fun affordable(w: Wake): Boolean {
        if (!keys.present) { note("- no key: cannot ask Claude"); return false }
        val ok = Share.allowed(w, budget.spent(), settings.options.value.mindCents)
        _overBudget.value = !ok; if (!ok) note("- the money for today is used up")
        return ok
    }

    /** One picture, one line: about a hundredth of a cent. */
    private suspend fun ask(w: Wake, why: String): String? {
        if (!affordable(w)) return null
        show(true, null)
        val a = mind.peek(peek, why + " Time: " + SimpleDateFormat("EEE HH:mm", Locale.ENGLISH).format(Date()) + "." + if (settings.options.value.away) " Nobody is at home." else " People live here and may be at home.")
        _trouble.value = mind.trouble
        note("- asked: ${mind.summary ?: "no answer"}, %.1f cents today".format(Locale.ROOT, budget.spent()))
        return a
    }

    private suspend fun think(w: Wake, why: String) {
        if (!affordable(w)) return
        show(true, null)
        val lately = memory.lately().takeLast(5)
        val end = mind.think((if (lately.isEmpty()) "" else "Lately: " + lately.joinToString(" | ") + "\n") + "Now: " + why, careful = (w.urgent && w != Wake.SPEECH) || settings.options.value.away) { t -> note(t); show(true, t) }
        _trouble.value = if (end == End.TROUBLE) mind.trouble else null
        _overBudget.value = end == End.BUDGET
        note("- " + end.name.lowercase() + ", %.1f cents today".format(Locale.ROOT, budget.spent()))
        memory.happened(SimpleDateFormat("EEE HH:mm", Locale.ENGLISH).format(Date()) + " " + (mind.summary ?: why.take(80)))
        plan(mind.restMinutes)
    }

    /** The owner says something the simple commands do not cover. */
    fun hear(words: String): Boolean {
        if (mind.busy) { mind.hear(words); return true }
        if (!keys.present) return false
        return wake(Wake.SPEECH, "Somebody says to you: \"$words\"")
    }
    fun stop() { mind.stop() }
    private fun note(t: String) { _log.value = (listOf(SimpleDateFormat("HH:mm:ss", Locale.ROOT).format(Date()) + "  " + t) + _log.value).take(60) }

    // ---------------------------------------------------------------- what the body needs
    override val language get() = if (settings.options.value.turkish) "Turkish" else "English"
    override val mayDrive get() = settings.options.value.mindDrives
    override val air get() = dust?.let { d -> "$d micrograms of fine dust, " + when { d < 35 -> "clean"; d < 150 -> "somebody may be cooking"; else -> "a lot: smoke?" } }
    override suspend fun speak(text: String) {
        show(true, text); speaker.say(text, settings.options.value.locale)
        withTimeoutOrNull(3000) { speaker.speaking.first { it } }
        withTimeoutOrNull(25_000) { speaker.speaking.first { !it } }
        spokeAt = now()
    }
    override suspend fun listen(): String? = hearWords()
    override suspend fun tellOwner(text: String, urgent: Boolean, picture: Boolean): Boolean {
        val o = settings.options.value; notifier.here(40, text)
        val ok = notifier.away(o, text, urgent)
        if (ok && picture && o.pushPhoto) photos.take()?.let { notifier.away(o, text, false, it) }
        return ok
    }
    override suspend fun sharpPicture(): ByteArray? {
        val f = photos.take() ?: return null
        return withContext(Dispatchers.Default) {
            val size = BitmapFactory.Options().apply { inJustDecodeBounds = true; BitmapFactory.decodeFile(f.path, this) }
            var n = 1; while (maxOf(size.outWidth, size.outHeight) / (n * 2) >= 1400) n *= 2
            val b = BitmapFactory.decodeFile(f.path, BitmapFactory.Options().apply { inSampleSize = n }) ?: return@withContext null
            val turn = when (ExifInterface(f.path).getAttributeInt(ExifInterface.TAG_ORIENTATION, 1)) { ExifInterface.ORIENTATION_ROTATE_90 -> 90f; ExifInterface.ORIENTATION_ROTATE_180 -> 180f; ExifInterface.ORIENTATION_ROTATE_270 -> 270f; else -> 0f }
            val k = (1400f / maxOf(b.width, b.height)).coerceAtMost(1f)
            val r = Bitmap.createBitmap(b, 0, 0, b.width, b.height, Matrix().apply { postScale(k, k); postRotate(turn) }, true)
            ByteArrayOutputStream().also { r.compress(Bitmap.CompressFormat.JPEG, 80, it) }.toByteArray()
        }
    }
}
