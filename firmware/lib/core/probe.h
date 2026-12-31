// Measures a wheel in the air: how many volts it takes to start, and how fast it turns per volt.
#pragma once
#include <cmath>
#include <cstdint>

namespace hc {

class WheelProbe {
public:
    enum class Result : uint8_t { Running, Done, NotTurning, Uneven };
    Result result{Result::Running};
    float voltsPerTurn{0}, dead{0};               // volts per (turn per second), volts before it moves
    bool backwards{false};                        // the position falls while the voltage is positive

    // Call at a steady pace. `steps` are the steps since the last call, not corrected for direction. Returns the motor duty.
    float step(float dt, int32_t steps, float volts) {
        if (result != Result::Running) return 0.f;
        t_ += dt;
        if (t_ > SETTLE) { turns_ += steps / 4096.f; time_ += dt; volts_ += volts * DUTY[n_] * dt; }
        if (t_ >= SETTLE + MEASURE) {
            speed_[n_] = turns_ / time_; u_[n_] = volts_ / time_;
            t_ = turns_ = time_ = volts_ = 0;
            if (++n_ == 4) { finish(); return 0.f; }
        }
        return DUTY[n_];
    }

private:
    static constexpr float DUTY[4] = {0.3f, 0.6f, -0.3f, -0.6f}, SETTLE = 0.6f, MEASURE = 0.8f;
    float speed_[4]{}, u_[4]{}, t_{0}, turns_{0}, time_{0}, volts_{0}; int n_{0};
    void finish() {
        backwards = speed_[1] < 0;
        const float s = backwards ? -1.f : 1.f;
        for (int i = 0; i < 4; i++) if (speed_[i] * u_[i] * s < 0.02f) { result = Result::NotTurning; return; }
        const float slow = s * (speed_[0] - speed_[2]) / 2, fast = s * (speed_[1] - speed_[3]) / 2, a = (u_[0] - u_[2]) / 2, b = (u_[1] - u_[3]) / 2;
        voltsPerTurn = (b - a) / (fast - slow); dead = a - voltsPerTurn * slow;
        // 106 turns a minute at 12 V are about 6 volts per turn per second. Far away from that something rubs, or the voltage is wrong.
        result = fast - slow > 0.05f && voltsPerTurn > 3.f && voltsPerTurn < 12.f && dead > -0.5f && dead < 3.f ? Result::Done : Result::Uneven;
    }
};

}  // namespace hc
