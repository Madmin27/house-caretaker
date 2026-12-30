package io.github.madmin27.housecaretaker.voice

import java.util.Locale

/** What a spoken sentence asks for. */
sealed interface Request {
    data object Stop : Request
    data class Go(val mm: Int) : Request
    data class Turn(val degrees: Int) : Request           // positive = to the robot's left
    data class Look(val degrees: Int) : Request           // positive = up
    data object Photo : Request
    data object Battery : Request
    data object Time : Request
    data object Hello : Request
    data object Help : Request
    data class Watch(val on: Boolean) : Request
    data class Away(val on: Boolean) : Request            // the last person leaves, or somebody is back
    data class Light(val on: Boolean) : Request
}

/** Understands a small set of English and Turkish commands. Works on text, offline. */
object Commands {
    private val tr = Locale.forLanguageTag("tr")

    fun parse(text: String, turkish: Boolean): Request? {
        val words = text.lowercase(if (turkish) tr else Locale.ENGLISH)
            .replace(Regex("(\\d)([a-zçğıöşü°])"), "$1 $2")
            .split(Regex("[^\\p{L}\\d.,°]+")).map { it.trim('.', ',') }.filter { it.isNotEmpty() }
        return if (turkish) turkish(words) else english(words)
    }

    private fun english(w: List<String>): Request? {
        fun has(vararg x: String) = w.any { it in x }
        if (has("stop", "halt", "freeze") && !has("watching", "guarding")) return Request.Stop
        val back = has("back", "backward", "backwards", "reverse")
        return when {
            has("leaving", "goodbye", "bye") -> Request.Away(true)
            (has("home") && has("i'm", "i", "we", "we're", "am", "are")) && !has("go") -> Request.Away(false)
            has("photo", "picture", "snapshot") -> Request.Photo
            has("battery", "charge") -> Request.Battery
            has("time", "clock") -> Request.Time
            has("watch", "watching", "guard", "guarding") -> Request.Watch(!has("stop", "end", "off", "finish"))
            has("light", "lights") -> Request.Light(!has("off"))
            has("look", "head") && has("up") -> Request.Look(25)
            has("look", "head") && has("down") -> Request.Look(-10)
            has("look", "head") && has("ahead", "straight", "forward") -> Request.Look(0)
            has("turn", "rotate", "spin", "left", "right") && (has("left") || has("right") || has("around")) ->
                Request.Turn(if (has("around")) 180 else angle(w, EN) * if (has("left")) 1 else -1)
            back && has("go", "move", "come", "drive", "reverse", "backward", "backwards") -> Request.Go(-distance(w, EN).coerceAtMost(300))
            has("forward", "forwards", "ahead") -> Request.Go(distance(w, EN))
            has("help") || has("can") && has("do") -> Request.Help
            has("hello", "hi", "hey") -> Request.Hello
            else -> null
        }
    }

    private fun turkish(w: List<String>): Request? {
        fun has(vararg x: String) = w.any { it in x }
        fun starts(vararg x: String) = w.any { k -> x.any(k::startsWith) }
        if (has("dur", "durun", "dursana", "stop", "durur")) return Request.Stop
        return when {
            has("çıkıyorum", "çıkıyoruz", "gidiyorum", "gidiyoruz") || has("hoşça", "hoşçakal") -> Request.Away(true)
            has("geldim", "geldik", "evdeyim", "evdeyiz") -> Request.Away(false)
            starts("fotoğraf", "resim", "resmi") || has("foto") -> Request.Photo
            has("pil", "pilin", "batarya", "bataryan", "şarj", "şarjın") -> Request.Battery
            has("saat") -> Request.Time
            starts("nöbet") -> Request.Watch(!starts("bitir", "bırak", "kapat", "sonlandır"))
            starts("ışı", "lamba") -> Request.Light(!starts("kapat", "söndür"))
            starts("yukarı") -> Request.Look(25)
            starts("aşağı") -> Request.Look(-10)
            has("düz", "karşıya", "önüne") && starts("bak") -> Request.Look(0)
            (has("arkanı", "arkana", "arkaya") && starts("dön")) || has("geri") && starts("dön") -> Request.Turn(180)
            starts("sol", "sağ") && !starts("sağol") && (starts("dön", "sola", "sağa")) -> Request.Turn(angle(w, TR) * if (starts("sol")) 1 else -1)
            starts("geri") -> Request.Go(-distance(w, TR).coerceAtMost(300))
            starts("ileri", "ilerle") -> Request.Go(distance(w, TR))
            has("yardım") || starts("yapabil") -> Request.Help
            has("merhaba", "selam", "hey") -> Request.Hello
            else -> null
        }
    }

    // ---- numbers
    private val EN = mapOf("half" to .5, "one" to 1.0, "a" to 1.0, "two" to 2.0, "three" to 3.0, "four" to 4.0, "five" to 5.0, "ten" to 10.0, "twenty" to 20.0,
        "thirty" to 30.0, "forty" to 40.0, "fifty" to 50.0, "sixty" to 60.0, "ninety" to 90.0, "hundred" to 100.0)
    private val TR = mapOf("yarım" to .5, "bir" to 1.0, "iki" to 2.0, "üç" to 3.0, "dört" to 4.0, "beş" to 5.0, "on" to 10.0, "yirmi" to 20.0,
        "otuz" to 30.0, "kırk" to 40.0, "elli" to 50.0, "altmış" to 60.0, "doksan" to 90.0, "yüz" to 100.0)

    private fun number(w: List<String>, names: Map<String, Double>, unit: (String) -> Boolean): Double? {
        val u = w.indexOfFirst(unit)
        if (u <= 0) return null
        val value = { s: String -> s.replace(',', '.').toDoubleOrNull() ?: names[s] }
        val last = value(w[u - 1]) ?: return null
        val before = if (u > 1) value(w[u - 2]) else null
        return if (before != null && before >= 10 && last < 10 && before % 10 == 0.0) before + last else last      // "forty five"
    }

    /** Millimetres, 300 when not said. The board accepts one metre at most. */
    private fun distance(w: List<String>, names: Map<String, Double>): Int {
        val cm = number(w, names) { it == "cm" || it.startsWith("santi") || it.startsWith("centi") }
        val m = number(w, names) { it == "m" || it.startsWith("metre") || it.startsWith("meter") }
        val mm = cm?.times(10) ?: m?.times(1000) ?: 300.0
        return mm.coerceIn(20.0, 1000.0).toInt()
    }

    private fun angle(w: List<String>, names: Map<String, Double>): Int =
        (number(w, names) { it == "°" || it.startsWith("derece") || it.startsWith("degree") } ?: 90.0).coerceIn(5.0, 180.0).toInt()
}
