package io.github.madmin27.housecaretaker.mind

import java.util.Base64
import java.util.concurrent.ConcurrentLinkedQueue
import org.json.JSONArray
import org.json.JSONObject

enum class Trouble { KEY, BUSY, NETWORK, OTHER }
class BrainException(val trouble: Trouble, message: String) : Exception(message)

/** Sends one request to the model and returns its answer. */
fun interface Brain { suspend fun ask(request: JSONObject): JSONObject }

/** What a tool did, and what the robot sees now. */
class Outcome(val text: String, val picture: ByteArray? = null, val rest: Int? = null, val harder: Boolean = false)

/** The hands and eyes of the mind. */
interface Body {
    suspend fun see(): Outcome
    suspend fun use(tool: String, input: JSONObject): Outcome
    suspend fun say(text: String)
}

/** Money spent today, in cents. */
class Budget(private val today: () -> String, private val load: () -> Pair<String, Double>, private val save: (String, Double) -> Unit) {
    fun spent(): Double = load().let { (d, c) -> if (d == today()) c else 0.0 }
    fun add(model: String, usage: JSONObject) {
        val (i, o) = PRICES[model] ?: PRICES.getValue(Mind.STRONG)
        val c = usage.optInt("input_tokens") * i + usage.optInt("cache_creation_input_tokens") * i * 1.25 + usage.optInt("cache_read_input_tokens") * i * (if (model == Mind.QUICK) .1 else .05) + usage.optInt("output_tokens") * o
        save(today(), spent() + c / 1e6 * 100)
    }
    private companion object { val PRICES = mapOf(Mind.QUICK to (.1 to .5), Mind.EVERYDAY to (2.0 to 10.0), Mind.STRONG to (4.0 to 20.0)) }     // dollars per million tokens, December 2026
}

enum class End { RESTED, STOPPED, BUDGET, TROUBLE, LONG }

/**
 * See, think, act, and look at the result. Claude decides; the phone does the sums and the board keeps the robot safe.
 * No Android classes here, so the loop is tested on a computer.
 */
class Mind(private val brain: Brain, private val body: Body, private val budget: Budget, private val prompt: String, private val tools: JSONArray, private val limitCents: () -> Int) {
    private val words = ConcurrentLinkedQueue<String>()
    @Volatile var busy = false; private set
    @Volatile private var stop = false
    var restMinutes: Int? = null; private set
    var summary: String? = null; private set
    var trouble: Trouble? = null; private set

    /** Somebody spoke while the robot was busy. */
    fun hear(text: String) { words += text }
    fun stop() { stop = true }

    /** [careful]: danger, or nobody at home. Then the thought does not begin with the cheapest model. */
    suspend fun think(why: String, careful: Boolean = false, thought: (String) -> Unit): End {
        busy = true; stop = false; restMinutes = null; summary = null; trouble = null
        try { return loop(why, if (careful) 1 else 0, thought) } finally { busy = false }
    }

    private suspend fun loop(why: String, first: Int, thought: (String) -> Unit): End {
        val talk = JSONArray(); var usual = first; var level = first; var left = 0; var before = first; var spoke = false
        body.see().let { talk.put(message("user", content(it, "$why\n\n"))) }
        repeat(STEPS) {
            if (stop) return End.STOPPED
            if (budget.spent() >= limitCents()) return End.BUDGET
            if (level != before) { forgetThinking(talk); before = level }
            forgetOldPictures(talk); remember(talk)
            val model = MODELS[level]
            val a = try { brain.ask(request(model, talk)) } catch (e: BrainException) { trouble = e.trouble; return End.TROUBLE }
            budget.add(model, a.optJSONObject("usage") ?: JSONObject())
            if (level > usual && --left <= 0) level = usual
            val c = a.getJSONArray("content"); talk.put(message("assistant", c))
            var call: JSONObject? = null; val text = StringBuilder()
            for (i in 0 until c.length()) c.getJSONObject(i).let { b -> when (b.optString("type")) { "text" -> text.append(b.getString("text")); "tool_use" -> if (call == null) call = b } }
            val said = text.toString().trim()
            if (said.isNotEmpty()) thought(said)
            if (stop) return End.STOPPED
            val t = call
            if (t == null || a.optString("stop_reason") != "tool_use") {          // it answered in words instead of using say
                if (said.isNotEmpty() && !spoke) body.say(said)
                return End.RESTED
            }
            val name = t.getString("name"); val input = t.optJSONObject("input") ?: JSONObject()
            if (name == "say" || name == "ask") spoke = true
            val o = if (level == 0 && name in EXACT) { usual = 1; level = 1; Outcome("not done yet: a more careful mind takes over, because this needs an exact point. Look at the last picture and point again") }
            else try { body.use(name, input) } catch (e: org.json.JSONException) { Outcome("that call was incomplete: ${e.message}") }
            if (o.harder) { level = minOf(level + 1, MODELS.lastIndex); left = STRONG_STEPS }
            if (o.rest != null) { restMinutes = o.rest; summary = input.optString("summary").ifEmpty { null }; return End.RESTED }
            val r = JSONObject().put("type", "tool_result").put("tool_use_id", t.getString("id")).put("content", content(o, ""))
            val m = JSONArray().put(r)
            while (true) { val w = words.poll() ?: break; m.put(JSONObject().put("type", "text").put("text", "Somebody says to you: \"$w\"")) }
            talk.put(message("user", m))
        }
        return End.LONG
    }

