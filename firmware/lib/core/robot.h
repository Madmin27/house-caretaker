// All decisions of the board, without any hardware access, so they can be tested on a computer.
// Units: metres, seconds, radians, volts, unless the name says otherwise.
#pragma once
#include <algorithm>
#include <cmath>
#include "protocol.h"
#include "upper.h"

namespace hc {

struct Config {
    // geometry, from hardware/v0.4/base.py
    float wheelRadius = 0.047f, track = 0.172f;
    float countsPerRev = 11.f * 4.f * 46.8f;      // encoder pulses x quadrature x gear ratio
    // speed limits
    float maxSpeed = 0.25f, maxTurn = 2.0f, creepSpeed = 0.06f, reverseSpeed = 0.10f;
    float accel = 0.5f, brake = 2.0f, turnAccel = 6.f, turnBrake = 15.f;
    float reverseBudget = 0.30f;                  // there is no sensor at the back
    // charging dock: let the feet down, then back up slowly until they touch a voltage
    float dockSpeed = 0.05f, dockSettle = 0.16f, dockReach = 0.36f, undockDistance = 0.25f;
    float footFolded = 90.f, footRate = 180.f;    // degrees; 0 is straight down
    // sensors
    uint16_t obstacleStopMm = 150, obstacleGoMm = 180, obstacleSlowMm = 400;
    uint16_t cliffMm = 125, cliffMinMm = 25;      // floor is ~77 mm away along the sensor axis; calibrate. Below the minimum something covers the sensor
    float sensorMaxAge = 0.10f, quietTime = 1.0f, cliffClearTime = 0.30f;
    float headingGain = 4.f;
    float linkTimeout = 0.50f, tipDeg = 25.f;
    // wheel controller, volts per m/s
    float kff = 22.f, kp = 20.f, ki = 60.f, deadVolts = 0.8f, maxVolts = 12.f;
    // battery (LiFePO4 4S)
    float battWarn = 12.4f, battNoDrive = 11.6f, battOff = 10.8f, battPresent = 6.f, battOffTime = 10.f, battRecover = 0.6f, supplyMin = 10.f;
    float battVolts[8] = {10.8f, 11.8f, 12.4f, 12.8f, 13.0f, 13.1f, 13.2f, 13.4f};
    float battShare[8] = {0.f, 6.f, 12.f, 25.f, 45.f, 65.f, 85.f, 100.f};
    // head
    float headMin = -10.f, headMax = 30.f, headRate = 60.f;
    // driving with something in the hands
    float carrySpeed = 0.10f, carryTurn = 0.8f;
    bool arms = true, dock = true;                // the test chassis has neither
};

// What the setup page measures and the board remembers.
struct Calibration {
    float wheelMm = 66.f, trackMm = 150.f;        // wheel diameter, distance between the middles of the two tyres
    float kff = 29.5f, dead = 1.2f;               // volts per m/s, volts before the wheel starts to turn: from the data sheet until measured
    bool reversed[2] = {false, true};             // left, right: which one is mounted the other way round
    bool backwards[2] = {false, false};           // the position falls while the motor voltage is positive
    bool measured = false;                        // kff and dead come from a measurement
    uint16_t floorMm[2] = {0, 0};                 // what the two stair sensors see on a flat floor; 0 is not measured yet
};

// The test chassis: a bought acrylic plate, two ST3215-HS servos as wheel motors, two 18650 cells in series.
inline Config testChassis(const Calibration& k) {
    Config c;
    c.wheelRadius = k.wheelMm / 2000.f; c.track = k.trackMm / 1000.f; c.countsPerRev = 4096.f;
    c.maxSpeed = 0.12f; c.maxTurn = 1.2f; c.creepSpeed = 0.05f; c.reverseSpeed = 0.08f;       // two cells leave little voltage in reserve
    c.kff = k.kff; c.deadVolts = k.dead; c.kp = 10.f; c.ki = 40.f; c.maxVolts = 8.4f;
    c.battWarn = 7.0f; c.battNoDrive = 6.7f; c.battOff = 6.4f; c.battPresent = 5.f; c.battRecover = 0.4f; c.supplyMin = 6.f;
    const float v[8] = {6.4f, 6.8f, 7.0f, 7.2f, 7.4f, 7.6f, 7.9f, 8.3f}, p[8] = {0.f, 5.f, 12.f, 25.f, 45.f, 60.f, 78.f, 100.f};
    for (int i = 0; i < 8; i++) { c.battVolts[i] = v[i]; c.battShare[i] = p[i]; }
    c.headMin = c.headMax = 0.f; c.arms = c.dock = false;             // the phone does not tilt
    const int low = std::min(k.floorMm[0], k.floorMm[1]), high = std::max(k.floorMm[0], k.floorMm[1]);
    c.cliffMm = low == 0 ? 0 : uint16_t(high + 45);                    // not measured: everything counts as a drop, so the robot does not drive forward
    c.cliffMinMm = uint16_t(low / 3);
    return c;
}

constexpr uint16_t RANGE_CLEAR = 8190;            // VL53L0X value for "nothing in range"
struct Range { uint16_t mm{0xFFFF}; float age{1e9f}; };

struct Inputs {
    float dt{0.02f};
    int32_t countsLeft{0}, countsRight{0};        // since the last step, forward positive
    Range front, cliffLeft, cliffRight;
    float battery{0.f};                           // volts at the pack
    bool charging{false}, linked{false};          // charging: the full 20 V are there
    bool touch{false};                            // the feet feel some voltage; a waiting dock gives about 4 V
    bool imu{false};
    float yawRate{0.f};                           // rad/s from the gyro, left is positive; its zero error is learned while standing
    float tiltDeg{0.f};                           // angle between the robot and straight up
    bool wheels{true};                            // false: the wheel motors do not answer
};

struct Outputs {
    float left{0.f}, right{0.f};                  // motor duty, -1..1
    float headDeg{0.f};
    UpperOutputs upper;
    float footDeg{90.f}; bool feetOn{false};      // charging feet; without pulses the gears hold them
    bool powerOff{false};
};

inline float clampf(float v, float lo, float hi) { return std::min(hi, std::max(lo, v)); }
inline float approach(float v, float target, float step) { return v < target ? std::min(target, v + step) : std::max(target, v - step); }

// Difference of a hardware counter that restarts from zero at +/-32767.
inline int32_t counterDelta(int16_t now, int16_t last) {
    int32_t d = int32_t(now) - last;
    if (d > 16383) d -= 32767;
    if (d < -16383) d += 32767;
    return d;
}

// Rough charge estimate. The LiFePO4 curve is flat, so expect +/-15 points in the middle.
inline uint8_t batteryPercent(float v, const Config& c = {}) {
    const float *V = c.battVolts, *P = c.battShare;
    if (v <= V[0]) return 0;
    for (int i = 1; i < 8; i++)
        if (v < V[i]) return uint8_t(P[i - 1] + (P[i] - P[i - 1]) * (v - V[i - 1]) / (V[i] - V[i - 1]));
    return 100;
}

class Wheel {
public:
    float speed{0.f};
    // Returns the motor voltage. `fault` is set when the wheel is blocked or the encoder contradicts the motor.
    float step(const Config& c, float target, float measured, float dt, Fault& fault) {
        speed += (measured - speed) * std::min(1.f, dt / 0.04f);
        if (std::fabs(target) < 1e-3f) { integral_ = 0; stall_ = wrong_ = 0; return 0.f; }
        const float e = target - speed;
        const float base = c.kff * target + std::copysign(c.deadVolts, target) + c.kp * e;
        const float next = integral_ + c.ki * e * dt;
        float u = base + next;
        if (std::fabs(u) <= c.maxVolts) integral_ = next;           // anti-windup
        u = clampf(base + integral_, -c.maxVolts, c.maxVolts);
        stall_ = (std::fabs(u) > 4.f && std::fabs(speed) < 0.010f) ? stall_ + dt : 0.f;
        wrong_ = (std::fabs(u) > 3.f && speed * u < 0 && std::fabs(speed) > 0.05f) ? wrong_ + dt : 0.f;
        if (stall_ > 0.6f) fault = Fault::Stall;
        if (wrong_ > 0.25f) fault = Fault::Encoder;                 // e.g. swapped encoder wires: would run away
        return u;
    }
    void reset() { integral_ = stall_ = wrong_ = 0; }
    void forgive() { stall_ = 0; }
private:
    float integral_{0.f}, stall_{0.f}, wrong_{0.f};
};

class Robot {
public:
    explicit Robot(Config c = {}) : cfg(c), reverseLeft_(c.reverseBudget) {}
    Config cfg;
    State state;
    UpperBody upper;
    LightMode light{LightMode::Auto};
    uint8_t r{0}, g{0}, b{0};
    bool resting{false};                    // the phone sleeps and the board keeps watch: motors and distance sensors off, few messages

