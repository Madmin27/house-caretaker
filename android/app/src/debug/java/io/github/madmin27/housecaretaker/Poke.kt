package io.github.madmin27.housecaretaker

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import io.github.madmin27.housecaretaker.mind.Wake
import kotlinx.coroutines.MainScope
import kotlinx.coroutines.launch

/** Plays the board in the test on the emulator: puts the phone to sleep and wakes it with a sound. */
class Poke : BroadcastReceiver() {
    override fun onReceive(c: Context, i: Intent) {
        val k = (c.applicationContext as App).caretaker
        if (i.getStringExtra("do") == "sleep") MainScope().launch { k.sleeper.nap(force = true) } else k.thinker.wake(Wake.SOUND, "test")
    }
}
