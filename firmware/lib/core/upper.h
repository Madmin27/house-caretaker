// Waist and arms: which moves are allowed, and how fast. No hardware access, so it can be tested on a computer.
// The poses and the moves between them are the ones checked for collisions in hardware/v0.4/check.py.
// Hobby servos report nothing back: the angles here are what the servos were told, not where they are.
// Directions are the robot's own: side 0 is its left arm, a positive waist angle turns it to its left.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace hc {

enum class Pose : uint8_t { Rest = 0, Lift = 1, Reach = 2, Drop = 3, Raise = 4 };
constexpr int POSES = 5;
enum class Upper : uint8_t { Off = 0, Homing = 1, Ready = 2 };

struct Joints { float shoulder, forearm; };       // degrees above the horizontal, 90 is straight up
constexpr Joints POSE[POSES] = {{4.f, 82.f}, {20.f, 15.f}, {-33.f, -34.f}, {32.f, -12.f}, {48.f, 100.f}};
constexpr Pose PARENT[POSES] = {Pose::Rest, Pose::Rest, Pose::Lift, Pose::Lift, Pose::Rest};   // the only allowed moves

struct UpperConfig {
    float handShut = -7.f, handOpen = 20.f;                       // finger angle
    float waistMax = 88.f;
    float reachFrom = 5.f, reachTo = 88.f;                        // waist angles, towards the arm's own side, at which it may go down
    float straight = 1.5f;                                        // the waist counts as straight below this angle
    float shoulderRate = 45.f, elbowRate = 70.f, handRate = 40.f, waistRate = 45.f, waistAccel = 90.f;   // degrees, seconds
    float homeTime = 0.8f;                                        // per joint group, while the servos find their first position
    float settle = 0.35f;                                         // the robot must stand still this long before anything moves
    float holdTime = 60.f, emptyHold = 2.f;                       // how long a stopped arm keeps holding before the servos are let go
    float leanDeg = 8.f, tipDeg = 25.f, tipTime = 0.15f;
};

struct Arm {
    Pose from{Pose::Rest}, to{Pose::Rest}, goal{Pose::Rest};
    float s{1.f}, hand{-7.f}, handGoal{-7.f};
    bool resting() const { return s >= 1.f && to == goal; }
    bool at(Pose p) const { return s >= 1.f && to == p; }
    bool low() const { return to == Pose::Reach || from == Pose::Reach ? !(s >= 1.f && to != Pose::Reach) : false; }
    float k() const { return s * s * (3.f - 2.f * s); }           // gentle start and stop
    Joints joints() const {
        const Joints a = POSE[int(from)], b = POSE[int(to)];
        return {a.shoulder + (b.shoulder - a.shoulder) * k(), a.forearm + (b.forearm - a.forearm) * k()};
    }
};

struct UpperOutputs {                                             // servo angles in degrees; a servo that is not on gets no pulses
    float waist{0}, shoulder[2]{}, elbow[2]{}, hand[2]{};         // elbow: forearm relative to the upper arm; 0 right, 1 left
    bool waistOn{false}, elbowsOn{false}, shouldersOn{false}, handsOn{false};
};

class UpperBody {
public:
    explicit UpperBody(UpperConfig c = {}) : cfg(c) {}
    UpperConfig cfg;
    Arm arm[2];
    Upper mode{Upper::Off};

