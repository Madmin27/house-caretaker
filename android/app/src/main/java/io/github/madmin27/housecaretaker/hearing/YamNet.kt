package io.github.madmin27.housecaretaker.hearing

import android.content.Context
import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.tensorflow.lite.Interpreter

/** Google's YAMNet: 521 kinds of sound. It runs on the phone, nothing is sent. The licence is in assets/yamnet-notice.txt. */
class YamNet(context: Context) : SoundModel, AutoCloseable {
    private val net = Interpreter(
        context.assets.open("yamnet.tflite").use { it.readBytes() }.let { b -> ByteBuffer.allocateDirect(b.size).order(ByteOrder.nativeOrder()).apply { put(b); rewind() } },
        Interpreter.Options().setNumThreads(2),
    )
    private val out = Array(1) { FloatArray(CLASSES) }

    init {
        check(net.getInputTensor(0).numElements() == SoundModel.SAMPLES && net.getOutputTensor(0).numElements() == CLASSES) { "unexpected sound model" }
    }

    override fun scores(samples: FloatArray): FloatArray { net.run(samples, out); return out[0] }
    override fun close() = net.close()

    private companion object { const val CLASSES = 521 }
}
