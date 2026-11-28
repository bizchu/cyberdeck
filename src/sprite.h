#pragma once
#include <stdint.h>

// One picture. px = RGB565 colors, a = opacity 0..255 per pixel (nullptr = fully opaque).
// x, y = where it sits on the 170x320 screen. w = 0 means "empty".
struct Sprite {
  int16_t x, y, w, h;
  const uint16_t *px;
  const uint8_t *a;
};
