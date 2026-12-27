package io.github.madmin27.housecaretaker.voice

import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import java.util.Locale
import kotlin.coroutines.resume
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext

sealed interface Heard {
    data class Words(val options: List<String>) : Heard
    data object Nothing : Heard
    data object Unavailable : Heard
}

/** Listens to one sentence. Offline unless [online] is true. */
class VoiceInput(private val context: Context) {
    suspend fun listen(locale: Locale, online: Boolean): Heard = withContext<Heard>(Dispatchers.Main) {
        val onDevice = !online && Build.VERSION.SDK_INT >= 31 && SpeechRecognizer.isOnDeviceRecognitionAvailable(context)
        if (!onDevice && !SpeechRecognizer.isRecognitionAvailable(context)) return@withContext Heard.Unavailable
        val r = if (onDevice && Build.VERSION.SDK_INT >= 31) SpeechRecognizer.createOnDeviceSpeechRecognizer(context) else SpeechRecognizer.createSpeechRecognizer(context)
        try {
            suspendCancellableCoroutine { c ->
                fun finish(h: Heard) { if (c.isActive) c.resume(h) }
                r.setRecognitionListener(object : RecognitionListener {
                    override fun onResults(b: Bundle?) {
                        val w = b?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION).orEmpty().filter { it.isNotBlank() }
                        finish(if (w.isEmpty()) Heard.Nothing else Heard.Words(w))
                    }
                    override fun onError(code: Int) = finish(
                        if (code == SpeechRecognizer.ERROR_NO_MATCH || code == SpeechRecognizer.ERROR_SPEECH_TIMEOUT) Heard.Nothing else Heard.Unavailable,
                    )
                    override fun onReadyForSpeech(b: Bundle?) = Unit
                    override fun onBeginningOfSpeech() = Unit
                    override fun onRmsChanged(v: Float) = Unit
                    override fun onBufferReceived(b: ByteArray?) = Unit
                    override fun onEndOfSpeech() = Unit
                    override fun onPartialResults(b: Bundle?) = Unit
                    override fun onEvent(t: Int, b: Bundle?) = Unit
                })
                r.startListening(
                    Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                        .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                        .putExtra(RecognizerIntent.EXTRA_LANGUAGE, locale.toLanguageTag())
                        .putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 5)
                        .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, !online),
                )
            }
        } finally {
            r.destroy()
        }
    }
}
