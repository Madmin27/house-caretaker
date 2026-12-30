package io.github.madmin27.housecaretaker

import io.github.madmin27.housecaretaker.voice.*
import org.junit.Assert.*
import org.junit.Test

class CommandsTest {
    private fun en(s: String) = Commands.parse(s, false)
    private fun tr(s: String) = Commands.parse(s, true)

    @Test fun english() {
        assertEquals(Request.Go(300), en("Go forward"))
        assertEquals(Request.Go(500), en("move forward 50 cm"))
        assertEquals(Request.Go(500), en("move forward half a meter".replace(" a ", " ")))
        assertEquals(Request.Go(1000), en("drive forward 5 meters"))
        assertEquals(Request.Go(-300), en("go back one meter"))
        assertEquals(Request.Turn(90), en("turn left"))
        assertEquals(Request.Turn(-45), en("turn right forty five degrees"))
        assertEquals(Request.Turn(180), en("turn around"))
        assertEquals(Request.Look(25), en("look up"))
        assertEquals(Request.Stop, en("please stop now"))
        assertEquals(Request.Watch(false), en("stop watching"))
        assertEquals(Request.Watch(true), en("start watching"))
        assertEquals(Request.Light(false), en("turn the lights off"))
        assertEquals(Request.Photo, en("take a picture"))
        assertEquals(Request.Battery, en("how is your battery"))
        assertEquals(Request.Away(true), en("I'm leaving")); assertEquals(Request.Away(false), en("I'm home")); assertNull(en("go home"))
        assertNull(en("the weather is nice"))
    }

    @Test fun turkish() {
        assertEquals(Request.Go(300), tr("İleri git"))
        assertEquals(Request.Go(400), tr("40 santim ileri git"))
        assertEquals(Request.Go(400), tr("kırk santim ileri git"))
        assertEquals(Request.Go(500), tr("yarım metre ilerle"))
        assertEquals(Request.Go(-300), tr("geri gel"))
        assertEquals(Request.Turn(90), tr("sola dön"))
        assertEquals(Request.Turn(-45), tr("sağa kırk beş derece dön"))
        assertEquals(Request.Turn(180), tr("arkanı dön"))
        assertEquals(Request.Look(25), tr("yukarı bak"))
        assertEquals(Request.Look(-10), tr("aşağıya bak"))
        assertEquals(Request.Stop, tr("Dur"))
        assertEquals(Request.Battery, tr("pil durumu nasıl"))
        assertEquals(Request.Watch(true), tr("nöbete başla"))
        assertEquals(Request.Watch(false), tr("nöbeti bitir"))
        assertEquals(Request.Light(true), tr("ışığı aç"))
        assertEquals(Request.Light(false), tr("IŞIKLARI KAPAT"))
        assertEquals(Request.Photo, tr("fotoğraf çek"))
        assertEquals(Request.Time, tr("saat kaç"))
        assertEquals(Request.Away(true), tr("Ben çıkıyorum")); assertEquals(Request.Away(false), tr("Biz geldik"))
        assertNull(tr("bugün hava güzel")); assertNull(tr("sağol"))
    }
}
