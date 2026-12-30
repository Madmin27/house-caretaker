// Where a sound comes from, dust in the air, and movement around the robot. No hardware access, so it is tested on a computer.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include "protocol.h"

namespace hc {

// Two microphones, one on each side of the body. A sound from the left reaches the left one first.
// Only the beginning of a sound is used: later the echoes of the room arrive from everywhere.
class SoundBearing {
public:
    static constexpr int RATE = 16000, BLOCK = 320, LAGS = 8;              // 20 ms blocks
    static constexpr float REACH = 0.144f / 343.f * RATE;                 // samples between the microphones for a sound from the side

    // One sample of each microphone, -1..1. True when a sudden loud sound has begun and its direction is known.
    bool feed(float left, float right) {
        const float a = left - lastL_, b = right - lastR_; lastL_ = left; lastR_ = right;      // stresses the high notes, where the direction is
        l_[n_ + LAGS] = a; r_[n_ + LAGS] = b;
        if (++n_ < BLOCK) return false;
        const bool done = block();
        std::copy(l_ + BLOCK, l_ + BLOCK + LAGS, l_); std::copy(r_ + BLOCK, r_ + BLOCK + LAGS, r_);
        n_ = 0;
        return done;
    }
    int bearing() const { return bearing_; }                               // degrees, -90 to 90, positive to the left

private:
    bool block() {
        float e = 1e-9f;
        for (int i = LAGS; i < BLOCK + LAGS; i++) e += l_[i] * l_[i] + r_[i] * r_[i];
        const float level = std::sqrt(e / (2 * BLOCK));
        if (!blocks_ && level > 6.f * floor_ && level > 0.002f && quiet_ > 15) { blocks_ = 2; energy_ = 0.f; std::fill(sum_, sum_ + 2 * LAGS + 1, 0.f); }
        quiet_ = level > 3.f * floor_ ? 0 : quiet_ + 1;
        floor_ += (level - floor_) * (level > floor_ ? 0.02f : 0.2f);
        if (!blocks_) return false;
        energy_ += e;
        for (int k = -LAGS; k <= LAGS; k++) {                              // k > 0: the right microphone hears it later
            float c = 0.f;
            for (int i = LAGS; i < BLOCK; i++) c += k >= 0 ? l_[i] * r_[i + k] : l_[i - k] * r_[i];
            sum_[k + LAGS] += c;
        }
        if (--blocks_) return false;
        int best = LAGS;
        for (int k = 1; k < 2 * LAGS; k++) if (sum_[k] > sum_[best]) best = k;
        if (sum_[best] < 0.15f * energy_ || best == 0 || best == 2 * LAGS) return false;     // the two do not hear the same thing
        const float y0 = sum_[best - 1], y1 = sum_[best], y2 = sum_[best + 1], d = y0 - 2 * y1 + y2;
        const float lag = best - LAGS + (d < 0.f ? 0.5f * (y0 - y2) / d : 0.f);
        bearing_ = int(std::lround(std::asin(std::max(-1.f, std::min(1.f, lag / REACH))) * 57.29578f));
        return true;
    }
    float l_[BLOCK + LAGS]{}, r_[BLOCK + LAGS]{}, sum_[2 * LAGS + 1]{};
    float lastL_{0}, lastR_{0}, floor_{0.01f}, energy_{0};
    int n_{0}, blocks_{0}, quiet_{0}, bearing_{0};
};

// Fine dust. Frying gives some, burning gives a lot. This is not a smoke detector: smoke fills a room from the ceiling, the robot stands on the floor.
class Air {
public:
    // PM2.5 in micrograms per cubic metre, once per second. True once when it has risen far above normal for 20 seconds.
    // While the sensor is switched off most of the time, [weight] says how many seconds one reading stands for.
    bool feed(uint16_t pm, float weight = 1.f) {
        if (seconds_ < 60) { usual_ += (std::min<float>(pm, 100.f) - usual_) / float(++seconds_); high_ = 0; return false; }      // the sensor needs half a minute after its start
        const bool much = pm > 150 && pm > 4.f * usual_;
        if (!much) usual_ += (pm - usual_) * std::min(1.f, weight * (pm > usual_ ? 0.0003f : 0.003f));
        high_ = much ? high_ + 1 : std::max(0, high_ - 2);
        if (high_ == 20 && !told_) { told_ = true; return true; }
        if (high_ == 0) told_ = false;
        return false;
    }
    float usual() const { return usual_; }
    bool rising() const { return high_ > 0; }
private:
    float usual_{0.f}; int seconds_{0}, high_{0}; bool told_{false};
};

// The dust sensor blows air with a small fan: 0.5 W and 3 years of life. So it looks every five minutes, and stays on when something is in the air or an alarm was heard.
class AirClock {
public:
    static constexpr float EVERY = 300.f, WARM = 30.f, LOOK = 15.f;          // seconds; the first half minute after a start does not count
    // True while the sensor should run.
    bool step(float dt, bool rising, bool alarm) {
        if (alarm) keep_ = 600.f;
        keep_ = rising ? std::max(keep_, 60.f) : std::max(0.f, keep_ - dt);
        t_ += dt; if (t_ >= EVERY) t_ = 0.f;
        const bool on = keep_ > 0.f || t_ < WARM + LOOK;
        warm_ = on ? warm_ + dt : 0.f;
        return on;
    }
    bool valid() const { return warm_ > WARM; }
    float weight() const { return keep_ > 0.f ? 1.f : EVERY / LOOK; }
private:
    float t_{0.f}, keep_{0.f}, warm_{0.f};
};

// Every message wakes the phone. While it sleeps, only changes that matter are sent, and one sign of life per minute.
class Whisper {
public:
    static constexpr float SIGN = 60.f;
    bool due(const State& s, bool resting, float dt) {
        const uint16_t f = s.flags & (BatteryLow | BatteryEmpty | BatteryUnknown | Charging);
        const bool change = f != flags_ || s.fault != fault_;
        flags_ = f; fault_ = s.fault; t_ += dt;
        if (!resting ? t_ < 0.095f : (!change && t_ < SIGN)) return false;
        t_ = 0.f; return true;
    }
private:
    uint16_t flags_{0}; Fault fault_{Fault::None}; float t_{0.f};
};

// Three heat movement sensors: left, right, behind. The phone camera looks to the front. They only make sense while the robot stands still.
class Around {
public:
    static constexpr int BEARING[3] = {90, -90, 180};
    // Returns the bearing of a new movement or NO_BEARING.
    int16_t step(const bool (&warm)[3], bool still, float dt) {
        still_ = still ? still_ + dt : 0.f;
        for (int i = 0; i < 3; i++) {
            pause_[i] = std::max(0.f, pause_[i] - dt);
            const bool rises = warm[i] && !before_[i]; before_[i] = warm[i];
            if (rises && still_ > 4.f && pause_[i] == 0.f) { pause_[i] = 20.f; return int16_t(BEARING[i]); }
        }
        return NO_BEARING;
    }
private:
    float still_{0.f}, pause_[3]{}; bool before_[3]{};
};

// The front has no heat sensor: awake, the phone looks there. During a rest the laser at the front measures twice per second instead.
class Doorway {
public:
    // Distance in mm. True when somebody steps in front of the robot, within about 1.2 m.
    bool feed(uint16_t mm) {
        const float d = std::min<float>(mm, 1300.f);                       // farther away it only sees noise
        if (n_ < 4) { usual_ = n_ ? std::min(usual_, d) : d; n_++; return false; }
        const bool closer = d < usual_ - 150.f;
        near_ = closer ? near_ + 1 : 0;
        if (near_ == 2) { usual_ = d; return true; }                       // told once; it may stay there
        if (!closer) usual_ += (d - usual_) * (d > usual_ ? 0.05f : 0.1f);
        return false;
    }
    void reset() { n_ = near_ = 0; }
private:
    float usual_{0.f}; int n_{0}, near_{0};
};

}  // namespace hc
