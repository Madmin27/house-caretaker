// What the setup page may do with the wheel servos. Runs in its own steady task, so a slow phone or network never keeps a wheel turning.
#pragma once
#include "busservo.h"
#include "probe.h"
#include "robot.h"

namespace hc {

class Bench {
public:
    enum class Message : uint8_t { None, Working, Found, Assigned, OnlyOne, NoAnswer, NoEcho, Garbled, LowVoltage, NotSaved, Turning, Stopped, Measured, NotTurning, Uneven };
    Message message{Message::None};
    uint8_t ids[4]{}; int count{0};
    Feedback seen[2]; bool there[2]{false, false};

    Bench(ServoBus& b, Calibration& k) : bus_(b), cal_(k) {}

    // Requests. They only leave a wish; the work happens in step().
    void scan() { want_ = Job::Scan; }
    void assign(int side) { want_ = Job::Assign; wantSide_ = side; }
    void spin(int side, int direction) { want_ = Job::Spin; wantSide_ = side; way_ = direction < 0 ? -1 : 1; hold_ = HOLD; }      // again at least every half second
    void measure() { want_ = Job::Measure; }
    void stop() { want_ = Job::Stop; }

    void step(float dt) {                                               // every 20 ms
        const Job w = want_; want_ = Job::None;
        switch (w) {
            case Job::Scan: halt(); look(); break;
            case Job::Assign: halt(); name(wantSide_); break;
            case Job::Spin: if (job_ != Job::Spin || side_ != wantSide_) { halt(); if (ready(wantSide_)) { side_ = wantSide_; job_ = Job::Spin; message = Message::Turning; } } break;
            case Job::Measure: halt(); if (ready(0) && ready(1)) begin(0); else bus_.allOff(); break;
            case Job::Stop: halt(); message = Message::Stopped; break;
            case Job::None: break;
        }
        if (job_ == Job::Spin) {
            hold_ -= dt;
            if (hold_ <= 0.f || !bus_.write16(id(), st::Pwm, signed10(int(sign(side_) * way_ * SLOW * 1000)))) { halt(); message = Message::Stopped; }
        } else if (job_ == Job::Measure) probe(dt);
        else if ((idle_ += dt) > 0.5f) { idle_ = 0.f; for (int i = 0; i < 2; i++) there[i] = bus_.feedback(uint8_t(i + 1), seen[i]); }
    }

private:
    enum class Job : uint8_t { None, Scan, Assign, Spin, Measure, Stop };
    static constexpr float HOLD = 0.5f, SLOW = 0.35f, LEAST = 6.2f;       // LEAST: below this it is not the battery that feeds the servo
    ServoBus& bus_; Calibration& cal_;
    volatile Job want_{Job::None}; volatile int wantSide_{0}, way_{1}; volatile float hold_{0.f};
    Job job_{Job::None}; int side_{0}, missed_{0}; float idle_{0.f};
    WheelProbe probe_; Feedback last_; float turn_[2]{}, dead_[2]{}; bool back_[2]{};

    uint8_t id() const { return uint8_t(side_ + 1); }
    int sign(int side) const { return cal_.reversed[side] ? -1 : 1; }
    void halt() { bus_.allOff(); job_ = Job::None; idle_ = 0.f; }
    Message why() const { return bus_.error == BusError::NoEcho ? Message::NoEcho : bus_.error == BusError::Garbled ? Message::Garbled : Message::NoAnswer; }

    bool look() {
        bool clash; count = bus_.find(ids, 4, clash);
        if (count == 0 && bus_.error != BusError::NoEcho) count = bus_.find(ids, 4, clash, 253);
        for (int i = 0; i < 2; i++) there[i] = false;
        if (count == 0) { message = why(); return false; }
        message = clash ? Message::OnlyOne : Message::Found;
        return !clash;
    }
    void name(int side) {
        if (!look()) return;
        if (count != 1) { message = Message::OnlyOne; return; }
        const uint8_t n = uint8_t(side + 1);
        if (!bus_.keep(ids[0], st::Id, n)) { message = Message::NotSaved; return; }
        ids[0] = n;
        message = bus_.keep(n, st::Mode, st::MODE_PWM) ? Message::Assigned : Message::NotSaved;
    }
    bool ready(int side) {
        const uint8_t n = uint8_t(side + 1);
        if (!bus_.feedback(n, seen[side])) { there[side] = false; message = why(); return false; }
        there[side] = true;
        if (seen[side].volts < LEAST) { message = Message::LowVoltage; return false; }
        if (!bus_.prepare(n)) { bus_.allOff(); message = why(); return false; }
        return true;
    }
    void begin(int side) { side_ = side; probe_ = WheelProbe(); missed_ = 0; last_ = seen[side]; job_ = Job::Measure; message = Message::Working; bus_.feedback(id(), last_); }
    void probe(float dt) {
        Feedback f;
        if (!bus_.feedback(id(), f)) { if (++missed_ > 4) { const Message m = why(); halt(); message = m; } return; }
        missed_ = 0; seen[side_] = f;
        const float d = probe_.step(dt, turned(f.position, last_.position), f.volts); last_ = f;
        bus_.write16(id(), st::Pwm, signed10(int(std::lround(d * 1000.f))));
        if (probe_.result == WheelProbe::Result::Running) return;
        if (probe_.result != WheelProbe::Result::Done) { halt(); message = probe_.result == WheelProbe::Result::NotTurning ? Message::NotTurning : Message::Uneven; return; }
        turn_[side_] = probe_.voltsPerTurn; dead_[side_] = probe_.dead; back_[side_] = probe_.backwards;
        if (side_ == 0) { begin(1); return; }
        halt();
        cal_.kff = (turn_[0] + turn_[1]) / 2.f / (float(M_PI) * cal_.wheelMm / 1000.f);
        cal_.dead = std::max(0.f, (dead_[0] + dead_[1]) / 2.f);
        cal_.backwards[0] = back_[0]; cal_.backwards[1] = back_[1];
        cal_.measured = true;
        message = Message::Measured;
    }
};

}  // namespace hc
