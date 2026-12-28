// Host tests for the ears: rules and synthetic sounds. The results with Google's model and real recordings are in docs/hearing.md.
//   g++ -std=c++17 -Wall -Wextra -I lib/core test/test_ears.cpp -o /tmp/e && /tmp/e
#include <cstdio>
#include <functional>
#include <memory>
#include <random>
#include <set>
#include "ears.h"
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
    std::printf("%d checks, %d failed\n", checks, failed); return failed != 0;
}
