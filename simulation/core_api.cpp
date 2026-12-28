// The decision code of the board (firmware/lib/core), unchanged, behind a small C interface for the simulation.
//   g++ -std=c++17 -O2 -shared -fPIC -I ../firmware/lib/core core_api.cpp -o core.so
#include "robot.h"
using namespace hc;
extern "C" {
void* hc_new() { return new Robot(); }
void hc_free(void* r) { delete static_cast<Robot*>(r); }
int hc_send(void* r, const uint8_t* d, int n) { Command c; if (!parse(d, n, c)) return 0; static_cast<Robot*>(r)->command(c); return 1; }
// in: dt, counts left, counts right, front mm, cliff left mm, cliff right mm, battery V, linked, tilt deg, charging, touch, yaw rate rad/s
// out: duty left, duty right, head, waist, (shoulder, elbow, hand) right, left, on bits (waist 1, elbows 2, shoulders 4, hands 8), feet, feet on
void hc_step(void* r, const float* i, float* o, int* s) {
    Inputs in; in.dt = i[0]; in.countsLeft = int32_t(i[1]); in.countsRight = int32_t(i[2]);
    in.front = {uint16_t(i[3]), 0.f}; in.cliffLeft = {uint16_t(i[4]), 0.f}; in.cliffRight = {uint16_t(i[5]), 0.f};
    in.battery = i[6]; in.linked = i[7] > 0; in.imu = true; in.tiltDeg = i[8]; in.charging = i[9] > 0; in.touch = i[10] > 0; in.yawRate = i[11];
    Robot& q = *static_cast<Robot*>(r); const Outputs k = q.step(in); const UpperOutputs& u = k.upper;
    o[0] = k.left; o[1] = k.right; o[2] = k.headDeg; o[3] = u.waist;
    for (int n = 0; n < 2; n++) { o[4 + 3 * n] = u.shoulder[n]; o[5 + 3 * n] = u.elbow[n]; o[6 + 3 * n] = u.hand[n]; }
    o[10] = float(u.waistOn | u.elbowsOn << 1 | u.shouldersOn << 2 | u.handsOn << 3);
    o[11] = k.footDeg; o[12] = float(k.feetOn);
    s[0] = q.state.flags; s[1] = int(q.state.move); s[2] = int(q.state.fault); s[3] = q.state.frontMm; s[4] = q.state.speedMmS;
}
}
