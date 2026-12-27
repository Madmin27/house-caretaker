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
        )
    }

    fun update(change: (Options) -> Options) {
        val o = change(flow.value)
        flow.value = o
        prefs.edit {
            putString("language", o.language); putBoolean("watch", o.watch); putBoolean("onlineSpeech", o.onlineSpeech)
            putBoolean("push", o.push); putBoolean("pushPhoto", o.pushPhoto); putBoolean("heartbeat", o.heartbeat)
            putString("server", o.server); putString("topic", o.topic)
        }
    }

    fun newTopic(): String {
        val letters = "abcdefghjkmnpqrstuvwxyz23456789"
        val r = SecureRandom()
        return "caretaker-" + (1..20).map { letters[r.nextInt(letters.length)] }.joinToString("")
    }
}