    void command(const Command& k) {
        state.seq = k.seq; quiet_ = 0.f; resting = k.op == Op::Rest;      // every other command ends the rest
        switch (k.op) {
            case Op::KeepAlive: break;
            case Op::Drive:
                if (state.move == MoveState::Running) state.move = MoveState::Aborted;
                wantV_ = k.a / 1000.f; wantW_ = k.b / 1000.f; driveAge_ = 0; break;
            case Op::Stop: stop(); break;
            case Op::Head: headTarget_ = clampf(k.a, cfg.headMin, cfg.headMax); break;
            case Op::Light: light = k.light; r = k.r; g = k.g; b = k.bl; break;
            case Op::ClearFault: state.fault = Fault::None; left_.reset(); right_.reset(); break;
            case Op::Move: startMove(k.a / 1000.f, k.b / 10.f * float(M_PI) / 180.f); break;
            case Op::Rest: stop(); if (upper.parked()) upper.off(); break;
            case Op::Dock: if (cfg.dock) startDock(k.a == 1); else state.move = MoveState::Aborted; break;
            case Op::Arm: upperCommand(upper.move(k.a, Pose(k.b))); break;
            case Op::Hand: upperCommand(upper.hand(k.a, k.b / 100.f)); break;
            case Op::Waist: upperCommand(upper.turn(k.a)); break;
            case Op::Upper: upperCommand(k.a == 0 ? (upper.off(), true) : k.a == 1 ? cfg.arms && upper.wake() : upper.park()); break;
        }
    }

