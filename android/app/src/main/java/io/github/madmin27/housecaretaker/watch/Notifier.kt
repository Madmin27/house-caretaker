package io.github.madmin27.housecaretaker.watch

import android.Manifest
import android.annotation.SuppressLint
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.util.Base64
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import io.github.madmin27.housecaretaker.Options
import io.github.madmin27.housecaretaker.R
import io.github.madmin27.housecaretaker.ui.MainActivity
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext

/** Notifications on this phone and, when switched on, messages to another phone through an ntfy server. */
class Notifier(private val context: Context) {
    companion object { const val WATCH = "watch"; const val ALERTS = "alerts" }

    init {
        context.getSystemService(NotificationManager::class.java).createNotificationChannels(
            listOf(
                NotificationChannel(WATCH, context.getString(R.string.watch_channel), NotificationManager.IMPORTANCE_LOW),
                NotificationChannel(ALERTS, context.getString(R.string.alert_channel), NotificationManager.IMPORTANCE_HIGH),
            ),
        )
    }

    fun builder(channel: String, text: String): NotificationCompat.Builder {
        val open = PendingIntent.getActivity(context, 0, Intent(context, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        return NotificationCompat.Builder(context, channel).setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(context.getString(R.string.app_name)).setContentText(text).setContentIntent(open)
            .setStyle(NotificationCompat.BigTextStyle().bigText(text))
    }

    @SuppressLint("MissingPermission")
    fun here(id: Int, text: String) {
        if (Build.VERSION.SDK_INT >= 33 && context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return
        NotificationManagerCompat.from(context).notify(id, builder(ALERTS, text).setPriority(NotificationCompat.PRIORITY_MAX).setAutoCancel(true).build())
    }

    /** Sends [text] and, separately, [photo]. Tries three times. Returns false when it did not arrive. */
    suspend fun away(o: Options, text: String, urgent: Boolean, photo: File? = null): Boolean {
        if (!o.pushReady) return false
        repeat(3) { n ->
            if (n > 0) delay(5000L * n)
            if (post(o, text, urgent, photo)) return true
        }
        return false
    }

    private suspend fun post(o: Options, text: String, urgent: Boolean, photo: File?): Boolean = withContext(Dispatchers.IO) {
        try {
            val c = URL("${o.server.trimEnd('/')}/${o.topic}").openConnection() as HttpURLConnection
            try {
                c.requestMethod = if (photo == null) "POST" else "PUT"
                c.connectTimeout = 10_000; c.readTimeout = 20_000; c.doOutput = true
                c.setRequestProperty("Title", "House Caretaker")
                c.setRequestProperty("Priority", if (urgent) "urgent" else "default")
                if (photo != null) {
                    c.setRequestProperty("Filename", "photo.jpg")
                    c.setRequestProperty("Message", "=?UTF-8?B?${Base64.encodeToString(text.toByteArray(), Base64.NO_WRAP)}?=")
                }
                c.outputStream.use { it.write(photo?.readBytes() ?: text.toByteArray()) }
                c.responseCode in 200..299
            } finally {
                c.disconnect()
            }
        } catch (e: Exception) {
            Log.w("Notifier", "message not sent: ${e.javaClass.simpleName}")
            false
        }
    }
}
