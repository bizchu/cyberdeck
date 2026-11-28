// Tiny app framework for the Cyber Deck.
//
// Every app is one `App` with three functions. To add a new app:
//   1. Copy src/apps/dressup.cpp's App definition pattern into src/apps/myapp.cpp
//   2. Add `extern const App MYAPP_APP;` and `&MYAPP_APP` in src/apps/registry.cpp
// It then shows up on the home menu automatically.
//
// Buttons (same everywhere):  hold LEFT = back to home menu.
#pragma once
#include <Arduino.h>
#include <Arduino_GFX_Library.h>

extern Arduino_GFX *display;

enum class Btn : uint8_t { None, LeftTap, RightTap, LeftHold, RightHold };

struct App {
  const char *name;
  void (*enter)();        // called once when the app opens (draw your first screen)
  void (*update)(Btn b);  // called every loop; b is Btn::None most of the time
  void (*leave)();        // called when going back home (free memory here)
};

extern const App *const APPS[];
extern const int APP_COUNT;

void openApp(int index);  // -1 = home menu
