package io.github.madmin27.housecaretaker

import io.github.madmin27.housecaretaker.mind.*
import java.io.File
import kotlin.math.PI
import kotlinx.coroutines.runBlocking
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test

class MindTest {
    private fun asset(n: String) = File("src/main/assets/mind/$n").readText()
    private val measures = Measures(JSONObject(asset("body.json")))
    private val floor = Floor(measures)

    // ---- the sums, compared with simulation/mind_world.py
    private fun spot(x: Double, y: Double, pan: Double, tilt: Double, h: Double, pitch: Double, roll: Double) = floor.spot(x, y, View(pan, tilt, pitch, roll, 54.0, 4.0 / 3, true), h)!!
    private fun near(a: Double, b: Double, s: Spot) { assertEquals(a, s.ahead, .05); assertEquals(b, s.left, .05) }
    @Test fun sameSumsAsTheSimulation() {
        near(688.43, 29.22, spot(.4, .8, .0, .0, .0, 1.5, .0))
        near(264.13, 74.80, spot(.6, .9, 30.0, -10.0, 15.0, -9.0, 2.0))
        near(260.46, -195.37, spot(.2, .75, -40.0, 5.0, 90.0, -3.0, -3.0))
    }
    @Test fun nothingAboveTheHorizon() = assertNull(floor.spot(.5, .4, View(.0, .0, .0, .0, 54.0, 4.0 / 3, true)))
    @Test fun theOtherEndOfThePhone() { val v = View(.0, .0, .0, .0, 54.0, 4.0 / 3, true); assertEquals(138.0, floor.spot(.5, .8, v.copy(eyeAtRight = false))!!.left - floor.spot(.5, .8, v)!!.left, .01) }
    @Test fun turnAndDriveBringTheHandThere() {
        for (side in listOf(1, -1)) {
            val s = Spot(420.0, -60.0); val h = floor.hand(measures.reachPan, measures.gripForward); val w = floor.beside(s, h.ahead, side * h.left)!!
            val q = floor.moved(floor.moved(s, 0.0, 0.0, Math.toRadians(w.turn)), w.drive, 0.0, 0.0)
            assertEquals(h.ahead, q.ahead, .01); assertEquals(side * h.left, q.left, .01); assertEquals(measures.reachPan, floor.aim(side * q.left, measures.gripForward), .01)
        }
    }
    @Test fun openingOfTheHand() { assertEquals(Floor.opening(36.0), Floor.opening(36.0)); assertTrue(Floor.opening(36.0) > Floor.opening(20.0)) }
    @Test fun placeKeepsCountOverHalfATurn() {
        val p = Place(); var yaw = 3.0; p.update(0.0, .1, yaw, false)
        repeat(10) { yaw += .1; p.update(0.0, .1, kotlin.math.atan2(kotlin.math.sin(yaw), kotlin.math.cos(yaw)), false) }
        assertEquals(1.0, p.heading, 1e-6); p.update(0.0, .1, yaw + 1, true); assertEquals("the waist is not the robot", 1.0, p.heading, 1e-6)
        val q = Place(); q.update(.2, 1.0, null, false); assertEquals(.2, q.x, 1e-9); q.update(0.0, .1, 0.0, false); q.update(0.0, .1, PI / 2, false); q.update(.2, 1.0, PI / 2, false); assertEquals(.2, q.y, 1e-9)
    }

