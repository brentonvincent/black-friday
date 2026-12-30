// Structures and constants used by both the shaders and the C++ renderer (src/gfx/shared.h wraps this file).
// Scalar layout everywhere: members are packed like a plain C struct. Keep 8-byte pointers first. PTR(T) is a GPU address in C++ and a typed pointer in GLSL.
#ifndef BF_SHADER_SHARED_H
#define BF_SHADER_SHARED_H

// ---- samplers (binding 1) ----
#define SMP_REPEAT 0          // trilinear + anisotropic, repeat: materials
#define SMP_CLAMP 1           // trilinear, clamp: screen images, lightmaps, volumes
#define SMP_POINT 2           // nearest, clamp
#define SMP_SHADOW 3          // depth comparison (reversed Z), outside = lit
#define SMP_MIN 4             // 2x2 minimum: depth pyramid
#define SMP_MAX 5
#define SMP_REPEAT_LINEAR 6   // trilinear, repeat, no anisotropy: noise
#define SMP_BORDER 7          // linear, zero outside
#define SMP_CLAMP_ANISO 8     // trilinear + anisotropic, clamp: atlases
#define SMP_COUNT 9

// ---- limits ----
#define MAX_SHADOWS 4
#define MAX_LIGHTS 256
#define LIGHT_WORDS 8         // MAX_LIGHTS / 32
#define CLUSTER_X 16
#define CLUSTER_Y 9
#define CLUSTER_Z 24
#define CLUSTER_NEAR 0.5      // first slice covers 0 .. this distance (m), the rest grow evenly up to CLUSTER_FAR
#define CLUSTER_FAR 110.0
#define FLOOR_TOP 1.2         // level surfaces up to this height mirror far lamps like the floor does (table tops too)
#define TILE 8                // lamp tiles: 8 x 8 pixels, each with a list of at most 8 lamps
#define GROUPS 16
#define MAX_LODS 8u           // hard ends for loops whose length is read from memory: no shader may run for ever, whatever it reads
#define MAX_SUBS 256u
#define NONE 0xffffffffu

// ---- draw buckets: one indirect draw call each ----
#define BUCKET_OPAQUE 0
#define BUCKET_OPAQUE_2S 1
#define BUCKET_MASK 2
#define BUCKET_MASK_2S 3
#define BUCKET_COUNT 4
#define VIEW_MAIN_A 0         // static things that were visible last frame
#define VIEW_MAIN_B 1         // everything else that passes the depth pyramid test, plus all moving things
#define VIEW_SHADOW 2         // + shadow index
#define VIEW_SUN_STILL 6      // what stands still as the sun sees it: only after a level was loaded or something of it was hidden
#define VIEW_SUN_MOVING 7
#define VIEW_COUNT 8

// ---- instance flags ----
#define IF_LIGHTMAP 1u
#define IF_VIEWMODEL 2u
#define IF_HANDS 2048u          /* your own arms on a ladder: in the depth of the world, lit like the gun (IF_VIEWMODEL) */
#define IF_NO_SHADOW 4u
#define IF_NO_REFLECT 8u
#define IF_BLEND 16u          // whole object is see-through (tint.a = opacity)
#define IF_ONLY_REFLECT_SHADOW 32u
#define IF_EXTERIOR 64u
#define IF_DYNAMIC 128u
#define IF_SKYLIGHT 256u
#define IF_OUTLINE 512u
#define IF_MIRRORED 1024u      // negative scale: triangles turn inside out
#define IF_HEAT_SHIFT 24       // moving things have no lightmap: here the top 8 bits say how warm it is for the heat view (heat.frag), 0 .. 127, + 128 = a friend
#define IF_LAYERS_SHIFT 24     // with IF_LIGHTMAP on a map whose light is a BLT3 file: the top 8 bits say in which layers this thing has light
#define IF_FAR 65536u          // land far below or far away under an open sky: no light of the level reaches it, it fades into the haze of the sky

// ---- material flags ----
#define MF_MASK 1u
#define MF_BLEND 2u
#define MF_GLASS 4u
#define MF_TWO_SIDED 8u
#define MF_TINT_VERTEX 16u    // instance tint only where vertex color B is painted
#define MF_TINT_ALPHA 32u     // instance tint only where the albedo image's alpha is 1
#define MF_TINT_OFF 64u
#define MF_OPTIC 256u         // the glass of a sight: a dot, a ring or a scope's picture shows in it (post_lens.cpp)
#define MF_GRATE 512u         // a floor of steel bars: under an open sky it closes to an even tone in the distance (grate.glsl)
#define MF_ERROR 128u         // unknown material: loud checkerboard
#define MF_SEE_THROUGH (MF_BLEND | MF_GLASS)

