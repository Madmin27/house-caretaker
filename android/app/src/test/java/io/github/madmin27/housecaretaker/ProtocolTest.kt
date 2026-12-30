package io.github.madmin27.housecaretaker

import io.github.madmin27.housecaretaker.link.*
import org.junit.Assert.*
import org.junit.Test

class ProtocolTest {
    private fun hex(b: ByteArray) = b.joinToString("") { "%02x".format(it) }

    @Test fun commandsMatchTheDocument() {
        assertEquals("010938ff6400", hex(Command.Drive(-200, 100).encode(9)))
        assertEquals("02ff", hex(Command.Stop.encode(255)))
        assertEquals("0301f6", hex(Command.Head(-10).encode(1)))
        assertEquals("040203ff5a00", hex(Command.Light(LightMode.ALARM, 255, 90, 0).encode(2)))
        assertEquals("0500f4010000", hex(Command.Go(500).encode(256)))
        assertEquals("05000000" + "7cfc", hex(Command.Turn(-90).encode(0)))
        assertEquals("0607", hex(Command.ClearFault.encode(7)))
        assertEquals("07010102", hex(Command.Arm(Side.RIGHT, Pose.REACH).encode(1)))
        assertEquals("08020064", hex(Command.Hand(Side.LEFT, 150).encode(2)))
        assertEquals("0903d3", hex(Command.Waist(-45).encode(3)))
        assertEquals("0a0402", hex(Command.UpperBody(Upper.PARK).encode(4)))
        assertEquals("0b05", hex(Command.KeepAlive.encode(5)))
        assertEquals("0c0601", hex(Command.Dock(true).encode(6)))
    }

    @Test fun decodesState() {
        val d = ByteArray(20)
        d[0] = Protocol.VERSION.toByte(); d[1] = 5; d[2] = 0x44; d[4] = 0x2C; d[5] = 0x33; d[6] = 70; d[7] = -10; d[8] = 0xFE.toByte(); d[9] = 0x1F
        d[10] = 0xFF.toByte(); d[11] = 0xFF.toByte(); d[14] = 0x9C.toByte(); d[15] = 0xFF.toByte(); d[18] = 2; d[19] = 1
        val s = RobotState.decode(d)!!
        assertEquals(13100, s.batteryMv); assertEquals(-10, s.headDegrees); assertEquals(-100, s.speedMmS)
        assertEquals(Protocol.NOTHING_IN_RANGE, s.frontMm); assertEquals(Protocol.NO_READING, s.cliffLeftMm)
        assertTrue(s.cliff); assertTrue(s.charging); assertFalse(s.obstacle)
        assertEquals(MoveState.DONE, s.move); assertEquals(Fault.STALL, s.fault)
    }

    @Test fun rejectsOtherVersionsAndSizes() {
        assertNull(RobotState.decode(ByteArray(20))); assertNull(RobotState.decode(ByteArray(19) { 1 }))
        val d = ByteArray(20); d[0] = Protocol.VERSION.toByte(); d[18] = 99; d[19] = 99
        assertEquals(Fault.UNKNOWN, RobotState.decode(d)!!.fault)
    }

    @Test fun whatTheBoardHeard() {
        assertEquals(BoardHeard(BoardSound.CRYING, 3, true, 300), BoardHeard.decode(byteArrayOf(2, 3, 1, 44, 1, -1, 127, -1, -1)))
        assertEquals(BoardHeard(BoardSound.SOUND, 4, true, 0, -40, 12), BoardHeard.decode(byteArrayOf(4, 4, 1, 0, 0, -40, -1, 12, 0)))
        assertNull(BoardHeard.decode(ByteArray(5))); assertNull(BoardHeard.decode(byteArrayOf(9, 1, 1, 0, 0, 0, 0, 0, 0)))
    }
}
