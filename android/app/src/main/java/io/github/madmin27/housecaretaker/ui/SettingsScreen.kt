package io.github.madmin27.housecaretaker.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import io.github.madmin27.housecaretaker.Caretaker
import io.github.madmin27.housecaretaker.Options
import io.github.madmin27.housecaretaker.R
import kotlinx.coroutines.launch

@Composable
fun SettingsScreen(c: Caretaker, close: () -> Unit) {
    val o by c.settings.options.collectAsStateWithLifecycle()
    val scope = rememberCoroutineScope()
    var photos by remember { mutableIntStateOf(c.photos.all().size) }
    var sent by remember { mutableStateOf<Boolean?>(null) }
    fun set(f: (Options) -> Options) = c.settings.update(f)

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).imePadding().padding(horizontal = 48.dp, vertical = 20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Row(Modifier.fillMaxWidth(), Arrangement.SpaceBetween, Alignment.CenterVertically) {
            Text(text(R.string.tab_settings), color = Color.White, fontSize = 24.sp)
            OutlinedButton(close) { Text(text(R.string.close)) }
        }
        Option(text(R.string.settings_watch), text(R.string.settings_watch_note), o.watch) { c.watch(it) }
        Option(text(R.string.settings_sleep), text(R.string.settings_sleep_note), o.sleep) { v -> set { it.copy(sleep = v) } }
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(text(R.string.settings_language), color = Color.White, modifier = Modifier.weight(1f))
            FilterChip(o.turkish, { set { it.copy(language = "tr") } }, { Text("Türkçe") })
            FilterChip(!o.turkish, { set { it.copy(language = "en") } }, { Text("English") })
        }
        Option(text(R.string.settings_online_speech), text(R.string.settings_online_speech_note), o.onlineSpeech) { v -> set { it.copy(onlineSpeech = v) } }

        HorizontalDivider()
        Option(text(R.string.settings_mind), text(R.string.settings_mind_note), o.mind) { v -> set { it.copy(mind = v) } }
        if (o.mind) {
            var key by remember { mutableStateOf("") }
            var saved by remember { mutableStateOf(c.thinker.keys.present) }
            OutlinedTextField(
                key, { key = it.trim() }, Modifier.fillMaxWidth(), label = { Text(text(if (saved) R.string.settings_key_saved else R.string.settings_key)) }, singleLine = true, visualTransformation = PasswordVisualTransformation(),
                trailingIcon = { TextButton({ c.thinker.keys.save(key); saved = c.thinker.keys.present; key = "" }) { Text(text(if (key.isEmpty() && saved) R.string.settings_key_delete else R.string.settings_key_save)) } },
            )
            Option(text(R.string.settings_mind_drives), text(R.string.settings_mind_drives_note), o.mindDrives) { v -> set { it.copy(mindDrives = v) } }
            Choice(text(R.string.settings_mind_budget), listOf(50, 100, 300, 1000), o.mindCents, { "$%.2f".format(it / 100f) }) { v -> set { it.copy(mindCents = v) } }
            Choice(text(R.string.settings_curious), listOf(0, 15, 30, 60), o.curious, { if (it == 0) c.text(R.string.settings_curious_never) else c.text(R.string.settings_minutes, it) }) { v -> set { it.copy(curious = v) } }
            OutlinedButton({ c.thinker.memory.clear() }) { Text(text(R.string.settings_forget_memory)) }
        }

        HorizontalDivider()
        Option(text(R.string.settings_push), text(R.string.settings_push_note), o.push) { v -> set { it.copy(push = v, topic = it.topic.ifEmpty { c.settings.newTopic() }) } }
        if (o.push) {
            OutlinedTextField(o.server, { v -> set { it.copy(server = v.trim()) } }, Modifier.fillMaxWidth(), label = { Text(text(R.string.settings_server)) }, singleLine = true, isError = !o.server.startsWith("https://"))
            OutlinedTextField(
                o.topic, { v -> set { it.copy(topic = v.trim()) } }, Modifier.fillMaxWidth(), label = { Text(text(R.string.settings_topic)) }, singleLine = true, isError = !Options.TOPIC.matches(o.topic),
                trailingIcon = { TextButton({ set { it.copy(topic = c.settings.newTopic()) } }) { Text(text(R.string.settings_new_topic)) } },
            )
            Option(text(R.string.settings_push_photo), text(R.string.settings_push_photo_note), o.pushPhoto) { v -> set { it.copy(pushPhoto = v) } }
            Option(text(R.string.settings_heartbeat), null, o.heartbeat) { v -> set { it.copy(heartbeat = v) } }
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                val hello = c.text(R.string.say_hello)
                OutlinedButton({ sent = null; scope.launch { sent = c.notifier.away(o, hello, false) } }, enabled = o.pushReady) { Text(text(R.string.settings_test)) }
                sent?.let { Text(text(if (it) R.string.settings_test_ok else R.string.settings_test_failed), color = Color.LightGray) }
            }
        }

        HorizontalDivider()
        Text(text(R.string.settings_photos), color = Color.LightGray)
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            OutlinedButton({ c.photos.deleteAll(); photos = 0 }, enabled = photos > 0) { Text(text(R.string.settings_delete_photos, photos)) }
            OutlinedButton({ c.link.forget() }) { Text(text(R.string.settings_forget)) }
        }
    }
}

@Composable
private fun Option(title: String, note: String?, on: Boolean, change: (Boolean) -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(16.dp)) {
        Column(Modifier.weight(1f)) {
            Text(title, color = Color.White)
            if (note != null) Text(note, color = Color.Gray, fontSize = 13.sp)
        }
        Switch(on, change)
    }
}

@Composable
private fun Choice(title: String, values: List<Int>, now: Int, name: (Int) -> String, change: (Int) -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(title, color = Color.White, modifier = Modifier.weight(1f))
        for (v in values) FilterChip(v == now, { change(v) }, { Text(name(v)) })
    }
}
