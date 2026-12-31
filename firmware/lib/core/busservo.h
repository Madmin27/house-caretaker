// Serial bus servos (Waveshare ST3215-HS) as wheel motors. No hardware access, so it can be tested on a computer.
// One data wire carries both directions: the board hears its own message first, then the answer.
// Addresses: docs.waveshare.com, "ST Servo Memory Map".
#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace hc {

enum class BusError : uint8_t { None = 0, NoEcho = 1, NoAnswer = 2, Garbled = 3 };      // NoEcho: the board does not even hear itself, so a wire at the board is wrong

class BusPort {
public:
    virtual ~BusPort() = default;
    virtual void send(const uint8_t* d, size_t n) = 0;                 // forgets everything received before
    virtual size_t receive(uint8_t* d, size_t n) = 0;                  // waits a few milliseconds at most, returns how many bytes came
    virtual void pause(int) {}                                         // milliseconds: permanent settings take the servo a moment
};

namespace st {
constexpr uint8_t BROADCAST = 0xFE;
enum Reg : uint8_t { Id = 5, MaxVolts = 14, MinVolts = 15, Mode = 33, Torque = 40, Pwm = 44, Lock = 55, Position = 56 };
constexpr uint8_t MODE_PWM = 2;                                         // the servo behaves like a plain motor; robot.h controls the speed
constexpr size_t FEEDBACK = 15;                                         // addresses 56 to 70
}

struct Feedback {
    uint16_t position{0};                                               // 0 to 4095 within one turn
    float load{0}, volts{0}, amps{0};                                   // load: share of the full motor voltage, with sign
    uint8_t celsius{0}, status{0};                                      // status: 1 voltage, 2 sensor, 4 heat, 8 current, 32 overload
};

inline uint16_t signed10(int v) { return uint16_t(std::min(std::abs(v), 1000) | (v < 0 ? 1 << 10 : 0)); }      // bit 10 is the sign
// Steps since the last reading; right as long as the wheel turns less than half a turn in between.
inline int turned(uint16_t now, uint16_t last) { return int((unsigned(now) - last + 2048u) & 4095u) - 2048; }

class ServoBus {
public:
    explicit ServoBus(BusPort& p) : port_(p) {}
    BusError error{BusError::None};
    uint8_t status{0};

    bool ping(uint8_t id) { return message(id, 1, nullptr, 0, nullptr, 0); }
    bool read(uint8_t id, uint8_t reg, uint8_t* out, uint8_t n) { const uint8_t p[2] = {reg, n}; return message(id, 2, p, 2, out, n); }
    int read8(uint8_t id, uint8_t reg) { uint8_t v; return read(id, reg, &v, 1) ? v : -1; }
    int read16(uint8_t id, uint8_t reg) { uint8_t v[2]; return read(id, reg, v, 2) ? v[0] | v[1] << 8 : -1; }
    bool write8(uint8_t id, uint8_t reg, uint8_t v) { const uint8_t p[2] = {reg, v}; return message(id, 3, p, 2, nullptr, 0); }
    bool write16(uint8_t id, uint8_t reg, uint16_t v) { const uint8_t p[3] = {reg, uint8_t(v), uint8_t(v >> 8)}; return message(id, 3, p, 3, nullptr, 0); }
    // One message for both wheels, so they start together. Nobody answers it.
    bool pwm(uint8_t idA, uint16_t a, uint8_t idB, uint16_t b) {
        const uint8_t p[8] = {st::Pwm, 2, idA, uint8_t(a), uint8_t(a >> 8), idB, uint8_t(b), uint8_t(b >> 8)};
        return message(st::BROADCAST, 0x83, p, 8, nullptr, 0);
    }
    // Every servo on the wire: motor voltage zero, motor off.
    // The factory value of the motor voltage is FULL SPEED: this must come before a servo is ever switched on.
    void allOff() { write16(st::BROADCAST, st::Pwm, 0); write8(st::BROADCAST, st::Torque, 0); }

    bool feedback(uint8_t id, Feedback& f) {
        uint8_t d[st::FEEDBACK];
        if (!read(id, st::Position, d, sizeof d)) return false;
        const int raw = d[0] | d[1] << 8, turn = raw & 0x8000 ? -(raw & 0x7FFF) : raw, load = d[4] | d[5] << 8, amps = d[13] | d[14] << 8;
        f.position = uint16_t(turn & 4095);
        f.load = (load & 0x3FF) / 1000.f * (load & 0x400 ? -1.f : 1.f);
        f.volts = d[6] / 10.f; f.celsius = d[7]; f.status = d[9]; f.amps = (amps & 0x7FFF) * 0.0065f;
        return true;
    }

