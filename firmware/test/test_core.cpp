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
    int swap{1}; float drag{0}; bool stuck{false}, alive{true};
    Inputs in; Outputs out;
    float wall{1e9f}, edge{1e9f};      // positions along x of an obstacle and of a stair edge
    float sensorDelay{0.06f};          // worst case age of a distance reading
    float hist[64]{}; int n{0};
    Sim() { in.battery = 13.1f; in.linked = true; in.dt = 0.02f; in.front.mm = RANGE_CLEAR; in.front.age = in.cliffLeft.age = in.cliffRight.age = 0; in.cliffLeft.mm = in.cliffRight.mm = 77; }
    static Command cmd(Op op, int a = 0, int b = 0) { Command c; c.op = op; c.a = a; c.b = b; c.seq = 7; return c; }
    void step(bool autoSense = true) {
        const float dt = in.dt, perCount = 2 * float(M_PI) * r.cfg.wheelRadius / r.cfg.countsPerRev;
        hist[n % 64] = x; int back = int(sensorDelay / dt + .5f); float seen = n > back ? hist[(n - back) % 64] : x; n++;
        if (autoSense) {
            float gap = (wall - (seen + 0.049f)) * 1000;      // front face is 49 mm ahead of the axle
            in.front.mm = gap > 2000 ? RANGE_CLEAR : uint16_t(std::max(0.f, gap));
            uint16_t c = seen + 0.078f > edge ? 253 : 77; in.cliffLeft.mm = in.cliffRight.mm = c;
        }
        if (alive && n % 12 == 1) r.command(cmd(Op::KeepAlive));
        out = r.step(in);
        auto wheel = [&](float& v, float duty) { float u = duty * in.battery * strength; float d = std::fabs(u) < .8f ? 0 : u - std::copysign(.8f, u); float target = stuck ? 0 : d / 22.f; v += (target - v) * dt / .08f; };
        wheel(vl, out.left); wheel(vr, out.right); if (t > 1.f && t < 1.8f) vr -= drag * dt;                      // something holds one wheel back for a moment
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
        CHECK(o[0] == PROTOCOL_VERSION && o[1] == 5 && o[2] == 4 && o[3] == 8 && (o[4] | o[5] << 8) == 13100 && o[7] == 0xF6 && o[14] == 0x9C && o[15] == 0xFF && o[19] == 2);
    }
    CHECK(counterDelta(5, 32760) == 12); CHECK(counterDelta(-5, -32760) == -12); CHECK(counterDelta(100, 90) == 10); CHECK(counterDelta(-20, 20) == -40);
    CHECK(batteryPercent(14.f) == 100 && batteryPercent(10.f) == 0 && batteryPercent(12.8f) == 25);

    for (float k : {.7f, 1.f, 1.3f}) { // speed control with weak and strong motors
        Sim s; s.strength = k; s.drive(3, 200); CHECK(std::fabs(s.r.state.speedMmS - 200) < 12); CHECK(std::fabs(s.vl - s.vr) < .005f);
        Sim q; q.strength = k; q.drive(3, 0, 1000); CHECK(std::fabs(q.r.state.turnMradS - 1000) < 80); CHECK(std::fabs(q.x) < .01f);
    }
    { Sim s; s.run(1); s.drag = 1.5f; s.drive(4, 200); std::printf("one wheel held back: heading off by %.1f deg\n", s.a * 57.2958f); CHECK(std::fabs(s.a) < .035f); }
    { Sim s; s.drive(3, 2000); CHECK(s.r.state.speedMmS < 265); }                                  // hard speed limit
    { Sim s; s.drive(2, 200); s.run(1.5f); CHECK(std::fabs(s.vl) < .005f); CHECK(s.flag(LinkTimeout)); }   // phone went silent
    { Sim s; s.drive(2, 200); s.in.linked = false; s.run(.4f); CHECK(std::fabs(s.vl) < .01f); }        // link lost
    for (float lag : {.06f, .10f}) for (float k : {.7f, 1.f, 1.3f}) { // stairs: the axle must stay well behind the edge, even with the oldest reading that is still accepted
        Sim s; s.strength = k; s.sensorDelay = lag; s.edge = 1.f; s.drive(8, 250); std::printf("stairs: axle stops %.0f mm before the edge\n", (s.edge - s.x) * 1000);
        CHECK(s.edge - s.x > .018f); CHECK(s.flag(Cliff)); CHECK(std::fabs(s.vl) < .005f);
        s.drive(1, 0, 800); CHECK(std::fabs(s.a) > .3f);                                         // may still turn away
        s.drive(1, -200); CHECK(s.x < s.edge - .06f);                                           // and back off
    }
    { Sim s; s.wall = 1.f; s.drive(15, 250); float gap = s.wall - s.x - .049f; std::printf("wall: stops %.0f mm away\n", gap * 1000); CHECK(gap > .11f && gap < .19f); CHECK(s.flag(ObstacleStop)); }
    { Sim s; s.drive(2, 200); s.in.front.age = 1; for (int i = 0; i < 100; i++) { s.r.command(Sim::cmd(Op::Drive, 200)); s.step(false); } CHECK(std::fabs(s.vl) < .005f); CHECK(s.flag(SensorFault)); }
    { Sim s; s.in.cliffLeft.mm = RANGE_CLEAR; for (int i = 0; i < 100; i++) { s.r.command(Sim::cmd(Op::Drive, 200)); s.step(false); } CHECK(s.travelled < .001f); }   // no echo is a drop
    { Sim s; s.drive(10, -250); std::printf("reverse: %.0f mm\n", -s.x * 1000); CHECK(-s.x > .25f && -s.x < .32f); CHECK(s.flag(ReverseLimit)); CHECK(std::fabs(s.vl) < .005f);
      s.drive(2, 200); s.drive(.6f, 0); float x = s.x; s.drive(1, -100); CHECK(s.x < x - .03f); }        // budget returns after driving forwards
    { Sim s; s.run(1); s.stuck = true; for (int i = 0; i < 2; i++) { s.r.command(Sim::cmd(Op::Move, 200)); s.run(3); CHECK(s.r.state.move == MoveState::Aborted && s.r.state.fault == Fault::None && s.out.left == 0); }
      s.r.command(Sim::cmd(Op::Move, 200)); s.run(3); CHECK(s.r.state.fault == Fault::Stall); }                                             // held back: two moves are given up, the third is a fault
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
    // ---------------------------------------------------------------- charging dock
    { const uint8_t d[] = {12, 1, 1}, e[] = {12, 1, 2}; Command c; CHECK(parse(d, 3, c) && c.op == Op::Dock && c.a == 1); CHECK(!parse(e, 3, c)); }
    { Sim s; s.run(.2f); s.r.command(Sim::cmd(Op::Dock, 1)); float fast = 0; s.run(9, [&] { s.in.charging = s.x <= -.25f; fast = std::max(fast, -s.vl); });
      CHECK(s.r.state.move == MoveState::Done && s.x < -.249f && s.x > -.266f && fast < .065f);      // stops on the contacts
      s.r.command(Sim::cmd(Op::Drive, 200)); s.run(1); CHECK(s.x < -.249f);                           // and stays there
      s.r.command(Sim::cmd(Op::Dock, 0)); s.run(8, [&] { s.in.charging = s.x <= -.25f; }); CHECK(s.r.state.move == MoveState::Done && std::fabs(s.x) < .02f);
      s.r.command(Sim::cmd(Op::Dock, 1)); s.run(1); const float a0 = s.a; s.r.command(Sim::cmd(Op::Move, 0, 450)); s.run(2); CHECK(s.a - a0 > .7f); }   // a move right after docking runs at its own speed
    { Sim s; s.run(.2f); s.r.command(Sim::cmd(Op::Dock, 1)); s.run(11); CHECK(s.r.state.move == MoveState::Aborted && s.x > -.38f && std::fabs(s.vl) < .005f); }   // nothing there: gives up
    { Sim s; s.run(.2f); s.r.command(Sim::cmd(Op::Dock, 1)); s.run(2); s.alive = false; s.run(2); CHECK(s.r.state.move == MoveState::Aborted && std::fabs(s.vl) < .005f); }   // phone silent on the way
    { Sim s; s.in.battery = 11.2f; s.run(5); CHECK(s.flag(BatteryEmpty)); s.r.command(Sim::cmd(Op::Dock, 1)); s.run(3); CHECK(s.x < -.08f); }   // nearly empty: the last way to the dock is still allowed
    { Sim s; s.run(.2f); s.r.command(Sim::cmd(Op::Dock, 1)); s.run(2); s.stuck = true; s.run(4); CHECK(s.r.state.move == MoveState::Aborted && s.r.state.fault == Fault::None); s.stuck = false; s.r.command(Sim::cmd(Op::Move, 200)); s.run(4); CHECK(s.r.state.move == MoveState::Done); }   // misses the contacts and gets free again
    { Sim s; s.run(.2f); s.r.command(Sim::cmd(Op::Dock, 0)); s.run(1); CHECK(s.x < .001f); }            // not on a dock: nothing to leave

    // ---------------------------------------------------------------- waist and arms
    auto up = [](Sim& s, Op op, int a = 0, int b = 0) { s.r.command(Sim::cmd(op, a, b)); s.step(); return !s.flag(UpperRefused); };
    auto ready = [&](Sim& s) { s.in.imu = true; s.run(.2f); up(s, Op::Upper, 1); s.run(4); };
    { const uint8_t a[] = {7, 1, 0, 2}, b[] = {7, 1, 2, 0}, w[] = {9, 1, 0xD3}, h[] = {8, 1, 1, 101}; Command c;
      CHECK(parse(a, 4, c) && c.op == Op::Arm && c.a == 0 && c.b == 2); CHECK(!parse(b, 4, c)); CHECK(parse(w, 3, c) && c.a == -45); CHECK(!parse(h, 4, c)); }
    { Sim s; s.in.imu = true; s.run(.2f); CHECK(!up(s, Op::Arm, 0, 1)); CHECK(!s.out.upper.shouldersOn && s.flag(UpperParked)); s.drive(1, 200); CHECK(s.travelled > .1f); }   // off: refused, driving is free
    { Sim s; s.run(.2f); CHECK(!up(s, Op::Upper, 1)); }                                         // without the tilt sensor the arms stay off
    { Sim s; s.in.imu = true; s.run(.2f); up(s, Op::Upper, 1); s.run(.5f); CHECK(s.out.upper.elbowsOn && !s.out.upper.shouldersOn && !s.out.upper.waistOn); s.run(1); CHECK(s.out.upper.shouldersOn && !s.flag(UpperReady)); s.run(3); CHECK(s.flag(UpperReady) && s.flag(UpperParked) && s.out.upper.waistOn); }
    { Sim s; ready(s); CHECK(!up(s, Op::Arm, 0, 2));                                                // looking ahead: not down
      up(s, Op::Waist, 30); s.run(3); CHECK(std::fabs(s.out.upper.waist - 30) < .1f); CHECK(!up(s, Op::Arm, 1, 2)); CHECK(up(s, Op::Arm, 0, 2));   // only the arm on that side
      s.run(6); CHECK(s.r.upper.arm[0].at(Pose::Reach)); CHECK(std::fabs(s.out.upper.shoulder[0] + 33) < .1f && std::fabs(s.out.upper.elbow[0] + 1) < .1f);
      CHECK(!up(s, Op::Waist, 0)); s.drive(1, 200); CHECK(s.travelled < .001f);                      // arm down: no turning, no driving
      CHECK(up(s, Op::Hand, 0, 100)); s.run(1); CHECK(s.out.upper.hand[0] == 20.f); up(s, Op::Hand, 0, 50); s.run(1);
      up(s, Op::Arm, 0, 1); s.run(3); CHECK(s.r.upper.arm[0].at(Pose::Lift) && std::fabs(s.out.upper.hand[0] - 6.5f) < .1f);   // keeps holding
      s.drive(1, 200); CHECK(s.travelled < .001f);                                                  // waist still turned
      up(s, Op::Waist, 0); s.run(3); s.drive(2, 250); CHECK(s.travelled > .05f && s.r.state.speedMmS < 115);   // slowly with a toy
      s.run(1); up(s, Op::Upper, 2); s.run(5); CHECK(s.flag(UpperParked) && s.out.upper.hand[0] == -7.f); s.drive(2, 200); CHECK(s.r.state.speedMmS > 180); }
    { Sim s; ready(s); up(s, Op::Waist, 30); s.run(3); up(s, Op::Arm, 0, 2); s.run(1.2f); s.in.linked = false; s.step(); const float a = s.out.upper.shoulder[0]; s.run(5);
      CHECK(a == s.out.upper.shoulder[0] && s.out.upper.shouldersOn); s.in.linked = true; s.run(1); CHECK(a == s.out.upper.shoulder[0]); up(s, Op::Arm, 0, 1); s.run(4); CHECK(s.r.upper.arm[0].at(Pose::Lift)); }   // link lost on the way: hold, wait
    { Sim s; ready(s); s.in.imu = true; up(s, Op::Waist, 40); s.run(1); s.in.tiltDeg = 50; s.run(.3f); CHECK(!s.out.upper.waistOn && !s.out.upper.shouldersOn); }   // tipped: let go
    { Sim s; ready(s); s.drive(1, 200); s.r.command(Sim::cmd(Op::Drive, 200)); up(s, Op::Waist, 40); s.step(); CHECK(s.out.upper.waist == 0.f); s.run(4); CHECK(std::fabs(s.vl) < .005f && std::fabs(s.out.upper.waist - 40) < .1f); }   // brakes first, then turns
    { Sim s; ready(s); up(s, Op::Arm, 0, 4); s.run(3); CHECK(up(s, Op::Hand, 0, 100)); s.run(1); CHECK(s.out.upper.hand[0] == 20.f); up(s, Op::Arm, 0, 0); float worst = -99; s.run(4, [&] { if (!s.r.upper.arm[0].at(Pose::Raise)) worst = std::max(worst, s.out.upper.hand[0]); }); CHECK(worst < -6.f); CHECK(s.r.upper.arm[0].at(Pose::Rest)); }   // closes before it passes the phone
    { Sim s; for (int i = 0; i < 100; i++) { s.r.command(Sim::cmd(Op::Drive, 200)); s.in.cliffLeft.mm = 5; s.in.cliffRight.mm = 77; s.in.front.mm = RANGE_CLEAR; s.step(false); } CHECK(s.travelled < .001f && s.flag(SensorFault)); }   // something covers a floor sensor
    { Sim s; s.r.command(Sim::cmd(Op::Move, 1000)); s.run(1.5f); s.alive = false; s.run(3); CHECK(s.r.state.move == MoveState::Aborted && std::fabs(s.vl) < .005f && s.x < .6f); }   // the app hangs during a move
    { Sim s; ready(s); up(s, Op::Waist, 30); s.run(3); up(s, Op::Arm, 0, 2); s.run(1.2f); s.alive = false; s.run(1.2f); const float a = s.out.upper.shoulder[0]; s.run(5); CHECK(a == s.out.upper.shoulder[0] && s.out.upper.shouldersOn); s.run(60); CHECK(!s.out.upper.shouldersOn); }   // hold, and after a minute let go
    { Sim s; ready(s); up(s, Op::Arm, 0, 1); s.run(3); for (int i = 0; i < 50; i++) { s.r.command(Sim::cmd(Op::KeepAlive)); s.in.cliffLeft.mm = s.in.cliffRight.mm = 400; s.step(false); }
      CHECK(!up(s, Op::Arm, 0, 3) || s.r.upper.frozen()); CHECK(s.r.upper.arm[0].at(Pose::Lift) && s.out.upper.shouldersOn); }   // somebody lifts the robot: nothing moves
    { Sim s; ready(s); up(s, Op::Waist, 30); s.run(3); s.in.tiltDeg = 12; s.run(.3f); CHECK(!up(s, Op::Waist, 0)); CHECK(std::fabs(s.out.upper.waist - 30) < .1f && s.out.upper.waistOn); s.in.tiltDeg = 0; s.run(.1f); CHECK(up(s, Op::Waist, 0)); }   // leaning
    { Sim s; ready(s); up(s, Op::Arm, 1, 1); s.run(3); s.in.battery = 12.f; s.run(6); CHECK(s.flag(BatteryLow)); CHECK(!up(s, Op::Arm, 1, 3)); CHECK(up(s, Op::Arm, 1, 0)); s.run(4); CHECK(s.r.upper.arm[1].at(Pose::Rest)); }   // battery low: only home
    { Sim s; ready(s); up(s, Op::Arm, 1, 1); s.run(3); s.in.charging = true; s.run(1); CHECK(s.out.upper.shouldersOn); s.run(2); CHECK(!s.out.upper.shouldersOn); }
    { // random commands: never an arm down while the waist turns, never wheels moving with an arm out, no jumps
      unsigned seed = 1; auto rnd = [&](int n) { seed = seed * 1103515245u + 12345u; return int((seed >> 16) % unsigned(n)); };
      Sim s; ready(s); bool bad = false; UpperOutputs last = s.out.upper; float lx = 0; int reached = 0, turned = 0;
      for (int i = 0; i < 90000; i++) {
          if (rnd(60) == 0) switch (rnd(6)) {
              case 0: case 1: s.r.command(Sim::cmd(Op::Arm, rnd(2), rnd(5))); break;
              case 2: s.r.command(Sim::cmd(Op::Hand, rnd(2), rnd(101))); break;
              case 3: s.r.command(Sim::cmd(Op::Waist, rnd(200) - 100)); break;
              case 4: s.r.command(Sim::cmd(Op::Drive, rnd(500) - 250, rnd(2000) - 1000)); break;
              case 5: if (rnd(8) == 0) s.r.command(Sim::cmd(Op::Stop)); else if (rnd(8) == 0) s.r.command(Sim::cmd(Op::Upper, 2)); break;
          }
          s.step(); const UpperOutputs& o = s.out.upper; const UpperBody& u = s.r.upper;
          for (int k = 0; k < 2; k++) {
              const float w = k == 0 ? o.waist : -o.waist;
              if (u.arm[k].low()) { reached++; if (w < 5.f || w > 88.f || o.waist != last.waist) bad = true; }
              if (std::fabs(o.shoulder[k] - last.shoulder[k]) > 2.f || std::fabs(o.elbow[k] - last.elbow[k]) > 3.f || std::fabs(o.hand[k] - last.hand[k]) > 1.f) bad = true;
              if (u.arm[k].s < 1.f && u.arm[k].from != Pose::Lift && u.arm[k].to != Pose::Lift && o.hand[k] > -6.f) bad = true;
          }
          if (u.arm[0].low() && u.arm[1].low()) bad = true;
          if (std::fabs(o.waist - last.waist) > 1.f) bad = true;
          if (std::fabs(o.waist - last.waist) > 0.f) turned++;
          if (!u.parked() && !u.carrying() && std::fabs(s.vl) > .02f && u.moving() && (o.waist != last.waist || o.shoulder[0] != last.shoulder[0])) bad = true;
          last = o; lx = s.x;
      }
      (void)lx; CHECK(!bad); CHECK(reached > 1000 && turned > 1000);
    }
    // ---------------------------------------------------------------- charging feet: down only for the dock
    { Sim s; s.run(1.2f); CHECK(s.out.footDeg == 90.f && !s.out.feetOn); s.drive(1, 200); CHECK(s.out.footDeg == 90.f && s.travelled > .1f);      // folded after a start, driving does not touch them
      s.run(1); const float x0 = s.x; bool early = false; s.r.command(Sim::cmd(Op::Dock, 1));
      s.run(9, [&] { s.in.touch = s.x <= x0 - .2f; if (s.out.footDeg > 0.f && std::fabs(s.x - x0) > .002f) early = true; });
      CHECK(!early && s.r.state.move == MoveState::Done && s.out.footDeg == 0.f && !s.flag(Charging));                                         // the dock waits at 4 V: arrived, but not charging
      s.r.command(Sim::cmd(Op::Move, 200)); const float x1 = s.x; early = false; s.run(5, [&] { s.in.touch = s.x < x1 + .01f; if (s.out.footDeg < 90.f && s.x > x1 + .002f) early = true; });
      CHECK(!early && s.r.state.move == MoveState::Done && s.out.footDeg == 90.f); }
    { Sim s; s.in.charging = true; s.run(3); CHECK(s.out.footDeg == 0.f); }                                                                   // starts on the dock: leaves the feet alone
    { Sim s; s.run(1.2f); s.in.charging = true; s.run(3); CHECK(s.out.footDeg == 90.f); }                                                      // charging by cable: the feet stay folded
    { Sim s; s.run(1); s.r.command(Sim::cmd(Op::Dock, 1)); s.run(12); CHECK(s.r.state.move == MoveState::Aborted && s.out.footDeg == 90.f); }  // no dock there: folded again
    // ---------------------------------------------------------------- gyro: sees the turn a slipping wheel hides, and forgets its own zero error
    { Sim s; s.in.imu = true; s.in.yawRate = .04f; s.run(3); s.r.command(Sim::cmd(Op::Move, 0, 900)); s.run(6, [&] { s.in.yawRate = .04f + (s.vr - s.vl) / s.r.cfg.track * .8f; }); CHECK(std::fabs(s.a * .8f - 1.571f) < .05f); }
    { Command c; const uint8_t a[2] = {13, 7}; CHECK(parse(a, 2, c) && c.op == Op::Rest);
      Sim s; ready(s); s.alive = false; s.r.command(Sim::cmd(Op::Rest)); s.run(1); CHECK(s.r.resting && !s.out.upper.shouldersOn && !s.out.upper.waistOn && s.out.left == 0.f);      // arms at rest: servos off
      s.r.command(Sim::cmd(Op::KeepAlive)); CHECK(!s.r.resting); }
    { Sim s; ready(s); up(s, Op::Waist, 30); s.run(3); s.alive = false; s.r.command(Sim::cmd(Op::Rest)); s.run(1); CHECK(s.out.upper.waistOn); }      // not parked: the arms are not dropped
    { Sim s; s.run(1); s.r.command(Sim::cmd(Op::Move, 1000)); s.run(.5f); s.alive = false; s.r.command(Sim::cmd(Op::Rest)); s.run(1); CHECK(s.r.state.move == MoveState::Aborted && std::fabs(s.vl) < .005f); }
    { HeardEvent h; h.kind = Heard::Crying; h.number = 3; h.ears = true; h.secondsAgo = 300; uint8_t o[HEARD_SIZE]; encode(h, o); CHECK(o[0] == 2 && o[1] == 3 && o[2] == 1 && o[3] == 44 && o[4] == 1 && o[5] == 0xFF && o[6] == 0x7F); }
    std::printf("%d checks, %d failed\n", checks, failed); return failed != 0;
}
