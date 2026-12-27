// A house with several floors for the tests: two galleries over the ground floor, a closed and an open staircase, a catwalk between them, a third floor, and a gallery that only a ladder leads to.
#pragma once
#include "game/map.h"
using namespace bf;
constexpr f32 UP = 3.f, UP2 = 6.2f;
constexpr u8 SOLID = COL_BLOCKS_BULLETS | COL_BLOCKS_MOVE | COL_BLOCKS_SIGHT;

struct House {
    MapData m; NavGrid g;
    void box(f32 x0, f32 x1, f32 y0, f32 y1, f32 z0, f32 z1, u8 flags = SOLID) { Obb o; o.center = {(x0 + x1) * .5f, (y0 + y1) * .5f, (z0 + z1) * .5f}; o.half = {(x1 - x0) * .5f, (y1 - y0) * .5f, (z1 - z0) * .5f}; o.flags = flags; m.world.statics.push_back(o); }
    void deck(f32 x0, f32 x1, f32 y, f32 z0, f32 z1) { box(x0, x1, y - .12f, y, z0, z1, COL_BLOCKS_MOVE); }          // steel grating: carries people, lets bullets and looks through
    void rail(f32 x0, f32 x1, f32 y, f32 z0, f32 z1) { box(x0 - .03f, x1 + .03f, y, y + 1.05f, z0 - .03f, z1 + .03f, COL_BLOCKS_MOVE); }
    // 16 steps from (x, z) on the ground up along dir; closed = solid down to the floor
    void stairs(f32 x, f32 y, f32 z, int dx, int dz, f32 wide, bool closed, f32 rise = UP) {
        const int n = 16; const f32 up = rise / (f32)n, run = .3125f; for (int i = 0; i < n; i++) {
            const f32 a = (f32)i * run, b = a + run, top = y + (f32)(i + 1) * up, low = closed ? y : top - .05f; const f32 x0 = dx ? x + (f32)dx * a : x - wide * .5f, x1 = dx ? x + (f32)dx * b : x + wide * .5f, z0 = dz ? z + (f32)dz * a : z - wide * .5f, z1 = dz ? z + (f32)dz * b : z + wide * .5f;
            box(std::min(x0, x1), std::max(x0, x1), low, top, std::min(z0, z1), std::max(z0, z1));
        }
    }
    void ladder(f32 x, f32 y, f32 z, f32 yaw, f32 height) { Marker k; k.kind = "ladder"; k.pos = {x, y, z}; k.yaw = yaw; k.a = height; k.b = .5f; m.markers.push_back(k); const bool ew = std::fabs(std::sin(yaw)) > .5f; box(x - (ew ? .03f : .25f), x + (ew ? .03f : .25f), y, y + height, z - (ew ? .25f : .03f), z + (ew ? .25f : .03f), COL_BLOCKS_MOVE); }
    void mark(const char* kind, f32 x, f32 y, f32 z) { Marker k; k.kind = kind; k.pos = {x, y, z}; m.markers.push_back(k); }
    House() {
        m.name = "house"; box(-20, 20, -1, 0, -20, 20); box(-20.3f, -20, 0, 9, -20, 20); box(20, 20.3f, 0, 9, -20, 20); box(-20, 20, 0, 9, -20.3f, -20); box(-20, 20, 0, 9, 20, 20.3f); box(-20, 20, 9, 9.3f, -20, 20);
        deck(-20, -8, UP, -20, 20); rail(-8, -8, UP, -20, -15); rail(-8, -8, UP, -13.4f, 9); rail(-8, -8, UP, 10.6f, 20);            // west gallery, open at the catwalk and at the closed stairs
        stairs(-3, 0, 9.8f, -1, 0, 1.6f, true); rail(-8, -3.4f, .6f, 9, 9); rail(-8, -3.4f, .6f, 10.6f, 10.6f);
        deck(8, 20, UP, -20, -8); rail(8, 8, UP, -20, -15); rail(8, 8, UP, -13.4f, -8); rail(8, 12, UP, -8, -8); rail(13.6f, 20, UP, -8, -8);                                      // east gallery, open at the catwalk and at the open stairs
        stairs(12.8f, 0, -3, 0, -1, 1.6f, false); rail(12, 12, 1.2f, -8, -4.6f); rail(13.6f, 13.6f, 1.2f, -8, -4.6f);
        deck(-8, 8, UP, -15, -13.4f); rail(-8, 8, UP, -15, -15); rail(-8, 8, UP, -13.4f, -13.4f);                                                                                     // the catwalk
        deck(12, 18, UP, 8, 16); rail(12, 12, UP, 8, 11.5f); rail(12, 12, UP, 12.5f, 16); rail(18, 18, UP, 8, 16); rail(12, 18, UP, 8, 8); rail(12, 18, UP, 16, 16);                                                  // only a ladder leads here
        stairs(-10, UP, -18.8f, -1, 0, 1.6f, false, UP2 - UP); deck(-20, -15, UP2, -20, -10); rail(-15, -15, UP2, -18, -13.5f); rail(-15, -15, UP2, -12.5f, -10); rail(-20, -15, UP2, -10, -10);                         // a third floor over the west gallery
        box(-16, -13, UP, UP + 1.1f, 0, 1); box(-2, 0, 0, 1.1f, 0, 2); box(3, 3.4f, 0, 2.4f, -6, 6);                                                                                    // a counter upstairs, one downstairs, a shelf
        for (int i = 0; i < 4; i++) mark("player_spawn", (f32)i * 1.5f, 0, 14); for (const f32 z : {-10.f, 3.f, 16.f}) mark("enemy_spawn", 17, 0, z); mark("patrol", 15, UP, 12); mark("patrol", -14, UP, 5);
        ladder(11.93f, 0, 12, -PI * .5f, UP); ladder(-14.93f, UP, -13, PI * .5f, UP2 - UP);
        Marker z; z.kind = "zone"; z.name = "Toys"; z.a = 21; z.b = 21; m.markers.push_back(z); m.world.build(); m.bounds = m.world.bounds; g.build(m);
    }
};
