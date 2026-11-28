// Shared drawing helpers for portrait (170x320) apps.
// Draw everything into a frame buffer in memory, then push it to the screen in one go
// (no flicker, soft edges thanks to per-pixel opacity).
#pragma once
#include "sprite.h"

namespace gfx {
constexpr int W = 170, H = 320;

bool begin();  // allocate the frame buffer (call in your app's enter())
void end();    // free it (call in your app's leave())
void blit(const Sprite &s, int dx = 0, int dy = 0);                  // draw at its own spot (+offset)
void blitAt(const Sprite &s, int x, int y);                          // draw with top-left at x,y
void blitColumns(const Sprite &s, int srcX, int w, int dstX);        // draw a vertical slice
void push();   // send the frame buffer to the display
}  // namespace gfx
