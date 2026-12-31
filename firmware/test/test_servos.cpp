// Host tests for the wheel servos, against simulated servos on one wire.
#include <cstdio>
#include <vector>
#include "busservo.h"
#include "bench.h"
#include "probe.h"
#include "robot.h"
using namespace hc;
static int failed = 0, checks = 0;
#define CHECK(x) do { ++checks; if (!(x)) { ++failed; std::printf("FAIL line %d: %s\n", __LINE__, #x); } } while (0)

struct Servo {                                                          // as delivered: number 1, position mode, motor voltage register at full speed
    uint8_t m[80]{}, kept[80]{}; bool power{true}; double pos{1000}, speed{0}; float volts{7.6f}, load{0}; int kept_writes{0}; bool everFull{false};
    int direction{1}; bool newName{false};                              // answers a change of number already under the new one
    explicit Servo(double p = 1000) : pos(p) { m[5] = 1; m[14] = 140; m[15] = 40; m[33] = 0; m[44] = 1000 & 255; m[45] = 1000 >> 8; m[55] = 1; std::memcpy(kept, m, sizeof m); }
    void restart() { std::memcpy(m, kept, sizeof m); m[40] = 0; m[44] = 1000 & 255; m[45] = 1000 >> 8; m[55] = 1; }
    float duty() const { const int v = m[44] | m[45] << 8; return m[40] == 1 && m[33] == 2 ? (v & 1023) / 1000.f * (v & 1024 ? -1 : 1) : 0.f; }
    void run(float dt) {
        if (!power) { speed = 0; return; }
        if (m[40] == 1 && std::fabs(duty()) > .95f) everFull = true;
        if (m[40] == 1 && m[33] == 0) everFull = true;                  // switched on in position mode: would jump
        const float u = duty() * volts, d = std::fabs(u) < 1.2f ? 0 : u - std::copysign(1.2f, u);
        const double target = load > 0 ? 0 : d / 6.1 * direction;       // turns per second
        speed += (target - speed) * std::min(1.f, dt / .05f); pos += speed * 4096 * dt;
    }
    void write(int a, const uint8_t* d, int n) {
        for (int i = 0; i < n; i++) { m[a + i] = d[i]; if (a + i < 40 && m[55] == 0) { kept[a + i] = d[i]; kept_writes++; } }
    }
    void refresh() {
        const int p = int(std::floor(pos)) & 4095; m[56] = p & 255; m[57] = p >> 8; const int l = int(std::fabs(duty()) * 1000); m[60] = l & 255; m[61] = l >> 8 | (duty() < 0 ? 4 : 0);
        m[62] = uint8_t(volts * 10); m[63] = 30; m[69] = 60; m[70] = 0;
    }
};
struct Line : BusPort {
    std::vector<Servo*> s; std::vector<uint8_t> rx; size_t at{0}; bool echo{true}; int noise{0}, count{0};
    static uint8_t sum(const std::vector<uint8_t>& v) { unsigned k = 0; for (size_t i = 2; i < v.size(); i++) k += v[i]; return uint8_t(~k); }
    void send(const uint8_t* d, size_t n) override {
        rx.clear(); at = 0; if (echo) rx.assign(d, d + n);
        std::vector<uint8_t> in(d, d + n - 1); if (n < 6 || sum(in) != d[n - 1] || !echo) return;
        const uint8_t id = d[2], what = d[4]; std::vector<std::vector<uint8_t>> all;
        for (Servo* v : s) {
            if (!v->power) continue;
            if (what == 0x83) { for (size_t k = 7; k + d[6] < n; k += d[6] + 1) if (d[k] == v->m[5]) v->write(d[5], d + k + 1, d[6]); continue; }
            if (id != v->m[5] && id != 0xFE) continue;
            v->refresh(); const uint8_t me = v->m[5]; std::vector<uint8_t> a = {255, 255, me, 2, 0};
            if (what == 2) { a[3] = uint8_t(d[6] + 2); for (int k = 0; k < d[6]; k++) a.push_back(v->m[d[5] + k]); }
            if (what == 3) { v->write(d[5], d + 6, int(n) - 7); if (v->newName) a[2] = v->m[5]; }
            a.push_back(sum(a)); if (id != 0xFE) all.push_back(a);
        }
        if (all.empty()) return;
        std::vector<uint8_t> mix = all[0]; for (auto& a : all) for (size_t i = 0; i < std::min(a.size(), mix.size()); i++) mix[i] &= a[i];      // two voices at once: a low level wins
        if (noise && ++count % noise == 0) mix[3] ^= 8;
        rx.insert(rx.end(), mix.begin(), mix.end());
    }
    size_t receive(uint8_t* d, size_t n) override { size_t k = 0; while (k < n && at < rx.size()) d[k++] = rx[at++]; return k; }
};

