// Wiring of the ESP32-S3-DevKitC-1. The table in docs/wiring.md shows the same pins.
#pragma once
constexpr int PIN_BATTERY = 1, PIN_CHARGE = 2;
constexpr int PIN_LEFT_IN1 = 4, PIN_LEFT_IN2 = 5, PIN_RIGHT_IN1 = 6, PIN_RIGHT_IN2 = 7;
constexpr int PIN_SERVO = 8, PIN_SDA = 10, PIN_SCL = 11;
constexpr int PIN_XSHUT_FRONT = 12, PIN_XSHUT_LEFT = 13, PIN_XSHUT_RIGHT = 14;
constexpr int PIN_ENC_LEFT_A = 15, PIN_ENC_LEFT_B = 16, PIN_ENC_RIGHT_A = 17, PIN_ENC_RIGHT_B = 18;
constexpr int PIN_LEDS = 21, PIN_BOOT = 0;

// Check these with the wheels off the floor, see docs/assembly.md.
constexpr bool LEFT_MOTOR_REVERSED = false, RIGHT_MOTOR_REVERSED = true;
constexpr bool LEFT_ENCODER_REVERSED = false, RIGHT_ENCODER_REVERSED = true;
constexpr int SERVO_CENTRE_US = 1500;          // pulse at which the head looks straight ahead
constexpr float SERVO_US_PER_DEG = 11.1f;      // negative if the head moves the wrong way
constexpr float BATTERY_DIVIDER = (47.f + 10.f) / 10.f;
constexpr int LEDS_PER_BAR = 5, LED_COUNT = 2 * LEDS_PER_BAR + 1;   // right bar, chest, left bar
