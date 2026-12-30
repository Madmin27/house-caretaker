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
    private val hearWords: suspend () -> String?, private val show: (busy: Boolean, caption: String?) -> Unit,
) : Household {
    private fun asset(n: String) = context.assets.open("mind/$n").use { it.readBytes().decodeToString() }
    val keys = Keys(context)
    val senses = Senses(context)
    val memory = Memory(File(context.filesDir, "memory.json")).apply { newStart() }
    private val place = Place()
    private val attention = Attention()
    private val budget = Budget({ SimpleDateFormat("yyyy-MM-dd", Locale.ROOT).format(Date()) }, settings::spent, settings::spent)
    @Volatile var eyes: Eyes? = null
    private val body = RobotBody(link, { eyes }, senses, memory, place, Measures(JSONObject(asset("body.json"))), this)
    private val mind = Mind(Claude(keys::read), body, budget, asset("prompt.txt"), JSONArray(asset("tools.json"))) { settings.options.value.mindCents }

    private val _log = MutableStateFlow(listOf<String>())
    private val _trouble = MutableStateFlow<Trouble?>(null)
    private val _overBudget = MutableStateFlow(false)
    val log: StateFlow<List<String>> = _log                      // newest first
    val trouble: StateFlow<Trouble?> = _trouble
    val overBudget: StateFlow<Boolean> = _overBudget
    val spentCents get() = budget.spent()
    val busy get() = mind.busy

    private var job: Job? = null
    private var next = Long.MAX_VALUE
    private var personAt = -1_000_000L
    private var followAt = 0L
    private var spokeAt = 0L
    @Volatile private var dust: Int? = null
    private fun now() = SystemClock.elapsedRealtime()

    /** The robot stands still: only then do camera and heat sensors tell who else is moving. */
    val still: Boolean get() { val s = link.state.value; return !mind.busy && (s == null || !s.driving && !s.upperMoving && s.move != MoveState.RUNNING) }
    private val ready get() = settings.options.value.mind && keys.present && eyes?.open == true

    init {
        scope.launch(Dispatchers.Default) {
            var last = now()
            link.state.collect { s -> val t = now(); val dt = (t - last).coerceAtMost(500) / 1000.0; last = t; if (s != null) place.update(s.speedMmS / 1000.0, dt, senses.yaw, s.upperMoving) }
        }
        scope.launch { while (true) { delay(150); reflex() } }
        scope.launch { while (true) { delay(10_000); if (now() >= next) { next = Long.MAX_VALUE; wake(Wake.TIMER, "Nothing special happened. Your rest is over: look around, or rest again.") } } }
    }

    /** Free of charge: looks at people, and decides whether something is worth a thought. */
    private suspend fun reflex() {
        val g = eyes?.glance?.value ?: return
        if (!ready || mind.busy || now() - g.at > 1000) return
        val person = g.things.filter { it.name == "person" }.maxByOrNull { it.size }
        if (person != null) {
            val away = now() - personAt; personAt = now()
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

    /** Returns false when the mind is off, busy with something else, or this is not worth its money. */
    fun wake(w: Wake, why: String, bearing: Int? = null): Boolean {
        if (!ready) return false
        if (mind.busy || job?.isActive == true) {
            if (!w.urgent || w == Wake.SPEECH) return false
            mind.stop(); val old = job                              // danger comes first
            scope.launch { old?.join(); wake(w, why, bearing) }
            return true
        }
        if (!attention.worth(w, now() / 1000)) return false
        next = Long.MAX_VALUE
        job = scope.launch {
            show(true, null)
            try {
                if (bearing != null) withTimeoutOrNull(4000) { body.glanceTo(bearing) }
                val lately = memory.lately().takeLast(5)
                val end = mind.think((if (lately.isEmpty()) "" else "Lately: " + lately.joinToString(" | ") + "\n") + "Now: " + why) { t -> note(t); show(true, t) }
                _trouble.value = if (end == End.TROUBLE) mind.trouble else null
                _overBudget.value = end == End.BUDGET
                note("- " + end.name.lowercase() + ", %.1f cents today".format(Locale.ROOT, budget.spent()))
                memory.happened(SimpleDateFormat("EEE HH:mm", Locale.ENGLISH).format(Date()) + " " + (mind.summary ?: why.take(80)))
                val c = settings.options.value.curious
                if (c > 0) next = now() + maxOf(c, mind.restMinutes ?: c) * 60_000L
            } catch (e: CancellationException) { throw e } catch (e: Exception) { Log.w("Thinker", "thought broken off", e); note("- ${e.javaClass.simpleName}") } finally {
                attention.rested(now() / 1000); show(false, null)
            }
        }
        return true
    }

    /** The owner says something the simple commands do not cover. */
    fun hear(words: String): Boolean {
        if (mind.busy) { mind.hear(words); return true }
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
