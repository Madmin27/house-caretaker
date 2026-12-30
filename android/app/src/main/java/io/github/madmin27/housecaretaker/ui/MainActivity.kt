package io.github.madmin27.housecaretaker.ui

import android.Manifest
import android.content.Context
import android.content.res.Configuration
import android.os.Build
import android.os.Bundle
import android.os.PowerManager
import android.provider.Settings as SystemSettings
import android.net.Uri
import android.content.Intent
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
import io.github.madmin27.housecaretaker.mind.Eyes
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.launch

/** Texts in the language chosen for the robot, which may differ from the language of the phone. */
val LocalText = staticCompositionLocalOf<Context> { error("missing") }

@Composable fun text(id: Int, vararg args: Any): String = LocalText.current.getString(id, *args)

enum class Screen { FACE, MIND, DRIVE, SETTINGS }

class MainActivity : ComponentActivity() {
    private val caretaker get() = (application as App).caretaker
    private val camera = Camera(this)
    private val eyes by lazy { Eyes(this, caretaker.thinker.senses) { caretaker.thinker.still } }
    private var watching: Job? = null
    private var dim: Job? = null
    private val ask = registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { caretaker.resumeWatch(); if (caretaker.settings.options.value.mind) eyes.start() }

    override fun onCreate(saved: Bundle?) {
        super.onCreate(saved)
        if (Build.VERSION.SDK_INT >= 27) setShowWhenLocked(true)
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
                            Screen.MIND -> MindScreen(caretaker, eyes) { screen = Screen.FACE }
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
        caretaker.thinker.senses.start()
        caretaker.thinker.eyes = eyes
        if (!caretaker.sleeper.awake.value) caretaker.sleeper.rouse(120)                     // somebody pressed the button of the phone
        watching = lifecycleScope.launch {
            launch { combine(caretaker.settings.options, caretaker.sleeper.awake) { o, a -> o.mind && a }.distinctUntilChanged().collect { if (it) eyes.start() else eyes.stop() } }      // the camera is open only while the mind is on and awake
            launch { caretaker.sleeper.awake.collect { if (it) { window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); bright() } else { window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); dim?.cancel(); brightness(.01f) } } }
            launch { caretaker.thinker.lamp.collect { if (it) { dim?.cancel(); brightness(1f) } else if (caretaker.sleeper.awake.value) bright() } }
        }
        stayReachable()
        caretaker.resumeWatch()
        bright()
    }

    override fun onPause() {
        if (caretaker.sleeper.awake.value) caretaker.stop()                                  // when the phone falls asleep the robot stands still already
        caretaker.photos.camera = null
        watching?.cancel()
        caretaker.thinker.eyes = null
        eyes.stop()
        caretaker.thinker.senses.stop()
        super.onPause()
    }

    /** Without this exception Android delays the messages of a sleeping phone. Asked once per start, only for the watch. */
    private var asked = false
    @android.annotation.SuppressLint("BatteryLife")
    private fun stayReachable() {
        val o = caretaker.settings.options.value
        if (asked || !o.watch || getSystemService(PowerManager::class.java).isIgnoringBatteryOptimizations(packageName)) return
        asked = true
        runCatching { startActivity(Intent(SystemSettings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:$packageName"))) }
    }

    override fun dispatchTouchEvent(e: MotionEvent): Boolean { caretaker.sleeper.rouse(120); bright(); return super.dispatchTouchEvent(e) }

    /** Full brightness for two minutes, then dim: the face is on all day. */
    private fun bright() {
        if (window.attributes.screenBrightness != WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE) brightness(WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE)
        dim?.cancel()
        dim = lifecycleScope.launch { delay(120_000); brightness(.08f) }
    }

    private fun brightness(v: Float) { window.attributes = window.attributes.apply { screenBrightness = v } }
}