// ---- light flags ----
#define LF_SPOT 1u
#define LF_RECT 2u
#define LF_SPEC_ONLY 4u       // its diffuse light is already in the baked lightmap / probes
#define LF_VOLUMETRIC 8u
#define LF_COOKIE 16u         // flashlight beam pattern
#define LF_SOFT_NEAR 64u      // LIGHT_SOFT_NEAR
#define LF_WALL 128u          // LIGHT_WALL
#define LF_BRIGHT 32u         // small and very bright map lamp: its highlight is always computed exactly, reflections only tell whether something is in the way
#define MIRROR_COS 0.88         // far lamps show in a level floor up to this angle around the mirror direction, but only in a narrow upright streak:
#define MIRROR_SIDE 0.17        // at most this far to the side of it
#define MIRROR_RANGE 90.0
#define MAX_BLACK 8           // black spots at once
#define MAX_LEAKS 8           // skylights it can rain in through
#define SKY_RADIANCE 0.11      // brightness of the storm clouds around the moon at group_light[0] = 1. Sky picture, quick light solver and light baker must agree on it
#define REFL_RANGE 48.0       // longest reflection ray (m); tex_refl_info.g = sqrt(hit distance / REFL_RANGE)

// ---- frame flags ----
#define FF_LIGHTMAP 1u        // baked lighting is loaded
#define FF_REFLECTIONS 2u     // tex_refl and tex_refl_info hold this frame's reflections
#define AO_SCALE 1.6          // raw ambient occlusion is stored divided by this
#define AO_RADIUS 1.1         // meters
#define AO_POWER 2.0          // contact shading stronger than real, because the quick light knows no fine shadows
#define AO_POWER_BAKED 1.3    // a bake has them
#define FF_HISTORY 8u         // last frame's image can be reprojected

// ---- debug views (Globals.debug) ----
#define DBG_OFF 0u
#define DBG_ALBEDO 1u
#define DBG_NORMAL 2u
#define DBG_ROUGH 3u
#define DBG_METAL 4u
#define DBG_AO 5u
#define DBG_DIFFUSE 6u        // diffuse light only, as on a white surface
#define DBG_SPECULAR 7u
#define DBG_REFLECTION 8u
#define DBG_LIGHTS 9u         // lights per cluster
#define DBG_LOD 10u
#define DBG_VELOCITY 11u
#define DBG_UV 12u
#define DBG_LIGHTMAP 13u
#define DBG_FULLBRIGHT 14u

#ifdef __cplusplus
#define PTR(T) u64
#ifndef BF_RELEASE                                          // the compiler of the download refuses dates, and players have no sources to compare with
inline constexpr char SHARED_H_SAVED[] = __TIMESTAMP__;     // when this file was saved, as the C++ compiler saw it: vk_frame.cpp refuses shaders of another version
#endif
#else
#extension GL_EXT_scalar_block_layout : require
#extension GL_EXT_buffer_reference : require
#extension GL_EXT_buffer_reference2 : require
#extension GL_EXT_buffer_reference_uvec2 : require
#extension GL_EXT_shader_explicit_arithmetic_types_int64 : require
#extension GL_EXT_shader_explicit_arithmetic_types_int16 : require
#extension GL_EXT_shader_16bit_storage : require
#define PTR(T) T
#endif

