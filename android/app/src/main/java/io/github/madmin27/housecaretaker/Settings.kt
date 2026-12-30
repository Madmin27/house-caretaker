package io.github.madmin27.housecaretaker

import android.content.Context
import androidx.core.content.edit
import java.security.SecureRandom
import java.util.Locale
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/** Everything that leaves the house is off by default and switched on one by one. */
data class Options(
    val language: String,                  // "en" or "tr"
    val watch: Boolean = false,
    val onlineSpeech: Boolean = false,
    val push: Boolean = false,
    val pushPhoto: Boolean = false,
    val heartbeat: Boolean = false,
    val server: String = "https://ntfy.sh",
    val topic: String = "",
    val mind: Boolean = false,             // pictures and words go to Claude
    val mindDrives: Boolean = false,
    val mindCents: Int = 100,              // most it may spend in a day
    val curious: Int = 0,                  // minutes between own ideas, 0 = none
    val sleep: Boolean = true,             // the phone sleeps while the board keeps watch
    val away: Boolean = false,             // nobody is at home: a person is news
) {
    val turkish get() = language == "tr"
    val locale: Locale get() = Locale.forLanguageTag(if (turkish) "tr-TR" else "en-US")
    val pushReady get() = push && server.startsWith("https://") && TOPIC.matches(topic)

    companion object { val TOPIC = Regex("[-_A-Za-z0-9]{8,64}") }
}

class Settings(context: Context) {
    private val prefs = context.getSharedPreferences("settings", Context.MODE_PRIVATE)
    private val flow = MutableStateFlow(load())
    val options: StateFlow<Options> = flow

    private fun load(): Options {
        val d = Options(if (Locale.getDefault().language == "tr") "tr" else "en")
        return Options(
            prefs.getString("language", null) ?: d.language, prefs.getBoolean("watch", d.watch), prefs.getBoolean("onlineSpeech", d.onlineSpeech),
            prefs.getBoolean("push", d.push), prefs.getBoolean("pushPhoto", d.pushPhoto), prefs.getBoolean("heartbeat", d.heartbeat),
            prefs.getString("server", null) ?: d.server, prefs.getString("topic", null) ?: d.topic,
            prefs.getBoolean("mind", d.mind), prefs.getBoolean("mindDrives", d.mindDrives), prefs.getInt("mindCents", d.mindCents), prefs.getInt("curious", d.curious), prefs.getBoolean("sleep", d.sleep), prefs.getBoolean("away", d.away),
        )
    }

    fun update(change: (Options) -> Options) {
        val o = change(flow.value)
        flow.value = o
        prefs.edit {
            putString("language", o.language); putBoolean("watch", o.watch); putBoolean("onlineSpeech", o.onlineSpeech)
            putBoolean("push", o.push); putBoolean("pushPhoto", o.pushPhoto); putBoolean("heartbeat", o.heartbeat)
            putString("server", o.server); putString("topic", o.topic)
            putBoolean("mind", o.mind); putBoolean("mindDrives", o.mindDrives); putInt("mindCents", o.mindCents); putInt("curious", o.curious)
            putBoolean("sleep", o.sleep); putBoolean("away", o.away)
        }
    }

    /** Cents spent on thinking: the day and the sum. */
    fun spent(): Pair<String, Double> = (prefs.getString("spentDay", null) ?: "") to prefs.getFloat("spent", 0f).toDouble()
    fun spent(day: String, cents: Double) = prefs.edit { putString("spentDay", day); putFloat("spent", cents.toFloat()) }

    fun newTopic(): String {
        val letters = "abcdefghjkmnpqrstuvwxyz23456789"
        val r = SecureRandom()
        return "caretaker-" + (1..20).map { letters[r.nextInt(letters.length)] }.joinToString("")
    }
}
