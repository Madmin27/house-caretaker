package io.github.madmin27.housecaretaker.ui

import android.Manifest
import android.content.Context
import android.content.res.Configuration
import android.os.Build
import android.os.Bundle
import android.view.MotionEvent
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.lifecycleScope
import io.github.madmin27.housecaretaker.App
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Texts in the language chosen for the robot, which may differ from the language of the phone. */
val LocalText = staticCompositionLocalOf<Context> { error("missing") }

@Composable fun text(id: Int, vararg args: Any): String = LocalText.current.getString(id, *args)

enum class Screen { FACE, DRIVE, SETTINGS }

class MainActivity : ComponentActivity() {
    private val caretaker get() = (application as App).caretaker
    private val camera = Camera(this)
    private var dim: Job? = null
    private val ask = registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { caretaker.resumeWatch() }

    override fun onCreate(saved: Bundle?) {
        super.onCreate(saved)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        WindowCompat.setDecorFitsSystemWindows(window, false)
        WindowInsetsControllerCompat(window, window.decorView).apply {
            hide(WindowInsetsCompat.Type.systemBars())
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
        caretaker.link.start()
        if (saved == null) ask.launch(permissions())
        setContent {
            val o by caretaker.settings.options.collectAsStateWithLifecycle()
            val base = LocalContext.current
            val local = remember(o.language) { base.createConfigurationContext(Configuration(base.resources.configuration).apply { setLocale(o.locale) }) }
            var screen by remember { mutableStateOf(Screen.FACE) }
            MaterialTheme(colorScheme = darkColorScheme(primary = Color(0xFF7DE8FF), background = Color.Black, surface = Color(0xFF10141C))) {
                CompositionLocalProvider(LocalText provides local) {
                    Box(Modifier.fillMaxSize().background(Color.Black)) {
                        when (screen) {
                            Screen.FACE -> FaceScreen(caretaker) { screen = it }
                            Screen.DRIVE -> DriveScreen(caretaker) { screen = Screen.FACE }
                            Screen.SETTINGS -> SettingsScreen(caretaker) { screen = Screen.FACE }
                        }
                    }
                }
            }
            BackHandler(screen != Screen.FACE) { screen = Screen.FACE }
        }
    }

    private fun permissions() = buildList {
        add(Manifest.permission.RECORD_AUDIO)
        add(Manifest.permission.CAMERA)
        if (Build.VERSION.SDK_INT >= 31) { add(Manifest.permission.BLUETOOTH_SCAN); add(Manifest.permission.BLUETOOTH_CONNECT) }
        else { add(Manifest.permission.ACCESS_FINE_LOCATION); add(Manifest.permission.ACCESS_COARSE_LOCATION) }
        if (Build.VERSION.SDK_INT >= 33) add(Manifest.permission.POST_NOTIFICATIONS)
    }.toTypedArray()

    override fun onResume() {
        super.onResume()
        caretaker.photos.camera = camera::take
        caretaker.resumeWatch()
        bright()
    }

    override fun onPause() {
        caretaker.link.drive(null)
        caretaker.photos.camera = null
        super.onPause()
    }

    override fun dispatchTouchEvent(e: MotionEvent): Boolean { bright(); return super.dispatchTouchEvent(e) }

    /** Full brightness for two minutes, then dim: the face is on all day. */
    private fun bright() {
        if (window.attributes.screenBrightness != WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE) brightness(WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE)
        dim?.cancel()
        dim = lifecycleScope.launch { delay(120_000); brightness(.08f) }
    }

    private fun brightness(v: Float) { window.attributes = window.attributes.apply { screenBrightness = v } }
}
