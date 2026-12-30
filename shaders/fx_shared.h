// Tables of the effects and picture passes (sprites, beams, decals, rain, air, anti-aliasing, sights, drops on the lens). Used by shaders/fx_*, decal_*, rain_*, vol_*, taa*, post_*, tonemap.frag and, wrapped by src/gfx/fx.h, by src/gfx/fx_*.cpp. Same rules as shared.h: packed like a plain C struct, 8-byte pointers first.
#ifndef BF_FX_SHARED_H
#define BF_FX_SHARED_H

// ---- flags of a sprite: the low bits are SpriteFlags of gfx.h ----
#define FX_ADDITIVE 1u
#define FX_LIT 2u
#define FX_STRETCH 4u
#define FX_VIEWMODEL 8u
#define FX_SOFT 16u
#define FX_FLAT 32u
#define FX_LINE 64u           // stretched sprites and beams: `pos` is one end, `axis` leads to the other
#define FX_EVEN 128u          // a beam with a round picture: the same brightness from end to end
#define FX_GLOW 256u          // the glow of a lamp: a small bright middle and a wide faint halo, never brighter than the eye bears
#define GLOW_WIDE 2.6         // the halo reaches this much farther than Sprite::size
#define FX_CELL_SHIFT 16      // upper half: number of the picture in the atlas

struct GpuFxCell { vec2 at, size; float cols, frames; vec2 texels; };      // first frame of a picture in the atlas (uv), size of one frame (uv), size of one frame (texels)
struct GpuSprite { vec3 pos; uint flags; vec3 axis; float size; uint color_rg, color_ba; float rot, frame, heat, reach; };       // reach: how far the thing extends toward the eye (m), for the soft edge
struct GpuSpriteLight { uint around, main, dir; };          // light at a sprite: from everywhere, from the strongest side (both shared-exponent colors), that direction (octahedral)
struct GpuDecal { vec4 r0, r1, r2; vec3 x, y, z; vec2 at, size; vec4 tint; float rough; vec2 texels; float fade; };      // world -> box (-0.5 .. 0.5); axes of the box; picture in the atlas

// ---- the air (volumetric.cpp, vol_*.comp) ----
#define AIR_NEAR 0.5          // m; the volume of light and haze covers what lies in front of the camera, its slices get thicker with distance
#define AIR_FAR 110.0
struct GpuBeam { vec3 pos; float reach; vec3 dir; float cos_outer; vec3 color; float soften; int shadow; float own, cos_scale, pad; };      // a lamp whose light can be seen in the air. soften: added to the squared distance; shadow: number of its shadow map, -1 = none; own = 1: the player's own torch
struct GpuShaft { vec4 side[4]; vec3 lamp; float y; vec2 lo, size; vec2 panes; float layer, power; vec3 mid; float round; };      // moonlight through a skylight: four planes around it (inside is positive), where the moon stands, height of the opening, its corner and size, bars, layer of the image that knows where the light ends; sphere around everything
#ifndef __cplusplus
BUF(BeamBuf, GpuBeam) BUF(ShaftBuf, GpuShaft)
#endif
struct PushAir { PTR(BeamBuf) beams; PTR(ShaftBuf) shafts; uint src, dst, beam_count, shaft_count, steps, blocked, nx, ny, nz, pad; };

// ---- between the eye and the picture (post_lens.cpp, post_*.vert/.frag) ----
struct GpuDrop { vec2 at; float size, tail, seed, power; };      // a drop on the lens. at: heights of the picture from the upper left corner; tail 0..1: how fast it runs; power: how clearly it shows

// ---- rain (fx_rain.cpp, rain_*) ----
#define RAIN_LOW -4.0         // the picture from above covers heights from RAIN_LOW to RAIN_LOW + RAIN_SPAN
#define RAIN_SPAN 24.0
#define RAIN_STREAK 0u        // kinds of GpuRain
#define RAIN_SPLASH 1u
struct GpuRain { vec3 pos; float size; vec3 axis; float age; uint color; float cover; uint kind; float seed; };      // a falling drop: `pos` is its lower end, `axis` leads back to where it came from while the picture was taken; a splash: `pos` is on the ground, size = width, age 0..1. color: shared exponent, cover: how much of the background it hides
struct GpuDrip { vec3 at; float low, seed; };               // the edge of a roof where water runs off; low = height of the ground below
#ifndef __cplusplus
BUF(RainBuf, GpuRain) RWBUF(RwRainBuf, GpuRain) BUF(DripBuf, GpuDrip)
#endif

#ifndef __cplusplus
BUF(DropBuf, GpuDrop)
BUF(FxCellBuf, GpuFxCell) BUF(SpriteBuf, GpuSprite) BUF(DecalBuf, GpuDecal) BUF(SpriteLightBuf, GpuSpriteLight) RWBUF(RwSpriteLightBuf, GpuSpriteLight)
#endif
struct PushSprites { PTR(SpriteBuf) sprites; PTR(FxCellBuf) cells; PTR(SpriteLightBuf) light; uint tex, tex_m, first, count, film_glow, film_cover, film_cell; float film_cols, film_frames, pad; };      // film_*: the large film of the fireball (glow and cover, one number each) for the picture number film_cell of the atlas; film_glow = 0: there is none
struct PushSpriteLight { PTR(SpriteBuf) sprites; PTR(RwSpriteLightBuf) light; uint count, pad; };
struct PushRain { PTR(RwRainBuf) out_; PTR(RwUintBuf) args; PTR(DripBuf) drips; vec3 fallen; float rain; vec3 speed; float open; vec3 cam_speed; uint near, far, splash, drip_count; };      // fallen: how far the drops have come since the start; open: seconds of light in one picture; near, far, splash: how many of each
struct PushRainDraw { PTR(RainBuf) list; };
struct PushRainTop { PTR(InstBuf) inst; PTR(PosBuf) pos; vec4 map; };
struct PushDecals { PTR(DecalBuf) decals; uint tex, tex_m, tex_nr, pad; };
struct PushOptic { uint inst, kind; float light, heat, charge; uint tex_heat; };        // kind 1: dot, 2: ring
struct PushDrops { PTR(DropBuf) drops; float shape; };      // shape: height / width of the picture
struct PushTone { uint src, copies, glow, drops, near, debug; float copy_count, core; uint motion; float shutter; };      // tonemap.frag. copies: smaller and smaller copies of the picture (R.bloom); glow: their sum from the second one on; core: share of the first one; drops, near: 0 = nothing there; motion, shutter: motion blur, 0 = off
struct PushTaa { uint hdr, old, dst, seen, seen_old, seen_dst, motion, motion_old, motion_dst, small, small_old, small_dst, mean_old, mean_dst, ratio, ratio_dst, light, light_dst, fresh, first; };      // the steps of the anti-aliasing (taa_small, taa_light, taa_look, taa): slots for reading, *_dst for writing; first = 1: there is no history
#endif
