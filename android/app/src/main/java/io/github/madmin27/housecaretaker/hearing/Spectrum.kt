package io.github.madmin27.housecaretaker.hearing

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

/** Power spectrum of one Hann-windowed frame. [size] must be a power of two. */
class Spectrum(val size: Int) {
    private val window = FloatArray(size) { (0.5 - 0.5 * cos(2 * PI * it / size)).toFloat() }
    private val cosT = FloatArray(size / 2) { cos(2 * PI * it / size).toFloat() }
    private val sinT = FloatArray(size / 2) { sin(2 * PI * it / size).toFloat() }
    private val re = FloatArray(size)
    private val im = FloatArray(size)
    val power = FloatArray(size / 2)

    fun compute(x: FloatArray): FloatArray {
        run(x) { window[it] }
        for (i in power.indices) power[i] = re[i] * re[i] + im[i] * im[i]
        return power
    }

    /** Real part of the Fourier transform of [x], without a window. The array is reused by the next call. */
    fun transform(x: FloatArray): FloatArray { run(x) { 1f }; return re }

    private inline fun run(x: FloatArray, weight: (Int) -> Float) {
        val bits = Integer.numberOfTrailingZeros(size)
        for (i in 0 until size) {
            val j = Integer.reverse(i) ushr (32 - bits)
            re[j] = x[i] * weight(i)
            im[j] = 0f
        }
        var half = 1
        while (half < size) {
            val step = size / (2 * half)
            var i = 0
            while (i < size) {
                for (k in 0 until half) {
                    val c = cosT[k * step]
                    val s = -sinT[k * step]
                    val a = i + k
                    val b = a + half
                    val tr = re[b] * c - im[b] * s
                    val ti = re[b] * s + im[b] * c
                    re[b] = re[a] - tr; im[b] = im[a] - ti
                    re[a] += tr; im[a] += ti
                }
                i += 2 * half
            }
            half *= 2
        }
    }
}