    // ---- noticing
    private fun grey(f: (Int, Int) -> Float) = FloatArray(32 * 24) { f(it % 32, it / 32) }
    @Test fun somebodyWalksOnTheLeft() {
        val m = Motion(); assertNull(m.feed(grey { _, _ -> 100f })); var z: Zone? = null
        for (k in 0..5) m.feed(grey { x, y -> if (x in k..k + 5 && y > 6) 180f else 100f })?.let { z = it }
        assertEquals(Zone.LEFT, z)
    }
    @Test fun lampIsNotMovement() { val m = Motion(); m.feed(grey { x, _ -> 60f + x }); repeat(6) { assertNull(m.feed(grey { x, _ -> 110f + x })) } }
    @Test fun notEveryEventIsWorthMoney() {
        val a = Attention(); assertTrue(a.worth(Wake.MOTION, 1000)); assertFalse(a.worth(Wake.SOUND, 1010)); assertTrue(a.worth(Wake.ALARM, 1011)); assertFalse(a.worth(Wake.ALARM, 1020))
        assertTrue(a.worth(Wake.SPEECH, 1021)); assertTrue(a.worth(Wake.SPEECH, 1022)); assertFalse(a.worth(Wake.MOTION, 1050)); assertTrue(a.worth(Wake.MOTION, 1070))
    }
    @Test fun ordinaryLifeIsFree() {
        val home = Sight(person = true)
        for (w in listOf(Wake.MOTION, Wake.PERSON, Wake.CARRIED, Wake.SOUND)) assertEquals(Step.SLEEP, Triage.decide(w, home, false))
        assertEquals(Step.LISTEN, Triage.decide(Wake.SOUND, home.copy(near = true), false)); assertEquals(Step.ASK, Triage.decide(Wake.SOUND, Sight(), false)); assertEquals(Step.SLEEP, Triage.decide(Wake.MOTION, Sight(moving = true), false))
        for (w in listOf(Wake.ALARM, Wake.SMOKE, Wake.CRYING, Wake.SPEECH)) for (a in listOf(true, false)) assertEquals(Step.THINK, Triage.decide(w, Sight(dark = true), a))
    }
    @Test fun nobodyHome() {
        assertEquals(Step.TELL, Triage.decide(Wake.MOTION, Sight(person = true), true)); assertEquals(Step.ASK, Triage.decide(Wake.MOTION, Sight(), true)); assertEquals(Step.TELL, Triage.decide(Wake.SOUND, Sight(dark = true), true))
    }
    @Test fun moneyIsKeptForDanger() { assertTrue(Share.allowed(Wake.SOUND, 59.0, 100)); assertFalse(Share.allowed(Wake.SOUND, 60.0, 100)); assertTrue(Share.allowed(Wake.ALARM, 99.0, 100)); assertFalse(Share.allowed(Wake.ALARM, 100.0, 100)) }
    @Test fun memorySurvives() {
        val f = File.createTempFile("memory", ".json").apply { delete() }; val m = Memory(f); val n = m.remember("the box is on the rug", 1.5, .1); m.remember("wrong"); m.happened("tidied up"); assertTrue(m.forget(n + 1)); assertFalse(m.forget(99))
        val k = Memory(f); assertEquals("the box is on the rug", k.all().single().text); assertEquals(1.5, k.all().single().x!!, 1e-9); assertEquals(listOf("tidied up"), k.lately()); k.newStart(); assertNull(Memory(f).all().single().x)
        assertEquals("numbers are not used twice", n + 2, k.remember("new"))
    }

    // ---- the loop
    private class FakeBody : Body {
        val used = mutableListOf<String>(); val spoken = mutableListOf<String>()
        override suspend fun see() = Outcome("the room", byteArrayOf(1))
        override suspend fun say(text: String) { spoken += text }
        override suspend fun use(tool: String, input: JSONObject): Outcome { used += tool; return when (tool) { "rest" -> Outcome("", rest = input.optInt("minutes")); "think_harder" -> Outcome("ok", harder = true); "say" -> { input.getString("text"); Outcome("said") }; else -> Outcome("did $tool", byteArrayOf(2)) } }
    }
    private fun call(name: String, input: String = "{}", text: String = "") = JSONObject("""{"stop_reason":"tool_use","usage":{"input_tokens":1000,"cache_read_input_tokens":2000,"output_tokens":100},"content":[{"type":"thinking","thinking":"","signature":"abc"},${if (text.isEmpty()) "" else """{"type":"text","text":"$text"},"""}{"type":"tool_use","id":"t","name":"$name","input":$input}]}""")
    private class Run(val answers: List<JSONObject>, val body: FakeBody = FakeBody(), limit: Int = 100, tools: JSONArray, prompt: String) {
        val asked = mutableListOf<JSONObject>(); var cents = 0.0; val thoughts = mutableListOf<String>(); var during: (Int) -> Unit = {}
        val mind: Mind = Mind({ r -> asked += JSONObject(r.toString()); during(asked.size); answers[asked.size - 1] }, body, Budget({ "today" }, { "today" to cents }, { _, c -> cents = c }), prompt, tools) { limit }
        fun go() = runBlocking { mind.think("Now: something") { thoughts += it } }
    }
    private fun run(vararg a: JSONObject, limit: Int = 100) = Run(a.toList(), limit = limit, tools = JSONArray(asset("tools.json")), prompt = asset("prompt.txt"))

