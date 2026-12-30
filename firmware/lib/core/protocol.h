// Bluetooth messages between the phone and the board. Described in docs/protocol.md; keep the two in step.
#pragma once
#include <cstddef>
#include <cstdint>

namespace hc {

constexpr uint8_t PROTOCOL_VERSION = 4;
constexpr char SERVICE_UUID[] = "7a1e0001-5c3b-4e0a-9d42-6f1c8b2d9e10";
constexpr char COMMAND_UUID[] = "7a1e0002-5c3b-4e0a-9d42-6f1c8b2d9e10";
constexpr char STATE_UUID[]   = "7a1e0003-5c3b-4e0a-9d42-6f1c8b2d9e10";

constexpr char HEARD_UUID[]   = "7a1e0004-5c3b-4e0a-9d42-6f1c8b2d9e10";

enum class Op : uint8_t { Drive = 1, Stop = 2, Head = 3, Light = 4, Move = 5, ClearFault = 6, Arm = 7, Hand = 8, Waist = 9, Upper = 10, KeepAlive = 11, Dock = 12, Rest = 13 };
enum class LightMode : uint8_t { Auto = 0, Solid = 1, Breathe = 2, Alarm = 3 };
enum class MoveState : uint8_t { Idle = 0, Running = 1, Done = 2, Aborted = 3 };
enum class Fault : uint8_t { None = 0, Stall = 1, Encoder = 2, Tipped = 3 };

enum Flag : uint16_t {
    ObstacleStop = 1 << 0,  ObstacleSlow = 1 << 1,  Cliff = 1 << 2,       SensorFault = 1 << 3,
    BatteryLow = 1 << 4,    BatteryEmpty = 1 << 5,  Charging = 1 << 6,    Driving = 1 << 7,
    ReverseLimit = 1 << 8,  LinkTimeout = 1 << 9,   ImuPresent = 1 << 10, BatteryUnknown = 1 << 11,
    UpperReady = 1 << 12,   UpperMoving = 1 << 13,  UpperParked = 1 << 14, UpperRefused = 1 << 15,
};

struct Command {
    Op op{Op::Stop};
    uint8_t seq{0};
    int16_t a{0}, b{0};                 // Drive: mm/s, mrad/s | Head: degrees | Move: mm, tenths of a degree
                                        // Arm: side (0 the robot's own left, 1 right), pose | Hand: side, percent open
                                        // Waist: degrees, positive to the robot's left | Upper: 0 off, 1 on, 2 park
                                        // Dock: 1 back onto the charging contacts, 0 leave them
    LightMode light{LightMode::Auto};
    uint8_t r{0}, g{0}, bl{0};
};

inline int16_t i16(const uint8_t* p) { return static_cast<int16_t>(p[0] | (p[1] << 8)); }

// Returns false for anything malformed: unknown op, wrong length, unknown light mode.
inline bool parse(const uint8_t* d, size_t n, Command& c) {
    if (n < 2) return false;
    Command k;
    k.seq = d[1];
    switch (d[0]) {
        case 1: if (n != 6) return false; k.op = Op::Drive; k.a = i16(d + 2); k.b = i16(d + 4); break;
        case 2: if (n != 2) return false; k.op = Op::Stop; break;
        case 3: if (n != 3) return false; k.op = Op::Head; k.a = static_cast<int8_t>(d[2]); break;
        case 4: if (n != 6 || d[2] > 3) return false;
                k.op = Op::Light; k.light = static_cast<LightMode>(d[2]); k.r = d[3]; k.g = d[4]; k.bl = d[5]; break;
        case 5: if (n != 6) return false; k.op = Op::Move; k.a = i16(d + 2); k.b = i16(d + 4); break;
        case 6: if (n != 2) return false; k.op = Op::ClearFault; break;
        case 7: if (n != 4 || d[2] > 1 || d[3] > 4) return false; k.op = Op::Arm; k.a = d[2]; k.b = d[3]; break;
        case 8: if (n != 4 || d[2] > 1 || d[3] > 100) return false; k.op = Op::Hand; k.a = d[2]; k.b = d[3]; break;
        case 9: if (n != 3) return false; k.op = Op::Waist; k.a = static_cast<int8_t>(d[2]); break;
        case 10: if (n != 3 || d[2] > 2) return false; k.op = Op::Upper; k.a = d[2]; break;
        case 11: if (n != 2) return false; k.op = Op::KeepAlive; break;
        case 12: if (n != 3 || d[2] > 1) return false; k.op = Op::Dock; k.a = d[2]; break;
        case 13: if (n != 2) return false; k.op = Op::Rest; break;
        default: return false;
    }
    c = k;
    return true;
}

struct State {
    uint8_t seq{0};
    uint16_t flags{0};
    uint16_t batteryMv{0};
    uint8_t batteryPct{0};
    int8_t headDeg{0};
    uint16_t frontMm{0xFFFF}, cliffLeftMm{0xFFFF}, cliffRightMm{0xFFFF};
    int16_t speedMmS{0}, turnMradS{0};
    MoveState move{MoveState::Idle};
    Fault fault{Fault::None};
};

constexpr size_t STATE_SIZE = 20;       // fits the smallest Bluetooth LE packet
inline void encode(const State& s, uint8_t* o) {
    auto put = [&](int i, uint16_t v) { o[i] = v & 0xFF; o[i + 1] = v >> 8; };
    o[0] = PROTOCOL_VERSION; o[1] = s.seq;
    put(2, s.flags); put(4, s.batteryMv);
    o[6] = s.batteryPct; o[7] = static_cast<uint8_t>(s.headDeg);
    put(8, s.frontMm); put(10, s.cliffLeftMm); put(12, s.cliffRightMm);
    put(14, static_cast<uint16_t>(s.speedMmS)); put(16, static_cast<uint16_t>(s.turnMradS));
    o[18] = static_cast<uint8_t>(s.move); o[19] = static_cast<uint8_t>(s.fault);
}

// What the board noticed by itself. The number changes with every new event.
enum class Heard : uint8_t { Nothing = 0, Alarm = 1, Crying = 2, MicrophoneSilent = 3, Sound = 4, Motion = 5, Smoke = 6 };
constexpr int16_t NO_BEARING = 0x7FFF;
constexpr uint16_t NO_AIR = 0xFFFF;
struct HeardEvent {
    Heard kind{Heard::Nothing}; uint8_t number{0}; bool ears{false}; uint16_t secondsAgo{0};
    int16_t bearing{NO_BEARING};                  // degrees to the robot's left. A sound may just as well come from behind: 30 can be 150
    uint16_t dust{NO_AIR};                        // PM2.5 now, micrograms per cubic metre
};
constexpr size_t HEARD_SIZE = 9;
inline void encode(const HeardEvent& h, uint8_t* o) {
    o[0] = static_cast<uint8_t>(h.kind); o[1] = h.number; o[2] = h.ears; o[3] = h.secondsAgo & 0xFF; o[4] = h.secondsAgo >> 8;
    o[5] = h.bearing & 0xFF; o[6] = uint16_t(h.bearing) >> 8; o[7] = h.dust & 0xFF; o[8] = h.dust >> 8;
}

}  // namespace hc
