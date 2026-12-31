// House Caretaker controller: hardware access only. Every decision is in lib/core/robot.h.
#include <Adafruit_NeoPixel.h>
#include <Arduino.h>
#include <NimBLEDevice.h>
#include <Preferences.h>
#include <VL53L0X.h>
#include <Wire.h>
#include <driver/pcnt.h>
#include <esp_sleep.h>
#include <esp_task_wdt.h>

#include "board.h"
#include "listen.h"
#include "notice.h"
#include "pins.h"
#include "robot.h"

using namespace hc;

static Robot robot;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static volatile bool resting = false, dustOn = true;

#ifdef TEST_CHASSIS
// ------------------------------------------------------------------ test chassis: two bus servos are the wheels, there is no head, waist or arm
static ServoBus bus(servoWire());
static WheelServos wheels(bus);
static Calibration calibration;

static void motorsOff() { wheels.off(); }
static void bodyBegin() {
    servoWireBegin();
    bus.allOff();                                                       // first of all, so nothing moves
    Serial.begin(115200);
    pinMode(PIN_BOOT, INPUT_PULLUP);
    calibrationLoad(calibration);
    Serial.printf("Test chassis: servo wire %s\n", bus.error == BusError::NoEcho ? "does not answer, check the two 1 kOhm resistors" : "works");
}
static void bodyRead(Inputs& in) {
    static uint32_t quiet = 0;
    if (resting) { if (quiet++ % 50 == 0) wheels.off(); return; }        // servos off while the robot rests
    quiet = 0;
    int32_t steps[2];
    in.wheels = wheels.step(in.dt, steps);
    in.countsLeft = steps[0]; in.countsRight = steps[1];
}
static void bodyWrite(const Outputs& out) { if (!robot.resting) wheels.drive(out.left, out.right); }
static void bodySleep() { wheels.off(); delay(20); wheels.off(); }         // the switch wakes the board up again
#else
// ------------------------------------------------------------------ motors and servo
constexpr int PWM_HZ = 20000, PWM_BITS = 10, PWM_MAX = (1 << PWM_BITS) - 1;
constexpr int SERVO_CHANNEL = 4, FOOT_CHANNEL = 5, SERVO_BITS = 14;        // channels 4 to 6, 50 Hz

static void motorsBegin() {
    const int pin[4] = {PIN_LEFT_IN1, PIN_LEFT_IN2, PIN_RIGHT_IN1, PIN_RIGHT_IN2};
    for (int c = 0; c < 4; c++) { ledcSetup(c, PWM_HZ, PWM_BITS); ledcAttachPin(pin[c], c); ledcWrite(c, 0); }
    ledcSetup(SERVO_CHANNEL, 50, SERVO_BITS);
    ledcAttachPin(PIN_SERVO, SERVO_CHANNEL);
    const int foot[2] = {PIN_FOOT_LEFT, PIN_FOOT_RIGHT};
    for (int i = 0; i < 2; i++) { ledcSetup(FOOT_CHANNEL + i, 50, SERVO_BITS); ledcAttachPin(foot[i], FOOT_CHANNEL + i); ledcWrite(FOOT_CHANNEL + i, 0); }
}
// DRV8871: both inputs high brakes, so the PWM alternates between driving and braking.
static void motorWrite(int channel, float duty, bool reversed) {
    if (reversed) duty = -duty;
    const int low = PWM_MAX - int(fabsf(duty) * PWM_MAX), high = PWM_MAX + 1;      // PWM_MAX + 1 is constantly on
    if (duty == 0.f) { ledcWrite(channel, high); ledcWrite(channel + 1, high); return; }
    ledcWrite(channel, duty > 0 ? high : low);
    ledcWrite(channel + 1, duty > 0 ? low : high);
}
static void motorsOff() { for (int c = 0; c < 4; c++) ledcWrite(c, 0); }
static void servoWrite(float deg) {
    const float us = constrain(SERVO_CENTRE_US + deg * SERVO_US_PER_DEG, 900.f, 2100.f);
    ledcWrite(SERVO_CHANNEL, uint32_t(us / 20000.f * (1 << SERVO_BITS)));
}