int main() {
    CHECK(turned(5, 4090) == 11); CHECK(turned(4090, 5) == -11); CHECK(turned(100, 100) == 0);
    CHECK(signed10(-300) == (1024 | 300) && signed10(2000) == 1000);
    { // nothing connected, a broken wire at the board, servos without power
        Line l; ServoBus b(l); CHECK(!b.ping(1) && b.error == BusError::NoAnswer); l.echo = false; CHECK(!b.ping(1) && b.error == BusError::NoEcho);
        l.echo = true; Servo a; a.power = false; l.s = {&a}; CHECK(!b.ping(1) && b.error == BusError::NoAnswer);
    }
    { // two new servos at once have the same number: noticed. One at a time gets its number, and keeps it
        Servo a(700), c(2300); Line l; ServoBus b(l); uint8_t id[4]; bool clash;
        l.s = {&a, &c}; CHECK(b.find(id, 4, clash) == 1 && clash);
        l.s = {&a}; CHECK(b.find(id, 4, clash) == 1 && !clash && id[0] == 1); CHECK(b.keep(1, st::Id, 2) && a.m[5] == 2 && a.kept[5] == 2 && a.m[55] == 1);
        const int w = a.kept_writes; CHECK(b.keep(2, st::Id, 2) && a.kept_writes == w);                    // no needless wear
        l.s = {&a, &c}; CHECK(b.find(id, 4, clash) == 2 && !clash && id[0] == 1 && id[1] == 2);
        a.restart(); CHECK(b.ping(2));
        Servo e; e.newName = true; l.s = {&e}; CHECK(b.keep(1, st::Id, 2) && e.kept[5] == 2 && e.m[55] == 1);
    }
    auto pair = [](Line& l, Servo& a, Servo& c) { a.m[5] = a.kept[5] = 1; c.m[5] = c.kept[5] = 2; l.s = {&a, &c}; };
    { // a new servo is never switched on at full speed or in position mode
        Servo a, c(3000); Line l; pair(l, a, c); ServoBus b(l); WheelServos w(b); int32_t n[2];
        for (int i = 0; i < 100; i++) { w.step(.02f, n); w.drive(0, 0); a.run(.02f); c.run(.02f); }
        CHECK(w.ready() && a.m[33] == 2 && c.m[33] == 2 && !a.everFull && !c.everFull && std::fabs(a.pos - 1000) < 1 && a.kept_writes == 1);
    }
    { // direction and counting
        Servo a, c(4000); Line l; pair(l, a, c); ServoBus b(l); WheelServos w(b); int32_t n[2]; long sum[2] = {0, 0};
        for (int i = 0; i < 200; i++) { if (w.step(.02f, n)) { sum[0] += n[0]; sum[1] += n[1]; } w.drive(.5f, .5f); a.run(.02f); c.run(.02f); }
        CHECK(sum[0] > 4096 && sum[1] > 4096 && a.pos > 5000 && c.pos < 0);                                  // forward on both sides, mounted the other way round on the right
        CHECK(std::fabs(sum[0] - (a.pos - 1000)) < 200);
        l.noise = 7; const double p0 = a.pos; const long s0 = sum[0]; for (int i = 0; i < 200; i++) { if (w.step(.02f, n)) sum[0] += n[0]; w.drive(.5f, .5f); a.run(.02f); c.run(.02f); }
        CHECK(w.ready() && std::fabs((sum[0] - s0) - (a.pos - p0)) < 200);                                   // a lost message loses no steps
    }
    { // one servo goes silent while driving: the other one is stopped within a quarter of a second
        Servo a, c; Line l; pair(l, a, c); ServoBus b(l); WheelServos w(b); int32_t n[2]; int alone = 0;
        for (int i = 0; i < 100; i++) { w.step(.02f, n); w.drive(.6f, .6f); a.run(.02f); c.run(.02f); }
        c.power = false; for (int i = 0; i < 100; i++) { const bool ok = w.step(.02f, n); if (ok) { w.drive(.6f, .6f); alone++; } a.run(.02f); }
        CHECK(alone <= 5 && a.m[40] == 0 && std::fabs(a.speed) < .01);
        c.power = true; c.restart(); bool ok = false; for (int i = 0; i < 100; i++) { ok = w.step(.02f, n); if (ok) w.drive(0, 0); a.run(.02f); c.run(.02f); } CHECK(ok && !c.everFull);
    }
    { // the board restarts while the wheels turn: the first message stops them
        Servo a, c; Line l; pair(l, a, c); ServoBus b(l); { WheelServos w(b); int32_t n[2]; for (int i = 0; i < 50; i++) { w.step(.02f, n); w.drive(.6f, .6f); a.run(.02f); c.run(.02f); } }
        CHECK(a.speed > .3); ServoBus fresh(l); fresh.allOff(); for (int i = 0; i < 30; i++) { a.run(.02f); c.run(.02f); } CHECK(std::fabs(a.speed) < .01 && a.m[40] == 0 && c.m[40] == 0);
    }
    for (int dir : {1, -1}) { // the measurement in the air
        Servo a; a.direction = dir; a.m[5] = a.kept[5] = 1; Line l; l.s = {&a}; ServoBus b(l); b.prepare(1); WheelProbe p; Feedback f, last; b.feedback(1, last); int i = 0;
        for (; i < 1000 && p.result == WheelProbe::Result::Running; i++) { b.feedback(1, f); const float d = p.step(.02f, turned(f.position, last.position), f.volts); last = f; b.write16(1, st::Pwm, signed10(int(d * 1000))); a.run(.02f); }
        CHECK(p.result == WheelProbe::Result::Done && std::fabs(p.voltsPerTurn - 6.1f) < .3f && std::fabs(p.dead - 1.2f) < .3f && p.backwards == (dir < 0) && i < 400); CHECK((a.m[44] | a.m[45] << 8) == 0);
    }
    { Servo a; a.load = 1; a.m[5] = 1; Line l; l.s = {&a}; ServoBus b(l); b.prepare(1); WheelProbe p; Feedback f, last; b.feedback(1, last); for (int i = 0; i < 400; i++) { b.feedback(1, f); const float d = p.step(.02f, turned(f.position, last.position), f.volts); last = f; b.write16(1, st::Pwm, signed10(int(d * 1000))); a.run(.02f); } CHECK(p.result == WheelProbe::Result::NotTurning); }

    { // the setup page: numbers, turning by hand, measuring
        using M = Bench::Message; Servo a(700), c(2300); Line l; ServoBus b(l); Calibration k; Bench w(b, k);
        auto run = [&](float s) { for (int i = 0; i < s * 50; i++) { w.step(.02f); a.run(.02f); c.run(.02f); } };
        w.scan(); run(.1f); CHECK(w.message == M::NoAnswer);
        l.s = {&a, &c}; w.assign(1); run(.1f); CHECK(w.message == M::OnlyOne && a.m[5] == 1 && c.m[5] == 1);
        l.s = {&c}; w.assign(1); run(.1f); CHECK(w.message == M::Assigned && c.kept[5] == 2 && c.kept[33] == 2);
        l.s = {&a}; w.assign(0); run(.1f); CHECK(w.message == M::Assigned && a.kept[5] == 1 && a.kept[33] == 2);
        l.s = {&a, &c}; w.assign(0); run(.1f); CHECK(w.message == M::OnlyOne);                               // both plugged in: refuses
        w.scan(); run(.1f); CHECK(w.message == M::Found && w.count == 2 && w.ids[0] == 1 && w.ids[1] == 2);
        const double p = a.pos, q = c.pos; w.spin(0, 1); run(.3f); CHECK(a.pos > p + 50 && std::fabs(c.pos - q) < 1); run(1); CHECK(std::fabs(a.speed) < .01 && a.m[40] == 0);      // the finger is gone: stops by itself
        const double q2 = c.pos; for (int i = 0; i < 10; i++) { w.spin(1, 1); run(.1f); } CHECK(c.pos < q2 - 500); w.stop(); run(.3f); CHECK(std::fabs(c.speed) < .01);      // forward on the right is the other way round
        w.spin(0, -1); run(.1f); CHECK(a.m[45] & 4); w.stop(); run(.2f);
        w.measure(); run(14); CHECK(w.message == M::Measured); std::printf("measured: %.1f V per m/s, %.2f V\n", k.kff, k.dead); CHECK(std::fabs(k.kff - 29.4f) < 1.5f && std::fabs(k.dead - 1.2f) < .3f && a.m[40] == 0 && c.m[40] == 0 && !a.everFull && !c.everFull);
        c.load = 1; w.measure(); run(14); CHECK(w.message == M::NotTurning && a.m[40] == 0); c.load = 0;
        w.measure(); run(2); w.stop(); run(.5f); CHECK(w.message == M::Stopped && std::fabs(a.speed) < .01);
        c.power = false; w.measure(); run(1); CHECK(w.message == M::NoAnswer && a.m[40] == 0); w.spin(1, 1); run(.1f); CHECK(w.message == M::NoAnswer);
        c.power = true; a.volts = c.volts = 4.6f; w.measure(); run(1); CHECK(w.message == M::LowVoltage);
        l.echo = false; w.scan(); run(.1f); CHECK(w.message == M::NoEcho);
    }

    // the whole chain on the test chassis: robot.h, wheel servos, 66 mm wheels, a battery from full to low
    Calibration k; k.floorMm[0] = 60; k.floorMm[1] = 64;
    struct Car {
        Servo a, c; Line l; ServoBus b{l}; WheelServos w{b}; Robot r; double x{0}, th{0}; float volts; int n{0}; Inputs in; Outputs out; float slowness{1};
        Car(const Calibration& k, float v) : r(testChassis(k)), volts(v) { a.m[5] = a.kept[5] = 1; c.m[5] = c.kept[5] = 2; l.s = {&a, &c}; in.linked = true; in.front.mm = RANGE_CLEAR; in.cliffLeft.mm = 60; in.cliffRight.mm = 64; }
        static Command cmd(Op op, int a = 0, int b = 0) { Command c; c.op = op; c.a = a; c.b = b; return c; }
        void step() {
            in.dt = .02f; in.battery = a.volts = c.volts = volts; in.front.age = in.cliffLeft.age = in.cliffRight.age = 0; int32_t s[2]; in.wheels = w.step(.02f, s); in.countsLeft = s[0]; in.countsRight = s[1];
            if (n++ % 10 == 0) r.command(cmd(Op::KeepAlive));
            out = r.step(in); w.drive(out.left, out.right); const double p = a.pos, q = c.pos; a.run(.02f); c.run(.02f);
            const double dl = (a.pos - p) / 4096 * M_PI * .066, dr = -(c.pos - q) / 4096 * M_PI * .066; x += (dl + dr) / 2; th += (dr - dl) / r.cfg.track;
        }
        void run(float s) { for (int i = 0; i < s * 50; i++) step(); }
        void drive(float s, int v, int t = 0) { for (int i = 0; i < s * 50; i++) { r.command(cmd(Op::Drive, v, t)); step(); } }
    };
    for (float v : {8.4f, 7.4f, 6.8f}) {
        Car q(k, v); q.run(2); q.drive(4, 120); CHECK(std::abs(q.r.state.speedMmS - 120) < 12); std::printf("%.1f V: %d mm/s, duty %.2f\n", v, q.r.state.speedMmS, q.out.left);
        Car m(k, v); m.run(2); m.r.command(Car::cmd(Op::Move, 300)); m.run(8); CHECK(m.r.state.move == MoveState::Done && std::fabs(m.x - .3) < .01);
        Car t(k, v); t.run(2); t.r.command(Car::cmd(Op::Move, 0, 900)); t.run(8); std::printf("turn 90: %.1f\n", t.th * 57.3); CHECK(t.r.state.move == MoveState::Done && std::fabs(t.th * 57.2958 - 90) < 4);
    }
    { Car q(k, 7.6f); q.run(2); q.r.command(Car::cmd(Op::Dock, 1)); CHECK(q.r.state.move == MoveState::Aborted); q.in.imu = true; q.run(.2f); q.r.command(Car::cmd(Op::Upper, 1)); q.run(.2f); CHECK((q.r.state.flags & UpperRefused) && !(q.r.state.flags & UpperReady)); q.drive(1, 100); CHECK(q.x > .03); }      // no arms, no dock
    { Car q(k, 6.6f); q.run(3); q.drive(2, 100); CHECK(std::fabs(q.x) < .001 && (q.r.state.flags & BatteryEmpty)); }
    { Car q(k, 6.2f); q.run(20); CHECK(q.out.powerOff); }
    { Car q(Calibration{}, 7.6f); q.run(2); q.drive(2, 100); CHECK(std::fabs(q.x) < .001 && (q.r.state.flags & Cliff)); }      // floor not measured yet: no driving forward
    { Car q(k, 7.6f); q.run(2); q.drive(2, 100); q.in.cliffLeft.mm = 200; for (int i = 0; i < 50; i++) { q.r.command(Car::cmd(Op::Drive, 100)); q.step(); } const double x = q.x; q.run(1); CHECK(std::fabs(q.x - x) < .002); }
    { Car q(k, 7.6f); q.run(2); q.a.load = 1; q.drive(3, 100); CHECK(q.r.state.fault == Fault::Stall && q.out.left == 0); }
    { Car q(k, 7.6f); q.run(2); q.drive(1, 100); q.c.power = false; q.drive(.5f, 100); CHECK(q.out.left == 0 && (q.r.state.flags & SensorFault)); const double x = q.x; q.drive(1, 100); CHECK(std::fabs(q.x - x) < .003); }
    CHECK(batteryPercent(8.4f, testChassis(k)) == 100 && batteryPercent(7.4f, testChassis(k)) == 45 && batteryPercent(6.3f, testChassis(k)) == 0);
    std::printf("%d checks, %d failed\n", checks, failed); return failed != 0;
}