    // Motor mode, standing still, switched on. Checks every step; leaves the servo off when one of them fails.
    bool prepare(uint8_t id) {
        if (!ping(id) || !write16(id, st::Pwm, 0) || !write8(id, st::Torque, 0)) return false;
        const int mode = read8(id, st::Mode);
        if (mode < 0 || (mode != st::MODE_PWM && !keep(id, st::Mode, st::MODE_PWM))) return false;
        if (!write16(id, st::Pwm, 0) || read16(id, st::Pwm) != 0) return false;
        return write8(id, st::Torque, 1);
    }
    // Writes one permanent setting. Writes only when it differs: this memory wears out.
    bool keep(uint8_t id, uint8_t reg, uint8_t v) {
        if (read8(id, reg) == v) return true;
        if (!write8(id, st::Lock, 0)) return false;
        port_.pause(10);
        write8(id, reg, v);                                               // a new number may already answer under the new name: what counts is reading it back
        port_.pause(20);
        const uint8_t now = reg == st::Id && ping(v) ? v : id;
        const bool locked = write8(now, st::Lock, 1);
        port_.pause(10);
        return locked && read8(now, reg) == v;
    }
    // Finds servos with numbers up to `last`. Both new servos have number 1 and may answer a ping with one voice,
    // but their positions differ: that answer is garbled, and `clash` is set.
    int find(uint8_t* ids, int room, bool& clash, uint8_t last = 20) {
        int n = 0; clash = false;
        for (int id = 1; id <= last; id++) {
            const bool there = ping(uint8_t(id));
            if (!there && error != BusError::Garbled) { if (error == BusError::NoEcho) return 0; continue; }
            int bad = there ? 0 : 1; Feedback f;
            for (int k = 0; k < 4; k++) if (!feedback(uint8_t(id), f)) bad++;
            if (bad) clash = true;
            if (n < room) ids[n++] = uint8_t(id);
        }
        return n;
    }

private:
    BusPort& port_;

    static uint8_t sum(const uint8_t* d, size_t n) { unsigned s = 0; for (size_t i = 0; i < n; i++) s += d[i]; return uint8_t(~s); }

    bool message(uint8_t id, uint8_t what, const uint8_t* p, size_t np, uint8_t* out, size_t nout) {
        uint8_t tx[24], rx[32];
        tx[0] = tx[1] = 0xFF; tx[2] = id; tx[3] = uint8_t(np + 2); tx[4] = what;
        if (np) std::memcpy(tx + 5, p, np);
        tx[5 + np] = sum(tx + 2, np + 3);
        const size_t n = np + 6;
        port_.send(tx, n);
        const size_t heard = port_.receive(rx, n);
        if (heard != n || std::memcmp(rx, tx, n) != 0) { error = BusError::NoEcho; return false; }
        if (id == st::BROADCAST) { error = BusError::None; return true; }
        const size_t want = nout + 6, got = port_.receive(rx, want);
        if (got == 0) { error = BusError::NoAnswer; return false; }
        if (got != want || rx[0] != 0xFF || rx[1] != 0xFF || rx[2] != id || rx[3] != nout + 2 || sum(rx + 2, nout + 3) != rx[want - 1]) { error = BusError::Garbled; return false; }
        status = rx[4];
        if (nout) std::memcpy(out, rx + 5, nout);
        error = BusError::None;
        return true;
    }
};

// The two wheels. Forward is positive on both sides, whatever way round the servos are mounted.
class WheelServos {
public:
    static constexpr uint8_t LEFT = 1, RIGHT = 2;
    explicit WheelServos(ServoBus& b) : bus(b) {}
    ServoBus& bus;
    bool reversed[2] = {false, true};                                    // the right one is mounted the other way round
    bool backwards[2] = {false, false};                                  // position falls while the motor voltage is positive
    Feedback last[2];
    bool ready() const { return ready_; }

    // Call every 20 ms. Fills the turned steps; returns false while the wheels cannot be trusted.
    bool step(float dt, int32_t steps[2]) {
        steps[0] = steps[1] = 0;
        if (!ready_) {
            wait_ -= dt;
            if (wait_ > 0.f) return false;
            wait_ = 1.f; bus.allOff();
            if (bus.error == BusError::NoEcho) return false;
            ready_ = bus.prepare(LEFT) && bus.prepare(RIGHT) && bus.feedback(LEFT, last[0]) && bus.feedback(RIGHT, last[1]);
            if (!ready_) bus.allOff();
            missed_[0] = missed_[1] = 0;
            return ready_;
        }
        for (int i = 0; i < 2; i++) {
            Feedback f;
            if (!bus.feedback(i ? RIGHT : LEFT, f)) { if (++missed_[i] >= 5) { lost(); return false; } continue; }
            missed_[i] = 0;
            steps[i] = turned(f.position, last[i].position) * (reversed[i] != backwards[i] ? -1 : 1);
            last[i] = f;
        }
        return true;
    }
    void drive(float left, float right) {                                // -1 to 1
        if (!ready_) return;
        const float d[2] = {left, right}; uint16_t v[2];
        for (int i = 0; i < 2; i++) v[i] = signed10(int(std::lround((reversed[i] ? -d[i] : d[i]) * 1000.f)));
        bus.pwm(LEFT, v[0], RIGHT, v[1]);
    }
    void off() { bus.allOff(); ready_ = false; wait_ = 0.f; }
    uint8_t trouble() const { return last[0].status | last[1].status; }

private:
    bool ready_{false}; float wait_{0.f}; int missed_[2] = {0, 0};
    void lost() { off(); wait_ = 1.f; }
};

}  // namespace hc
