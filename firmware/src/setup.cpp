// Test chassis only: the wire to the wheel servos, and a setup page on the board's own Wi-Fi.
// The wheels are moved by a separate task; when the phone, the page or the network goes quiet, they stop.
#ifdef TEST_CHASSIS
#include <Arduino.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>

#include "bench.h"
#include "board.h"
#include "listen.h"
#include "page.h"
#include "pins.h"

using namespace hc;

class Uart : public BusPort {
public:
    void begin() { Serial1.setRxBufferSize(256); Serial1.begin(1000000, SERIAL_8N1, PIN_BUS_RX, PIN_BUS_TX); Serial1.setRxFIFOFull(1); }
    void send(const uint8_t* d, size_t n) override {
        delayMicroseconds(200);                                          // the last answer may still be ending
        while (Serial1.available()) Serial1.read();
        Serial1.write(d, n);
    }
    size_t receive(uint8_t* d, size_t n) override {
        const uint32_t t = micros();
        size_t k = 0;
        while (k < n && micros() - t < 5000) { const int c = Serial1.read(); if (c >= 0) d[k++] = uint8_t(c); }
        return k;
    }
    void pause(int ms) override { delay(ms); }
};
static Uart uart;
void servoWireBegin() { uart.begin(); }
BusPort& servoWire() { return uart; }

static void calibrationSave(const Calibration& k) { Preferences p; p.begin("robot", false); p.putBytes("chassis", &k, sizeof k); p.end(); }
void calibrationLoad(Calibration& k) {
    Preferences p; p.begin("robot", false);
    Calibration n;
    if (p.getBytesLength("chassis") == sizeof n && p.getBytes("chassis", &n, sizeof n) == sizeof n) k = n;
    p.end();
}
bool setupWanted() { Preferences p; p.begin("robot", false); const bool done = p.getBool("setup", false); p.end(); return !done; }
static void setupDone(bool done) { Preferences p; p.begin("robot", false); p.putBool("setup", done); p.end(); }
void setupAgain() { setupDone(false); delay(100); ESP.restart(); for (;;) {} }

static Bench* bench;
static void benchTask(void*) {
    TickType_t wake = xTaskGetTickCount();
    for (;;) { bench->step(0.02f); vTaskDelayUntil(&wake, pdMS_TO_TICKS(20)); }
}

// Both floor lasers for one second. They must agree and look at the floor from a sensible height.
struct FloorCheck {
    int n{-1}; uint32_t sum[2]{}, at{0}; uint16_t low[2]{}, high[2]{}; uint8_t message{0};
    void start() { n = 0; for (int i = 0; i < 2; i++) { sum[i] = 0; low[i] = 0xFFFF; high[i] = 0; } at = millis(); message = 1; }
    bool step(uint16_t out[2]) {
        if (n < 0 || millis() - at < 50) return false;
        at = millis();
        const Readings r = readings();
        for (int i = 0; i < 2; i++) {
            const uint16_t v = r.mm[i + 1];
            if (!r.fresh[i + 1]) { n = -1; message = 3; return false; }
            sum[i] += v; low[i] = min(low[i], v); high[i] = max(high[i], v);
        }
        if (++n < 20) return false;
        n = -1; message = 3;
        const int a = sum[0] / 20, b = sum[1] / 20;
        if (min(a, b) < 25 || max(a, b) > 130 || abs(a - b) > 25 || high[0] - low[0] > 20 || high[1] - low[1] > 20) return false;
        out[0] = uint16_t(a); out[1] = uint16_t(b); message = 2;
        return true;
    }
};