    Outputs step(const Inputs& in) {
        const float dt = clampf(in.dt, 0.001f, 0.1f);
        uint16_t flags = 0;

        // --- odometry
        const float perCount = 2.f * float(M_PI) * cfg.wheelRadius / cfg.countsPerRev;
        const float dl = in.countsLeft * perCount, dr = in.countsRight * perCount;
        const float ds = (dl + dr) / 2.f; float da = (dr - dl) / cfg.track;
        if (in.imu) {                                               // the gyro also sees a turn when a wheel slips on a sill or a carpet
            const bool still = in.countsLeft == 0 && in.countsRight == 0 && v_ == 0.f && w_ == 0.f && std::fabs(in.yawRate - bias_) < 0.1f;
            stillTime_ = still ? stillTime_ + dt : 0.f;
            if (stillTime_ > 0.5f) { bias_ += (in.yawRate - bias_) * std::min(1.f, dt / (biasKnown_ ? 2.f : 0.3f)); if (stillTime_ > 1.5f) biasKnown_ = true; }
            if (biasKnown_) da = (in.yawRate - bias_) * dt;
        }
        reverseLeft_ = clampf(reverseLeft_ + ds, 0.f, cfg.reverseBudget);

        // --- battery
        if (in.battery > cfg.battPresent) {
            volts_ = volts_ == 0.f ? in.battery : volts_ + (in.battery - volts_) * std::min(1.f, dt / 1.f);
            if (volts_ < cfg.battWarn) flags |= BatteryLow;
            if (volts_ < cfg.battNoDrive) empty_ = true;
            if (volts_ > cfg.battNoDrive + cfg.battRecover) empty_ = false;
            offTime_ = (volts_ < cfg.battOff && !in.charging) ? offTime_ + dt : 0.f;
        } else { volts_ = 0.f; offTime_ = 0.f; empty_ = true; flags |= BatteryUnknown; }
        if (empty_) flags |= BatteryEmpty;

        // --- what the phone wants
        driveAge_ += dt; quiet_ += dt;
        if (!in.linked && quiet_ > 60.f) resting = true;             // nobody there: the board goes on listening alone
        const bool alive = in.linked && quiet_ < cfg.quietTime;    // connected, and the app is not hanging
        if (!alive && aliveBefore_) stop();                         // the phone went away; the arms stop and keep holding
        aliveBefore_ = alive;
        float v = 0.f, w = 0.f;
        chargeTime_ = in.charging || in.touch ? chargeTime_ + dt : 0.f;         // a few millimetres further, so the pads do not stop on the edge of the contacts
        if (state.move == MoveState::Running && docking_ && chargeTime_ >= cfg.dockSettle) { state.move = MoveState::Done; docking_ = false; docked_ = true; }   // arrived
        if (state.move != MoveState::Running) docking_ = undocking_ = false;
        if (state.move == MoveState::Running) runMove(ds, da, dt, v, w);
        else if (driveAge_ <= cfg.linkTimeout) { v = wantV_; w = wantW_; }
        else if (wantV_ != 0.f || wantW_ != 0.f) flags |= LinkTimeout;
        v = clampf(v, -cfg.maxSpeed, cfg.maxSpeed); w = clampf(w, -cfg.maxTurn, cfg.maxTurn);

        // --- charging feet: folded away unless the robot is on the dock or on its way there. The wheels wait for them.
        if (docking_) footGoal_ = 0.f;
        else if (undocking_ || (!in.charging && (!docked_ || v != 0.f || w != 0.f))) { footGoal_ = cfg.footFolded; docked_ = false; }
        footTime_ = foot_ == footGoal_ ? footTime_ + dt : 0.f;
        foot_ = approach(foot_, footGoal_, cfg.footRate * dt);
        if (footTime_ < 0.3f && (docking_ || undocking_ || foot_ != cfg.footFolded || footTime_ == 0.f)) v = w = 0.f;

        // --- what the board allows. Nothing here depends on the phone.
        const bool wanted = v != 0.f || w != 0.f;
        if (!upper.parked()) {                                      // arms out or waist turned: stand still, or creep with a lifted toy
            const bool creep = upper.carrying();
            v = creep ? clampf(v, -cfg.carrySpeed, cfg.carrySpeed) : 0.f; w = creep ? clampf(w, -cfg.carryTurn, cfg.carryTurn) : 0.f;
        }
        const bool stale = !fresh(in.front) || !floorSeen(in.cliffLeft) || !floorSeen(in.cliffRight);
        if (stale) flags |= SensorFault;
        const bool edge = isCliff(in.cliffLeft) || isCliff(in.cliffRight);
        cliffHold_ = edge ? cfg.cliffClearTime : std::max(0.f, cliffHold_ - dt);
        if (cliffHold_ > 0.f) flags |= Cliff;
        if (fresh(in.front) && in.front.mm < cfg.obstacleStopMm) blocked_ = true;
        if (fresh(in.front) && in.front.mm > cfg.obstacleGoMm) blocked_ = false;
        if (blocked_) flags |= ObstacleStop;
        if (v > 0.f) {
            if (stale || cliffHold_ > 0.f || blocked_) { v = 0.f; }
            else if (in.front.mm < cfg.obstacleSlowMm) {
                const float k = float(in.front.mm - cfg.obstacleStopMm) / (cfg.obstacleSlowMm - cfg.obstacleStopMm);
                const float limit = cfg.creepSpeed + (cfg.maxSpeed - cfg.creepSpeed) * clampf(k, 0.f, 1.f);
                if (v > limit) { v = limit; flags |= ObstacleSlow; }
            }
        } else if (v < 0.f) {
            const float left = docking_ ? 1.f : reverseLeft_;       // onto the dock: startDock has its own limit
            const float room = std::sqrt(2.f * cfg.accel * std::max(0.f, left - 0.005f));
            v = -std::min({-v, cfg.reverseSpeed, room});
            if (left < 0.01f) { v = 0.f; flags |= ReverseLimit; }
        }
        if (in.imu) {
            flags |= ImuPresent;
            tipTime_ = in.tiltDeg > cfg.tipDeg ? tipTime_ + dt : 0.f;
            if (tipTime_ > 0.15f) state.fault = Fault::Tipped;
        }
        if (in.charging) flags |= Charging;
        if (!in.wheels) flags |= SensorFault;
        const bool off = !in.wheels || state.fault != Fault::None || (empty_ && !docking_) || (in.charging && !undocking_ && !docking_);
        if (off) { v = w = 0.f; }

        // --- smooth ramps; braking is always quicker than speeding up
        const bool slower = std::fabs(v) < std::fabs(v_) || v * v_ < 0.f;
        v_ = approach(v_, v, (slower ? cfg.brake : cfg.accel) * dt);
        const bool slowerTurn = std::fabs(w) < std::fabs(w_) || w * w_ < 0.f;
        w_ = approach(w_, w, (slowerTurn ? cfg.turnBrake : cfg.turnAccel) * dt);

        if (state.move == MoveState::Running) {                      // give up when held back for too long
            const bool held = off || (wanted && std::fabs(v_) < 0.005f && std::fabs(w_) < 0.05f);
            heldTime_ = held ? heldTime_ + dt : 0.f;
            if (heldTime_ > 1.0f) { state.move = MoveState::Aborted; }
        }

        // --- straight on: win back the lost heading, e.g. when one wheel meets a carpet first
        if (v_ != 0.f && w_ == 0.f) drift_ += da; else drift_ = 0.f;
        const float hold = clampf(-cfg.headingGain * drift_, -0.8f, 0.8f);

        // --- wheels
        Outputs out;
        Fault f = Fault::None;
        const float ul = left_.step(cfg, v_ - (w_ + hold) * cfg.track / 2.f, dl / dt, dt, f);
        const float ur = right_.step(cfg, v_ + (w_ + hold) * cfg.track / 2.f, dr / dt, dt, f);
        if (f == Fault::Stall && turning_ && state.move == MoveState::Running && std::fabs(da) > 0.08f * dt) {
            f = Fault::None; left_.forgive(); right_.forgive();       // one wheel leans against the edge of a rug, but the robot does turn
        }
        if (f == Fault::Stall && state.move == MoveState::Running && (docking_ || ++stuck_ < 3)) {      // a move that does not work is given up; a fault only after three in a row
            f = Fault::None; docking_ = false; state.move = MoveState::Aborted; v_ = w_ = 0.f; left_.reset(); right_.reset();
        }
        if (state.move == MoveState::Done) stuck_ = 0;
        if (f != Fault::None && state.fault == Fault::None) state.fault = f;
        if (!off) {
            const float supply = std::max(volts_, cfg.supplyMin);
            out.left = clampf(ul / supply, -1.f, 1.f); out.right = clampf(ur / supply, -1.f, 1.f);
        } else { v_ = w_ = 0.f; left_.reset(); right_.reset(); }

        // --- head and feet
        head_ = approach(head_, headTarget_, cfg.headRate * dt);
        out.headDeg = head_;
        out.footDeg = foot_; out.feetOn = state.fault == Fault::None && (footTime_ < 0.5f || docking_);
        out.powerOff = offTime_ > cfg.battOffTime;

        // --- waist and arms: only while the wheels stand still
        const bool standing = v_ == 0.f && w_ == 0.f && std::fabs(left_.speed) < 0.01f && std::fabs(right_.speed) < 0.01f;
        if (upper.mode == Upper::Ready) flags |= UpperReady;
        if (upper.moving()) flags |= UpperMoving;
        if (upper.parked()) flags |= UpperParked;
        if (refused_) flags |= UpperRefused;
        UpperBody::In u;
        u.dt = dt; u.standing = standing; u.fault = state.fault != Fault::None; u.imu = in.imu; u.tiltDeg = in.tiltDeg; u.alive = alive;
        u.floor = !(isCliff(in.cliffLeft) && isCliff(in.cliffRight)) && fresh(in.cliffLeft) && fresh(in.cliffRight);
        u.batteryLow = flags & BatteryLow; u.batteryEmpty = empty_; u.charging = in.charging;
        out.upper = upper.step(u);

        // --- report
        const float mv = (left_.speed + right_.speed) / 2.f, mw = (right_.speed - left_.speed) / cfg.track;
        if (std::fabs(mv) > 0.01f || std::fabs(mw) > 0.1f) flags |= Driving;
        state.flags = flags;
        state.batteryMv = uint16_t(volts_ * 1000.f); state.batteryPct = volts_ == 0.f ? 0 : batteryPercent(volts_, cfg);
        state.headDeg = int8_t(std::lround(head_));
        state.frontMm = fresh(in.front) ? in.front.mm : 0xFFFF;
        state.cliffLeftMm = fresh(in.cliffLeft) ? in.cliffLeft.mm : 0xFFFF;
        state.cliffRightMm = fresh(in.cliffRight) ? in.cliffRight.mm : 0xFFFF;
        state.speedMmS = int16_t(std::lround(mv * 1000.f)); state.turnMradS = int16_t(std::lround(mw * 1000.f));
        return out;
    }

private:
    bool fresh(const Range& q) const { return q.age <= cfg.sensorMaxAge && q.mm != 0xFFFF; }
    bool floorSeen(const Range& q) const { return fresh(q) && q.mm >= cfg.cliffMinMm; }     // a covered sensor is as bad as none
    // No echo from the floor counts as a drop: a very dark floor stops the robot, stairs never go unnoticed because of it.
    bool isCliff(const Range& q) const { return fresh(q) && q.mm > cfg.cliffMm; }

