package io.github.madmin27.housecaretaker.link

import android.Manifest
import android.annotation.SuppressLint
import android.bluetooth.*
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanFilter
import android.bluetooth.le.ScanResult
import android.bluetooth.le.ScanSettings
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.ParcelUuid
import android.os.PowerManager
import android.os.SystemClock
import android.util.Log
import java.util.UUID
import java.util.concurrent.ConcurrentLinkedQueue
import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.*
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

enum class LinkStatus { SEARCHING, CONNECTING, PAIRING, CONNECTED, NO_PERMISSION, BLUETOOTH_OFF, WRONG_VERSION }

/** Keeps a paired Bluetooth LE connection to the board: search, connect, pair, exchange messages, start again when it drops. */
@SuppressLint("MissingPermission")          // checked in run() before every attempt
class RobotLink(private val context: Context, private val scope: CoroutineScope) {
    private val _status = MutableStateFlow(LinkStatus.SEARCHING)
    private val _state = MutableStateFlow<RobotState?>(null)
    val status: StateFlow<LinkStatus> = _status
    val state: StateFlow<RobotState?> = _state

    /** The last sound the board recognised by itself, also when it happened before this phone was connected. */
    private val _heard = MutableStateFlow<BoardHeard?>(null)
    val heard: StateFlow<BoardHeard?> = _heard

