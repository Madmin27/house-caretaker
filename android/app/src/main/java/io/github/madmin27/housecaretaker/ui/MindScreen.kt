package io.github.madmin27.housecaretaker.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import io.github.madmin27.housecaretaker.Caretaker
import io.github.madmin27.housecaretaker.R
import io.github.madmin27.housecaretaker.mind.Eyes
import io.github.madmin27.housecaretaker.mind.Trouble

/** What the robot sees, what the phone recognises in it, and what the mind is thinking. */
@Composable
fun MindScreen(c: Caretaker, eyes: Eyes, close: () -> Unit) {
    val o by c.settings.options.collectAsStateWithLifecycle()
    val picture by eyes.picture.collectAsStateWithLifecycle()
    val glance by eyes.glance.collectAsStateWithLifecycle()
    val log by c.thinker.log.collectAsStateWithLifecycle()
    val trouble by c.thinker.trouble.collectAsStateWithLifecycle()
    val over by c.thinker.overBudget.collectAsStateWithLifecycle()
    DisposableEffect(Unit) { eyes.wanted = true; onDispose { eyes.wanted = false } }

    Row(Modifier.fillMaxSize().padding(20.dp), horizontalArrangement = Arrangement.spacedBy(20.dp)) {
        Box(Modifier.fillMaxHeight().aspectRatio(4f / 3f, matchHeightConstraintsFirst = true), contentAlignment = Alignment.Center) {
            val p = picture
            if (p == null) Text(text(if (o.mind) R.string.mind_no_camera else R.string.mind_off), color = Color.Gray)
            else {
                Image(p.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.FillBounds)
                Canvas(Modifier.fillMaxSize()) {
                    for (t in glance.things) drawRect(Color(0xFF7DE8FF), Offset(t.left * size.width, t.top * size.height), Size((t.right - t.left) * size.width, (t.bottom - t.top) * size.height), style = Stroke(3f))
                }
            }
        }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Row(Modifier.fillMaxWidth(), Arrangement.SpaceBetween, Alignment.CenterVertically) {
                Text(text(R.string.tab_mind), color = Color.White, fontSize = 22.sp)
                OutlinedButton(close) { Text(text(R.string.close)) }
            }
            if (glance.things.isNotEmpty()) Text(glance.things.take(5).joinToString { it.name }, color = Color(0xFF7DE8FF), fontSize = 14.sp)
            if (o.mind && !c.thinker.keys.present) Text(text(R.string.mind_no_key), color = Color(0xFFFFB454))
            trouble?.let { Text(text(when (it) { Trouble.KEY -> R.string.mind_bad_key; Trouble.NETWORK -> R.string.mind_no_net; Trouble.BUSY -> R.string.mind_busy; Trouble.OTHER -> R.string.mind_error }), color = Color(0xFFFFB454)) }
            if (over) Text(text(R.string.mind_over), color = Color(0xFFFFB454))
            LazyColumn(verticalArrangement = Arrangement.spacedBy(4.dp)) { items(log) { Text(it, color = Color.LightGray, fontSize = 13.sp) } }
        }
    }
}
