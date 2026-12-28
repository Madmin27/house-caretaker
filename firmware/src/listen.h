// The microphone and Google's sound model, in two tasks of their own. They never touch the motors.
#pragma once
#include "ears.h"
void listenBegin();
hc::Heard listenPoll();          // what was heard since the last call
bool listenReady();              // false: no PSRAM, no model or no microphone driver
