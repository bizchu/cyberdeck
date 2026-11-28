#include "gfx.h"

#include <esp_heap_caps.h>

#include "app.h"

namespace gfx {
namespace {
uint16_t *fb = nullptr;

// Mix source color over destination with opacity a (0..255).
inline uint16_t blend(uint16_t dst, uint16_t src, uint8_t a) {
  if (a == 255) return src;
  const uint16_t ia = 255 - a;
  const uint16_t r = (((src >> 11) & 31) * a + ((dst >> 11) & 31) * ia) / 255;
  const uint16_t g = (((src >> 5) & 63) * a + ((dst >> 5) & 63) * ia) / 255;
  const uint16_t b = ((src & 31) * a + (dst & 31) * ia) / 255;
  return (r << 11) | (g << 5) | b;
}

void draw(const Sprite &s, int srcX, int w, int dstX, int dstY) {
  if (!fb || !s.px || s.w == 0) return;
  for (int y = 0; y < s.h; ++y) {
    const int ty = dstY + y;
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
}  // namespace

bool begin() {
  if (fb) return true;
  fb = static_cast<uint16_t *>(heap_caps_malloc(W * H * 2, MALLOC_CAP_SPIRAM));
  if (!fb) fb = static_cast<uint16_t *>(heap_caps_malloc(W * H * 2, MALLOC_CAP_8BIT));
  return fb != nullptr;
}

void end() {
  heap_caps_free(fb);
  fb = nullptr;
}

void blit(const Sprite &s, int dx, int dy) { draw(s, 0, s.w, s.x + dx, s.y + dy); }
void blitAt(const Sprite &s, int x, int y) { draw(s, 0, s.w, x, y); }
void blitColumns(const Sprite &s, int srcX, int w, int dstX) { draw(s, srcX, w, dstX, s.y); }

void push() {
  if (fb) display->draw16bitRGBBitmap(0, 0, fb, W, H);
}
}  // namespace gfx