static void feetWrite(float deg, bool on) {                          // deg: 90 folded away, 0 down
    for (int i = 0; i < 2; i++) {
        const float us = constrain(FOOT_FOLDED_US[i] + (90.f - deg) * FOOT_US_PER_DEG[i], 600.f, 2400.f);
        ledcWrite(FOOT_CHANNEL + i, on ? uint32_t(us / 20000.f * (1 << SERVO_BITS)) : 0);
    }
}

// ------------------------------------------------------------------ waist and arms: PCA9685 on its own bus.
// OE has a pull-up on the servo board, so a reset, a broken cable or a sleeping ESP32 switches every servo off.
constexpr uint8_t PCA = 0x40;
static bool pcaReady = false;
static bool pcaWrite(uint8_t reg, uint8_t v) { Wire1.beginTransmission(PCA); Wire1.write(reg); Wire1.write(v); return Wire1.endTransmission() == 0; }
static void upperBegin() {
    pinMode(PIN_SERVOS_OFF, OUTPUT); digitalWrite(PIN_SERVOS_OFF, HIGH);
    Wire1.begin(PIN_SDA_UPPER, PIN_SCL_UPPER, 100000);
    Wire1.setTimeOut(5);
}
static bool pcaBegin() {                                            // 50 Hz: 25 MHz / 4096 / 50 - 1 = 121
    if (!pcaWrite(0x00, 0x10) || !pcaWrite(0xFE, 121) || !pcaWrite(0x00, 0x20)) return false;
    delayMicroseconds(500);
    return pcaWrite(0xFD, 0x10);                                    // all channels off
}
static void upperWrite(const UpperOutputs& u) {
    static uint32_t retry = 0;
    const bool any = u.waistOn || u.elbowsOn || u.shouldersOn || u.handsOn;
    if (!any) { digitalWrite(PIN_SERVOS_OFF, HIGH); pcaReady = false; return; }
    if (!pcaReady) {
        if (millis() - retry < 1000) return;
        retry = millis(); pcaReady = pcaBegin();
        if (!pcaReady) { log_e("servo board not found"); return; }
    }
    const float deg[7] = {u.waist, u.shoulder[0], u.elbow[0], u.hand[0], u.shoulder[1], u.elbow[1], u.hand[1]};
    const bool on[7] = {u.waistOn, u.shouldersOn, u.elbowsOn, u.handsOn, u.shouldersOn, u.elbowsOn, u.handsOn};
    Wire1.beginTransmission(PCA); Wire1.write(0x06);
    for (int i = 0; i < 7; i++) {
        const float us = constrain(UPPER_ZERO_US[i] + deg[i] * UPPER_US_PER_DEG[i], SERVO_MIN_US, SERVO_MAX_US);
        const uint16_t t = on[i] ? uint16_t(us * 4096.f / 20000.f) : 0x1000;      // 0x1000 is the full-off bit
        Wire1.write(0); Wire1.write(0); Wire1.write(t & 0xFF); Wire1.write(t >> 8);
    }
    if (Wire1.endTransmission() != 0) { digitalWrite(PIN_SERVOS_OFF, HIGH); pcaReady = false; robot.upper.off(); log_e("servo board lost"); return; }
    digitalWrite(PIN_SERVOS_OFF, LOW);
}

// ------------------------------------------------------------------ encoders
static void encoderBegin(pcnt_unit_t unit, int a, int b) {
    pinMode(a, INPUT_PULLUP); pinMode(b, INPUT_PULLUP);
    for (int i = 0; i < 2; i++) {                                   // count all four edges
        pcnt_config_t c = {};
        c.pulse_gpio_num = i ? b : a; c.ctrl_gpio_num = i ? a : b;
        c.unit = unit; c.channel = i ? PCNT_CHANNEL_1 : PCNT_CHANNEL_0;
        c.pos_mode = i ? PCNT_COUNT_INC : PCNT_COUNT_DEC; c.neg_mode = i ? PCNT_COUNT_DEC : PCNT_COUNT_INC;
        c.lctrl_mode = PCNT_MODE_REVERSE; c.hctrl_mode = PCNT_MODE_KEEP;
        c.counter_h_lim = 32767; c.counter_l_lim = -32767;
        pcnt_unit_config(&c);
    }
    pcnt_set_filter_value(unit, 1000); pcnt_filter_enable(unit);    // ignore pulses under 12.5 us
    pcnt_counter_pause(unit); pcnt_counter_clear(unit); pcnt_counter_resume(unit);
}
static int32_t encoderDelta(pcnt_unit_t unit, bool reversed) {
    static int16_t last[2] = {0, 0};
    int16_t now = last[unit];
    pcnt_get_counter_value(unit, &now);
    const int32_t d = counterDelta(now, last[unit]);
    last[unit] = now;
    return reversed ? -d : d;
}

