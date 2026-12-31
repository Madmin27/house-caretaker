package io.github.madmin27.housecaretaker.mind

import io.github.madmin27.housecaretaker.link.*
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.roundToInt
import kotlin.math.sqrt
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.withTimeoutOrNull
import org.json.JSONObject

/** What the body needs from the rest of the app. */
interface Household {
    val language: String
    val mayDrive: Boolean
    suspend fun speak(text: String)                              // returns when the words are spoken
    suspend fun listen(): String?
    suspend fun tellOwner(text: String, urgent: Boolean, picture: Boolean): Boolean
    suspend fun sharpPicture(): ByteArray?
    val air: String?                                              // report of the dust sensor
}

/** Carries out the tools of assets/mind/tools.json. The board checks every movement again. Tried out in simulation/mind_world.py. */
class RobotBody(
    private val link: RobotLink, private val eyes: () -> Eyes?, private val senses: Senses, private val memory: Memory, private val place: Place,
    private val m: Measures, private val house: Household,
) : Body {
    private val floor = Floor(m)
    private var pan = 0; private var tilt = 0
    private val holding = mutableSetOf<String>()
    private val state get() = link.state.value

    override suspend fun see() = Outcome(report(), eyes()?.jpeg())
    override suspend fun say(text: String) = house.speak(text)

    private fun report(): String {
        val s = state; val g = eyes()?.glance?.value; val up = s?.upperReady == true
        val out = mutableListOf<String>()
        out += "time: " + SimpleDateFormat("EEE d MMM HH:mm", Locale.ENGLISH).format(Date())
        out += "where: %.2f m ahead and %.2f m left of where you started, heading %d deg (estimated)".format(Locale.ROOT, place.x, place.y, wrap(Math.toDegrees(place.heading)).roundToInt())
        out += "looking: pan $pan, tilt $tilt" + if (eyes()?.jpeg() == null) ". Your camera is off, you see nothing" else ""
        if (g != null && g.things.isNotEmpty()) out += "your phone recognises (it can be wrong): " + g.things.take(8).joinToString { it.words() }
        out += "ahead: " + when { s == null -> "unknown"; s.frontMm == Protocol.NO_READING -> "no reading"; s.frontMm in 1..1199 -> "something ${s.frontMm / 10} cm in front of your wheels"; else -> "nothing within 1.2 m" }
        out += "wheels: " + when {
            s == null -> "no connection to your body: you can only look, listen and speak"
            !house.mayDrive -> "the owner has not allowed you to drive or move. You may only look, listen and speak"
            s.fault != Fault.NONE -> "FAULT ${s.fault}: a person must look at you"
            s.charging -> "charging, you stay here"
            s.batteryEmpty -> "battery too low to drive"
            s.cliff -> "allowed, stopped by a drop ahead"
            s.obstacle -> "allowed, stopped by an obstacle"
            else -> "allowed"
        }
        if (s != null) {
            out += if (up) "hands: " + listOf("left", "right").joinToString { "$it ${if (it in holding) "closed on something?" else "empty"}" } + ". Your eye is at your ${if (senses.eyeAtRight) "right" else "left"} end: you can see your ${if (senses.eyeAtRight) "right" else "left"} hand when it is folded, not the other one"
            else "waist and arms: switched off. A person must fold the arms and start them on the drive screen. Your head still tilts"
            out += "battery: " + if (s.batteryUnknown) "unknown" else "${s.batteryPercent} %"
        }
        senses.lux?.let { out += "light: " + when { it < 5 -> "dark"; it < 60 -> "dim"; else -> "bright" } }
        house.air?.let { out += "air: $it" }
        if (senses.bumped(5000)) out += "you were just bumped or moved"
        out += "language: ${house.language}"
        memory.all().takeIf { it.isNotEmpty() }?.let { n -> out += "you remember: " + n.joinToString("; ") { "[${it.number}] ${it.text}" + if (it.x != null) " (at %.1f m ahead, %.1f m left)".format(Locale.ROOT, it.x, it.y) else "" } }
        return out.joinToString("\n")
    }

    private fun wrap(d: Double) = ((d + 180) % 360 + 360) % 360 - 180
    private suspend fun after(text: String) = Outcome((if (text.isEmpty()) "done" else text) + "\n" + report(), eyes()?.jpeg())

    // ---------------------------------------------------------------- movements
    private suspend fun move(c: Command): MoveState? {
        val n = link.send(c) ?: return null
        return withTimeoutOrNull(25_000) { link.state.first { it == null || it.seq == n && it.move != MoveState.RUNNING } }?.move
    }
    private suspend fun upper(c: Command): Boolean {
        if (link.send(c) == null) return false
        delay(250)
        val s = withTimeoutOrNull(15_000) { link.state.first { it == null || !it.upperMoving } } ?: return false
        return !s.upperRefused
    }
    private suspend fun waist(d: Int): Boolean = (abs(d - pan) < 1 || upper(Command.Waist(d))).also { if (it) pan = d }
    private suspend fun head(d: Int) { link.send(Command.Head(d)); tilt = d; delay(450) }

    private class Driven(val text: String, val complete: Boolean)
    private suspend fun drive(turn: Double, mm: Double): Driven {
        if (state?.upperReady == true && pan != 0 && !waist(0)) return Driven("your waist did not turn back, so you did not drive", false)
        val said = mutableListOf<String>()
        if (abs(turn) >= 1) {
            val h = place.heading; move(Command.Turn(turn.roundToInt())); delay(200)
            val got = Math.toDegrees(place.heading - h); said += "turned ${got.roundToInt()} of ${turn.roundToInt()} deg"
            if (senses.yaw != null && abs(got - turn) > 6) return Driven(said[0] + ", then something held a wheel, so you did not drive. There may be a thing right beside you: back off first", false)      // never drive in a direction nobody chose
        }
        if (abs(mm) >= 5) {
            val x = place.x; val y = place.y; val r = move(Command.Go(mm.roundToInt().coerceIn(-300, 1000))); delay(150)
            val got = sqrt((place.x - x) * (place.x - x) + (place.y - y) * (place.y - y)) * 100; val s = state
            said += "drove ${got.roundToInt()} of ${(abs(mm) / 10).roundToInt()} cm" + (if (mm < 0) " backwards" else "") + if (r == MoveState.DONE) "" else ", then the board stopped you: " + when {
                s == null -> "the connection broke"; s.cliff -> "a drop ahead"; s.obstacle -> "an obstacle"; s.fault != Fault.NONE -> "fault ${s.fault}"
                s.reverseLimit -> "you may not drive further back without having seen the way"; else -> "something held the wheels"
            }
        }
        return Driven(said.joinToString().ifEmpty { "stayed where you are" }, true)
    }

    private fun view() = View(pan.toDouble(), tilt.toDouble(), senses.pitch(), senses.roll(), eyes()?.fovV ?: 54.0, eyes()?.aspect() ?: (4.0 / 3), senses.eyeAtRight)

    /** The thing lies at [s]. Drives beside it, aims with the waist and uses the hand. */
    private suspend fun reach(s: Spot, up: Boolean, side: Side, name: String, width: Double, across: Double): String {
        val sign = if (side == Side.LEFT) 1 else -1; val forward = if (up) m.gripForward else m.dropForward
        val want = floor.hand(if (up) m.reachPan else DROP_PAN, forward)
        val beside = if (up) want.left else max(want.left, 112 + across / 2)         // a box stays clear of the wheel, the hand comes over its near half
        val way = floor.beside(s, want.ahead, sign * beside)
        if (way == null || way.drive < -290) return "too close: drive back a little and point at it again"
        val x = place.x; val y = place.y; val h = place.heading
        val r = drive(way.turn, way.drive); if (!r.complete) return r.text
        var left = 0.0; var off = 0.0; var angle = DROP_PAN
        for (n in 0..2) {                                                            // where the thing is now, from what wheels and gyro say
            val dx = (place.x - x) * 1000; val dy = (place.y - y) * 1000
            val q = floor.moved(s, dx * kotlin.math.cos(h) + dy * kotlin.math.sin(h), -dx * kotlin.math.sin(h) + dy * kotlin.math.cos(h), place.heading - h)
            if (up) angle = floor.aim(sign * q.left, forward)
            left = q.ahead - floor.hand(angle, forward).ahead; off = sign * q.left - floor.hand(angle, forward).left
            if (abs(left) > 5 && n < 2 && state?.fault == Fault.NONE) { move(Command.Go(left.roundToInt().coerceIn(-100, 100))); delay(150) }
        }
        if (abs(left) > if (up) 25 else 45) return r.text + "; did not get there, so the arm stayed as it is"
        if (up && abs(off) > 15) return r.text + "; you came past too far to the side, so the arm stayed as it is: drive back a little and point at it again"
        val ok = waist((sign * angle).roundToInt()) && upper(Command.Arm(side, Pose.LIFT)) && (!up || upper(Command.Hand(side, 100))) && upper(Command.Arm(side, if (up) Pose.REACH else Pose.DROP))
        if (!ok) return r.text + "; the board refused the arm"
        if (up) {
            upper(Command.Hand(side, Floor.opening(width))); upper(Command.Arm(side, Pose.LIFT)); holding += name; head(-10)
            return r.text + "; lowered the hand, closed it and lifted it"
        }
        upper(Command.Hand(side, 100)); delay(600); upper(Command.Arm(side, Pose.LIFT)); upper(Command.Arm(side, Pose.REST)); holding -= name
        return r.text + "; opened the hand"
    }

    override suspend fun use(tool: String, input: JSONObject): Outcome {
        fun side() = if (input.getString("side") == "left") Side.LEFT else Side.RIGHT
        when (tool) {                                                                // these need no body
            "say" -> { house.speak(input.getString("text")); return Outcome("said") }
            "ask" -> { house.speak(input.getString("text")); return Outcome(house.listen()?.let { "you heard: \"$it\"" } ?: "nobody answered") }
            "tell_owner" -> return Outcome(if (house.tellOwner(input.getString("text"), input.optBoolean("urgent"), input.optBoolean("picture"))) "sent" else "NOT sent: messages are switched off or there is no internet. Say it aloud")
            "remember" -> { val here = input.optBoolean("here"); memory.remember(input.getString("text"), if (here) place.x else null, if (here) place.y else null); return Outcome("remembered") }
            "forget" -> return Outcome(if (memory.forget(input.getInt("number"))) "forgotten" else "there is no such number")
            "think_harder" -> return Outcome("the stronger mind takes over", harder = true)
            "rest" -> return Outcome("resting", rest = input.optInt("minutes", 0))
            "examine" -> return Outcome("the sharp picture", house.sharpPicture() ?: return after("the camera gave no sharp picture"))
        }
        val s = state ?: return after("you have no connection to your body")
        if (!house.mayDrive) return after("the owner has not allowed you to move")
        if (tool == "look") {
            val t = input.getInt("tilt").coerceIn(-10, 30); val p = input.getInt("pan").coerceIn(-88, 88); head(t)
            return after(if (!s.upperReady && p != 0) "your waist is switched off: use go to turn" else if (p == pan || waist(p)) "" else "refused by the board")
        }
        if (tool == "go") return after(drive(input.getInt("turn").coerceIn(-180, 180).toDouble(), input.getInt("forward").coerceIn(-30, 60) * 10.0).text)
        if (tool == "go_to") {
            val q = floor.spot(input.getDouble("x"), input.getDouble("y"), view()) ?: return after("that point is not on the floor, or it is too far away: point at where the thing touches the floor")
            val way = (q.distance - m.front - input.optInt("stop_before", 15).coerceAtLeast(5) * 10).coerceIn(-300.0, 1000.0)
            return after("that point is about ${(q.distance / 10).roundToInt()} cm away, ${q.bearing.roundToInt()} deg to your left; " + drive(q.bearing, way).text)
        }
        if (!s.upperReady) return after("your arms are switched off. A person must fold them and start them on the drive screen")
        val name = input.getString("side")
        return when (tool) {
            "arm" -> after(if (upper(Command.Arm(side(), Pose.valueOf(input.getString("pose").uppercase(Locale.ROOT))))) "" else "refused by the board")
            "hand" -> { val o = input.getInt("open"); val ok = upper(Command.Hand(side(), o)); if (ok && o > 50) holding -= name; after(if (ok) "" else "refused by the board") }
            "pick_up", "put_down" -> {
                val up = tool == "pick_up"; val width = input.optDouble("width", 3.0).coerceIn(1.0, 4.4) * 10; val height = if (up) minOf(width, 40.0) / 2 else input.optInt("height").coerceIn(0, 11) * 10.0
                val q = floor.spot(input.getDouble("x"), input.getDouble("y"), view(), height) ?: return after("that point is not on the floor: point at the thing itself")
                if (q.distance > if (up) 440 else 620) after("too far for a good aim (${(q.distance / 10).roundToInt()} cm); " + drive(q.bearing, q.distance - if (up) 330 else 480).text + ". Point at it again")
                else after(reach(q, up, side(), name, width, input.optInt("across", 30) * 10.0))
            }
            else -> after("no such tool")
        }
    }

    /** Turns towards something the robot noticed, before any thinking. Degrees to the left. */
    suspend fun glanceTo(bearing: Int) {
        if (state?.upperReady != true || !house.mayDrive || holding.isNotEmpty()) return
        waist(bearing.coerceIn(-80, 80))
    }
    /** Keeps somebody in the middle of the picture. [x] from 0 to 1. */
    suspend fun follow(x: Float) {
        val off = (.5 - x) * (eyes()?.fovV ?: 54.0) * (eyes()?.aspect() ?: 1.33)
        if (abs(off) > 9) glanceTo((pan + off * .8).roundToInt())
    }

    private companion object { const val DROP_PAN = 50.0 }
}