    // --- commands; false means refused, nothing changes
    // Before waking, a person puts both arms into the rest position by hand and the waist straight: nothing here can measure it.
    bool wake() { if (!fit_) return false; if (mode == Upper::Off) { mode = Upper::Homing; t_ = 0.f; } return true; }
    void off() { mode = Upper::Off; for (Arm& a : arm) a = Arm{}; waist_ = waistV_ = waistGoal_ = held_ = 0.f; frozen_ = waistAfter_ = false; }
    bool turn(float deg) {
        if (mode != Upper::Ready || !fit_ || arm[0].low() || arm[1].low() || arm[0].goal == Pose::Reach || arm[1].goal == Pose::Reach) return false;
        waistGoal_ = std::min(cfg.waistMax, std::max(-cfg.waistMax, deg)); return true;
    }
    bool move(int side, Pose p) {
        if (mode != Upper::Ready || side < 0 || side > 1 || int(p) >= POSES) return false;
        if (!fit_ || (tired_ && p != Pose::Rest && p != Pose::Lift)) return false;       // battery low: only back towards rest
        if (p == Pose::Reach && (!mayReach(side) || arm[1 - side].low() || arm[1 - side].goal == Pose::Reach)) return false;
        arm[side].goal = p; return true;
    }
    bool hand(int side, float open) {                             // 0 shut, 1 fully open
        if (mode != Upper::Ready || side < 0 || side > 1) return false;
        const Arm& a = arm[side];
        if (open > 0.f && !(a.resting() && a.to != Pose::Rest)) return false;
        arm[side].handGoal = cfg.handShut + (cfg.handOpen - cfg.handShut) * std::min(1.f, std::max(0.f, open)); return true;
    }
    bool park() { bool ok = true; for (int i = 0; i < 2; i++) ok &= move(i, Pose::Rest); waistAfter_ = ok; return ok; }
    void freeze() {                                               // stop where it is and keep holding
        frozen_ = true; waistAfter_ = false;
    }
    void resume() { frozen_ = false; held_ = 0.f; }

    // --- what the wheels need to know
    bool parked() const { return mode == Upper::Off || (mode == Upper::Ready && straight() && arm[0].at(Pose::Rest) && arm[1].at(Pose::Rest) && still()); }
    bool carrying() const {                                       // lifted in front, waist straight: slow driving is allowed
        auto ok = [](const Arm& a) { return a.at(Pose::Rest) || a.at(Pose::Lift); };
        return mode == Upper::Ready && straight() && ok(arm[0]) && ok(arm[1]) && still();
    }
    bool moving() const { return mode == Upper::Homing || !still(); }
    bool frozen() const { return frozen_; }
    float waist() const { return waist_; }
    bool mayReach(int side) const {
        const float w = side == 0 ? waist_ : -waist_, g = side == 0 ? waistGoal_ : -waistGoal_;
        return std::fabs(w - g) < 0.5f && w >= cfg.reachFrom && w <= cfg.reachTo;
    }