// ---- geometry pool. Static meshes first, then room for skinned vertices written by skin.comp -------------------------------
struct GpuAttr { vec2 uv0; uint uv1; uint color; };         // uv1 = 2 x unorm16, color = 4 x unorm8 (AO, dirt, wet/paint, tangent sign)
struct GpuMesh { vec3 lo; uint first_lod; vec3 hi; uint lod_count; };
struct GpuLod { uint first_sub, sub_count; float max_dist; uint first_vertex; uint vertex_count; };
struct GpuSub { uint first_index, index_count; int vertex_offset; uint material; uint mask_bit; };   // mask_bit: which bit of submesh_mask controls it
struct GpuMaterial {
    uint albedo, normal, orm, emissive;                     // texture slots, 0 = none
    uint detail, macro, flags, surface;
    vec3 tint; float rough;
    vec3 glow; float metal;                                 // emissive color x scale
    float normal_scale, uv_scale, clearcoat, sheen;
    float wet, macro_scale, cutoff, detail_scale;           // macro_scale = 1 / macro_m
    vec3 avg_albedo; float avg_rough;                       // whole-image averages, for bounced light and ray hits
};
struct GpuInst {
    vec4 r0, r1, r2;                                        // object -> world, three rows
    vec4 tint;                                              // rgb color, a opacity
    vec4 lm;                                                // lightmap uv: scale xy, offset zw
    vec3 center; float radius;                              // world bounding sphere
    uint mesh, flags; int skin_delta; uint prev;            // skin_delta: added to vertex numbers to reach the skinned copy; prev: index into prev_xf or NONE
    uint sub_mask_lo, sub_mask_hi, lod, key;                // lod: fixed LOD, NONE = by distance
    float emissive, wet; uint group; float scale;           // group: light group that switches the glow, NONE = always on; scale = largest axis scale
};
struct GpuXf { vec4 r0, r1, r2; };
struct GpuDrawCmd { uint index_count, instance_count, first_index; int vertex_offset; uint first_instance; };   // = VkDrawIndexedIndirectCommand
struct GpuDraw { uint inst, material; };                    // looked up with gl_InstanceIndex
struct GpuView { mat4 vp; vec4 planes[6]; vec3 origin; float lod_scale; uint skip_flags, force_lod, pad0, pad1; uint first_draw[BUCKET_COUNT]; uint max_draws[BUCKET_COUNT]; };
struct GpuLight {
    vec3 pos; float radius;
    vec3 color; float source_radius;                        // color x intensity (W/sr)
    vec3 dir; float cos_outer;
    float cos_scale; uint flags; int shadow; uint group;    // cos_scale = 1 / (cos_inner - cos_outer)
    vec3 right; float half_w; float half_h; float mirror, pad1, pad2;   // rect lights; mirror 0..1: may show in far floors (map lamps, 0 = a wall is in the way)
};
// Lamps of the map in 32 bytes, because every pixel reads a few of them. color: 9 bits each + 5 bit exponent; dir and right: octahedral; right: for spots cos_outer and cos_scale as half floats; size: half width and height (rect) or source radius; misc: radius (half float), mirror (8 bit), LF_ flags (8 bit)
struct GpuLamp { vec3 pos; uint color, dir, right, size, misc; };
struct GpuCluster { uint mask[LIGHT_WORDS]; };
struct GpuExposure { float value, target, avg_lum, store; };      // avg_lum: the picture before the exposure; store: baked light where one looks
struct GpuBounce { vec3 pos; float spread; vec3 n; float ok; vec3 flux, torch; float fresh, even; vec3 look[4]; };      // light that the patch in the beam of a torch throws back: its middle, its size (square of the usual distance from the middle, m2), where it faces, and how much. even: 1 = all lit places face the same way; fresh: above 0 for four frames after another torch has taken this place; look: four lit places, for the question who can see the patch. Made by rt_bounce.comp
struct GpuPost { float exposure, damage, low_health, flash, blur, desaturate, droplets, dof_viewmodel, dof_focus, vignette, fade_black, grain, brightness, bloom, sharpen, scope; vec3 tint; float scope_power; vec2 scope_at; };      // scope: 0..1 the eye is behind a scope, scope_power: how often it magnifies, scope_at: where the middle of its rear lens is (half picture heights, y up)

#ifndef __cplusplus
#define BUF(N, T) layout(buffer_reference, scalar, buffer_reference_align = 4) readonly buffer N { T v[]; };
#define RWBUF(N, T) layout(buffer_reference, scalar, buffer_reference_align = 4) buffer N { T v[]; };
BUF(PosBuf, vec3) BUF(NtBuf, uvec2) BUF(AttrBuf, GpuAttr) BUF(MeshBuf, GpuMesh) BUF(LodBuf, GpuLod) BUF(SubBuf, GpuSub) BUF(MatBuf, GpuMaterial) BUF(InstBuf, GpuInst) BUF(XfBuf, GpuXf)
BUF(BounceBuf, GpuBounce) BUF(LampBuf, GpuLamp) BUF(DrawBuf, GpuDraw) BUF(ViewBuf, GpuView) BUF(LightBuf, GpuLight) BUF(ClusterBuf, GpuCluster) BUF(UintBuf, uint) BUF(MatrixBuf, mat4)
RWBUF(RwPosBuf, vec3) RWBUF(RwNtBuf, uvec2) RWBUF(RwDrawBuf, GpuDraw) RWBUF(RwCmdBuf, GpuDrawCmd) RWBUF(RwUintBuf, uint) RWBUF(RwClusterBuf, GpuCluster)
layout(buffer_reference, scalar, buffer_reference_align = 4) buffer ExposureBuf { GpuExposure e; };
layout(buffer_reference, scalar, buffer_reference_align = 2) readonly buffer HalfBuf { uint16_t v[]; };
#endif

