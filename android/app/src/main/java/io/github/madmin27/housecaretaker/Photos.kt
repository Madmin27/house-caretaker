package io.github.madmin27.housecaretaker

import android.content.Context
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** Pictures stay in the app's private folder. */
class Photos(context: Context) {
    private val dir = File(context.filesDir, "photos").apply { mkdirs() }

    /** Set by the screen while it is visible, because Android gives the camera only to an app in front. */
    @Volatile var camera: (suspend (File) -> Boolean)? = null

    suspend fun take(): File? {
        val f = File(dir, SimpleDateFormat("yyyyMMdd-HHmmss-SSS", Locale.ROOT).format(Date()) + ".jpg")
        if (camera?.invoke(f) != true || !f.exists()) { f.delete(); return null }
        all().dropLast(50).forEach { it.delete() }
        return f
    }

    fun all(): List<File> = dir.listFiles()?.sortedBy { it.name }.orEmpty()
    fun deleteAll() = all().forEach { it.delete() }
}
