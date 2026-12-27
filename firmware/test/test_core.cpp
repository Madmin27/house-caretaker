// Host tests for the decision code, with a simple simulated robot.
//   g++ -std=c++17 -Wall -Wextra -I lib/core test/test_core.cpp -o /tmp/t && /tmp/t
#include <cstdio>
#include <functional>
#include "robot.h"
using namespace hc;
static int failed = 0, checks = 0;
#define CHECK(x) do { ++checks; if (!(x)) { ++failed; std::printf("FAIL line %d: %s\n", __LINE__, #x); } } while (0)

struct Sim {
    Robot r; float x{0}, a{0}, vl{0}, vr{0}, t{0}, strength{1}, fl{0}, fr{0}, travelled{0};
    int swap{1}; bool stuck{false};
    Inputs in; Outputs out;
    float wall{1e9f}, edge{1e9f};      // positions along x of an obstacle and of a stair edge
    float sensorDelay{0.06f};          // worst case age of a distance reading
    float hist[64]{}; int n{0};
    Sim() { in.battery = 13.1f; in.linked = true; in.dt = 0.02f; in.front.mm = RANGE_CLEAR; in.front.age = in.cliffLeft.age = in.cliffRight.age = 0; in.cliffLeft.mm = in.cliffRight.mm = 46; }
    static Command cmd(Op op, int a = 0, int b = 0) { Command c; c.op = op; c.a = a; c.b = b; c.seq = 7; return c; }
    void step(bool autoSense = true) {
        const float dt = in.dt, perCount = 2 * float(M_PI) * r.cfg.wheelRadius / r.cfg.countsPerRev;
        hist[n % 64] = x; int back = int(sensorDelay / dt + .5f); float seen = n > back ? hist[(n - back) % 64] : x; n++;
        if (autoSense) {
            float gap = (wall - (seen + 0.049f)) * 1000;      // front face is 49 mm ahead of the axle
            in.front.mm = gap > 2000 ? RANGE_CLEAR : uint16_t(std::max(0.f, gap));
            uint16_t c = seen + 0.071f > edge ? 240 : 46; in.cliffLeft.mm = in.cliffRight.mm = c;
        }
        out = r.step(in);
        auto wheel = [&](float& v, float duty) { float u = duty * in.battery * strength; float d = std::fabs(u) < .8f ? 0 : u - std::copysign(.8f, u); float target = stuck ? 0 : d / 22.f; v += (target - v) * dt / .08f; };
        wheel(vl, out.left); wheel(vr, out.right);
        x += (vl + vr) / 2 * dt; a += (vr - vl) / r.cfg.track * dt; t += dt; travelled += std::fabs(vl + vr) / 2 * dt;
        fl += vl * dt / perCount; fr += vr * dt / perCount;
        in.countsLeft = int32_t(fl) * swap; in.countsRight = int32_t(fr) * swap; fl -= int32_t(fl); fr -= int32_t(fr);
    }
    void run(float s, std::function<void()> each = nullptr) { for (int i = 0; i < s / in.dt; i++) { if (each) each(); step(); } }
    void drive(float s, int v, int w = 0) { run(s, [&] { r.command(cmd(Op::Drive, v, w)); }); }
    bool flag(uint16_t f) const { return r.state.flags & f; }
};