static void bodyBegin() {
    upperBegin();
    motorsBegin();                                                      // first of all, so nothing moves
    Serial.begin(115200);
    pinMode(PIN_BOOT, INPUT_PULLUP); pinMode(PIN_CHARGE, INPUT);
    analogSetPinAttenuation(PIN_CHARGE, ADC_11db);
    encoderBegin(PCNT_UNIT_0, PIN_ENC_LEFT_A, PIN_ENC_LEFT_B);
    encoderBegin(PCNT_UNIT_1, PIN_ENC_RIGHT_A, PIN_ENC_RIGHT_B);
    for (int p : PIN_PIR) pinMode(p, INPUT_PULLDOWN);
    pinMode(PIN_DUST_SLEEP, OUTPUT); digitalWrite(PIN_DUST_SLEEP, LOW);
}
static void bodyRead(Inputs& in) {
    in.countsLeft = encoderDelta(PCNT_UNIT_0, LEFT_ENCODER_REVERSED);
    in.countsRight = encoderDelta(PCNT_UNIT_1, RIGHT_ENCODER_REVERSED);
    const float input = analogReadMilliVolts(PIN_CHARGE) * CHARGE_DIVIDER / 1000.f;
    in.charging = input > CHARGE_VOLTS; in.touch = input > TOUCH_VOLTS;
}
static void bodyWrite(const Outputs& out) {
    if (robot.resting) motorsOff();                                     // both inputs low: the drivers sleep
    else { motorWrite(0, out.left, LEFT_MOTOR_REVERSED); motorWrite(2, out.right, RIGHT_MOTOR_REVERSED); }
    servoWrite(out.headDeg);
    feetWrite(out.footDeg, out.feetOn);
    upperWrite(out.upper);
}
static void bodySleep() {
    motorsOff(); digitalWrite(PIN_SERVOS_OFF, HIGH); ledcWrite(SERVO_CHANNEL, 0); feetWrite(0, false);
    esp_sleep_enable_ext0_wakeup(gpio_num_t(PIN_CHARGE), 1);            // wake up when the charger is connected
}
#endif

// ------------------------------------------------------------------ distance sensors and IMU, in their own task.
// If the bus hangs, the readings grow old and robot.h stops the robot.
struct Shared { uint16_t mm[3] = {0xFFFF, 0xFFFF, 0xFFFF}; uint32_t at[3] = {0, 0, 0}; bool imu = false; float tilt = 0, yaw = 0; uint16_t dust = NO_AIR; };
static Shared shared;

static bool imuWrite(uint8_t reg, uint8_t v) { Wire.beginTransmission(0x68); Wire.write(reg); Wire.write(v); return Wire.endTransmission() == 0; }
static bool imuRead(float& tilt, float& yaw) {                       // MPU-6050 family, Z axis up
    Wire.beginTransmission(0x68); Wire.write(0x3B);
    if (Wire.endTransmission(false) != 0 || Wire.requestFrom(0x68, 14) != 14) return false;
    int16_t w[7];
    for (int16_t& k : w) { const int hi = Wire.read(), lo = Wire.read(); k = int16_t(hi << 8 | lo); }
    yaw = w[6] / 131.f * float(M_PI) / 180.f;                       // 250 degrees per second range
    const float x = w[0] / 16384.f, y = w[1] / 16384.f, z = w[2] / 16384.f, n = sqrtf(x * x + y * y + z * z);
    if (n < 0.5f || n > 1.6f) return true;                          // bump: keep the previous angle
    tilt = acosf(constrain(z / n, -1.f, 1.f)) * 57.29578f;
    return true;
}