void setupRun(ServoBus& bus, Calibration& k, void (*light)(uint8_t, uint8_t, uint8_t)) {
    static WebServer web(80);
    static FloorCheck floorCheck;
    static int16_t heard = NO_BEARING;
    bench = new Bench(bus, k);
    xTaskCreatePinnedToCore(benchTask, "bench", 6144, nullptr, 5, nullptr, 1);
    WiFi.mode(WIFI_AP);
    WiFi.softAP("Caretaker-Setup", "caretaker", 6, 0, 1);                // one phone at a time
    const uint32_t code = pairingCode();
    Serial.println("Setup page: join the Wi-Fi Caretaker-Setup, password caretaker, then open http://192.168.4.1");

    web.on("/", HTTP_GET, [] { web.send_P(200, "text/html; charset=utf-8", PAGE); });
    web.on("/s", HTTP_GET, [&k, code] {
        const Readings r = readings();
        float mic[2]; listenLevels(mic);
        char b[900];
        int n = snprintf(b, sizeof b, "{\"mm\":[%u,%u,%u],\"fresh\":[%s,%s,%s],\"imu\":%s,\"tilt\":%.1f,\"bat\":%.2f,\"mic\":[%.4f,%.4f],\"dir\":%d,\"msg\":%u,\"ids\":[",
                         r.mm[0], r.mm[1], r.mm[2], r.fresh[0] ? "true" : "false", r.fresh[1] ? "true" : "false", r.fresh[2] ? "true" : "false", r.imu ? "true" : "false",
                         r.tilt, r.battery, mic[0], mic[1], heard == NO_BEARING ? 999 : int(heard), unsigned(bench->message));
        for (int i = 0; i < bench->count && i < 4; i++) n += snprintf(b + n, sizeof b - n, "%s%u", i ? "," : "", bench->ids[i]);
        n += snprintf(b + n, sizeof b - n, "],\"sv\":[");
        for (int i = 0; i < 2; i++) n += snprintf(b + n, sizeof b - n, "%s{\"on\":%s,\"v\":%.1f,\"t\":%u,\"p\":%u}", i ? "," : "", bench->there[i] ? "true" : "false", bench->seen[i].volts, bench->seen[i].celsius, bench->seen[i].position);
        snprintf(b + n, sizeof b - n, "],\"wheel\":%.1f,\"track\":%.1f,\"measured\":%s,\"kff\":%.2f,\"dead\":%.2f,\"floor\":[%u,%u],\"floormsg\":%u,\"code\":%u}",
                 k.wheelMm, k.trackMm, k.measured ? "true" : "false", k.kff, k.dead, k.floorMm[0], k.floorMm[1], floorCheck.message, unsigned(code));
        web.send(200, "application/json", b);
    });
    web.on("/do", HTTP_POST, [&k] {
        const String a = web.arg("a");
        const int side = web.arg("side").toInt() == 1 ? 1 : 0;
        if (a == "scan") bench->scan();
        else if (a == "assign") bench->assign(side);
        else if (a == "spin") bench->spin(side, web.arg("way").toInt());
        else if (a == "measure") bench->measure();
        else if (a == "swap") { bench->stop(); k.reversed[side] = !k.reversed[side]; calibrationSave(k); }
        else if (a == "floor") floorCheck.start();
        else if (a == "size") {
            const float w = web.arg("wheel").toFloat(), t = web.arg("track").toFloat();
            if (w >= 40 && w <= 120) { k.kff *= k.wheelMm / w; k.wheelMm = w; }                        // the measured turns stay, the metres change
            if (t >= 80 && t <= 300) k.trackMm = t;
            calibrationSave(k);
        }
        else if (a == "finish") { bench->stop(); delay(200); calibrationSave(k); setupDone(true); web.send(200, "text/plain", "ok"); delay(300); ESP.restart(); }
        else bench->stop();
        web.send(200, "text/plain", "ok");
    });
    web.onNotFound([] { web.sendHeader("Location", "http://192.168.4.1/"); web.send(302, "text/plain", ""); });
    web.begin();
    auto last = Bench::Message::None;
    for (;;) {
        web.handleClient();
        const Listened h = listenPoll();
        if (h.kind == Heard::Sound) heard = h.bearing;
        if (floorCheck.step(k.floorMm)) calibrationSave(k);
        if (bench->message != last) { last = bench->message; if (last == Bench::Message::Measured) calibrationSave(k); }
        const uint8_t glow = uint8_t(20 + 15 * sinf(millis() / 500.f));
        static uint32_t lit = 0;
        if (millis() - lit > 40) { lit = millis(); light(glow, 0, glow); }
        delay(2);
    }
}
#endif