    @Test fun seesThinksActsAndRests() {
        val r = run(call("look", """{"pan":30,"tilt":0}""", "I look left"), call("rest", """{"summary":"all quiet","minutes":20}""")); assertEquals(End.RESTED, r.go())
        assertEquals(listOf("look", "rest"), r.body.used); assertEquals(listOf("I look left"), r.thoughts); assertEquals("all quiet", r.mind.summary); assertEquals(20, r.mind.restMinutes)
        val m = r.asked[1].getJSONArray("messages"); assertEquals(3, m.length()); assertEquals("abc", m.getJSONObject(1).getJSONArray("content").getJSONObject(0).getString("signature"))      // goes back unchanged
        val t = m.getJSONObject(2).getJSONArray("content").getJSONObject(0); assertEquals("tool_result", t.getString("type")); assertEquals("image", t.getJSONArray("content").getJSONObject(0).getString("type"))
        assertEquals("claude-haiku-5-5", r.asked[0].getString("model")); assertFalse(r.asked[0].has("thinking")); assertFalse(r.asked[0].has("temperature"))
        assertEquals(2 * (1000 * .1 + 2000 * .01 + 100 * .5) / 1e4, r.cents, 1e-9)
    }
    @Test fun aCheapQuestion() {
        fun words(t: String) = JSONObject().put("stop_reason", "end_turn").put("usage", JSONObject().put("input_tokens", 700).put("output_tokens", 40)).put("content", JSONArray().put(JSONObject().put("type", "text").put("text", t)))
        val r = run(words("CALM: an empty room"), words("LOOK: water on the floor")); runBlocking { assertNull(r.mind.peek("q", "a bang")); assertEquals("water on the floor", r.mind.peek("q", "a bang")) }
        assertFalse(r.asked[0].has("tools")); assertEquals(2 * (700 * .1 + 40 * .5) / 1e4, r.cents, 1e-9)
    }
    @Test fun strongerMindForAWhile() { val r = run(call("think_harder", """{"question":"?"}"""), *Array(9) { call("examine") }, call("rest")); r.go(); assertEquals(listOf("claude-haiku-5-5") + List(8) { "claude-sonnet-5-6" } + List(2) { "claude-haiku-5-5" }, r.asked.map { it.getString("model") }) }
    @Test fun exactWorkNeedsABetterMind() {
        val r = run(call("look"), call("pick_up"), call("pick_up"), call("think_harder"), call("look"), call("rest")); r.go()
        assertEquals(listOf("claude-haiku-5-5", "claude-haiku-5-5", "claude-sonnet-5-6", "claude-sonnet-5-6", "claude-opus-5-6", "claude-opus-5-6"), r.asked.map { it.getString("model") })
        assertEquals("the first try is not carried out", listOf("look", "pick_up", "think_harder", "look", "rest"), r.body.used)
        assertFalse("notes of another model stay out", r.asked[2].getJSONArray("messages").toString().contains("\"thinking\"")); assertTrue(r.asked[3].getJSONArray("messages").toString().contains("\"thinking\""))
    }
    @Test fun dangerStartsCarefully() { val r = run(call("rest")); runBlocking { r.mind.think("smoke", careful = true) {} }; assertEquals("claude-sonnet-5-6", r.asked[0].getString("model")) }
    @Test fun stopsWhenTold() { val r = run(call("go"), call("go"), call("go")); r.during = { if (it == 2) r.mind.stop() }; assertEquals(End.STOPPED, r.go()); assertEquals("the second movement never starts", listOf("go"), r.body.used) }
    @Test fun stopsAtTheBudget() { val r = run(call("look"), call("look"), call("look"), limit = 0); assertEquals(End.BUDGET, r.go()); assertTrue(r.asked.isEmpty()) }
    @Test fun hearsWordsWhileBusy() { val r = run(call("look"), call("rest")); r.during = { if (it == 1) r.mind.hear("come here") }; r.go(); assertTrue(r.asked[1].getJSONArray("messages").getJSONObject(2).toString().contains("come here")) }
    @Test fun plainWordsAreSpoken() { val r = run(JSONObject("""{"stop_reason":"end_turn","content":[{"type":"text","text":"Hello!"}]}""")); assertEquals(End.RESTED, r.go()); assertEquals(listOf("Hello!"), r.body.spoken) }
    @Test fun incompleteCallGoesBack() { val r = run(call("say"), call("rest")); assertEquals(End.RESTED, r.go()); assertTrue(r.asked[1].toString().contains("incomplete")) }
    @Test fun oldPicturesAreDroppedTogether() {
        val r = run(*Array(22) { call("look") }, call("rest")); r.go(); val n = r.asked.map { Regex("\"type\":\"image\"").findAll(it.toString()).count() }
        assertEquals((1..20).toList() + listOf(Mind.KEEP, 5, 6), n)
    }
    @Test fun oneMarkForTheCache() {
        val r = run(call("look"), call("look"), call("rest")); r.go()
        for (a in r.asked) { val m = a.getJSONArray("messages"); assertEquals(1, Regex("cache_control").findAll(m.toString()).count()); assertTrue(m.getJSONObject(m.length() - 1).toString().contains("cache_control")) }
    }
    @Test fun troubleEndsTheThought() { val m = Mind({ throw BrainException(Trouble.NETWORK, "x") }, FakeBody(), Budget({ "" }, { "" to 0.0 }, { _, _ -> }), "", JSONArray()) { 100 }; assertEquals(End.TROUBLE, runBlocking { m.think("") {} }); assertEquals(Trouble.NETWORK, m.trouble); assertFalse(m.busy) }

    /** Every tool the mind is offered is one the body knows. */
    @Test fun toolsAreKnown() {
        val source = File("src/main/java/io/github/madmin27/housecaretaker/mind/RobotBody.kt").readText(); val a = JSONArray(asset("tools.json"))
        for (i in 0 until a.length()) assertTrue(a.getJSONObject(i).getString("name"), source.contains("\"" + a.getJSONObject(i).getString("name") + "\""))
    }
}