static uint16_t dustRead() {                                         // PMSA003I, PM2.5 for ordinary air
    if (Wire.requestFrom(0x12, 32) != 32) return NO_AIR;
    uint8_t b[32]; uint16_t sum = 0;
    for (int i = 0; i < 32; i++) { b[i] = Wire.read(); if (i < 30) sum += b[i]; }
    return b[0] == 0x42 && b[1] == 0x4D && sum == (b[30] << 8 | b[31]) ? uint16_t(b[12] << 8 | b[13]) : NO_AIR;
}

Readings readings() {
    portENTER_CRITICAL(&lock); const Shared s = shared; portEXIT_CRITICAL(&lock);
    Readings r;
    for (int i = 0; i < 3; i++) { r.mm[i] = s.mm[i]; r.fresh[i] = s.at[i] != 0 && millis() - s.at[i] < 500; }
    r.imu = s.imu; r.tilt = s.tilt; r.yaw = s.yaw;
    r.battery = analogReadMilliVolts(PIN_BATTERY) * BATTERY_DIVIDER / 1000.f;
    return r;
}

static void sensorTask(void*) {
    bool asleep = false;
    static VL53L0X tof[3];
    const int xshut[3] = {PIN_XSHUT_FRONT, PIN_XSHUT_LEFT, PIN_XSHUT_RIGHT};
    bool ok[3] = {false, false, false};
    uint32_t started = 0;
    float tilt = 0, yaw = 0;
    uint32_t dustAt = 0;
    Wire.begin(PIN_SDA, PIN_SCL, 400000);
    Wire.setTimeOut(20);
    for (;;) {
        const uint32_t now = millis();
        if (resting != asleep) {                                    // three lasers use 60 mA: they pause while the robot rests
            asleep = resting;
            for (int i = 0; i < 3; i++) if (ok[i]) { if (asleep) tof[i].stopContinuous(); else tof[i].startContinuous(); }
            started = now;
        }
        bool missing = false;
        for (int i = 0; i < 3; i++) missing |= !ok[i] || now - shared.at[i] > 1000;
        if (!asleep && missing && (started == 0 || now - started > 3000)) {    // (re)start all three, one address each
            for (int p : xshut) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
            delay(10);
            for (int i = 0; i < 3; i++) {
                pinMode(xshut[i], INPUT);                           // released; the module pulls it up
                delay(5);
                tof[i] = VL53L0X(); tof[i].setTimeout(60);
                ok[i] = tof[i].init();
                if (!ok[i]) { pinMode(xshut[i], OUTPUT); digitalWrite(xshut[i], LOW); log_e("distance sensor %d not found", i); continue; }
                tof[i].setAddress(0x30 + i);
                tof[i].setMeasurementTimingBudget(20000);
                tof[i].startContinuous();
            }
            imuWrite(0x6B, 0); imuWrite(0x1A, 4);                   // wake up, 20 Hz low-pass
            started = millis();
        }
        for (int i = 0; i < 3; i++) {
            if (asleep || !ok[i] || (tof[i].readReg(VL53L0X::RESULT_INTERRUPT_STATUS) & 7) == 0) continue;
            const uint16_t mm = tof[i].readRangeContinuousMillimeters();
            if (tof[i].timeoutOccurred() || tof[i].last_status != 0) continue;
            portENTER_CRITICAL(&lock); shared.mm[i] = mm; shared.at[i] = millis(); portEXIT_CRITICAL(&lock);
        }
        static uint32_t peekAt = 0;
        if (asleep && ok[0] && now - peekAt > 500) {                 // one short look per half second
            peekAt = now;
            const uint16_t mm = tof[0].readRangeSingleMillimeters();
            if (!tof[0].timeoutOccurred()) { portENTER_CRITICAL(&lock); shared.mm[0] = mm; shared.at[0] = millis(); portEXIT_CRITICAL(&lock); }
        }
        const bool imu = imuRead(tilt, yaw);
        portENTER_CRITICAL(&lock); shared.imu = imu; shared.tilt = tilt; shared.yaw = yaw; portEXIT_CRITICAL(&lock);
        if (dustOn && now - dustAt > 1000) {
            dustAt = now; Wire.setClock(100000); const uint16_t d = dustRead(); Wire.setClock(400000);      // this sensor is slower than the others
            portENTER_CRITICAL(&lock); shared.dust = d; portEXIT_CRITICAL(&lock);
        }
        delay(asleep ? 100 : 5);
    }
}

