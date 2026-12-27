package io.github.madmin27.housecaretaker

import android.app.Application

class App : Application() {
    val caretaker by lazy { Caretaker(this) }
}
