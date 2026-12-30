package io.github.madmin27.housecaretaker.link

import java.util.UUID

/** Messages between the phone and the board. The same definitions are in firmware/lib/core/protocol.h and docs/protocol.md. */
object Protocol {
    const val VERSION = 4
    val SERVICE: UUID = UUID.fromString("7a1e0001-5c3b-4e0a-9d42-6f1c8b2d9e10")
    val COMMAND: UUID = UUID.fromString("7a1e0002-5c3b-4e0a-9d42-6f1c8b2d9e10")
    val STATE: UUID = UUID.fromString("7a1e0003-5c3b-4e0a-9d42-6f1c8b2d9e10")
    val HEARD: UUID = UUID.fromString("7a1e0004-5c3b-4e0a-9d42-6f1c8b2d9e10")
    const val STATE_SIZE = 20
    const val NOTHING_IN_RANGE = 8190
    const val NO_READING = 0xFFFF
}

enum class LightMode { AUTO, SOLID, BREATHE, ALARM }
enum class Side { LEFT, RIGHT }                      // the robot's own left and right
enum class Pose { REST, LIFT, REACH, DROP, RAISE }
enum class Upper { OFF, ON, PARK }
enum class MoveState { IDLE, RUNNING, DONE, ABORTED }
enum class Fault { NONE, STALL, ENCODER, TIPPED, UNKNOWN }

sealed interface Command {
    /** Has to be repeated at least every 0.5 s, or the board stops by itself. */
    data class Drive(val mmPerS: Int, val mradPerS: Int) : Command
    data object Stop : Command
    data class Head(val degrees: Int) : Command
    data class Light(val mode: LightMode, val r: Int = 0, val g: Int = 0, val b: Int = 0) : Command
    data class Go(val mm: Int) : Command
    data class Turn(val degrees: Int) : Command
    data object ClearFault : Command
    data class Arm(val side: Side, val pose: Pose) : Command
    data class Hand(val side: Side, val percentOpen: Int) : Command
    data class Waist(val degrees: Int) : Command          // positive = to the robot's left
    data class UpperBody(val mode: Upper) : Command

    /** Backs slowly onto the charging dock behind the robot, or leaves it. */
    data class Dock(val enter: Boolean) : Command

    /** Sent while nothing else is: the board stops every movement after one second of silence. */
    data object KeepAlive : Command

    /** The phone goes to sleep and the board keeps watch. Every other command ends the rest. */
    data object Rest : Command

    fun encode(seq: Int): ByteArray {
        fun frame(op: Int, vararg rest: Int) = byteArrayOf(op.toByte(), seq.toByte(), *ByteArray(rest.size) { rest[it].toByte() })
        fun two(op: Int, a: Int, b: Int): ByteArray {
            val x = a.coerceIn(-32768, 32767)
            val y = b.coerceIn(-32768, 32767)
            return frame(op, x, x shr 8, y, y shr 8)
        }
        return when (this) {
            is Drive -> two(1, mmPerS, mradPerS)
            Stop -> frame(2)
            is Head -> frame(3, degrees.coerceIn(-128, 127))
            is Light -> frame(4, mode.ordinal, r, g, b)
            is Go -> two(5, mm, 0)
            is Turn -> two(5, 0, degrees * 10)
            ClearFault -> frame(6)
            is Arm -> frame(7, side.ordinal, pose.ordinal)
            is Hand -> frame(8, side.ordinal, percentOpen.coerceIn(0, 100))
            is Waist -> frame(9, degrees.coerceIn(-88, 88))
            is UpperBody -> frame(10, mode.ordinal)
            KeepAlive -> frame(11)
            Rest -> frame(13)
            is Dock -> frame(12, if (enter) 1 else 0)
        }
    }
}

data class RobotState(
    val seq: Int,
    val flags: Int,
    val batteryMv: Int,
    val batteryPercent: Int,
    val headDegrees: Int,
    val frontMm: Int,
    val cliffLeftMm: Int,
    val cliffRightMm: Int,
    val speedMmS: Int,
    val turnMradS: Int,
    val move: MoveState,
    val fault: Fault,
) {
    private fun has(bit: Int) = flags shr bit and 1 == 1
    val obstacle get() = has(0)
    val cliff get() = has(2)
    val sensorFault get() = has(3)
    val batteryLow get() = has(4) && !batteryUnknown
    val batteryEmpty get() = has(5) && !batteryUnknown
    val charging get() = has(6)
    val driving get() = has(7)
    val reverseLimit get() = has(8)
    val batteryUnknown get() = has(11)
    val upperReady get() = has(12)
    val upperMoving get() = has(13)
    val upperParked get() = has(14)
    val upperRefused get() = has(15)

    companion object {
        /** Returns null for a message of another protocol version or size. */
        fun decode(d: ByteArray): RobotState? {
            if (d.size != Protocol.STATE_SIZE || d[0].toInt() != Protocol.VERSION) return null
            fun u8(i: Int) = d[i].toInt() and 0xFF
            fun u16(i: Int) = u8(i) or (u8(i + 1) shl 8)
            fun i16(i: Int) = u16(i).toShort().toInt()
            return RobotState(
                seq = u8(1), flags = u16(2), batteryMv = u16(4), batteryPercent = u8(6), headDegrees = d[7].toInt(),
                frontMm = u16(8), cliffLeftMm = u16(10), cliffRightMm = u16(12), speedMmS = i16(14), turnMradS = i16(16),
                move = MoveState.entries.getOrElse(u8(18)) { MoveState.ABORTED },
                fault = Fault.entries.getOrElse(u8(19)) { Fault.UNKNOWN },
            )
        }
    }
}

enum class BoardSound { NOTHING, ALARM, CRYING, MICROPHONE_SILENT, SOUND, MOTION, SMOKE }

/**
 * What the board noticed with its own microphones and sensors. [number] changes with every new event.
 * [bearing] in degrees to the robot's left. [dust] is PM2.5 in micrograms per cubic metre.
 */
data class BoardHeard(val sound: BoardSound, val number: Int, val listening: Boolean, val secondsAgo: Int, val bearing: Int? = null, val dust: Int? = null) {
    companion object {
        fun decode(d: ByteArray): BoardHeard? {
            if (d.size != 9) return null
            fun u8(i: Int) = d[i].toInt() and 0xFF
            fun u16(i: Int) = u8(i) or (u8(i + 1) shl 8)
            return BoardHeard(BoardSound.entries.getOrNull(u8(0)) ?: return null, u8(1), u8(2) == 1, u16(3), u16(5).toShort().toInt().takeIf { it != 0x7FFF }, u16(7).takeIf { it != 0xFFFF })
        }
    }
}
