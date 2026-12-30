package io.github.madmin27.housecaretaker.mind

import java.io.File
import org.json.JSONArray
import org.json.JSONObject

data class Note(val number: Int, val text: String, val x: Double?, val y: Double?)

/** What the robot knows about the home, and what happened lately. A small file in the app's private folder. */
class Memory(private val file: File, private val keep: Int = 80) {
    private val notes = mutableListOf<Note>()
    private val events = mutableListOf<String>()
    private var next = 1

    init {
        runCatching {
            val j = JSONObject(file.readText())
            j.getJSONArray("notes").let { a -> for (i in 0 until a.length()) a.getJSONObject(i).let { n -> notes += Note(n.getInt("n"), n.getString("t"), if (n.has("x")) n.getDouble("x") else null, if (n.has("y")) n.getDouble("y") else null) } }
            j.getJSONArray("events").let { a -> for (i in 0 until a.length()) events += a.getString(i) }
            next = j.getInt("next")
        }
    }

    @Synchronized fun all(): List<Note> = notes.toList()
    @Synchronized fun lately(): List<String> = events.toList()
    @Synchronized fun remember(text: String, x: Double? = null, y: Double? = null): Int {
        notes += Note(next, text.take(200), x, y)
        while (notes.size > keep) notes.removeAt(0)
        save(); return next++.also { save() }
    }
    @Synchronized fun forget(number: Int): Boolean = notes.removeAll { it.number == number }.also { save() }
    @Synchronized fun happened(text: String) { events += text.take(300); while (events.size > 12) events.removeAt(0); save() }
    @Synchronized fun clear() { notes.clear(); events.clear(); save() }

    /** Positions are worth nothing after a restart: the robot may have been carried. The facts stay. */
    @Synchronized fun newStart() { for (i in notes.indices) notes[i] = notes[i].copy(x = null, y = null); save() }

    private fun save() {
        val j = JSONObject().put("next", next).put("events", JSONArray(events))
            .put("notes", JSONArray(notes.map { n -> JSONObject().put("n", n.number).put("t", n.text).apply { if (n.x != null) put("x", n.x); if (n.y != null) put("y", n.y) } }))
        runCatching { val t = File(file.path + ".new"); t.writeText(j.toString()); t.renameTo(file) }
    }
}