// ---- everything a pass may want to know about the frame. Shaders read it as G.name (common.glsl): a constant block, bound once per frame by bind_frame() ----------------------------------------------------------------------
struct GpuSky {                                             // an open sky over the sea, struct Sky in gfx.h; the picture is made in sky_open.glsl. kind 0: the storm over the store, nothing else in here counts
    vec3 sun_at; uint kind; vec3 sun_to; float sea_y;       // sun_at: where the sun or the moon stands in the sky; sun_to: where the light of the sun in the level comes from, one direction for the whole match
    vec3 zenith; float haze; vec3 horizon; float clouds; vec3 sun; float stars; uint tex_clouds, tex_sea, tex_sun; float sun_texel;      // tex_sun: shadows, 0 = no sun and no moon. See sun.glsl
    mat4 sun_vp; vec3 sun_across; float sun_soft; vec3 sun_up; float pad; vec3 sun_away; float pad1;      // sun_across, sun_up, sun_away: how far one gets in the world with one step of 1 across, along and into the shadow picture
};
struct Globals {
    PTR(PosBuf) pos; PTR(NtBuf) nt; PTR(AttrBuf) attr; PTR(PosBuf) prev_pos;      // prev_pos: skinned vertices only, index = vertex - skin_base
    PTR(MeshBuf) meshes; PTR(LodBuf) lods; PTR(SubBuf) subs; PTR(MatBuf) mats;
    PTR(InstBuf) inst; PTR(XfBuf) prev_xf; PTR(DrawBuf) draws; PTR(ViewBuf) views;
    PTR(LightBuf) lights; PTR(ClusterBuf) clusters; PTR(ExposureBuf) exposure; PTR(LampBuf) lamps; PTR(UintBuf) tiles; PTR(UintBuf) hidden;   // lamps: lights moving_lights .. light_count - 1 again, packed; tiles: two words per lamp tile = 8 lamp numbers, 255 = end
      // hidden: one bit per map instance

    mat4 view, proj, vp, inv_vp;                            // world camera, jittered
    mat4 vp_nj, prev_vp_nj;                                 // without jitter: motion vectors
    mat4 vm_vp, vm_inv_vp, vm_vp_nj, vm_prev_vp_nj;         // first-person gun and arms: same eye, own field of view
    mat4 shadow_vp[MAX_SHADOWS + 1];                        // the last one: the sun
    vec3 cam; float time;
    vec3 prev_cam; float dt;
    vec3 cam_fwd; float znear;
    vec2 res, inv_res;                                      // internal render size
    vec2 out_res, jitter;                                   // jitter in pixels, -0.5 .. 0.5
    vec2 prev_jitter; float proj_x, proj_y;                 // proj_x = proj[0][0], proj_y = |proj[1][1]|
    uint frame, flags, debug, light_count;
    uint skin_base, inst_count, map_count;    // map_count: instances that belong to the map (for hidden bits)
    float mip_bias, shadow_texel, shadow_soft;

    vec4 group_light[GROUPS];                               // rgb multiplier per baked light group, w = how bright the glowing parts of that group's lamps are (1 = normal)
    vec4 group_r[4], group_g[4], group_b[4];                // the same numbers sorted by color: red = dot(texel of groups 0-3, group_r[0]) + ...
    vec3 probe_lo; uint tex_probe_walls; vec3 probe_scale; float ground_y;    // ground_y: height of the lowest floor (0 in the store). uvw = (p - lo) * scale + half a texel; tex_probe_walls: where a wall runs through a cell of the grid, see probe_uvw() in lighting.glsl
    vec3 probe_n;
    vec3 sky_color; float lightning;                        // average sky radiance, already lit by group 0
    vec3 moon_dir; float floor_y; vec3 moon_color; float haze_y;      // height of the floor below the camera: floor_y for the lamps that show in it (changes at once), haze_y for the haze above it (glides). 0 in the store
    vec3 fog_color; float fog_density; float fog_height, rain, wetness, wind_x; float wind_z; uint moving_lights, tiles_x, half_shift;       // moving_lights: lights 0 .. n-1 come from the game (torches, muzzle flashes), the rest are lamps of the map

