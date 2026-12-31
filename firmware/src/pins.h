// Wiring of the ESP32-S3-DevKitC-1. The table in docs/wiring.md shows the same pins.
#pragma once
constexpr float BATTERY_DIVIDER = (47.f + 10.f) / 10.f;
constexpr int MICROPHONE_SHIFT = 13;           // 16 would be 1:1 for a 24-bit microphone; 13 makes it 8 times louder
constexpr bool MICROPHONES_SWAPPED = false;    // true when a clap from the left is reported on the right

#ifdef TEST_CHASSIS
// Test chassis, docs/test-chassis.md: everything sits on the left row of pins (the one with 3V3 at the top), so the board also works on one breadboard.
constexpr int PIN_BOOT = 0, PIN_BATTERY = 7;
constexpr int PIN_MIC_SCK = 4, PIN_MIC_WS = 5, PIN_MIC_SD = 6;                 // both INMP441
constexpr int PIN_SDA = 10, PIN_SCL = 11;
constexpr int PIN_XSHUT_FRONT = 12, PIN_XSHUT_LEFT = 13, PIN_XSHUT_RIGHT = 14;
constexpr int PIN_BUS_TX = 17, PIN_BUS_RX = 18;                               // each through its own 1 kOhm to the data wire of the wheel servos
constexpr int PIN_LEDS = 48, LED_COUNT = 1;                                   // the light on the board itself; version 1.1 of the board has it on 38
#else
constexpr int PIN_BATTERY = 1, PIN_CHARGE = 2;
constexpr int PIN_LEFT_IN1 = 4, PIN_LEFT_IN2 = 5, PIN_RIGHT_IN1 = 6, PIN_RIGHT_IN2 = 7;
constexpr int PIN_SERVO = 8, PIN_SDA = 10, PIN_SCL = 11;
constexpr int PIN_XSHUT_FRONT = 12, PIN_XSHUT_LEFT = 13, PIN_XSHUT_RIGHT = 14;
constexpr int PIN_ENC_LEFT_A = 15, PIN_ENC_LEFT_B = 16, PIN_ENC_RIGHT_A = 17, PIN_ENC_RIGHT_B = 18;
constexpr int PIN_LEDS = 21, PIN_BOOT = 0;
constexpr int PIN_FOOT_LEFT = 39, PIN_FOOT_RIGHT = 40;                         // charging feet
constexpr int PIN_MIC_SCK = 47, PIN_MIC_WS = 48, PIN_MIC_SD = 38;              // INMP441 microphone
constexpr int PIN_PIR[3] = {3, 19, 20};                                        // AM312 movement sensors: left, right, behind
constexpr int PIN_DUST_SLEEP = 46;                                            // gate of a 2N7000 that pulls SET of the PMSA003I to ground. No pull-up here: 46 must be low at a start
constexpr int PIN_SDA_UPPER = 41, PIN_SCL_UPPER = 42, PIN_SERVOS_OFF = 9;     // own bus through the waist; SERVOS_OFF is OE of the PCA9685, high = off

// Check these with the wheels off the floor, see docs/assembly.md.
constexpr bool LEFT_MOTOR_REVERSED = false, RIGHT_MOTOR_REVERSED = true;
constexpr bool LEFT_ENCODER_REVERSED = false, RIGHT_ENCODER_REVERSED = true;
constexpr int SERVO_CENTRE_US = 1500;          // pulse at which the head looks straight ahead
constexpr float SERVO_US_PER_DEG = 11.1f;      // negative if the head moves the wrong way
// Waist and arms, in the order of the PCA9685 channels: waist, left shoulder, elbow, hand, right shoulder, elbow, hand.
// Pulse at 0 degrees and change per degree; the sign follows from how the servo sits. Calibrate one by one, see docs/assembly.md.
// 0 degrees: waist straight, upper arm level, forearm in line with the upper arm, fingers parallel.
constexpr float UPPER_ZERO_US[7] = {1500, 1500, 1300, 1500, 1500, 1700, 1500};
constexpr float UPPER_US_PER_DEG[7] = {11.1f, 11.1f, 11.1f, 11.1f, -11.1f, -11.1f, -11.1f};
constexpr float SERVO_MIN_US = 500, SERVO_MAX_US = 2500;
// Charging feet: pulse when folded away, and change per degree towards "down". The two servos mirror each other.
constexpr float FOOT_FOLDED_US[2] = {1000, 2000}, FOOT_US_PER_DEG[2] = {11.1f, -11.1f};
constexpr float CHARGE_DIVIDER = (100.f + 18.f) / 18.f, CHARGE_VOLTS = 15.f, TOUCH_VOLTS = 2.5f;
constexpr int LEDS_PER_BAR = 5, LED_COUNT = 2 * LEDS_PER_BAR + 1;   // right bar, chest, left bar
#endif
