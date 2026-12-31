// What the setup page of the test chassis needs from the board.
#pragma once
#include <cstdint>
#include "busservo.h"
#include "robot.h"

struct Readings { uint16_t mm[3]; bool fresh[3]; bool imu; float tilt, yaw, battery; };      // front, left stair, right stair
Readings readings();
uint32_t pairingCode();

void servoWireBegin();
hc::BusPort& servoWire();
void calibrationLoad(hc::Calibration& k);
bool setupWanted();                                                    // true until the setup page was finished once
[[noreturn]] void setupAgain();                                        // restart into the setup page
[[noreturn]] void setupRun(hc::ServoBus& bus, hc::Calibration& k, void (*light)(uint8_t, uint8_t, uint8_t));
