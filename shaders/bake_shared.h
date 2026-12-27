// Tables of the light baker, read by shaders/bake_* and written by src/gfx/bake.cpp. Same rules as shared.h: scalar layout, 8-byte pointers first.
#ifndef BF_BAKE_SHARED_H
#define BF_BAKE_SHARED_H
#define BAKE_TILE 256         // the atlas is worked on in squares of this many texels, so that no single job keeps the card busy for long
#define BAKE_DIR 4            // number of the image that holds the main direction; 0 to 3 hold the light groups
struct BakeInst { vec4 r0, r1, r2, lm; vec3 tint; float texel; uint first_sub, flags, group, mesh; };      // lm: uv1 -> atlas, scale 0 = lit by probes; texel: size of a lightmap pixel in meters
struct BakeLamp { vec3 pos; float radius; vec3 dir; float power; vec3 right; float half_w; vec3 up; float half_h; float cos_outer, cos_scale, size, over; uint type, group; };      // type as in MapLight: 0 ball, 1 spot, 2 rectangle
#ifndef __cplusplus
BUF(BakeInstBuf, BakeInst) BUF(BakeLampBuf, BakeLamp) RWBUF(BakeProbeBuf, vec4)
#endif
struct BakeWorld {
    PTR(UintBuf) tlas; PTR(BakeInstBuf) inst; PTR(BakeLampBuf) lamps; PTR(PosBuf) pos; PTR(NtBuf) nt; PTR(AttrBuf) attr; PTR(UintBuf) index; PTR(SubBuf) subs; PTR(MatBuf) mats;
    PTR(BakeProbeBuf) probes, probes_new;                   // 16 x vec4 per probe: irradiance E(n) = x + dot(yzw, n). probes: finished light of the last round
    PTR(RwUintBuf) probe_bad;                               // per probe: share of rays that saw the inside of something, 0 .. 1000
    uint lamp_count, atlas, tex_pos, tex_nrm;
    uint direct[5], ind[5], cur[5], cur_tex[5];             // storage images: light straight from lamps; bounced light; both together (cur_tex: the same for sampling)
    vec3 probe_lo; float sky;                               // sky: radiance of the clouds in group 0
    vec3 probe_step; float ambient;                         // ambient: a little of group 0 from everywhere, for the light that found its way over more corners than we follow. Only what is close by keeps it away
    uint probe_n[3]; uint probe_count;
    vec3 sun_to; uint open;                                 // open: an open sky with the sea below instead of clouds over a town, and a sun in group 14 (sun_to: towards it). Its direct light is drawn by sun.cpp, the bake only holds what comes back from the places it falls on
    float weight[GROUPS];                                   // brightness of each light group in normal play, for the main direction
};
#ifndef __cplusplus
layout(buffer_reference, scalar, buffer_reference_align = 8) readonly buffer BakeWorldBuf { BakeWorld w; };
#endif
struct PushBake { PTR(BakeWorldBuf) world; uint x, y, first, count, round, step_, mode, inst; vec2 shift; };      // first, count: which rays of the sequence; round: how many batches are already in the average
#endif
