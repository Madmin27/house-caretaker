// The microphone and Google's sound model, in two tasks of their own. They never touch the motors.
#pragma once
#include "ears.h"
#include "notice.h"
void listenBegin();
struct Listened { hc::Heard kind; int16_t bearing; };
Listened listenPoll();           // what was heard since the last call
bool listenReady();              // false: no PSRAM, no model or no microphone driver
