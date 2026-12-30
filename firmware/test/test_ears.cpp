// Host tests for the ears: rules and synthetic sounds. The results with Google's model and real recordings are in docs/hearing.md.
//   g++ -std=c++17 -Wall -Wextra -I lib/core test/test_ears.cpp -o /tmp/e && /tmp/e
#include <cstdio>
#include <functional>
#include <memory>
#include <random>
#include <set>
#include <vector>
#include "ears.h"
#include "notice.h"
using namespace hc;
static int failed = 0, checks = 0;
#define CHECK(x) do { ++checks; if (!(x)) { ++failed; std::printf("FAIL line %d: %s\n", __LINE__, #x); } } while (0)

struct Scores { int8_t v[521]; Scores() { for (int8_t& k : v) k = -128; } Scores& set(int k, float p) { v[k] = int8_t(std::lround(p * 256) - 128); return *this; } };
static std::set<Heard> listen(int seconds, float noise, std::function<float(float)> sound, std::function<Scores(int)> model) {
    auto e = std::make_unique<Ears>(); std::set<Heard> out; std::mt19937 g(1); std::normal_distribution<float> n(0, 1); int patch = 0;
    for (int i = 0; i < seconds * Ears::RATE; i++)
        if (e->feed(sound(float(i) / Ears::RATE) + noise * n(g))) { const Scores s = model(patch++); e->answer(e->quiet() ? nullptr : s.v); const Heard h = e->poll(); if (h != Heard::Nothing) out.insert(h); }
    return out;
}
static float tone(float f, float t) { return std::sin(2 * float(M_PI) * std::fmod(f * t, 1.f)); }

