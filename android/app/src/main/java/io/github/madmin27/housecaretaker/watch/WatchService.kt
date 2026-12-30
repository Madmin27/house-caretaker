package io.github.madmin27.housecaretaker.watch

import android.Manifest
import android.annotation.SuppressLint
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.PowerManager
import android.util.Log
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import io.github.madmin27.housecaretaker.App
import io.github.madmin27.housecaretaker.R
import io.github.madmin27.housecaretaker.hearing.Sound
import io.github.madmin27.housecaretaker.hearing.SoundModel
import io.github.madmin27.housecaretaker.hearing.SoundWatch
import io.github.madmin27.housecaretaker.hearing.YamNet
import kotlin.concurrent.thread

/** Keeps listening while the screen is off or another app is open. Sound is analysed in memory and thrown away. */
class WatchService : Service() {
    companion object {
        @Volatile var running = false
            private set

        fun start(c: Context): Boolean {
            if (c.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) return false
            return runCatching { ContextCompat.startForegroundService(c, Intent(c, WatchService::class.java)) }.isSuccess
        }
        fun stop(c: Context) { c.stopService(Intent(c, WatchService::class.java)) }
    }

    private val caretaker get() = (application as App).caretaker
    private var worker: Thread? = null
    private var wake: PowerManager.WakeLock? = null
    @Volatile private var alive = false

    override fun onBind(i: Intent?) = null

    override fun onStartCommand(i: Intent?, flags: Int, id: Int): Int {
        try {
            val n = caretaker.notifier.builder(Notifier.WATCH, caretaker.text(R.string.watch_notification)).setOngoing(true).build()
            ServiceCompat.startForeground(this, 1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
        } catch (e: Exception) {                      // Android refuses the microphone to a service it restarted by itself
            Log.w("WatchService", "cannot listen in the background", e)
            stopSelf()
            return START_NOT_STICKY
        }
        if (worker == null) {
            alive = true
            running = true
            wake = getSystemService(PowerManager::class.java).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "caretaker:watch").apply { setReferenceCounted(false); acquire() }
            worker = thread(name = "listening") { listen() }
        }
        return START_NOT_STICKY
    }

    override fun onDestroy() {
        alive = false
        running = false
        worker?.join(1500)
        if (wake?.isHeld == true) wake?.release()
        super.onDestroy()
    }

    private fun listen() {
        YamNet(this).use { model ->
            model.scores(FloatArray(SoundModel.SAMPLES))
            Log.i("WatchService", "sound model ready")
            listen(model)
        }
    }

    @SuppressLint("MissingPermission")
    private fun listen(model: SoundModel) {
        val watch = SoundWatch(model) {
            caretaker.alert(when (it) { Sound.ALARM -> Alert.ALARM_SOUND; Sound.CRYING -> Alert.CRYING; Sound.MICROPHONE_SILENT -> Alert.MICROPHONE_SILENT })
        }
        val block = ShortArray(1600)
        var failures = 0
        while (alive) {
            if (caretaker.microphoneNeeded) { Thread.sleep(50); continue }       // speech recognition has the microphone
            if (caretaker.sleeper.boardWatches) {                                 // two ears on the board do the work: phone microphone and processor may rest
                if (wake?.isHeld == true) { Log.i("WatchService", "the board listens"); wake?.release() }
                Thread.sleep(250); continue
            }
            if (wake?.isHeld == false) { Log.i("WatchService", "the phone listens"); wake?.acquire() }
            val size = maxOf(AudioRecord.getMinBufferSize(SoundWatch.RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT), 16000)
            val r = runCatching { AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, SoundWatch.RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, size) }.getOrNull()
            try {
                if (r?.state != AudioRecord.STATE_INITIALIZED) error("no microphone")
                r.startRecording()
                while (alive && !caretaker.microphoneNeeded && !caretaker.sleeper.boardWatches) {
                    val n = r.read(block, 0, block.size)
                    if (n <= 0) error("read failed: $n")
                    watch.feed(block, n)
                    failures = 0
                }
            } catch (e: Exception) {
                Log.w("WatchService", "listening stopped: ${e.message}")
                if (++failures == 10) caretaker.alert(Alert.MICROPHONE_SILENT)   // silence is reported too
                Thread.sleep(3000)
            } finally {
                runCatching { r?.stop() }
                r?.release()
            }
        }
    }
}