int main() {
    { // messages
        Command c; const uint8_t d[] = {1, 9, 0x38, 0xFF, 0x64, 0x00};
        CHECK(parse(d, 6, c) && c.op == Op::Drive && c.seq == 9 && c.a == -200 && c.b == 100);
        CHECK(!parse(d, 5, c)); CHECK(!parse(d, 1, c));
        const uint8_t u[] = {99, 0}; CHECK(!parse(u, 2, c));
        const uint8_t l[] = {4, 0, 7, 0, 0, 0}; CHECK(!parse(l, 6, c));
        const uint8_t h[] = {3, 1, 0xF6}; CHECK(parse(h, 3, c) && c.a == -10);
        State s; s.seq = 5; s.flags = 0x0804; s.batteryMv = 13100; s.headDeg = -10; s.speedMmS = -100; s.fault = Fault::Encoder;
        uint8_t o[STATE_SIZE]; encode(s, o);
        CHECK(o[0] == 1 && o[1] == 5 && o[2] == 4 && o[3] == 8 && (o[4] | o[5] << 8) == 13100 && o[7] == 0xF6 && o[14] == 0x9C && o[15] == 0xFF && o[19] == 2);
    }
    CHECK(counterDelta(5, 32760) == 12); CHECK(counterDelta(-5, -32760) == -12); CHECK(counterDelta(100, 90) == 10); CHECK(counterDelta(-20, 20) == -40);
    CHECK(batteryPercent(14.f) == 100 && batteryPercent(10.f) == 0 && batteryPercent(12.8f) == 25);

    for (float k : {.7f, 1.f, 1.3f}) { // speed control with weak and strong motors
        Sim s; s.strength = k; s.drive(3, 200); CHECK(std::fabs(s.r.state.speedMmS - 200) < 12); CHECK(std::fabs(s.vl - s.vr) < .005f);
        Sim q; q.strength = k; q.drive(3, 0, 1000); CHECK(std::fabs(q.r.state.turnMradS - 1000) < 80); CHECK(std::fabs(q.x) < .01f);
    }
    { Sim s; s.drive(3, 2000); CHECK(s.r.state.speedMmS < 265); }                                  // hard speed limit
    { Sim s; s.drive(2, 200); s.run(1.5f); CHECK(std::fabs(s.vl) < .005f); CHECK(s.flag(LinkTimeout)); }   // phone went silent
    { Sim s; s.drive(2, 200); s.in.linked = false; s.run(.4f); CHECK(std::fabs(s.vl) < .01f); }        // link lost
    for (float k : {.7f, 1.f, 1.3f}) { // stairs: the axle must stay well behind the edge
        Sim s; s.strength = k; s.edge = 1.f; s.drive(8, 250); std::printf("stairs: axle stops %.0f mm before the edge\n", (s.edge - s.x) * 1000);
        CHECK(s.edge - s.x > .020f); CHECK(s.flag(Cliff)); CHECK(std::fabs(s.vl) < .005f);
        s.drive(1, 0, 800); CHECK(std::fabs(s.a) > .3f);                                         // may still turn away
        s.drive(1, -200); CHECK(s.x < s.edge - .06f);                                           // and back off
    }
    { Sim s; s.wall = 1.f; s.drive(15, 250); float gap = s.wall - s.x - .049f; std::printf("wall: stops %.0f mm away\n", gap * 1000); CHECK(gap > .11f && gap < .19f); CHECK(s.flag(ObstacleStop)); }
    { Sim s; s.drive(2, 200); s.in.front.age = 1; for (int i = 0; i < 100; i++) { s.r.command(Sim::cmd(Op::Drive, 200)); s.step(false); } CHECK(std::fabs(s.vl) < .005f); CHECK(s.flag(SensorFault)); }
    { Sim s; s.in.cliffLeft.mm = RANGE_CLEAR; for (int i = 0; i < 100; i++) { s.r.command(Sim::cmd(Op::Drive, 200)); s.step(false); } CHECK(s.travelled < .001f); }   // no echo is a drop
    { Sim s; s.drive(10, -250); std::printf("reverse: %.0f mm\n", -s.x * 1000); CHECK(-s.x > .25f && -s.x < .32f); CHECK(s.flag(ReverseLimit)); CHECK(std::fabs(s.vl) < .005f);
      s.drive(2, 200); s.drive(.6f, 0); float x = s.x; s.drive(1, -100); CHECK(s.x < x - .03f); }        // budget returns after driving forwards
    { Sim s; s.stuck = true; s.drive(3, 200); CHECK(s.r.state.fault == Fault::Stall); CHECK(s.out.left == 0); s.stuck = false; s.drive(1, 200); CHECK(s.x < .02f);
      s.r.command(Sim::cmd(Op::ClearFault)); s.drive(2, 200); CHECK(s.x > .1f); }
    { Sim s; s.swap = -1; s.drive(4, 200); CHECK(s.r.state.fault == Fault::Encoder); CHECK(s.out.left == 0); std::printf("swapped encoder: stopped after %.0f mm\n", s.travelled * 1000); CHECK(s.travelled < .35f); }
    { Sim s; s.in.imu = true; s.drive(1, 200); s.in.tiltDeg = 60; s.drive(.5f, 200); CHECK(s.r.state.fault == Fault::Tipped && s.out.left == 0); }
    { Sim s; s.in.battery = 11.f; s.drive(2, 200); CHECK(s.travelled < .001f && s.flag(BatteryEmpty) && !s.out.powerOff); s.in.battery = 10.5f; s.run(30); CHECK(s.out.powerOff); s.in.charging = true; s.run(1); CHECK(!s.out.powerOff); }
    { Sim s; s.in.battery = 0; s.drive(20, 200); CHECK(s.travelled < .001f && s.flag(BatteryUnknown) && !s.out.powerOff); }   // on the bench, USB only
    { Sim s; s.in.charging = true; s.drive(1, 200); CHECK(s.travelled < .001f && s.flag(Charging)); }
    for (int d : {500, 100, -200}) { Sim s; s.r.command(Sim::cmd(Op::Move, d)); s.run(12); CHECK(s.r.state.move == MoveState::Done); std::printf("move %d mm: %.0f\n", d, s.x * 1000); CHECK(std::fabs(s.x * 1000 - d) < 15); }
    for (int d : {900, -450, 1800}) { Sim s; s.r.command(Sim::cmd(Op::Move, 0, d)); s.run(12); CHECK(s.r.state.move == MoveState::Done); std::printf("turn %d deg: %.1f\n", d / 10, s.a * 57.2958f); CHECK(std::fabs(s.a * 57.2958f - d / 10.f) < 4); }
    { Sim s; s.wall = .3f; s.r.command(Sim::cmd(Op::Move, 800)); s.run(12); CHECK(s.r.state.move == MoveState::Aborted); }
    { Sim s; s.r.command(Sim::cmd(Op::Move, 800, 100)); CHECK(s.r.state.move == MoveState::Aborted); s.r.command(Sim::cmd(Op::Move, 5000)); CHECK(s.r.state.move == MoveState::Aborted); s.run(1); CHECK(s.travelled < .001f); }
    { Sim s; s.r.command(Sim::cmd(Op::Move, 800)); s.run(1); s.r.command(Sim::cmd(Op::Stop)); s.run(.5f); CHECK(s.r.state.move == MoveState::Aborted && std::fabs(s.vl) < .01f); }
    { Sim s; s.r.command(Sim::cmd(Op::Head, 90)); s.run(.1f); CHECK(s.out.headDeg < 8); s.run(1); CHECK(s.out.headDeg == 30); s.r.command(Sim::cmd(Op::Head, -90)); s.run(2); CHECK(s.out.headDeg == -10); }
    std::printf("%d checks, %d failed\n", checks, failed); return failed != 0;
}
