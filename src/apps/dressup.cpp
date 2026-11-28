// Dress-up game. Portrait 170x320.
//   LEFT tap  = next category (hair, top, bottom, shoes, extra)
//   RIGHT tap = next item in that category
//   hold RIGHT = save the outfit -> curtain closes, opens on the reveal
// Art comes from art/make_art.py -> src/apps/dressup_art.h
#include <Preferences.h>
#include <esp_heap_caps.h>

#include "../app.h"
#include "dressup_art.h"

namespace {
constexpr int W = 170, H = 320;
constexpr int CATEGORIES = 5;
constexpr int ITEM_COUNT[CATEGORIES] = {4, 4, 4, 4, 5};  // extra: 0 = none, 1..4
constexpr uint32_t CLOSE_MS = 600, PAUSE_MS = 350, OPEN_MS = 800, FRAME_MS = 30;

enum class Mode : uint8_t { Dress, Closing, Pause, Opening, Reveal };

uint16_t *fb = nullptr;  // our own frame buffer: draw everything here, then push once
int category = 0;
uint8_t outfit[CATEGORIES] = {0, 0, 0, 0, 1};
Mode mode = Mode::Dress;
uint32_t modeStart = 0, lastFrame = 0;

// Mix source color over destination with opacity a (0..255) - gives soft edges.
inline uint16_t blend(uint16_t dst, uint16_t src, uint8_t a) {
  if (a == 255) return src;
  const uint16_t ia = 255 - a;
  const uint16_t r = (((src >> 11) & 31) * a + ((dst >> 11) & 31) * ia) / 255;
  const uint16_t g = (((src >> 5) & 63) * a + ((dst >> 5) & 63) * ia) / 255;
  const uint16_t b = ((src & 31) * a + (dst & 31) * ia) / 255;
  return (r << 11) | (g << 5) | b;
}

// Draw columns [srcX, srcX+w) of sprite s with its left edge at screen x = dstX.
void blitPart(const Sprite &s, int srcX, int w, int dstX, int dy = 0) {
  if (!s.px) return;
  for (int y = 0; y < s.h; ++y) {
    const int ty = s.y + dy + y;
    if (ty < 0 || ty >= H) continue;
    const uint16_t *src = s.px + y * s.w + srcX;
    const uint8_t *alpha = s.a ? s.a + y * s.w + srcX : nullptr;
    uint16_t *dst = fb + ty * W;
    for (int x = 0; x < w; ++x) {
      const int tx = dstX + x;
      if (tx < 0 || tx >= W) continue;
      const uint8_t a = alpha ? alpha[x] : 255;
      if (a) dst[tx] = blend(dst[tx], src[x], a);
    }
  }
}

void blit(const Sprite &s, int dx = 0, int dy = 0) { blitPart(s, 0, s.w, s.x + dx, dy); }

// Layer order: accessories and shoes always sit on top of clothes.
void drawGirl() {
  blit(*HAIR_BACKS[outfit[0]]);
  blit(BODY);
  blit(*BOTTOMS[outfit[2]]);
  blit(*TOPS[outfit[1]]);
  blit(*SHOESS[outfit[3]]);
  blit(*HAIR_FRONTS[outfit[0]]);
  if (outfit[4] > 0) blit(*EXTRAS[outfit[4] - 1]);
}

void drawCurtain(float closed) {  // 0 = open, 1 = fully closed
  const int w = constrain(static_cast<int>(85 * closed), 0, 85);
  if (w > 0) {
    blitPart(DRAPE, 85 - w - DRAPE.x, w, 0);    // left drape slides in from the left
    blitPart(DRAPE, 85 - DRAPE.x, w, W - w);    // right drape from the right
  }
  blit(VALANCE);
}

void render() {
  float t = 0;
  const uint32_t age = millis() - modeStart;
  if (mode == Mode::Closing) t = min(1.0f, age / float(CLOSE_MS));
  if (mode == Mode::Opening) t = min(1.0f, age / float(OPEN_MS));

  const bool reveal = mode == Mode::Opening || mode == Mode::Reveal;
  blit(reveal ? BG_REVEAL : BG_DRESS);
  drawGirl();
  if (mode == Mode::Dress) {
    blit(*UI_TOPS[category]);
    int sel = outfit[category];
    if (category == 4) sel -= 1;  // extra: "none" has no box
    if (sel >= 0) blit(SEL_FRAME, 6 + sel * 40, 39);
    blit(UI_FOOTER);
  }
  if (mode == Mode::Closing) drawCurtain(t);
  if (mode == Mode::Pause) drawCurtain(1);
  if (mode == Mode::Opening) drawCurtain(1 - t);
  if (mode == Mode::Reveal) {
    drawCurtain(0);
    blit(SAVED_PILL);
  }
  display->draw16bitRGBBitmap(0, 0, fb, W, H);
}

void setMode(Mode m) {
  mode = m;
  modeStart = millis();
}

void saveOutfit() {
  Preferences p;
  p.begin("dressup", false);
  p.putBytes("outfit", outfit, sizeof(outfit));
  p.end();
}

void loadOutfit() {
  Preferences p;
  p.begin("dressup", true);
  if (p.getBytesLength("outfit") == sizeof(outfit)) p.getBytes("outfit", outfit, sizeof(outfit));
  p.end();
  for (int c = 0; c < CATEGORIES; ++c)
    if (outfit[c] >= ITEM_COUNT[c]) outfit[c] = 0;
}

void enter() {
  fb = static_cast<uint16_t *>(heap_caps_malloc(W * H * 2, MALLOC_CAP_SPIRAM));
  if (!fb) fb = static_cast<uint16_t *>(heap_caps_malloc(W * H * 2, MALLOC_CAP_8BIT));
  display->setRotation(0);
  if (!fb) {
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
  if (!fb) return;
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
  heap_caps_free(fb);
  fb = nullptr;
}
}  // namespace

extern const App DRESSUP_APP = {"dress up", enter, update, leave};
