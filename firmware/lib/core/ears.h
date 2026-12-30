// The ears of the board: turns microphone samples into the input of Google's sound model and its answers into events.
// No hardware access, so it is tested on a computer. The model itself runs in src/listen.cpp.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include "mel.h"
#include "protocol.h"

namespace hc {

// 512-point power spectrum of 400 samples, 25 ms at 16 kHz, with a periodic Hann window
class Spectrum512 {
public:
    Spectrum512() {
        for (int i = 0; i < 400; i++) window_[i] = 0.5f - 0.5f * std::cos(2.f * float(M_PI) * i / 400.f);
        for (int i = 0; i < 256; i++) { cos_[i] = std::cos(2.f * float(M_PI) * i / 512.f); sin_[i] = -std::sin(2.f * float(M_PI) * i / 512.f); }
    }
    void power(const float* x, float* p) {                          // p: 257 values
        for (int i = 0; i < 512; i++) { re_[reverse(i)] = i < 400 ? x[i] * window_[i] : 0.f; im_[i] = 0.f; }
        for (int n = 2; n <= 512; n *= 2)
            for (int s = 0; s < 512; s += n)
                for (int k = 0; k < n / 2; k++) {
                    const float c = cos_[k * (512 / n)], d = sin_[k * (512 / n)];
                    const int a = s + k, b = a + n / 2;
                    const float r = re_[b] * c - im_[b] * d, i = re_[b] * d + im_[b] * c;
                    re_[b] = re_[a] - r; im_[b] = im_[a] - i; re_[a] += r; im_[a] += i;
                }
        for (int i = 0; i <= 256; i++) p[i] = re_[i] * re_[i] + im_[i] * im_[i];
    }
private:
    static int reverse(int i) { int r = 0; for (int b = 0; b < 9; b++) r |= ((i >> b) & 1) << (8 - b); return r; }
    float window_[400], cos_[256], sin_[256], re_[512], im_[512];
};

class Ears {
public:
    static constexpr int RATE = 16000, HOP = 160, FRAMES = 96, BANDS = 64;      // one patch for the model: 0.96 s
    static constexpr float IN_SCALE = 0.04802061f, OUT_SCALE = 1.f / 256.f;     // quantisation of the model
    static constexpr int IN_ZERO = 16, OUT_ZERO = -128;
    static constexpr int CRYING = 19, BABY_CRY = 20, SMOKE_ALARM = 393, FIRE_ALARM = 394;   // class numbers of the model
    static constexpr int ALARM = 382, ALARM_CLOCK = 389, BEEP = 475;

    // 16 kHz samples, -1..1. Returns true when a new patch is ready; call patch() then.
    bool feed(float v) {
        ring_[fill_++] = v;
        if (fill_ < 400) return false;
        frame();
        std::memmove(ring_, ring_ + HOP, (400 - HOP) * sizeof(float)); fill_ = 400 - HOP;
        if (++rows_ < FRAMES) return false;
        rows_ = 0;
        return true;
    }
    const int8_t* patch() const { return patch_; }                 // 96 x 64
    bool quiet() const { return loudest_ < 1e-3f; }                 // nothing louder than -60 dB in this patch: no need to run the model

    // Once per patch: the 521 outputs of the model, or nullptr when it was skipped.
    void answer(const int8_t* out) {
        auto score = [&](int k) { return out ? (out[k] - OUT_ZERO) * OUT_SCALE : 0.f; };
        const float cry = std::max(score(CRYING), score(BABY_CRY)), smoke = std::max(score(SMOKE_ALARM), score(FIRE_ALARM));
        const float beep = std::max({smoke, score(ALARM), score(ALARM_CLOCK), score(BEEP)});
        cry_ = (cry_ << 1 | (cry > 0.4f)) & 0xFFFFF;                // the last 20 patches, about 20 s
        smoke_ = (smoke_ << 1 | (smoke > 0.2f)) & 0xFFFFF;
        beep_ = (beep_ << 1 | (beep > 0.1f)) & 0xFFFFF;
        patches_++; loudest_ = 0.f;
        if (count(smoke_) >= 4 || (tone_ && beep_)) report(Heard::Alarm, alarmAt_);
        if (count(cry_) >= 3) report(Heard::Crying, cryAt_);
        tone_ = false;
        dead_ = peak_ == 0.f ? dead_ + 1 : 0; peak_ = 0.f;
        if (dead_ == 60) next_ = Heard::MicrophoneSilent;
    }
    Heard poll() { const Heard h = next_; next_ = Heard::Nothing; return h; }

private:
    void frame() {
        float sum = 0.f;
        for (int i = 0; i < 400; i++) { sum += ring_[i] * ring_[i]; peak_ = std::max(peak_, std::fabs(ring_[i])); }
        const float rms = std::sqrt(sum / 400.f);
        loudest_ = std::max(loudest_, rms);
        fft_.power(ring_, power_);
        const float* w = MEL_WEIGHTS;
        for (int b = 0; b < BANDS; b++) {
            float m = 0.001f;
            for (int i = 0; i < MEL_BANDS[b].count; i++) m += *w++ * std::sqrt(power_[MEL_BANDS[b].first + i]);
            const long q = std::lround(std::log(m) / IN_SCALE) + IN_ZERO;
            patch_[rows_ * BANDS + b] = int8_t(std::min(127L, std::max(-128L, q)));
        }
        tone(rms);
    }
    // A loud, clean, steady tone between 2.6 and 4.5 kHz, beeping or continuous: 2.6 s of it within 10 s, over at least 6 s.
    // Household smoke detectors beep at about 3 kHz, many ovens and egg boilers just below 2.5 kHz.
    void tone(float rms) {
        int best = 84; float total = 1e-9f, peak = 0.f;
        for (int i = 84; i <= 144; i++) if (power_[i] > power_[best]) best = i;
        for (int i = 10; i <= 240; i++) total += power_[i];
        for (int i = best - 3; i <= best + 3; i++) peak += power_[i];
        const bool clean = peak / total > 0.55f && rms > 0.004f;
        at_ = (at_ + 1) % TONES; tones_[at_] = clean ? uint8_t(best) : 0; seen_ = std::min(seen_ + 1, TONES);
        if (!clean) return;
        int same = 0, first = 0;
        for (int k = 0; k < seen_; k++) {
            const int t = tones_[(at_ - k + TONES) % TONES];
            if (t && std::abs(t - best) <= 1) { same++; first = k; }
        }
        if (same >= 260 && first >= 600) tone_ = true;
    }
    static int count(uint32_t v) { int n = 0; for (; v; v &= v - 1) n++; return n; }
    void report(Heard h, int32_t& at) { if (at >= 0 && patches_ - at < 30) return; at = patches_; next_ = h; }     // at most every half minute

    static constexpr int TONES = 1000;
    Spectrum512 fft_;
    float ring_[400], power_[257], loudest_{0.f}, peak_{0.f};
    int fill_{0}, rows_{0}, at_{0}, seen_{0}, dead_{0};
    int8_t patch_[FRAMES * BANDS];
    uint8_t tones_[TONES]{};
    bool tone_{false};
    uint32_t cry_{0}, smoke_{0}, beep_{0};
    int32_t patches_{0}, alarmAt_{-1}, cryAt_{-1};
    Heard next_{Heard::Nothing};
};

}  // namespace hc