    vec4 black_spot[MAX_BLACK]; uint black_count, black_pad;  // black spots of a blackout: x, z, 1 / radius^2, how black. See black.glsl

    uint tex_depth, tex_nr, tex_velocity, tex_ao;           // this frame's prepass: depth, normal+roughness, motion
    uint tex_refl, tex_refl_info, tex_half_z, tex_lightmap;
    uint tex_probe_r, tex_probe_g, tex_probe_b, tex_brdf;
    uint tex_shadow, tex_noise, tex_hzb, tex_outline;         // tex_outline: 0 = nothing is outlined in this frame
    // tex_refl: reflected light, already multiplied by tex_refl_info.r; tex_refl_info: r = how much of the reflection is known, g = how far away the reflected thing is; tex_half_z: metres in front of the camera at half size.
    // Half-size images look at one pixel of every 2 x 2 block, another one in every frame: full pixel = half pixel * 2 + (half_shift & 1, half_shift >> 1)
    uint tex_decal, tex_haze, tex_air, tex_rain;              // tex_decal: color of bullet holes and splashes, premultiplied, 0 = none in this picture; tex_haze: light and clearness of the air between the eye and a place (volume, 0 = off); tex_air: flashlight cones and moonlight in the air, half size; tex_rain: the level seen from straight above, how high the first thing under the sky is (0 = no such picture), see rain.glsl
    vec4 rain_map;                                          // place in tex_rain = (x, z of the world - xy) * zw
    PTR(BounceBuf) bounce; uint bounce_count, tex_bounce_seen, tex_glow, leak_count;   // light thrown back from the beams of torches, torch_bounce() in lighting.glsl; tex_bounce_seen: which share of each patch can be seen, on the grid of the probes; tex_glow: all of that light at half size, for everything solid in the picture
    vec4 leak[MAX_LEAKS], leak_wet[MAX_LEAKS / 4];          // floors under skylights it rains in through: middle and half size (x, z), and how far the water has spread, 0 to 1. See mesh_in.glsl
    GpuSky sky; uint tex_light_way, light_layers;           // baked light of a BLT3 file: tex_lightmap has two groups per layer, tex_light_way the direction; light_layers: bit k = layer k shines in this frame. light_a, light_b: color of its two groups
    vec4 light_a[8], light_b[8];
    vec4 group_tone[GROUPS], black_tall[MAX_BLACK];          // maps with a BLT3 file only. group_tone: which color the glowing parts of a group have left, on top of group_light.w (bells that sink to dull red); black_tall: between which heights a black spot is dark (lowest, highest)
    GpuPost post;                                           // PostParams of this frame, used by the last image passes
};

// ---- push constants (at most 128 bytes); the numbers of the frame are in Globals ------------------------------------------------------------
struct PushDraw { uint view, inst, material, pad; };                           // mesh passes. view = shadow index in shadow passes; inst = NONE: look the draw up in Globals.draws, else this instance and material
struct PushCull { PTR(RwCmdBuf) cmds; PTR(RwDrawBuf) draws; PTR(RwUintBuf) counts; PTR(RwUintBuf) visible; uint view, first, count, phase; vec2 hzb_size; float hzb_mips; uint pad; };
struct PushSkin { PTR(PosBuf) src_pos; PTR(NtBuf) src_nt; PTR(UintBuf) skin; PTR(MatrixBuf) bones; PTR(MatrixBuf) prev_bones; PTR(RwPosBuf) dst_pos; PTR(RwNtBuf) dst_nt; PTR(RwPosBuf) dst_prev; uint first, count, dst, dst_prev_first; };
struct PushImage { uint src, dst, src2, dst2; vec2 size, inv_size; float p0, p1, p2, p3; uint u0, u1, u2, u3; };   // image passes
struct PushProbe { PTR(HalfBuf) sh; uint dst_r, dst_g, dst_b, pad; uint nx, ny, nz, pad1; };
struct PushUi { PTR(UintBuf) verts; vec2 scale; uint tex, mode, blur_tex, decoded; vec2 tex_size; };      // decoded: the texture unit already turned sRGB into linear light, undo it
#endif
