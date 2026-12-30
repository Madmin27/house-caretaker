package io.github.madmin27.housecaretaker.ui

import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import io.github.madmin27.housecaretaker.Caretaker
import io.github.madmin27.housecaretaker.Mood
import io.github.madmin27.housecaretaker.R
import io.github.madmin27.housecaretaker.link.LinkStatus
import kotlin.random.Random
import kotlinx.coroutines.delay

@Composable
fun FaceScreen(c: Caretaker, open: (Screen) -> Unit) {
    val mood by c.mood.collectAsStateWithLifecycle()
    val caption by c.caption.collectAsStateWithLifecycle()
    val speaking by c.speaker.speaking.collectAsStateWithLifecycle()
    val status by c.link.status.collectAsStateWithLifecycle()
    val robot by c.link.state.collectAsStateWithLifecycle()

    val awake by c.sleeper.awake.collectAsStateWithLifecycle()
    val lamp by c.thinker.lamp.collectAsStateWithLifecycle()
    var closed by remember { mutableStateOf(false) }
    var glance by remember { mutableStateOf(Offset.Zero) }              // also moves the picture around, against screen burn-in
    LaunchedEffect(Unit) {
        while (true) {
            delay(Random.nextLong(2200, 6000)); closed = true; delay(120); closed = false
            if (Random.nextInt(3) == 0) glance = Offset(Random.nextFloat() * 2 - 1, Random.nextFloat() * 2 - 1)
        }
    }
    val open01 by animateFloatAsState(if (closed || !awake) .06f else 1f, tween(90), label = "blink")
    val look by animateOffsetAsState(glance, tween(500), label = "look")
    val pulse = if (mood == Mood.ALERT || mood == Mood.LISTENING || speaking) {
        rememberInfiniteTransition(label = "pulse").animateFloat(0f, 1f, infiniteRepeatable(tween(260), RepeatMode.Reverse), label = "pulse").value
    } else 0f

    Box(Modifier.fillMaxSize().clickable(remember { MutableInteractionSource() }, null) { c.listen() }) {
        if (lamp) Canvas(Modifier.fillMaxSize()) { drawRect(Color.White) }          // light for the camera in a dark room
        else Canvas(Modifier.fillMaxSize()) { face(mood, open01, look, pulse, speaking) }

        Text(
            caption.ifEmpty { if (status == LinkStatus.CONNECTED) "" else linkText(status) },
            Modifier.align(Alignment.BottomCenter).padding(horizontal = 120.dp, vertical = 14.dp),
            color = Color.White.copy(alpha = .75f), fontSize = 18.sp, textAlign = TextAlign.Center,
        )
        Row(Modifier.align(Alignment.TopEnd).padding(8.dp)) {
            val away = c.settings.options.collectAsStateWithLifecycle().value.away
            TextButton({ c.settings.update { it.copy(away = !away) } }) { Text(text(if (away) R.string.tab_away else R.string.tab_home), color = if (away) Color(0xFFFFB454) else Color.White.copy(alpha = .35f)) }
            TextButton({ open(Screen.MIND) }) { Text(text(R.string.tab_mind), color = Color.White.copy(alpha = .35f)) }
            TextButton({ open(Screen.DRIVE) }) { Text(text(R.string.tab_remote), color = Color.White.copy(alpha = .35f)) }
            TextButton({ open(Screen.SETTINGS) }) { Text(text(R.string.tab_settings), color = Color.White.copy(alpha = .35f)) }
        }
        val o by c.settings.options.collectAsStateWithLifecycle()
        if (o.mind && awake) Canvas(Modifier.align(Alignment.BottomStart).padding(18.dp).size(12.dp)) { drawCircle(Color(0xFF66FF99)) }      // the camera is on
        robot?.takeIf { it.batteryLow || it.charging }?.let {
            Text("${it.batteryPercent} %", Modifier.align(Alignment.TopStart).padding(20.dp), color = if (it.charging) Color(0xFF7CFFB0) else Color(0xFFFFB454), fontSize = 16.sp)
        }
    }
}

@Composable
fun linkText(s: LinkStatus) = text(
    when (s) {
        LinkStatus.SEARCHING -> R.string.link_searching
        LinkStatus.CONNECTING -> R.string.link_connecting
        LinkStatus.PAIRING -> R.string.link_pairing
        LinkStatus.CONNECTED -> R.string.link_connected
        LinkStatus.NO_PERMISSION -> R.string.link_no_permission
        LinkStatus.BLUETOOTH_OFF -> R.string.link_bluetooth_off
        LinkStatus.WRONG_VERSION -> R.string.link_version
    },
)

private fun DrawScope.face(mood: Mood, open: Float, look: Offset, pulse: Float, speaking: Boolean) {
    val u = size.height / 100f
    val color = when (mood) {
        Mood.ALERT -> Color(1f, .25f + .3f * pulse, .15f)
        Mood.WORRIED -> Color(0xFFFFB454)
        else -> Color(0xFF9CEBFF)
    }
    val middle = Offset(size.width / 2 + look.x * 5 * u, size.height * .44f + look.y * 3 * u)
    val high = when (mood) { Mood.LISTENING -> 36f + 3 * pulse; Mood.ALERT -> 38f; Mood.THINKING -> 20f; else -> 32f } * u * open
    val wide = (if (mood == Mood.ALERT) 24f else 21f) * u
    for (side in intArrayOf(-1, 1)) {
        val e = middle + Offset(side * 32 * u, 0f)
        drawRoundRect(color, e - Offset(wide / 2, high / 2), Size(wide, high), CornerRadius(minOf(wide, high) * .42f))
        if (mood == Mood.WORRIED || mood == Mood.ALERT) {               // brows
            rotate(side * 14f, e - Offset(0f, 27 * u)) { drawLine(color, e - Offset(10 * u, 27 * u), e - Offset(-10 * u, 27 * u), 3.2f * u, StrokeCap.Round) }
        }
    }
    val m = middle + Offset(0f, 30 * u)
    when {
        speaking -> drawOval(color, m - Offset(8 * u, (2 + 5 * pulse) * u), Size(16 * u, (4 + 10 * pulse) * u))
        mood == Mood.ALERT -> drawOval(color, m - Offset(6 * u, 6 * u), Size(12 * u, 12 * u), style = Stroke(3 * u))
        mood == Mood.THINKING -> drawLine(color, m - Offset(7 * u, 0f), m + Offset(7 * u, 0f), 3 * u, StrokeCap.Round)
        else -> {
            val bend = if (mood == Mood.WORRIED) -7 * u else 8 * u
            drawPath(Path().apply { moveTo(m.x - 12 * u, m.y); quadraticTo(m.x, m.y + bend, m.x + 12 * u, m.y) }, color, style = Stroke(3.2f * u, cap = StrokeCap.Round))
        }
    }
}