    struct In {
        float dt{0.02f};
        bool standing{false};                                     // the wheels are stopped and told to stay so
        bool fault{false}, imu{false}, floor{false};              // floor: both floor sensors see it, so nobody is carrying the robot
        bool batteryLow{false}, batteryEmpty{false}, charging{false};
        bool alive{false};                                        // the phone is connected and talking
        float tiltDeg{0.f};
    };
    UpperOutputs step(const In& in) {
        const float dt = in.dt;
        lean_ = in.tiltDeg > cfg.leanDeg ? lean_ + dt : 0.f; tip_ = in.tiltDeg > cfg.tipDeg ? tip_ + dt : 0.f;
        fit_ = in.imu && in.floor && lean_ == 0.f && !in.fault && !in.batteryEmpty && !in.charging && in.alive;
        tired_ = in.batteryLow;
        if (in.fault || tip_ > cfg.tipTime || (!in.imu && mode != Upper::Off)) off();       // let go: no pulses, nothing keeps pressing
        if (mode != Upper::Off && (!in.alive || !in.floor || lean_ > cfg.tipTime || in.batteryEmpty || in.charging)) freeze();
        held_ = frozen_ && mode != Upper::Off && !parkedPose() ? held_ + dt : 0.f;
        if (held_ > cfg.holdTime || (held_ > cfg.emptyHold && (in.batteryEmpty || in.charging))) off();
        const bool standing = in.standing;
        stood_ = standing ? stood_ + dt : 0.f;
        if (mode == Upper::Homing && stood_ >= cfg.settle && !frozen_) {      // one group after the other: less current, less swing
            t_ += dt; if (t_ > 4.f * cfg.homeTime) mode = Upper::Ready;
        }
        if (mode == Upper::Ready && stood_ >= cfg.settle && !frozen_) {
            for (int i = 0; i < 2; i++) stepArm(i, dt);
            if (waistAfter_ && arm[0].at(Pose::Rest) && arm[1].at(Pose::Rest)) { waistGoal_ = 0.f; waistAfter_ = false; }
            if (arm[0].resting() && arm[1].resting() && !arm[0].low() && !arm[1].low()) stepWaist(dt); else waistV_ = 0.f;   // one big servo at a time
        } else waistV_ = 0.f;
        UpperOutputs o;
        o.waist = waist_;
        for (int i = 0; i < 2; i++) { const Joints j = arm[i].joints(); o.shoulder[i] = j.shoulder; o.elbow[i] = j.forearm - j.shoulder; o.hand[i] = arm[i].hand; }
        const float n = mode == Upper::Ready ? 9.f : mode == Upper::Homing && t_ > 0.f ? t_ / cfg.homeTime : -1.f;
        o.elbowsOn = n >= 0.f; o.shouldersOn = n >= 1.f; o.handsOn = n >= 2.f; o.waistOn = n >= 3.f;
        return o;
    }

private:
    bool parkedPose() const { return arm[0].at(Pose::Rest) && arm[1].at(Pose::Rest); }
    bool straight() const { return std::fabs(waist_) < cfg.straight && std::fabs(waistGoal_) < cfg.straight; }
    bool still() const {
        for (const Arm& a : arm) if (!a.resting() || std::fabs(a.hand - a.handGoal) > 0.5f) return false;
        return std::fabs(waist_ - waistGoal_) < 0.5f && !waistAfter_;
    }
    static Pose hop(Pose at, Pose goal) {                         // next pose on the way through the tree
        for (Pose p = goal; p != Pose::Rest; p = PARENT[int(p)]) if (PARENT[int(p)] == at) return p;
        return PARENT[int(at)];
    }
    void stepArm(int i, float dt) {
        Arm& a = arm[i];
        if (a.s >= 1.f && a.to != a.goal) {
            const Pose n = hop(a.to, a.goal);
            const bool shut = n == Pose::Rest || a.to == Pose::Rest;   // passes the phone: only with a closed hand
            const float limit = shut ? cfg.handShut : cfg.handOpen;
            if (a.handGoal > limit) a.handGoal = limit;
            if (n == Pose::Reach && !mayReach(i)) { a.goal = a.to; return; }
            if (a.hand <= limit + 0.5f) { a.from = a.to; a.to = n; a.s = 0.f; }
        } else if (a.s < 1.f && a.goal != a.to && hop(a.to, a.goal) == a.from) {   // changed its mind on the way
            std::swap(a.from, a.to); a.s = 1.f - a.s;
        }
        if (a.s < 1.f) {
            const Joints p = POSE[int(a.from)], q = POSE[int(a.to)];
            const float need = 1.5f * std::max(std::fabs(q.shoulder - p.shoulder) / cfg.shoulderRate, std::fabs((q.forearm - q.shoulder) - (p.forearm - p.shoulder)) / cfg.elbowRate);
            a.s = std::min(1.f, a.s + dt / std::max(need, 0.1f));
        }
        const float d = cfg.handRate * dt;
        a.hand = a.hand < a.handGoal ? std::min(a.handGoal, a.hand + d) : std::max(a.handGoal, a.hand - d);
    }
    void stepWaist(float dt) {
        const float e = waistGoal_ - waist_, top = std::min(cfg.waistRate, std::sqrt(2.f * cfg.waistAccel * std::fabs(e)));
        const float v = std::fabs(e) < 0.05f ? 0.f : std::copysign(top, e);
        waistV_ = waistV_ < v ? std::min(v, waistV_ + cfg.waistAccel * dt) : std::max(v, waistV_ - 2.f * cfg.waistAccel * dt);
        const float d = waistV_ * dt;
        waist_ = std::fabs(d) >= std::fabs(e) && d * e >= 0.f ? waistGoal_ : waist_ + d;
    }
    float waist_{0}, waistV_{0}, waistGoal_{0}, t_{0}, stood_{0};
    float lean_{0}, tip_{0}, held_{0};
    bool frozen_{false}, waistAfter_{false}, fit_{false}, tired_{false};
};

}  // namespace hc
