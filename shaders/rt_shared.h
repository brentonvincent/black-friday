// Tables of the passes in src/gfx/rt.cpp: ray-traced reflections, and the shadows of moving things (with rays, or without them). Same rules as shared.h: scalar layout, 8-byte pointers first.
#ifndef BF_RT_SHARED_H
#define BF_RT_SHARED_H
#define RT_FAR 160.0          // longest ray (m): once across the store and the parking lot
#define RT_REFLECT 1u         // instance masks of moving things: seen in reflections, throws a shadow
#define RT_SHADOW 2u
#define CELLS 64              // around the camera lies a grid of squares, 1 m wide, which knows what moves near each of them. Only there the shadow pass has something to do
#define SHADOW_REACH 4.5      // a moving thing shades surfaces up to this far away (m); the shadow gets weaker towards the end
struct GpuCaster { vec3 center; float radius; uint first, count; float solid, box; };      // one moving thing as a handful of balls (or one box), for shadows without rays. solid: how much light it stops (a wire basket: less than half)
struct GpuBall { vec4 r0, r1, r2; };                        // world -> a ball of radius 1 around the origin (or a box from -1 to 1)
#ifndef __cplusplus
BUF(CasterBuf, GpuCaster) BUF(BallBuf, GpuBall)
#endif
struct RtWorld {
    PTR(UintBuf) still, moving;                             // the two structures that rays walk through: the level, and what moves in it (0 = nothing moves right now). Not pointers to numbers, only their address
    PTR(InstBuf) things;                                    // moving things, in the order of `moving`. Things of the level are G.inst
    PTR(UintBuf) index; PTR(UintBuf) cells; PTR(CasterBuf) casters; PTR(BallBuf) balls;      // cells: four numbers of casters per square, 255 = none
    vec2 cell_lo; uint pad0, pad1;                          // world x and z where the grid begins
};
#ifndef __cplusplus
layout(buffer_reference, scalar, buffer_reference_align = 8) readonly buffer RtWorldBuf { RtWorld w; };
#endif
// Who can see the lit patch in the beam of a torch (rt_bounce_seen.comp)? Everything that blocks the view, as a tree of boxes that may be turned around the y axis.
struct SightNode { vec3 lo; int first; vec3 hi; int count; };      // count 0: the two nodes from `first` on, otherwise so many boxes
struct SightBox { vec3 c; float cs; vec3 h; float sn; };
#ifndef __cplusplus
BUF(SightNodeBuf, SightNode) BUF(SightBoxBuf, SightBox)
#endif
struct PushSeen { PTR(SightNodeBuf) nodes; PTR(SightBoxBuf) boxes; uint dst, turn; float keep; uint pad; };      // turn: which quarter of the probes looks again in this frame; keep: how much of the old answer stays, 0 = everything is new
struct PushRt { PTR(RtWorldBuf) world; uint src, dst, dst2, src2; vec2 size, inv_size; float p0, p1, p2, p3; uint u0, u1, u2, u3; };      // like PushImage
#endif
