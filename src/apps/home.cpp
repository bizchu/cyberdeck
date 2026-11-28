// Home menu: LEFT tap = move, RIGHT tap = open. Portrait 170x320.
// Pill art for each app comes from art/make_art.py (APP_LABELS). Apps without art
// get a plain pill with the built-in font.
#include "../app.h"
#include "../gfx.h"
#include "home_art.h"

namespace {
int selected = 0;
bool ready = false;

int pillY(int i) { return 104 + i * 50; }

void render() {
  gfx::blit(HOME_BG);
  for (int i = 0; i < APP_COUNT && i < HOME_PILL_COUNT; ++i)
    gfx::blitAt(i == selected ? *PILL_ON[i] : *PILL_OFF[i], 0, pillY(i));
  gfx::push();
  for (int i = HOME_PILL_COUNT; i < APP_COUNT; ++i) {  // fallback for apps without pill art
    const bool on = i == selected;
    const uint16_t pink = display->color565(240, 92, 150);
    display->fillRoundRect(12, pillY(i), 146, 36, 12, on ? pink : WHITE);
    display->setTextSize(2);
    display->setTextColor(on ? WHITE : pink);
    display->setCursor(85 - strlen(APPS[i]->name) * 6, pillY(i) + 11);
    display->print(APPS[i]->name);
  }
}

void enter() {
  display->setRotation(0);
  ready = gfx::begin();
  if (ready) render();
}

void update(Btn b) {
  if (!ready) return;
  if (b == Btn::LeftTap) {
    selected = (selected + 1) % APP_COUNT;
    render();
  } else if (b == Btn::RightTap) {
    openApp(selected);
  }
}

void leave() {
  gfx::end();
  ready = false;
}
}  // namespace

extern const App HOME_APP = {"home", enter, update, leave};
