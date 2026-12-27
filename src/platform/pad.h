// The controller, for window.cpp only: everybody else reads InputFrame::pad.
#pragma once
#include "platform/platform.h"
#include <SDL3/SDL.h>
namespace bf {
bool pad_open(); void pad_close();                          // with the window. Without a controller, or on a PC where SDL cannot look for one, the game simply goes on
bool pad_event(const SDL_Event& e, InputFrame& in);         // true: that one was about a controller
void pad_frame(InputFrame& in, bool focused);               // once a frame, after all events
} // namespace bf
