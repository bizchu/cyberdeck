// Dress-up game. Portrait 170x320.
//   LEFT tap   = next category (skin, hair, eyes, colour, brows, mouth, makeup, top, bottom, shoes, head, bling)
//   RIGHT tap  = next item in that category (the picker scrolls)
//   hold RIGHT = save the outfit -> curtain closes, opens on the reveal
// Art comes from art/make_art.py -> src/apps/dressup_art.h
#include <Preferences.h>

#include "../app.h"
#include "../gfx.h"
#include "dressup_art.h"

namespace {
enum Cat { SKIN, HAIR, EYE_SHAPE, EYE_COLOR, BROW_STYLE, MOUTH, MAKEUP, TOP, BOTTOM, SHOE, HEAD, BLING, CATEGORIES };  // same order as art CATS
constexpr uint32_t CLOSE_MS = 600, PAUSE_MS = 350, OPEN_MS = 800, FRAME_MS = 30;
constexpr int VISIBLE = 4;  // picker boxes on screen

enum class Mode : uint8_t { Dress, Closing, Pause, Opening, Reveal };

int category = 0;
uint8_t outfit[CATEGORIES] = {};
Mode mode = Mode::Dress;
uint32_t modeStart = 0, lastFrame = 0;
bool ready = false;

// Layer order: shoes, accessories and bags always sit on top of clothes.
void drawGirl() {
  gfx::blit(*HAIR_BACKS[outfit[HAIR]]);
  gfx::blit(*BODYS[outfit[SKIN]]);
  gfx::blit(*EYES[outfit[EYE_COLOR] * EYE_SHAPES + outfit[EYE_SHAPE]]);  // open / wink / happy, in any colour
  gfx::blit(*BROWS[outfit[BROW_STYLE]]);
  gfx::blit(*MOUTHS[outfit[MOUTH]]);
  gfx::blit(*MAKEUPS[outfit[MAKEUP]]);
  gfx::blit(*BOTTOMS[outfit[BOTTOM]]);
  gfx::blit(*TOPS[outfit[TOP]]);
  gfx::blit(*SHOESS[outfit[SHOE]]);
  gfx::blit(*HAIR_FRONTS[outfit[HAIR]]);
  gfx::blit(*HEADS[outfit[HEAD]]);
  gfx::blit(*BLINGS[outfit[BLING]]);
}

void drawPicker() {
  gfx::blit(*HEADERS[category]);
  const int count = ITEM_COUNT[category];
  const int sel = outfit[category];
  const int first = constrain(sel - (VISIBLE - 1), 0, max(0, count - VISIBLE));
  for (int k = 0; k < VISIBLE && first + k < count; ++k) {
    const int x = 6 + k * 40;
    gfx::blitAt(UI_BOX, x, PICK_Y);
    gfx::blitAt(*THUMBS[category][first + k], x + 4, PICK_Y + 4);
    if (first + k == sel) gfx::blitAt(SEL_FRAME, x, PICK_Y);
  }
  if (first > 0) gfx::blitAt(ARROW_L, 0, PICK_Y + 13);
  if (first + VISIBLE < count) gfx::blitAt(ARROW_R, 164, PICK_Y + 13);
  gfx::blit(UI_FOOTER);
}

void drawCurtain(float closed) {  // 0 = open, 1 = fully closed
  const int w = constrain(static_cast<int>(85 * closed), 0, 85);
  if (w > 0) {
    gfx::blitColumns(DRAPE, 85 - w - DRAPE.x, w, 0);  // left drape slides in from the left
    gfx::blitColumns(DRAPE, 85 - DRAPE.x, w, gfx::W - w);
  }
  gfx::blit(VALANCE);
}

void render() {
  const uint32_t age = millis() - modeStart;
  const bool reveal = mode == Mode::Opening || mode == Mode::Reveal;
  gfx::blit(reveal ? BG_REVEAL : BG_DRESS);
  drawGirl();
  switch (mode) {
    case Mode::Dress: drawPicker(); break;
    case Mode::Closing: drawCurtain(min(1.0f, age / float(CLOSE_MS))); break;
    case Mode::Pause: drawCurtain(1); break;
    case Mode::Opening: drawCurtain(1 - min(1.0f, age / float(OPEN_MS))); break;
    case Mode::Reveal:
      drawCurtain(0);
      gfx::blit(SAVED_PILL);
      break;
  }
  gfx::push();
}

void setMode(Mode m) {
  mode = m;
  modeStart = millis();
}

void saveOutfit() {
  Preferences p;
  p.begin("dressup", false);
  p.putBytes("outfit12", outfit, sizeof(outfit));
  p.end();
}

void loadOutfit() {
  Preferences p;
  p.begin("dressup", true);
  if (p.getBytesLength("outfit12") == sizeof(outfit)) p.getBytes("outfit12", outfit, sizeof(outfit));
  p.end();
  for (int c = 0; c < CATEGORIES; ++c)
    if (outfit[c] >= ITEM_COUNT[c]) outfit[c] = 0;
}

void enter() {
  display->setRotation(0);
  ready = gfx::begin();
  if (!ready) {
    display->fillScreen(RED);
    display->setCursor(10, 150);
    display->setTextColor(WHITE);
    display->print("out of memory");
    return;
  }
  loadOutfit();
  category = 0;
  setMode(Mode::Dress);
  render();
}

void update(Btn b) {
  if (!ready) return;
  const uint32_t age = millis() - modeStart;
  switch (mode) {
    case Mode::Dress:
      if (b == Btn::LeftTap) {
        category = (category + 1) % CATEGORIES;
        render();
      } else if (b == Btn::RightTap) {
        outfit[category] = (outfit[category] + 1) % ITEM_COUNT[category];
        render();
      } else if (b == Btn::RightHold) {
        saveOutfit();
        setMode(Mode::Closing);
      }
      break;
    case Mode::Closing:
      if (age >= CLOSE_MS) setMode(Mode::Pause);
      break;
    case Mode::Pause:
      if (age >= PAUSE_MS) setMode(Mode::Opening);
      break;
    case Mode::Opening:
      if (age >= OPEN_MS) {
        setMode(Mode::Reveal);
        render();
      }
      break;
    case Mode::Reveal:
      if (b == Btn::LeftTap || b == Btn::RightTap) {
        setMode(Mode::Dress);
        render();
      }
      break;
  }
  const bool animating = mode == Mode::Closing || mode == Mode::Pause || mode == Mode::Opening;
  if (animating && millis() - lastFrame >= FRAME_MS) {
    lastFrame = millis();
    render();
  }
}

void leave() {
  gfx::end();
  ready = false;
}
}  // namespace

extern const App DRESSUP_APP = {"dress up", enter, update, leave};
