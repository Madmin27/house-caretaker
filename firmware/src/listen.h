// The microphone and Google's sound model, in two tasks of their own. They never touch the motors.
#pragma once
#include "ears.h"
#include "notice.h"
void listenBegin();
struct Listened { hc::Heard kind; int16_t bearing; };
Listened listenPoll();           // what was heard since the last call
void listenLevels(float out[2]);  // loudness of the left and right microphone, 0 to 1, since the last call
bool listenReady();              // false: no PSRAM, no model or no microphone driver