// ------------------------------------------------------------------ Bluetooth
static QueueHandle_t commands;
static volatile bool linked = false;
static NimBLECharacteristic *stateChar, *heardChar;
static uint32_t passkey;

struct ServerEvents : NimBLEServerCallbacks {
    void onDisconnect(NimBLEServer*, NimBLEConnInfo&, int) override { linked = false; NimBLEDevice::startAdvertising(); }
    uint32_t onPassKeyDisplay() override { Serial.printf("Pairing code: %06u\n", unsigned(passkey)); return passkey; }
    void onAuthenticationComplete(NimBLEConnInfo& c) override {
        if (!c.isEncrypted() || !c.isAuthenticated()) { NimBLEDevice::getServer()->disconnect(c.getConnHandle()); return; }
        linked = true;
    }
};
struct CommandEvents : NimBLECharacteristicCallbacks {
    void onWrite(NimBLECharacteristic* ch, NimBLEConnInfo&) override {
        const NimBLEAttValue v = ch->getValue();
        Command c;
        if (parse(v.data(), v.size(), c)) xQueueSend(commands, &c, 0);
    }
};

uint32_t pairingCode() {
    Preferences p;
    p.begin("robot", false);
    uint32_t k = p.getUInt("passkey", 0);
    if (k == 0) { k = 100000 + esp_random() % 900000; p.putUInt("passkey", k); }                    // every board makes its own
    p.end();
    return k;
}

static void bluetoothBegin() {
    passkey = pairingCode();
    NimBLEDevice::init("House Caretaker");
    NimBLEDevice::setSecurityAuth(true, true, true);
    NimBLEDevice::setSecurityPasskey(passkey);
    NimBLEDevice::setSecurityIOCap(BLE_HS_IO_DISPLAY_ONLY);
    NimBLEServer* s = NimBLEDevice::createServer();
    s->setCallbacks(new ServerEvents());
    NimBLEService* sv = s->createService(SERVICE_UUID);
    sv->createCharacteristic(COMMAND_UUID, NIMBLE_PROPERTY::WRITE | NIMBLE_PROPERTY::WRITE_NR | NIMBLE_PROPERTY::WRITE_ENC | NIMBLE_PROPERTY::WRITE_AUTHEN, 20)
        ->setCallbacks(new CommandEvents());
    stateChar = sv->createCharacteristic(STATE_UUID, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY | NIMBLE_PROPERTY::READ_ENC | NIMBLE_PROPERTY::READ_AUTHEN, STATE_SIZE);
    heardChar = sv->createCharacteristic(HEARD_UUID, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY | NIMBLE_PROPERTY::READ_ENC | NIMBLE_PROPERTY::READ_AUTHEN, HEARD_SIZE);
    s->start();
    NimBLEAdvertising* a = NimBLEDevice::getAdvertising();
    a->addServiceUUID(SERVICE_UUID);
    a->enableScanResponse(true);
    a->setName("House Caretaker");
    a->start();
    Serial.printf("Pairing code: %06u\n", unsigned(passkey));
}

// Hold the BOOT button for five seconds: forget all phones and make a new code.
static void bootButton() {
    static uint32_t since = 0;
#ifdef TEST_CHASSIS
    if (digitalRead(PIN_BOOT) == HIGH && since != 0 && millis() - since > 1000) { motorsOff(); setupAgain(); }      // one to five seconds: back to the setup page
#endif
    if (digitalRead(PIN_BOOT) == HIGH) { since = 0; return; }
    if (since == 0) since = millis();
    if (millis() - since < 5000) return;
    motorsOff();
    NimBLEDevice::deleteAllBonds();
    Preferences p; p.begin("robot", false); p.remove("passkey"); p.end();
    delay(200); ESP.restart();
}