    /** A cheap question with one picture and no tools: is this worth getting up for? Returns null when it is not, or when the answer did not come. */
    suspend fun peek(question: String, why: String): String? {
        trouble = null
        val o = body.see(); if (o.picture == null) return null
        val q = JSONObject().put("model", QUICK).put("max_tokens", 1000).put("system", question).put("output_config", JSONObject().put("effort", "low"))
            .put("messages", JSONArray().put(message("user", content(Outcome(why, o.picture), ""))))
        val a = try { brain.ask(q) } catch (e: BrainException) { trouble = e.trouble; return null }
        budget.add(QUICK, a.optJSONObject("usage") ?: JSONObject())
        val c = a.getJSONArray("content")
        val t = (0 until c.length()).map { c.getJSONObject(it) }.filter { it.optString("type") == "text" }.joinToString("") { it.getString("text") }.trim()
        summary = t
        return if (t.startsWith("LOOK")) t.removePrefix("LOOK").trim(' ', ':') else null
    }

    private fun message(role: String, content: JSONArray) = JSONObject().put("role", role).put("content", content)

    private fun content(o: Outcome, before: String): JSONArray {
        val a = JSONArray()
        o.picture?.let { p ->
            a.put(JSONObject().put("type", "image").put("source", JSONObject().put("type", "base64").put("media_type", "image/jpeg").put("data", Base64.getEncoder().encodeToString(p))))
        }
        return a.put(JSONObject().put("type", "text").put("text", before + o.text))
    }

    fun request(model: String, talk: JSONArray): JSONObject = JSONObject()
        .put("model", model).put("max_tokens", 4000)
        .put("system", JSONArray().put(JSONObject().put("type", "text").put("text", prompt).put("cache_control", JSONObject().put("type", "ephemeral"))))
        .put("tools", tools).put("tool_choice", JSONObject().put("type", "auto").put("disable_parallel_tool_use", true))
        .put("output_config", JSONObject().put("effort", if (model == STRONG) "medium" else "low"))
        .put("messages", talk)

    /** What was sent before is read again at a tenth of the price, as long as it does not change. So the mark sits on the newest message. */
    private fun remember(talk: JSONArray) {
        for (i in 0 until talk.length()) talk.getJSONObject(i).let { m -> if (m.getString("role") == "user") m.getJSONArray("content").let { c -> for (k in 0 until c.length()) c.getJSONObject(k).remove("cache_control") } }
        talk.getJSONObject(talk.length() - 1).getJSONArray("content").let { it.getJSONObject(it.length() - 1).put("cache_control", JSONObject().put("type", "ephemeral")) }
    }

    /** Private notes of one model are of no use to another. */
    private fun forgetThinking(talk: JSONArray) {
        for (i in 0 until talk.length()) talk.getJSONObject(i).let { m -> if (m.getString("role") == "assistant") m.getJSONArray("content").let { c -> for (k in c.length() - 1 downTo 0) if (c.getJSONObject(k).optString("type").endsWith("thinking") && c.length() > 1) c.remove(k) } }
    }

    /** Dropping one picture makes everything after it expensive again. So many stay, and then most go at once. */
    private fun forgetOldPictures(talk: JSONArray) {
        val all = mutableListOf<Pair<JSONArray, Int>>()
        for (i in 0 until talk.length()) {
            val c = talk.getJSONObject(i).getJSONArray("content")
            for (k in 0 until c.length()) { val b = c.getJSONObject(k); if (b.optString("type") == "image") all += c to k else if (b.optString("type") == "tool_result") b.getJSONArray("content").let { n -> for (x in 0 until n.length()) if (n.getJSONObject(x).optString("type") == "image") all += n to x } }
        }
        if (all.size > PICTURES) for ((c, k) in all.dropLast(KEEP)) c.put(k, JSONObject().put("type", "text").put("text", "(older picture removed)"))
    }

    companion object {
        const val QUICK = "claude-haiku-5-5"               // one-picture questions and conversation: a twentieth of the price
        const val EVERYDAY = "claude-sonnet-5-6"
        const val STRONG = "claude-opus-5-6"
        val MODELS = listOf(QUICK, EVERYDAY, STRONG)
        val EXACT = setOf("go_to", "pick_up", "put_down")
        const val STEPS = 60
        const val STRONG_STEPS = 8
        const val PICTURES = 20
        const val KEEP = 4
    }
}
