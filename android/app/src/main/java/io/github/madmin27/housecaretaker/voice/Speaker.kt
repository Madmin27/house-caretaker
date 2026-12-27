package io.github.madmin27.housecaretaker.voice

import android.content.Context
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.util.Log
import java.util.Locale
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/** Text to speech with an installed voice when there is one. */
class Speaker(context: Context) {
    private val _speaking = MutableStateFlow(false)
    val speaking: StateFlow<Boolean> = _speaking
    private var ready = false
    private var waiting: Pair<String, Locale>? = null
    private val tts: TextToSpeech = TextToSpeech(context) { status ->
        ready = status == TextToSpeech.SUCCESS
        if (ready) waiting?.let { say(it.first, it.second) } else Log.w("Speaker", "no speech engine")
        waiting = null
    }

    init {
        tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
            override fun onStart(id: String?) { _speaking.value = true }
            override fun onDone(id: String?) { _speaking.value = false }
            override fun onStop(id: String?, interrupted: Boolean) { _speaking.value = false }
            @Deprecated("Deprecated in Java") override fun onError(id: String?) { _speaking.value = false }
        })
    }

    fun say(text: String, locale: Locale) {
        if (!ready) { waiting = text to locale; return }
        if (tts.setLanguage(locale) < TextToSpeech.LANG_AVAILABLE) Log.w("Speaker", "no voice for $locale")
        runCatching {
            tts.voices?.filter { it.locale.language == locale.language && !it.isNetworkConnectionRequired && "notInstalled" !in it.features }
                ?.maxByOrNull { it.quality }?.let { tts.voice = it }
        }
        tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "say")
    }

    fun quiet() { if (ready) tts.stop(); _speaking.value = false }
}
