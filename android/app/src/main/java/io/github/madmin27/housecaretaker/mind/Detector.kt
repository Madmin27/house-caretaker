package io.github.madmin27.housecaretaker.mind

import android.content.Context
import android.graphics.Bitmap
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.zip.ZipInputStream
import org.tensorflow.lite.Interpreter

/** Something recognised in the picture. All values from 0 to 1, measured from the top left corner. */
data class Thing(val name: String, val score: Float, val left: Float, val top: Float, val right: Float, val bottom: Float) {
    val x get() = (left + right) / 2
    val size get() = (right - left) * (bottom - top)
    fun words(): String = "$name (${when { x < .36f -> "left"; x > .64f -> "right"; else -> "middle" }}, ${when { size > .25f -> "near"; size < .03f -> "small or far" else -> "" }})".replace(", )", ")")
}

/** Google's EfficientDet-Lite0: 80 everyday kinds of things, on the phone. The licence is in assets/efficientdet-notice.txt. */
class Detector(context: Context) : AutoCloseable {
    private val bytes = context.assets.open("efficientdet.tflite").use { it.readBytes() }
    private val names = labels(bytes)
    private val net = Interpreter(ByteBuffer.allocateDirect(bytes.size).order(ByteOrder.nativeOrder()).apply { put(bytes); rewind() }, Interpreter.Options().setNumThreads(2))
    private val input = ByteBuffer.allocateDirect(SIDE * SIDE * 3).order(ByteOrder.nativeOrder())
    private val pixels = IntArray(SIDE * SIDE)
    private val scores = Array(1) { FloatArray(25) }
    private val boxes = Array(1) { Array(25) { FloatArray(4) } }
    private val count = FloatArray(1)
    private val kinds = Array(1) { FloatArray(25) }

    fun find(b: Bitmap, least: Float = .45f): List<Thing> {
        val s = Bitmap.createScaledBitmap(b, SIDE, SIDE, true)
        s.getPixels(pixels, 0, SIDE, 0, 0, SIDE, SIDE)
        if (s !== b) s.recycle()
        input.rewind()
        for (p in pixels) { input.put((p shr 16).toByte()); input.put((p shr 8).toByte()); input.put(p.toByte()) }
        input.rewind()
        net.runForMultipleInputsOutputs(arrayOf<Any>(input), mapOf<Int, Any>(0 to scores, 1 to boxes, 2 to count, 3 to kinds))
        return (0 until 25).filter { scores[0][it] >= least }.map { i -> boxes[0][i].let { (t, l, bo, r) -> Thing(names.getOrElse(kinds[0][i].toInt()) { "thing" }, scores[0][i], l.coerceIn(0f, 1f), t.coerceIn(0f, 1f), r.coerceIn(0f, 1f), bo.coerceIn(0f, 1f)) } }
    }

    override fun close() = net.close()

    private companion object {
        const val SIDE = 320

        /** The list of names is stored behind the model, as an uncompressed zip entry. */
        fun labels(b: ByteArray): List<String> {
            val sign = byteArrayOf(0x50, 0x4B, 3, 4)
            for (i in b.size - 30 downTo 0) if (b[i] == sign[0] && b[i + 1] == sign[1] && b[i + 2] == sign[2] && b[i + 3] == sign[3])
                return ZipInputStream(b.inputStream(i, b.size - i)).use { z -> z.nextEntry; z.readBytes().decodeToString().lines().filter { it.isNotBlank() } }
            return emptyList()
        }
    }
}