    /** The board keeps watch and sends little; the phone may sleep until a message arrives. */
    @Volatile var resting = false
        private set
    /** Called for every message that arrives during a rest: the board is the clock of the sleeping phone. */
    var pulse: () -> Unit = {}
    private val nudge = context.getSystemService(PowerManager::class.java).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "caretaker:link").apply { setReferenceCounted(false) }

    fun rest() { if (send(Command.Rest) != null) resting = true }
    fun wake() { if (resting) { resting = false; nudge.acquire(5000); events.trySend(Event.Wake) } }

    private sealed interface Event {
        data class Connection(val up: Boolean) : Event
        data class Done(val ok: Boolean) : Event            // the running GATT operation has finished
        data object Wake : Event
    }

    private val manager = context.getSystemService(BluetoothManager::class.java)
    private var events = Channel<Event>(Channel.UNLIMITED)
    private val queue = ConcurrentLinkedQueue<ByteArray>()
    private val seq = AtomicInteger(0)
    @Volatile private var drive: Command.Drive? = null
    @Volatile private var lastState = 0L
    @Volatile private var wrongVersion = false
    private var job: Job? = null

    fun start() {
        if (job?.isActive == true) return
        job = scope.launch(Dispatchers.Default) { run() }
        scope.launch { while (true) { uiSeen = SystemClock.elapsedRealtime(); delay(200) } }
    }

    /** Queues a command. Returns the number the board will report back, or null when there is no connection. */
    fun send(c: Command): Int? {
        if (_status.value != LinkStatus.CONNECTED) return null
        if (c is Command.Stop || c is Command.Go || c is Command.Turn) drive = null
        val n = seq.incrementAndGet() and 0xFF
        if (c != Command.Rest) resting = false
        if (c is Command.Stop) queue.clear()
        queue.add(c.encode(n))
        events.trySend(Event.Wake)
        return n
    }

    /** Drives until called with null. The command is repeated while it lasts, and the board stops when the repeats stop. */
    fun drive(c: Command.Drive?) {
        val was = drive
        drive = c
        if (c == null && was != null) send(Command.Stop)
    }

    fun forget() {
        manager?.adapter?.bondedDevices?.filter { it.name == "House Caretaker" }?.forEach { d ->
            runCatching { d.javaClass.getMethod("removeBond").invoke(d) }.onFailure { Log.w(TAG, "could not remove the pairing", it) }
        }
    }

    @Volatile private var uiSeen = 0L

    /** Beats on the main thread. When the app hangs, the board hears nothing more and stops the robot. */
    private fun uiAlive() = SystemClock.elapsedRealtime() - uiSeen < 800

    private fun permitted(): Boolean {
        val need = if (Build.VERSION.SDK_INT >= 31) listOf(Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT)
        else listOf(Manifest.permission.ACCESS_FINE_LOCATION)
        return need.all { context.checkSelfPermission(it) == PackageManager.PERMISSION_GRANTED }
    }

    private suspend fun run() {
        while (true) {
            val adapter = manager?.adapter
            when {
                !permitted() -> { _status.value = LinkStatus.NO_PERMISSION; delay(2000); continue }
                adapter == null || !adapter.isEnabled -> { _status.value = LinkStatus.BLUETOOTH_OFF; delay(2000); continue }
            }
            try {
                if (_status.value != LinkStatus.WRONG_VERSION) _status.value = LinkStatus.SEARCHING
                val device = search(adapter!!)
                if (device != null) session(device)
            } catch (e: TimeoutCancellationException) {
                Log.i(TAG, "no answer from the robot")
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Log.i(TAG, "connection ended: ${e.message}")
            }
            drive = null
            resting = false
            queue.clear()
            _state.value = null
            if (wrongVersion) { _status.value = LinkStatus.WRONG_VERSION; delay(10_000) }
            delay(1500)
        }
    }

    private suspend fun search(adapter: BluetoothAdapter): BluetoothDevice? {
        val scanner = adapter.bluetoothLeScanner ?: return null
        val found = CompletableDeferred<BluetoothDevice>()
        val callback = object : ScanCallback() {
            override fun onScanResult(type: Int, r: ScanResult) { found.complete(r.device) }
            override fun onScanFailed(code: Int) { found.completeExceptionally(IllegalStateException("scan failed: $code")) }
        }
        val filter = ScanFilter.Builder().setServiceUuid(ParcelUuid(Protocol.SERVICE)).build()
        scanner.startScan(listOf(filter), ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build(), callback)
        try {
            return withTimeoutOrNull(20_000) { found.await() }
        } finally {
            runCatching { scanner.stopScan(callback) }
        }
    }

    private suspend fun session(device: BluetoothDevice) {
        events = Channel(Channel.UNLIMITED)
        wrongVersion = false
        _status.value = LinkStatus.CONNECTING
        val gatt = device.connectGatt(context, false, Callback(events), BluetoothDevice.TRANSPORT_LE) ?: error("no GATT")
        try {
            withTimeout(15_000) { while (events.receive() != Event.Connection(true)) Unit }
            if (device.bondState != BluetoothDevice.BOND_BONDED) {
                _status.value = LinkStatus.PAIRING
                device.createBond()
                withTimeout(90_000) {
                    delay(1000)
                    while (device.bondState != BluetoothDevice.BOND_BONDED) {
                        check(device.bondState == BluetoothDevice.BOND_BONDING) { "pairing refused" }
                        delay(300)
                    }
                }
                _status.value = LinkStatus.CONNECTING
            }
            operation { gatt.discoverServices() }
            val service = gatt.getService(Protocol.SERVICE) ?: error("service missing")
            val command = service.getCharacteristic(Protocol.COMMAND) ?: error("command characteristic missing")
            val stateChar = service.getCharacteristic(Protocol.STATE) ?: error("state characteristic missing")
            operation { @Suppress("DEPRECATION") gatt.readCharacteristic(stateChar) }      // also switches encryption on
            check(!wrongVersion) { "other protocol version" }
            gatt.setCharacteristicNotification(stateChar, true)
            val notify = stateChar.getDescriptor(NOTIFY) ?: error("notifications missing")
            operation { write(gatt, notify) }
            service.getCharacteristic(Protocol.HEARD)?.let { h ->
                operation { @Suppress("DEPRECATION") gatt.readCharacteristic(h) }
                gatt.setCharacteristicNotification(h, true)
                h.getDescriptor(NOTIFY)?.let { n -> operation { write(gatt, n) } }
            }
            lastState = SystemClock.elapsedRealtime()
            queue.clear()
            _status.value = LinkStatus.CONNECTED

            var nextDrive = 0L
            var nextSign = 0L
            var slow = false
            while (true) {
                val now = SystemClock.elapsedRealtime()
                val quiet = resting && queue.isEmpty()
                if (quiet != slow) { slow = quiet; lastState = now; gatt.requestConnectionPriority(if (slow) BluetoothGatt.CONNECTION_PRIORITY_LOW_POWER else BluetoothGatt.CONNECTION_PRIORITY_BALANCED) }
                check(now - lastState < if (slow) 150_000 else 3000) { "the robot went silent" }
                val d = drive
                val frame = queue.poll() ?: when {
                    d != null -> if (now >= nextDrive) { nextDrive = now + 100; d.encode(seq.incrementAndGet() and 0xFF) } else null
                    slow -> null
                    now >= nextSign && uiAlive() -> Command.KeepAlive.encode(seq.get() and 0xFF)      // the number stays, so that nobody waits for it
                    else -> null
                }
                if (frame != null) nextSign = now + 250
                if (frame != null) operation { write(gatt, command, frame) }
                else when (val e = withTimeoutOrNull(if (d != null) 30 else if (slow) 30_000 else 200) { events.receive() }) {
                    is Event.Connection -> check(e.up) { "disconnected" }
                    else -> Unit
                }
            }
        } finally {
            runCatching { gatt.disconnect() }
            runCatching { gatt.close() }
        }
    }

    /** Android allows one GATT operation at a time: start it and wait for the answer. */
    private suspend fun operation(start: () -> Boolean) {
        check(start()) { "Bluetooth is busy" }
        withTimeout(10_000) {
            while (true) when (val e = events.receive()) {
                is Event.Done -> { check(e.ok) { "refused by the robot" }; return@withTimeout }
                is Event.Connection -> check(e.up) { "disconnected" }
                Event.Wake -> Unit
            }
        }
    }

    @Suppress("DEPRECATION")
    private fun write(gatt: BluetoothGatt, c: BluetoothGattCharacteristic, v: ByteArray): Boolean {
        val type = BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT
        if (Build.VERSION.SDK_INT >= 33) return gatt.writeCharacteristic(c, v, type) == BluetoothStatusCodes.SUCCESS
        c.writeType = type
        c.value = v
        return gatt.writeCharacteristic(c)
    }

    @Suppress("DEPRECATION")
    private fun write(gatt: BluetoothGatt, d: BluetoothGattDescriptor): Boolean {
        val v = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
        if (Build.VERSION.SDK_INT >= 33) return gatt.writeDescriptor(d, v) == BluetoothStatusCodes.SUCCESS
        d.value = v
        return gatt.writeDescriptor(d)
    }

    private fun received(from: UUID, v: ByteArray) {
        if (resting) { nudge.acquire(3000); scope.launch { delay(100); pulse() } }
        if (from == Protocol.HEARD) { BoardHeard.decode(v)?.let { _heard.value = it }; return }
        val s = RobotState.decode(v)
        if (s == null) { wrongVersion = v.isNotEmpty() && v[0].toInt() != Protocol.VERSION && v[0].toInt() != 0; return }
        lastState = SystemClock.elapsedRealtime()
        _state.value = s
    }

    private inner class Callback(private val out: Channel<Event>) : BluetoothGattCallback() {
        override fun onConnectionStateChange(g: BluetoothGatt, status: Int, state: Int) {
            if (resting) nudge.acquire(10_000)
            out.trySend(Event.Connection(status == BluetoothGatt.GATT_SUCCESS && state == BluetoothProfile.STATE_CONNECTED))
        }
        override fun onServicesDiscovered(g: BluetoothGatt, status: Int) { done(status) }
        override fun onDescriptorWrite(g: BluetoothGatt, d: BluetoothGattDescriptor, status: Int) { done(status) }
        override fun onCharacteristicWrite(g: BluetoothGatt, c: BluetoothGattCharacteristic, status: Int) { done(status) }

        override fun onCharacteristicRead(g: BluetoothGatt, c: BluetoothGattCharacteristic, v: ByteArray, status: Int) {
            if (status == BluetoothGatt.GATT_SUCCESS) received(c.uuid, v)
            done(status)
        }
        override fun onCharacteristicChanged(g: BluetoothGatt, c: BluetoothGattCharacteristic, v: ByteArray) { received(c.uuid, v) }

        @Deprecated("Android 12 and earlier")
        @Suppress("DEPRECATION")
        override fun onCharacteristicRead(g: BluetoothGatt, c: BluetoothGattCharacteristic, status: Int) {
            if (Build.VERSION.SDK_INT >= 33) return
            if (status == BluetoothGatt.GATT_SUCCESS) c.value?.let { received(c.uuid, it.copyOf()) }
            done(status)
        }
        @Deprecated("Android 12 and earlier")
        @Suppress("DEPRECATION")
        override fun onCharacteristicChanged(g: BluetoothGatt, c: BluetoothGattCharacteristic) {
            if (Build.VERSION.SDK_INT < 33) c.value?.let { received(c.uuid, it.copyOf()) }
        }
        private fun done(status: Int) { out.trySend(Event.Done(status == BluetoothGatt.GATT_SUCCESS)) }
    }

    private companion object {
        const val TAG = "RobotLink"
        val NOTIFY: UUID = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")
    }
}
