package io.github.madmin27.housecaretaker.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import io.github.madmin27.housecaretaker.Caretaker
import io.github.madmin27.housecaretaker.R
import io.github.madmin27.housecaretaker.link.*
import java.util.Locale

/** For trying the motors and sensors. The robot drives only while a finger is on the pad. */
@Composable
fun DriveScreen(c: Caretaker, close: () -> Unit) {
    val status by c.link.status.collectAsStateWithLifecycle()
    val robot by c.link.state.collectAsStateWithLifecycle()
    var head by remember { mutableFloatStateOf(0f) }
    DisposableEffect(Unit) { onDispose { c.link.drive(null) } }

    Row(Modifier.fillMaxSize().padding(24.dp), horizontalArrangement = Arrangement.spacedBy(28.dp), verticalAlignment = Alignment.CenterVertically) {
        Pad(Modifier.fillMaxHeight().aspectRatio(1f)) { p ->
            c.link.drive(p?.let { Command.Drive((-it.y * 250).toInt(), (-it.x * 1500).toInt()) })
        }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(linkText(status), color = Color.White, fontSize = 18.sp)
            robot?.let { s ->
                Text(if (s.batteryUnknown) text(R.string.battery_unknown) else text(R.string.battery_line, s.batteryPercent, String.format(Locale.ROOT, "%.1f", s.batteryMv / 1000f)), color = Color.LightGray)
                val ahead = when { s.frontMm == Protocol.NO_READING -> "?"; s.frontMm >= Protocol.NOTHING_IN_RANGE -> text(R.string.clear_ahead); else -> text(R.string.cm, s.frontMm / 10) }
                Text(text(R.string.front_line, ahead), color = Color.LightGray)
                c.problem(s)?.let { Text(it, color = Color(0xFFFFB454)) }
                if (s.fault != Fault.NONE) OutlinedButton({ c.link.send(Command.ClearFault) }) { Text(text(R.string.clear_fault)) }
            }
            Text(text(R.string.head) + "  ${head.toInt()}°", color = Color.LightGray)
            Slider(head, { head = it }, valueRange = -10f..30f, onValueChangeFinished = { c.link.send(Command.Head(head.toInt())) })
            robot?.let { s ->
                Text(text(if (s.upperReady) R.string.arms_on else R.string.arms_off), color = Color.Gray, fontSize = 13.sp)
                OutlinedButton({ c.link.send(Command.UpperBody(if (s.upperReady) Upper.PARK else Upper.ON)) }, enabled = !s.upperMoving) { Text(text(if (s.upperReady) R.string.arms_park else R.string.arms_start)) }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Button({ c.link.send(Command.Stop) }, colors = ButtonDefaults.buttonColors(containerColor = Color(0xFFD32F2F), contentColor = Color.White)) { Text(text(R.string.stop), fontSize = 20.sp) }
                OutlinedButton(close) { Text(text(R.string.close)) }
            }
        }
    }
}

/** Reports -1..1 on both axes while touched, and null on release. */
@Composable
private fun Pad(modifier: Modifier, onMove: (Offset?) -> Unit) {
    var knob by remember { mutableStateOf<Offset?>(null) }
    val move by rememberUpdatedState(onMove)
    Canvas(
        modifier.background(Color(0xFF10141C), CircleShape).pointerInput(Unit) {
            fun at(p: Offset): Offset {
                val r = size.width / 2f
                val v = Offset((p.x - r) / r, (p.y - r) / r)
                val d = v.getDistance()
                return if (d < .12f) Offset.Zero else if (d > 1f) v / d else v
            }
            awaitEachGesture {
                val down = awaitFirstDown()
                try {
                    var p = at(down.position)
                    knob = p; move(p)
                    while (true) {
                        val change = awaitPointerEvent().changes.firstOrNull { it.id == down.id } ?: break
                        if (!change.pressed) break
                        change.consume()
                        p = at(change.position)
                        knob = p; move(p)
                    }
                } finally {
                    knob = null; move(null)
                }
            }
        },
    ) {
        val r = size.width / 2
        drawCircle(Color(0xFF7DE8FF), r * .2f, center + (knob ?: Offset.Zero) * (r * .8f), alpha = if (knob == null) .4f else 1f)
    }
}