// ------------------------------------------------------------------ lights
static Adafruit_NeoPixel leds(LED_COUNT, PIN_LEDS, NEO_GRB + NEO_KHZ800);
static void showLights() {
    const float t = millis() / 1000.f, wave = 0.25f + 0.75f * (0.5f + 0.5f * sinf(t * (robot.resting ? 0.7f : 2.f)));
    const uint16_t f = robot.state.flags;
    float r = 0, g = 90, b = 130, k = (robot.resting ? 0.12f : 0.4f) * wave;      // calm blue; slow and dim while it rests
    switch (robot.light) {
        case LightMode::Auto: if (linked && !robot.resting) k = 0.5f; break;
        case LightMode::Solid: r = robot.r; g = robot.g; b = robot.b; k = 1; break;
        case LightMode::Breathe: r = robot.r; g = robot.g; b = robot.b; k = wave; break;
        case LightMode::Alarm: r = 255; g = b = 0; k = fmodf(t, 0.5f) < 0.25f ? 1 : 0; break;
    }
    if (robot.light != LightMode::Alarm) {                              // what the board has to say comes first
        if (robot.state.fault != Fault::None) { r = 255; g = 90; b = 0; k = fmodf(t, 1.f) < 0.5f ? 0.8f : 0; }
        else if ((f & BatteryEmpty) && !(f & BatteryUnknown)) { r = 255; g = b = 0; k = 0.4f * wave; }
        else if (f & Charging) { r = 0; g = 160; b = 30; k = 0.5f * wave; }
    }
    leds.fill(leds.Color(leds.gamma8(r * k), leds.gamma8(g * k), leds.gamma8(b * k)));
    leds.show();
}

// ------------------------------------------------------------------ main
void setup() {
    bodyBegin();
    analogSetPinAttenuation(PIN_BATTERY, ADC_11db);
    leds.begin(); leds.setBrightness(80); leds.show();
    commands = xQueueCreate(16, sizeof(Command));
    xTaskCreatePinnedToCore(sensorTask, "sensors", 6144, nullptr, 3, nullptr, 0);
#ifdef TEST_CHASSIS
    dustOn = false;
    if (setupWanted()) { listenBegin(); setupRun(bus, calibration, [](uint8_t r, uint8_t g, uint8_t b) { leds.fill(leds.Color(r, g, b)); leds.show(); }); }      // never comes back
    robot.cfg = testChassis(calibration);
    for (int i = 0; i < 2; i++) { wheels.reversed[i] = calibration.reversed[i]; wheels.backwards[i] = calibration.backwards[i]; }
#endif
    bluetoothBegin();
    listenBegin();
    esp_task_wdt_init(1, true);                                         // a stuck control loop restarts the board
    esp_task_wdt_add(nullptr);
}

void loop() {
    static uint32_t lastUs = micros(), tick = 0;
    static TickType_t wake = xTaskGetTickCount();
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(20));
    esp_task_wdt_reset();

    Command c;
    while (xQueueReceive(commands, &c, 0) == pdTRUE) robot.command(c);

    Inputs in;
    const uint32_t us = micros(); in.dt = (us - lastUs) * 1e-6f; lastUs = us;
    bodyRead(in);
    portENTER_CRITICAL(&lock); const Shared s = shared; portEXIT_CRITICAL(&lock);
    const uint32_t now = millis();
    Range* q[3] = {&in.front, &in.cliffLeft, &in.cliffRight};
    for (int i = 0; i < 3; i++) if (s.at[i] != 0) { q[i]->mm = s.mm[i]; q[i]->age = int32_t(now - s.at[i]) / 1000.f; }
    in.imu = s.imu; in.tiltDeg = s.tilt; in.yawRate = s.yaw;
    in.battery = analogReadMilliVolts(PIN_BATTERY) * BATTERY_DIVIDER / 1000.f;
    in.linked = linked;

    const Outputs out = robot.step(in);
    if (out.powerOff) {                                                 // protect the empty battery
        leds.clear(); leds.show(); bodySleep();
        esp_deep_sleep_start();
    }
    resting = robot.resting;
    bodyWrite(out);

    // What the board notices. It works without the phone: lights at once, and the message waits until a phone is connected.
    static HeardEvent heard;
    static uint32_t heardAt = 0;
    static Air air;
    static AirClock airClock;
    static Whisper whisper;
    static Around around;
    static uint16_t quiet = 0;
    quiet = out.left == 0.f && out.right == 0.f && !(robot.state.flags & UpperMoving) ? std::min<uint16_t>(quiet + 1, 1000) : 0;      // its own motors make noise and warmth