int main() {
    using S = std::set<Heard>;
    auto none = [](int) { return Scores(); };
    auto beeps = [](int) { return Scores().set(Ears::BEEP, .3f); };
    auto smoke = [](float t) { const float c = std::fmod(t, 4.f); return c < 3 && std::fmod(c, 1.f) < .5f ? .2f * tone(3150, t) : 0.f; };
    CHECK(listen(20, .002f, smoke, beeps) == S{Heard::Alarm});
    CHECK(listen(20, .002f, smoke, none).empty());                                                              // a clean tone the model does not take for a beep: a machine
    CHECK(listen(20, .002f, [](float t) { return t > 3 && t < 8 && std::fmod(t, 1.f) < .5f ? .2f * tone(2000, t) : 0.f; }, beeps).empty());      // microwave oven
    auto hum = [](float t) { return .1f * tone(100, t); };
    CHECK(listen(25, .002f, hum, [](int p) { return p == 3 || p == 7 || p == 12 ? Scores().set(Ears::BABY_CRY, .8f) : Scores(); }) == S{Heard::Crying});
    CHECK(listen(25, .002f, hum, [](int p) { return p == 3 || p == 7 ? Scores().set(Ears::BABY_CRY, .9f) : Scores(); }).empty());
    CHECK(listen(25, .002f, hum, [](int p) { return p > 2 && p < 8 ? Scores().set(Ears::SMOKE_ALARM, .4f) : Scores(); }) == S{Heard::Alarm});
    CHECK(listen(20, 1e-5f, [](float) { return 0.f; }, [](int) { return Scores().set(Ears::BABY_CRY, .9f); }).empty());      // silence: the model is not asked
    CHECK(listen(70, 0.f, [](float) { return 0.f; }, none) == S{Heard::MicrophoneSilent});
    // ---------------------------------------------------------------- direction of a sound: a clap in a room with echoes
    { std::mt19937 g(3); std::normal_distribution<float> n(0, 1); int close = 0, all = 0; float worst = 0;
      for (int deg = -80; deg <= 80; deg += 20) for (int k = 0; k < 5; k++) {
          const float lag = SoundBearing::REACH * std::sin(deg / 57.29578f); const int N = 40000, at = 24000; std::vector<float> s(N + 64), l(N), r(N);
          for (int i = 0; i < 1600; i++) s[at + i] = .3f * n(g) * std::exp(-i / 250.f);
          auto take = [&](float d, float a, std::vector<float>& o) { for (int i = 40; i < N; i++) { const float p = i - 20 - d; const int q = int(std::floor(p)); if (q >= 0 && q + 1 < N) o[i] += a * (s[q] + (p - q) * (s[q + 1] - s[q])); } };
          take(-lag / 2, 1, l); take(lag / 2, 1, r);                                                       // from the left: earlier on the left
          for (int e = 0; e < 25; e++) { const float d = 60 + std::abs(n(g)) * 900, a = .5f * std::exp(-d / 900.f), x = SoundBearing::REACH * std::sin(float(e) * 2.1f); take(d - x / 2, a, l); take(d + x / 2, a, r); }
          SoundBearing b; bool got = false; for (int i = 0; i < N; i++) if (b.feed(l[i] + .0005f * n(g), r[i] + .0005f * n(g))) got = true;
          all++; const float err = got ? std::fabs(float(b.bearing() - deg)) : 180; close += err < 15; worst = std::max(worst, err); }
      std::printf("direction of a clap: %d of %d within 15 degrees, worst %.0f\n", close, all, worst); CHECK(close >= all * 9 / 10); }
    { SoundBearing b; std::mt19937 g(4); std::normal_distribution<float> n(0, 1); bool got = false; for (int i = 0; i < 160000; i++) got |= b.feed(.01f * n(g), .01f * n(g)); CHECK(!got); }      // steady noise: nothing to report
    { Air a; int told = 0; for (int i = 0; i < 4000; i++) told += a.feed(uint16_t(12 + i % 5)); CHECK(told == 0); for (int i = 0; i < 120; i++) told += a.feed(90); CHECK(told == 0);       // frying
      for (int i = 0; i < 300; i++) told += a.feed(uint16_t(std::min(600, 90 + i * 10)));
      CHECK(told == 1); }                                                                               // burning: told once
    { Around a; const bool none3[3] = {false, false, false}, left[3] = {true, false, false}; int told = 0; auto go = [&](const bool (&w)[3], bool still, int ticks) { for (int i = 0; i < ticks; i++) told += a.step(w, still, .02f) == 90; };
      go(none3, false, 100); go(left, false, 50); go(none3, true, 100); CHECK(told == 0); go(none3, true, 200); go(left, true, 50); CHECK(told == 1); go(none3, true, 50); go(left, true, 50); CHECK(told == 1); }
    { AirClock c; int on = 0, valid = 0; for (int i = 0; i < 36000; i++) { on += c.step(.1f, false, false); valid += c.valid(); } CHECK(on > 5300 && on < 5500 && valid > 1700);      // 15 % of the time
      c.step(.1f, false, true); int kept = 0; for (int i = 0; i < 5000; i++) kept += c.step(.1f, false, false); CHECK(kept == 5000);                                       // an alarm was heard
      AirClock d; Air a; int told = 0, first = -1; for (int i = 0; i < 36000; i++) { const bool on2 = d.step(.1f, a.rising(), false); if (on2 && d.valid() && i % 10 == 0 && a.feed(i > 18500 ? 500 : 12, d.weight())) { told++; if (first < 0) first = i; } }
      CHECK(told == 1 && first - 18500 < 3600); std::printf("smoke told after %d s, although the sensor sleeps most of the time\n", (first - 18500) / 10); }
    { Whisper w; State s; int n = 0; for (int i = 0; i < 500; i++) n += w.due(s, false, .02f); CHECK(n > 95 && n < 105); n = 0; for (int i = 0; i < 30000; i++) n += w.due(s, true, .02f); CHECK(n == 10);
      s.flags |= Driving | SensorFault; CHECK(!w.due(s, true, .02f)); s.flags |= BatteryLow; CHECK(w.due(s, true, .02f)); s.fault = Fault::Tipped; CHECK(w.due(s, true, .02f)); }
    { Doorway d; int told = 0; for (int i = 0; i < 400; i++) told += d.feed(uint16_t(i % 7 ? 900 + i % 30 : 8190)); CHECK(told == 0); for (int i = 0; i < 20; i++) told += d.feed(500); CHECK(told == 1);
      for (int i = 0; i < 40; i++) told += d.feed(8190);
      CHECK(told == 1); told += d.feed(600); told += d.feed(8190); CHECK(told == 1);
      for (int i = 0; i < 5; i++) told += d.feed(700);
      CHECK(told == 2); }      // one wild reading is nothing
    std::printf("%d checks, %d failed\n", checks, failed); return failed != 0;
}
