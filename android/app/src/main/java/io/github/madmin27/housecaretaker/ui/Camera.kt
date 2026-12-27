package io.github.madmin27.housecaretaker.ui

import android.Manifest
import android.content.pm.PackageManager
import android.util.Log
import androidx.activity.ComponentActivity
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.core.content.ContextCompat
import java.io.File
import kotlin.coroutines.resume
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

/** Takes one picture with the camera above the face. The camera is on only for that second. */
class Camera(private val activity: ComponentActivity) {
    private val one = Mutex()

    suspend fun take(file: File): Boolean = one.withLock {
        withContext(Dispatchers.Main) {
            if (activity.checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) return@withContext false
            try {
                val provider = provider()
                val capture = ImageCapture.Builder().setJpegQuality(85).build()
                try {
                    provider.bindToLifecycle(activity, CameraSelector.DEFAULT_FRONT_CAMERA, capture)
                    delay(900)                                     // exposure settles
                    shoot(capture, file)
                } finally {
                    provider.unbind(capture)
                }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Log.w("Camera", "no picture: ${e.message}")
                false
            }
        }
    }

    private suspend fun provider(): ProcessCameraProvider = suspendCancellableCoroutine { c ->
        val f = ProcessCameraProvider.getInstance(activity)
        f.addListener({ c.resumeWith(runCatching { f.get() }) }, ContextCompat.getMainExecutor(activity))
    }

    private suspend fun shoot(capture: ImageCapture, file: File): Boolean = suspendCancellableCoroutine { c ->
        capture.takePicture(
            ImageCapture.OutputFileOptions.Builder(file).build(), ContextCompat.getMainExecutor(activity),
            object : ImageCapture.OnImageSavedCallback {
                override fun onImageSaved(r: ImageCapture.OutputFileResults) { if (c.isActive) c.resume(true) }
                override fun onError(e: ImageCaptureException) { Log.w("Camera", "no picture: ${e.message}"); if (c.isActive) c.resume(false) }
            },
        )
    }
}
