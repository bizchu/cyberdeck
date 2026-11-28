// Home menu: LEFT tap = move, RIGHT tap = open. Portrait 170x320.
#include "../app.h"

namespace {
int selected = 0;

uint16_t rgb(uint8_t r, uint8_t g, uint8_t b) { return display->color565(r, g, b); }

void centered(const char *text, uint8_t size, int y, uint16_t color) {
  display->setTextSize(size);
  display->setTextColor(color);
  const int w = strlen(text) * 6 * size;
  display->setCursor((display->width() - w) / 2, y);
  display->print(text);
}

void drawItem(int i) {
  const int y = 70 + i * 46;
  const bool on = i == selected;
  const uint16_t pink = rgb(240, 92, 150);
  display->fillRoundRect(12, y, 146, 36, 10, on ? pink : WHITE);
  display->drawRoundRect(12, y, 146, 36, 10, rgb(92, 38, 72));
  centered(APPS[i]->name, 2, y + 11, on ? WHITE : pink);
}

void drawAll() {
  display->fillScreen(rgb(255, 214, 232));
  display->fillRect(0, 0, 170, 40, rgb(240, 92, 150));
  centered("my cyber", 2, 6, WHITE);
  centered("deck", 2, 22, WHITE);
  for (int i = 0; i < APP_COUNT; ++i) drawItem(i);
  display->fillRect(0, 296, 170, 24, rgb(240, 92, 150));
  centered("L: move   R: open", 1, 300, WHITE);
  centered("hold L anywhere = home", 1, 310, WHITE);
}

void enter() {
  display->setRotation(0);
  drawAll();
}

void update(Btn b) {
  if (b == Btn::LeftTap) {
    const int old = selected;
    selected = (selected + 1) % APP_COUNT;
    drawItem(old);
    drawItem(selected);
  } else if (b == Btn::RightTap) {
    openApp(selected);
  }
}

void leave() {}
}  // namespace

extern const App HOME_APP = {"home", enter, update, leave};