    void upperCommand(bool ok) { refused_ = !ok; if (ok) upper.resume(); }
    void stop() {
        wantV_ = wantW_ = 0.f; upper.freeze();
        if (state.move == MoveState::Running) state.move = MoveState::Aborted;
    }
    void startMove(float dist, float angle) {
        wantV_ = wantW_ = 0.f; docking_ = undocking_ = false;
        const bool one = (dist != 0.f) != (angle != 0.f);
        if (!one || std::fabs(dist) > 1.0f || std::fabs(angle) > 3.15f || dist < -cfg.reverseBudget) { state.move = MoveState::Aborted; return; }
        turning_ = angle != 0.f; remaining_ = turning_ ? angle : dist;
        moveTime_ = heldTime_ = 0.f;
        moveLimit_ = 3.f + std::fabs(remaining_) / (turning_ ? 0.4f : 0.05f);
        state.move = MoveState::Running;
    }
    void startDock(bool in) {                                       // the app has already placed the robot with its back to the dock
        if (!in && !docked_ && !(state.flags & Charging)) { state.move = MoveState::Aborted; return; }
        wantV_ = wantW_ = 0.f; turning_ = false; docking_ = in; undocking_ = !in;
        remaining_ = in ? -cfg.dockReach : cfg.undockDistance;
        moveTime_ = heldTime_ = 0.f; moveLimit_ = 13.f; state.move = MoveState::Running;
    }
    void runMove(float ds, float da, float dt, float& v, float& w) {
        remaining_ -= turning_ ? da : ds; moveTime_ += dt;
        const float left = std::fabs(remaining_), tol = turning_ ? 0.01f : 0.003f;
        if (left < tol) { state.move = docking_ ? MoveState::Aborted : MoveState::Done; return; }      // no charge after the whole way: missed it
        if (moveTime_ > moveLimit_) { state.move = MoveState::Aborted; return; }
        const float top = turning_ ? 1.2f : 0.18f, low = turning_ ? 0.25f : 0.03f, a = turning_ ? 2.f : 0.25f;
        float s = std::copysign(clampf(std::sqrt(2.f * a * left), low, top), remaining_);
        if (docking_ || undocking_) s = clampf(s, -cfg.dockSpeed, cfg.dockSpeed);
        (turning_ ? w : v) = s;
    }

    Wheel left_, right_;
    float wantV_{0}, wantW_{0}, driveAge_{1e6f}, quiet_{1e6f}, v_{0}, w_{0};
    float reverseLeft_, volts_{0}, offTime_{0}, cliffHold_{0}, tipTime_{0};
    bool empty_{false}, blocked_{false}, aliveBefore_{false}, turning_{false}, docking_{false}, undocking_{false}, refused_{false};
    float chargeTime_{0}, drift_{0}, remaining_{0}, moveTime_{0}, moveLimit_{0}, heldTime_{0};
    float head_{0}, headTarget_{0};
    float foot_{0}, footGoal_{0}, footTime_{0};                   // after a reset the feet may be down
    bool docked_{false}, biasKnown_{false};
    float bias_{0}, stillTime_{0};
    int stuck_{0};
};

}  // namespace hc
