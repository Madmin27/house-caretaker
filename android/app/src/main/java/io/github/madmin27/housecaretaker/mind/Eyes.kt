package io.github.madmin27.housecaretaker.mind

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Matrix
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraManager
import android.os.Build
import android.os.PowerManager
import android.os.SystemClock
import android.util.Log
import android.util.Size
import android.view.Surface
import androidx.activity.ComponentActivity
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.core.resolutionselector.ResolutionStrategy
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.core.content.ContextCompat
import java.io.ByteArrayOutputStream
import java.util.concurrent.Executors
import kotlin.math.atan
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/** What the phone notices by itself, several times per second and without the internet. */
data class Glance(val things: List<Thing> = emptyList(), val moving: Zone? = null, val at: Long = 0)

/** Keeps the camera open while the app is in front. Everything here stays on the phone; a picture is handed out only when the mind asks. */
class Eyes(private val activity: ComponentActivity, private val senses: Senses, private val still: () -> Boolean) {
    private val worker = Executors.newSingleThreadExecutor()
    private var use: ImageAnalysis? = null
    private var detector: Detector? = null
    private val motion = Motion()
    private var stillSince = 0L
    private var nextLook = 0L
    private var nextFind = 0L
    private var things = emptyList<Thing>()
    @Volatile private var newest: Bitmap? = null
    @Volatile var wanted = false                          // the screen shows the picture

    private val _glance = MutableStateFlow(Glance())
    private val _picture = MutableStateFlow<Bitmap?>(null)
    val glance: StateFlow<Glance> = _glance
    val picture: StateFlow<Bitmap?> = _picture
    val open get() = use != null

    /** Vertical field of view for pictures in the shape 4:3. */
    val fovV: Double by lazy {
        runCatching {
            val m = activity.getSystemService(Context.CAMERA_SERVICE) as CameraManager
            val c = m.cameraIdList.map { m.getCameraCharacteristics(it) }.first { it.get(CameraCharacteristics.LENS_FACING) == CameraCharacteristics.LENS_FACING_FRONT }
            val s = c.get(CameraCharacteristics.SENSOR_INFO_PHYSICAL_SIZE)!!; val f = c.get(CameraCharacteristics.LENS_INFO_AVAILABLE_FOCAL_LENGTHS)!!.first()
            val high = minOf(minOf(s.width, s.height), maxOf(s.width, s.height) * .75f)
            Math.toDegrees(2 * atan(high / (2.0 * f))).also { check(it in 25.0..100.0) }
        }.getOrDefault(54.0)
    }

    fun start() {
        if (use != null || activity.checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) return
        val f = ProcessCameraProvider.getInstance(activity)
        f.addListener({
            if (use != null) return@addListener
            try {
                val a = ImageAnalysis.Builder().setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888).setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                    .setResolutionSelector(ResolutionSelector.Builder().setResolutionStrategy(ResolutionStrategy(Size(640, 480), ResolutionStrategy.FALLBACK_RULE_CLOSEST_HIGHER_THEN_LOWER)).build()).build()
                a.setAnalyzer(worker, ::frame)
                f.get().bindToLifecycle(activity, CameraSelector.DEFAULT_FRONT_CAMERA, a)
                use = a
            } catch (e: Exception) { Log.w(TAG, "no camera: ${e.message}") }
        }, ContextCompat.getMainExecutor(activity))
    }

    fun stop() {
        val a = use ?: return
        use = null; a.clearAnalyzer()
        runCatching { ProcessCameraProvider.getInstance(activity).get().unbind(a) }
        newest = null; _picture.value = null; _glance.value = Glance()
        worker.execute { detector?.close(); detector = null; motion.reset(); things = emptyList() }
    }

    private fun hot(): Boolean = Build.VERSION.SDK_INT >= 29 && (activity.getSystemService(PowerManager::class.java)?.currentThermalStatus ?: 0) >= PowerManager.THERMAL_STATUS_SEVERE

    private fun frame(p: ImageProxy) {
        p.use {
            val now = SystemClock.elapsedRealtime()
            if (now < nextLook) return
            nextLook = now + if (hot()) 1000 else 180
            @Suppress("DEPRECATION") val turn = activity.windowManager.defaultDisplay.rotation
            senses.eyeAtRight = turn != Surface.ROTATION_270
            use?.targetRotation = turn
            val raw = p.toBitmap(); val r = p.imageInfo.rotationDegrees
            val b = if (r == 0) raw else Bitmap.createBitmap(raw, 0, 0, raw.width, raw.height, Matrix().apply { postRotate(r.toFloat()) }, false)
            newest = b
            if (wanted) _picture.value = b
            if (!still()) { stillSince = now; motion.reset() }
            val zone = if (now - stillSince > 900) motion.feed(grey(b)) else null
            if (now >= nextFind) {
                nextFind = now + if (hot()) 3000 else 600
                try { val d = detector ?: Detector(activity).also { detector = it; Log.i(TAG, "object model ready") }; things = d.find(b) } catch (e: Exception) { Log.w(TAG, "object model: ${e.message}"); nextFind = now + 60_000 }
            }
            _glance.value = Glance(things, zone, now)
        }
    }

    private fun grey(b: Bitmap): FloatArray {
        val s = Bitmap.createScaledBitmap(b, 32, 24, true); val p = IntArray(32 * 24); s.getPixels(p, 0, 32, 0, 0, 32, 24)
        return FloatArray(p.size) { ((p[it] shr 16 and 255) * .3f + (p[it] shr 8 and 255) * .59f + (p[it] and 255) * .11f) }
    }

    /** The newest picture, or null when the camera is closed. */
    fun jpeg(): ByteArray? = newest?.let { b -> ByteArrayOutputStream().also { b.compress(Bitmap.CompressFormat.JPEG, 75, it) }.toByteArray() }
    fun aspect(): Double = newest?.let { it.width.toDouble() / it.height } ?: (4.0 / 3)

    private companion object { const val TAG = "Eyes" }
}