#ifdef TEST_CHASSIS
    int16_t moved = NO_BEARING;                                         // no movement sensors
    (void)around;
#else
    const bool warm[3] = {digitalRead(PIN_PIR[0]) == HIGH, digitalRead(PIN_PIR[1]) == HIGH, digitalRead(PIN_PIR[2]) == HIGH};
    int16_t moved = around.step(warm, quiet > 50, in.dt);
#endif
    static Doorway doorway;
    static uint32_t frontAt = 0;
    if (!robot.resting) doorway.reset();
    else if (s.at[0] != frontAt) { frontAt = s.at[0]; if (doorway.feed(s.mm[0])) moved = 0; }
    Listened h = listenPoll();
#ifndef TEST_CHASSIS
    dustOn = airClock.step(in.dt, air.rising(), h.kind == Heard::Alarm);
    digitalWrite(PIN_DUST_SLEEP, dustOn ? LOW : HIGH);
#endif
    bool smoke = false;
    if (tick % 50 == 0 && airClock.valid()) {
        heard.dust = s.dust;
        smoke = heard.dust != NO_AIR && air.feed(heard.dust, airClock.weight());
    }
    if (h.kind == Heard::Sound && quiet < 50) h.kind = Heard::Nothing;
    if (smoke) h = {Heard::Smoke, NO_BEARING};
    else if (h.kind == Heard::Nothing && moved != NO_BEARING) h = {Heard::Motion, moved};
    const auto serious = [](Heard k) { return k == Heard::Alarm || k == Heard::Crying || k == Heard::Smoke; };
    const bool news = h.kind != Heard::Nothing && (linked || serious(h.kind) || !serious(heard.kind));      // while nobody listens, a clap does not hide an alarm
    if (news) {
        heard.kind = h.kind; heard.bearing = h.bearing; heard.number = heard.number == 255 ? 1 : heard.number + 1; heardAt = now;
        if (h.kind == Heard::Alarm || h.kind == Heard::Smoke) robot.light = LightMode::Alarm;      // red blinking, until the phone sends another light command
        Serial.printf("noticed: %u, bearing %d\n", unsigned(h.kind), int(h.bearing));
    }
    if (tick % 50 == 0 || news) {
        heard.ears = listenReady(); heard.secondsAgo = uint16_t(std::min<uint32_t>(0xFFFF, (now - heardAt) / 1000));
        uint8_t buf[HEARD_SIZE]; encode(heard, buf);
        heardChar->setValue(buf, HEARD_SIZE);
        if (linked && (news || (!robot.resting && tick % 500 == 0))) heardChar->notify();
    }

    if (whisper.due(robot.state, robot.resting, in.dt)) {
        uint8_t buf[STATE_SIZE]; encode(robot.state, buf);
        stateChar->setValue(buf, STATE_SIZE);
        if (linked) stateChar->notify();
    }
    if (tick % 2 == 0) showLights();
    bootButton();
    if (tick % 250 == 0) Serial.printf("battery %u mV, front %u, floor %u %u mm, flags %04x, fault %u, linked %d\n", robot.state.batteryMv, robot.state.frontMm,
                                       robot.state.cliffLeftMm, robot.state.cliffRightMm, robot.state.flags, unsigned(robot.state.fault), linked);
    tick++;
}
