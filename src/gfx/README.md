# Renderer

**See your asset in the game's own renderer (no window, writes a PNG):**
```
build/tools/view --mesh cart --out shots/cart.png
```
More of the same tool (`build/tools/view --help` lists everything):
```
build/tools/view --mesh shelf_snacks,shelf_cans,cart --out a.png        several side by side
build/tools/view --mesh chr_dog --turn 6 --size 800x800 --out a.png     six sides in one picture
build/tools/view --mesh vending_drink --light flash --out a.png         lit by a flashlight only (store | studio | flash | dark)
build/tools/view --mat concrete_polished,metal_dark --out a.png         ball and box of a material; "--mat all" = all of them
build/tools/view --map store --marker hero --out a.png                  a level from one of its camera markers, or --cam x,y,z,yaw,pitch
build/tools/view --map store --marker hero --light darkflash --out a.png   the same in a blackout with the flashlight ("dark": without it), as dark as in the game
build/tools/view --map store --marker hero --groups 12 --out a.png      only the lamps of some light groups; --black x,z,radius adds a black spot
build/tools/view --map store --marker lot --rt medium --out a.png       with ray tracing: off (what you get without the option) | medium | high
build/tools/view --map store --marker hero --move 3,0,0,0,0 --out a.png   the picture at the end of a movement (here 3 m/s to the right): shows what flickers or smears
build/tools/view --map store --marker center --anim idle_rifle --light darkflash --place "chr_base_tac@2.2,-.5,8;chr_dog@3.2,.4,25" --out a.png   things in front of the camera: meters away, to the right, degrees turned
build/tools/view --map carrier --marker west_walk --hour 4 --out a.png   another map, under the sky of wave 4 ("--light dark": its blackout)
build/tools/view --mesh cart --view normal --out a.png                  one ingredient: albedo normal rough metal ao uv lod lightmap flat ...
build/tools/view --mesh rack_full_a --lod 2 --out a.png                 force a detail level
build/tools/view --cpu --mesh cart --size 960x540 --frames 8 --out a.png   when the graphics card queue is long: draws on the processor
```
Missing textures show as plain colors, unknown materials as a magenta checkerboard, unknown meshes as a magenta box. Each is named once in the log.

**Turn your PNGs into game textures** (only what changed is cooked again; about half a second per image):
```
build/tools/bfcook art/out/tex data/tex              everything that is new
build/tools/bfcook art/out/tex data/tex cart_ ui/    only names containing one of these words;  --force  --fast  --check
build/tools/view --tex cart_a --out a.png            look at a cooked texture
```
The end of the name decides the treatment: `_a` color (alpha = cut-out or see-through mask), `_n` normal map (OpenGL style, green = up), `_orm` occlusion/roughness/metal, `_e` glow, `_m` four plain masks, `ui/*` interface pictures kept exactly as stored.
Cut-out materials (`"mode": "mask"` in data/materials): the small sizes hold the share of the area that is filled, and from a distance the renderer draws that share as an even veil. So a fence that is one fifth wire hides one fifth of what is behind it, near and far. Cut-outs cooked before 05:15 on the 26th turn into lace: cook them again. Roughness maps get rougher where the matching normal map is averaged away.

---
Everything below is for people who work on the renderer itself.

## Build, test, measure
```
cmake -S . -B build/<you> -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo && nice ninja -C build/<you> -j4 test_gfx_view test_gfx_features test_gfx_window bfcook
tools/gpu.sh light build/<you>/test_gfx_view --map store --marker all --out x.png --validation        every camera of the store
tools/gpu.sh light build/<you>/test_gfx_features --validation            100 checks: broken files, gun, glass, outlines, shadows, light groups, baked light, walls between probes, black spots, lamp in the hand, fences near and far, interface, settings, restart, a card that is too small ...
tools/gpu.sh light build/<you>/test_gfx_maps        28 checks of the change between maps: what each one loads, what the store looks like afterwards, light files, broken ones
BF_GPU=llvmpipe LP_NUM_THREADS=4 nice build/<you>/test_gfx_window --validation        23 checks of the window code with a window that exists only in memory (1 to 3 minutes, no graphics card)
tools/gpu.sh alone build/<you>/test_gfx_view --map store --marker hero,lot --light flash --size 1920x1080 --quality medium --bench 1.5        milliseconds per pass
python3 tools/brightness.py store|dark|lamp x_hero.png                   the user's rule for darkness: with power, blackout ("--light dark"), blackout with the flashlight ("--light darkflash")
```
- **After a change that others should see**: `bash src/gfx/publish_tools.sh build/<you>` puts your viewer, cooker and shaders into `build/tools`, where the artists use them. Let the feature test and the brightness rules pass first (`bash tests/scripts/tour.sh build/<you>/blackfriday --set preset=high` checks them in the real game, 43 pictures).
- `--validation` must end with `validation errors: 0`. It includes synchronization checks. `BF_GPU_ASSISTED=1` adds the slow checks of what shaders read.
- `--bench` prints two numbers per pass: the middle one, and "undisturbed" = the fastest tenth of the frames, which hardly changes when other programs use the card.
- The download is built with zig's clang, which is stricter than gcc (dates such as `__TIMESTAMP__` are errors, for example). Try your file before you finish:
  `ZIG_GLOBAL_CACHE_DIR=build/zig ZIG_LOCAL_CACHE_DIR=build/zig toolchain/zig/zig c++ -target x86_64-linux-gnu.2.38 -DBF_RELEASE -DBF_DEV_DATA_DIR='""' -DVK_NO_PROTOTYPES -Isrc -Ithird_party/vulkan -idirafter /usr/include -std=gnu++20 -O2 -Wall -Wextra -Wno-missing-field-initializers -c src/gfx/<file>.cpp -o /dev/null`
- One ingredient of the picture: `--view albedo|normal|rough|metal|ao|diffuse|specular|reflection|lights|lod|motion|uv|lightmap|flat` (`DBG_*` in `shaders/shared.h`, drawn by `shaders/debug.glsl`). `reflection` says little on its own, because reflections read last frame's picture, which then is a debug picture, too.
- Environment: `BF_GPU=<part of a name>` picks the card, `BF_SHADERS=<folder>` the compiled shaders, `BF_LABELS=1` names passes and objects for frame debuggers, `BF_VRAM_MB=1300` pretends that the card has no more memory than that.
- **Shaders belong to one build.** Program and shaders share the structures in `shaders/shared.h`. `gfx_init` refuses shaders of another build ("belongs to another build than this program"): build both again.

## Files
| file | content |
|---|---|
| `vk.h`, `vk_core.cpp`, `vk_mem.cpp`, `vk_frame.cpp`, `vk_sdl.cpp` | Vulkan: function table (dlopen), device choice, memory, images, bindless slots, barriers, pipelines and their disk cache, frames in flight, timers, uploads, swapchain. `vk_sdl.cpp` is the only file that uses SDL |
| `internal.h` | what all files below share: `Renderer R`, `FrameCtx`, `Part`, helpers |
| `gfx.cpp` | the functions of `gfx.h`, order of the frame, list of parts |
| `assets.cpp` | meshes, materials, textures into one pool; `map.cpp`: level, baked light, quick light solution |
| `scene.cpp` | `FrameInput` -> tables for the card (camera, moving things, lamps, shadow views, sorted see-through draws) |
| `passes.cpp`, `targets.cpp` | the passes; all images and tables that depend on the picture size |
| `post.cpp` | anti-aliasing and upscaling, glow, eye adaptation, tone |
| `post_lens.cpp` | what lies between the eye and the picture: dot and ring in the glass of a sight (`post_optic.*`, designs in `post_reticle.glsl`), drops of rain on the lens (`post_drop.*`), soft look of the gun right in front of the eye (`post_near.comp`) |
| `load_list.cpp` | what a map needs on the card (`data/shared.txt`) |
| `sky.cpp`, `sun.cpp` | the open sky of a map and its sun: `sky_open.glsl` (air, clouds, stars, sea, land far below), `sun.glsl` (its shadows), see "Maps other than the store" |
| `outline.cpp` | the example of a part (see "Add a part") |
| `heat.cpp` | the heat view of the holo sight: `heat.frag` draws everything with `DrawItem::heat` once more, half size and through walls; `post_optic.frag` shows it, and only in the glass. `PostSettings::heat` 0 = off, then it costs nothing |
| `fx.h`, `fx_sprites.cpp`, `fx_decals.cpp` | particles, beams and marks: `shaders/fx_shared.h` (structures), `fx_light.comp`, `fx_sprite.vert/.frag`, `decal_box.vert/.frag`, `decal.glsl` |
| `fx_rain.cpp` | rain: `rain_top.vert` (the level from above: where the sky is open), `rain_fall.comp` + `rain_drop.vert/.frag` (falling drops, splashes, water dripping from roofs), `rain_rings.glsl` (puddles), `rain_beads.glsl` (drops on guns and cars), `rain.glsl` (`under_sky()` for every shader) |
| `volumetric.cpp` | the air: `vol_air.comp` (haze that takes on the light around it), `vol_beams.comp` + `vol_soft.comp` (cones of flashlights and headlights, moonlight under the skylights), `haze.glsl` (how the other shaders use it) |
| `bake.cpp` | the light baker: `bake_*` in `shaders/`, see "Baked light" |
| `rt.cpp`, `rt_accel.cpp`, `rt.h` | ray tracing: structures, reflections (`rt_reflect.comp`), shadows of moving things (`contact*`, `rt_contact.comp`), see "Ray tracing" |
| `rt_bounce.cpp` | light that the lit patch of a torch throws back (`rt_bounce.comp`), who can see that patch (`rt_bounce_seen.comp`), and the light itself at half size (`rt_glow.comp`) |
| `shaders/shared.h` | structures and constants for C++ **and** GLSL; `common.glsl` helpers, `lighting.glsl` all light, `lamps.glsl` lamps of the map, `black.glsl` black spots, `lobe.glsl` rays of a rough mirror, `mask.glsl` cut-outs, `grate.glsl` floors of steel bars, `material.glsl`, `sky.glsl` |

## One frame
| pass (name in the timings) | does | writes |
|---|---|---|
| | `scene_build`, then `Part::frame`, then `Globals` goes to the card | frame memory |
| skinning | `skin.comp`: bodies of this frame behind the static vertices | `R.pos`, `R.nt`, `R.prev_pos` |
| **Stage::Geometry** | | |
| ray tracing structures | `rt.cpp`: the triangles of bodies follow their skinned vertices; table of everything that moves; the table of the level only after `hidden_instances` has changed | structures for the rays |
| probe light | `probe_relight.comp`, only when a light group changed | `R.probe[3]` |
| culling, prepass | `cull.comp`. View A: map things visible last frame. Then the depth pyramid. View B: everything else that is not hidden, and all moving things. The gun comes first | `R.depth`, `R.nr`, `R.motion`, `R.hzb` |
| **Stage::Depth** | | |
| marks | `decal_box.frag`: bullet holes, blood, soot in boxes on what the depth image shows | `G.tex_decal` (color), `R.nr` (normal, roughness) |
| shadows | up to 4 torches | `R.shadow` (4 layers) |
| light grid | `cluster.comp`: 16 x 9 x 24 blocks, one bit per light | `R.clusters` |
| ambient occlusion | `ao.comp`, `ao_filter.comp`, half size | `R.ao[1]`, `R.half_z` |
| contact shadows | `rt_contact.comp` with rays, `contact.comp` without, `contact_filter.comp`, half size: how much baked light people, dogs and carts take away. Only while something that moves is near | second channel of `G.tex_ao` |
| reflections, smooth reflections | `rt_reflect.comp` (one ray per pixel through the level) or, without ray tracing, `ssr.comp` (one ray per pixel into last frame's picture); `ssr_filter.comp` (neighbours, then an average with the last frames). Half size, full size with `RtMode::High` | `R.refl[0]` raw, `R.refl[1]` + `R.refl_info[1]` finished; `[2]` = last frame |
| **Stage::ScreenLight** | | |
| torch glow | `rt_bounce.comp`: where the beams of the torches end, and in which color the place shines back. `rt_bounce_seen.comp`: which light probes can see it. `rt_glow.comp`: how much of it arrives at every second pixel | `G.bounce`, `G.tex_bounce_seen`, `G.tex_glow` |
| haze | `vol_air.comp`: light and clearness of the air between the eye and every place, one volume for the view (120 x 68 x 56 cells at Medium), from the probes and all lamps of the game that shine around themselves. `vol_beams.comp`, half size: cones with shadows, moonlight; `vol_soft.comp` smooths them | `G.tex_haze` (volume), `G.tex_air` (half size) |
| particle light | `fx_light.comp`: one light value per lit particle, from the probes and every torch and flash that reaches it, with shadows | frame memory |
| lamp tiles | `lamp_tiles.comp`: the 8 lamps that matter most per 8 x 8 pixels | `R.tiles` |
| shading | `mesh_fwd.frag` once per pixel (depth test EQUAL), then `sky.frag` | `R.hdr` |
| **Stage::Lit** | | |
| see-through | `mesh_blend.frag`, far to near, the gun's glass last | `R.hdr` |
| **Stage::Picture** | outline, warm bodies (`heat.frag`, only while somebody looks through a charged holo sight) | `heat_image()` |
| rain | `rain_fall.comp` together with the shadow maps and the light grid: works out all drops of this picture | drawn at the start of the next pass |
| particles | `fx_sprite.frag`: particles, beams and marks on glass in one order from far to near, those of the gun last | `R.hdr`, `fx_fresh()` (where they are: the anti-aliasing trusts its memory less there) |
| anti-aliasing | from here on everything has the size of the window. `taa_small.comp` (coarse brightness and color), `taa_light.comp` (how has the light changed since the last frame?), `taa_look.comp` (where was this pixel, was it in view, thin lines seen lately), `taa.comp` (average of the shifted frames at window size) | `R.taa[]` (window size) |
| glow | `bloom_down.comp` (smaller and smaller copies), `post_glow.comp` (their sum on the way back up), `exposure.comp` | `R.bloom` (whole chain), `R.exposure` |
| tone + grade | `tonemap.frag`: also bends the picture where drops are, blurs the near end of the gun and shows the round picture of a scope | `R.final` |
| sights | `post_optic.frag`: the mark in every pane of `optic_glass` of `att_reddot*` and `att_holo`, in the holo sight also the heat view | `R.final` |
| **Stage::Final** | | |
| interface | `ui.frag` | `R.final` |

Images: depth D32 (reversed: 1 = near, 0 = sky; the gun lives in 0.9 .. 1) | `nr` A2B10G10R10: octahedral normal, roughness, a = moves by itself | `motion` RG16F: uv now minus uv before | colors B10G11R11 | `hzb` R32F, farthest depth, power of two | `final` RGBA8, already sRGB, output size | `ao` R8, or RG8 from `rt.cpp` while something that moves is near: g = sqrt(baked light it takes away / 4) (raw values divided by `AO_SCALE`; radius and strength: `AO_RADIUS`, `AO_POWER`, weaker with baked light: `AO_POWER_BAKED`) | `half_z` R16F, meters | `refl` B10G11R11, already multiplied by `refl_info.r` | `refl_info` RG8: r = how sure (0 = use probes and lamps), g = sqrt(distance / `REFL_RANGE`), in the finished ones (RGBA8) b = how much g differs between the rays of the neighbourhood; g = 0 marks dull things (roughness above .62) without a mirror image: whoever averages or enlarges these images has to leave them out, or the floor gets a pale rim around every piece of paper.
**Bandwidth is what the laptop lacks**: no 16-bit float colors where 11/11/10 does, half size where nobody sees it.

**Half-size images** look at one pixel of every 2 x 2 block, another one in every frame. In a compute pass: `ivec2 full = HALF_TO_FULL(c)`. When shading: `half_size_uv(px, z, slope)`, which keeps neighbours from other surfaces out.

## What a shader can reach
Start with `#include "common.glsl"`, then `PUSH(PushImage)` (or your own struct in `shared.h`, at most 128 bytes) gives you `p`. Include `lamps.glsl` or `lighting.glsl` after that.
- `G.<name>`: everything about the frame (`struct Globals`): matrices, camera, light groups, weather, slots of all images.
- Images are numbers: `TEXL(G.tex_depth, SMP_POINT, uv, 0.0)`, `FETCH(slot, px)`, `TEXA` (layers), `TEX3`, `FETCH3` (volumes), `imageStore(i2d[p.dst], px, v)`. In C++ `image.tex` is the number for reading, `image.img` for writing, `mip_tex[]` / `mip_img[]` single levels. Slot 0 is white.
- Tables are pointers: `G.inst.v[i]`, `G.mats.v[k]`. A new one: `BUF(NameBuf, Struct)` in `shared.h`, a `PTR(NameBuf)` field, `field = buffer.addr` in C++.
- Useful: `WORLD_FROM_DEPTH(uv, d)`, `LINEAR_Z(d)`, `depth_is_vm(d)` (the gun), `unpack_normal(nr)`, `ign(px, G.frame)` (noise that anti-aliasing averages well; two of them for one pixel are **not** independent and leave a woven pattern), `ray_noise(px)` (three independent numbers for the direction and start of a ray), `lum`, `sat`, `hash_f`.
- `store_light(wpos)` in `black.glsl`: whoever reads baked light or lamps of the map multiplies with it, except outside the building (`IF_EXTERIOR`). It makes the black spots of a blackout.
- `mask_hole(...)` in `mask.glsl` decides whether a pixel is in a hole of a cut-out (needs derivatives, so fragment shaders only; a ray can compare the alpha of the right mip with `ign`: the small sizes hold the filled share).
- `material.glsl` can be used for ray hits: fill `VtxIn`, `px` = how many metres of the surface one pixel covers (for a ray its width there). Rain rings fade out by it.

## Add a part
A part is a piece of the renderer in files of its own. `outline.cpp` is a complete one: pipeline, image, numbers for the shaders, commands.
1. `src/gfx/<yours>.cpp` with `const Part part_<yours>{"name", start, stop, size, assets, map, frame, pass};` (leave out what you do not need, `internal.h` says when each function runs) and your shaders in `shaders/`. Run cmake again after adding files.
2. `extern const Part part_<yours>;` in `internal.h`, and its name in `PARTS` in `gfx.cpp`. Within a stage, parts run in that order.
3. In `pass(f, stage)`:
```cpp
if (s != Stage::Lit) return;
VkCommandBuffer c = f.cmd; PassScope ps(c, "fog");                              // timer and label
Barriers(c).add(R.depth, use::depth_read).add(g_image, use::storage, true);     // true = old content is not needed
PushImage p{}; p.src = R.hdr.tex; p.dst = g_image.img; bind(c, g_pipe); push(c, p); dispatch_px(c, g_image.w, g_image.h_);
Barriers(c).add(g_image, use::sample);                                          // leave it readable for whoever comes next
```
- Barriers for images know the last use by themselves; buffers written by a shader need `.buffers(from stage, access, to stage, access)`.
- Per-frame data: `frame_alloc_t<T>(count, addr)`, 12 MB per frame in all. Load time only: `buf_create`, `img_create`, `upload_buffer`, `upload_image`, `gpu_once`.
- To take over from the screen-space version, as `rt.cpp` does, set `f.own_reflections` (and `f.g->flags |= FF_REFLECTIONS`) or `f.own_occlusion` in `frame()` and fill the images named there in `internal.h` at `Stage::ScreenLight`. For reflections: write the raw result to `R.refl[0]` / `R.refl_info[0]` and run `ssr_filter.comp` as `pass_screen_light` does, or write finished ones to `[1]`, color multiplied by certainty. `[2]` is last frame's and only valid while `R.refl_ok`.
- **No endless work.** Every loop in a shader needs a hard end that does not come from memory (`MAX_LODS`, `MAX_SUBS`, `MAX_LIGHTS`). One submission may take 10 s at most: split long jobs such as baking into many `gpu_once` calls. After 10 s without an answer the program ends with code 70 and says in which pass the card stopped (`gpu_lost`).
- Never wait for the card while playing, never create anything per frame.

## Light
- **Units**: lamps in W/sr, irradiance E = intensity x cos / distance², faded out smoothly at `radius`. A high-bay lamp 7 m up needs about 85, a flashlight about 1200. A white wall under E looks E / pi bright.
- **Groups**: baked light is gray, one value per group; all color comes from `FrameInput::group_light`. A lamp shines with `group_light[group] x intensity`. `Globals::group_light[g].w` = brightness now / brightness in the map and dims the glowing parts of the lamp itself. Things in group 0 (sky) glow all the time.
- **Lamps of the map** give highlights only (`LF_SPEC_ONLY`); their diffuse light is in the lightmap or the probes. Rough things (> 0.68) show no highlight per lamp. Highlights do not know walls, except far lamps in floors (`lamp_mirror_visible`) and small bright lamps (`LF_BRIGHT`): the reflections know how far their rays came, and `lamp_seen()` makes from the mean and the spread of these distances which share of the lamp is hidden. A lamp with an area shines from the point that is closest to the mirror direction (`shape_rect()`), measured in the space in which the highlight is round: on a floor it is drawn out towards the viewer, and measured plainly a lamp at an angle shows a cross. A clear coat uses its own mirror direction, whatever grain lies under it. A long lamp spreads its highlight over its length (`LightHit::spread`). Checked against a sum over the whole lamp for roughness .25 to .4: within 25 % for the 4.6 m strips, 15 % for the ceiling lamps. Smoother things show lamps too dim, at .12 about 60 %.
- **Lamp tiles**: every tile of 8 x 8 pixels keeps the 8 lamps that matter most. Each quarter of it looks at 2 x 2 pixels, others in every frame, and takes the smoothest for the strength and the dullest for the reach. A lamp list made from too few looks shows as square blocks around wet spots.
- **Lights of the game** (torches, muzzle flashes, explosions) count fully. The 4 most important spots cast shadows. Your own torch does not light your gun, and your own body does not block it. `LIGHT_WALL` is for lamps without shadow on an outer wall: nothing behind the wall gets light.
- **Lamps in a hand** (`LIGHT_SOFT_NEAR`) follow three rules of their own, all in `lighting.glsl`. The light falls much slower than that of a real lamp, to two thirds at 10 m and to a half at 14 m (`light_hit`). It levels off at what the eye bears at the current exposure (`bearable`): in a blackout the exposure is wide open, and without this rule paper and posters in the beam turn into white and pink patches. And satin surfaces that face you do not mirror the lamp, because it sits right beside your eye (`hand_veil`); sharp glints and metal stay. Whoever draws the visible beam in the haze should take its light from `light_hit()`, too, so that both fit together.
- **Light thrown back** (`rt_bounce.cpp`, `torch_bounce()` in `lighting.glsl`): for every torch with a shadow map 256 looks at the shadow map and at last frame's picture tell where the beam ends, how wide the lit patch is and what color it has. Two soft lights per torch stand for it, one for the near and one for the far part, because a beam often hits a shelf and passes over it. `GLOW` = how strong (2 = twice what comes back at the first time, because it goes on from wall to wall), `GLOW_ROOM` = the share that comes from all sides, so that a shelf beside the beam is dark but not a black hole. **Walls stop it**: every light probe looks at four lit places through the boxes of everything with `COL_BLOCKS_SIGHT` (`G.tex_bounce_seen`, one channel per torch; in every frame a quarter of the probes in the picture and a sixteenth of the others), and a surface listens to the probes on its own side only. The boxes are in the tree of `BoxWorld`, which is split so that both halves get small: cut in the middle, large slabs of the roof blow up every branch, and the slowest walks took two and a half times as long. Everything solid in the picture reads the light at half size (`G.tex_glow`), see-through things and your arms work it out themselves. Your own arms and gun get a minimum (`HAND_SEEN`) and three times as much from your own beam (`GLOW_HAND`), from the beams of others only what is real. Works in every `RtMode`.
- **Black spots** (`FrameInput::black_spots`): x, z, radius, how black (`black_tall`: between which heights, on maps with floors). They swallow lightmaps, probes and lamps of the map, never torches, muzzle flashes or fires.
- **Outlines**: `DRAW_OUTLINE` shines through walls, `DRAW_OUTLINE_SEEN` only where the thing itself is in view, `outline_strength` 0..1 fades it.
- **Probes**: per group 4 half floats, c.x = 1/4 of the integral of L over the sphere, c.yzw = 1/2 of the integral of L x direction; E(n) = c.x + dot(c.yzw, n). x runs fastest, then y, then z; position = `probe_lo + index * probe_step`. The shader uses a fit that keeps more contrast (`sh_irradiance`). **Walls**: `grid_walls()` in `map.cpp` notes for every cell of the grid where something that blocks the view runs through it, `wall_image()` turns that into `G.tex_probe_walls`, and `probe_at()` then listens only to the probes on its own side. Next to a door the change is gradual, because the card blends that image between cells. This works for baked probes too, whatever their spacing. Always sample through `probe_at()`.
- **Lightmap**: 5 layers RGBA8. Layers 0 to 3 hold groups 0-3, 4-7, 8-11, 12-15 as sqrt(E / 4); layer 4 = main direction x 0.5 + 0.5, a = how much of the light comes from there. An instance uses it when it is `INST_LIGHTMAPPED`, not `INST_PROBE_LIT`, its mesh has lightmap UVs and its rectangle is not empty. The first row of a layer is v = 0. E is what the flat surface receives; the direction only moves light between the bumps of the normal map. The feature test ("baked light") has a complete small `.bflight` with known numbers: the same irradiance looks the same from a lightmap, from probes and from a lamp.
- **Without a bake** `lights_fallback()` solves the probes on the processor at load (all lamps, 3 bounces against the collision boxes, 90,000 probes 1.6 m apart in 0.3 to 0.6 s), so nothing is ever black. Glass and wire fences let light through. Lamps longer than 1.6 m count as a row of small ones. Its constants are tuned until every camera passes the user's brightness rule, with power and in a blackout; a bake has to pass the same check.
- **The look** (change with care, `tools/brightness.py` decides): `exposure.comp`: in a level the eyes follow the store's own baked light at what one looks at (lit 1.8, blackout 3.2, front lot 1.7), so no torch, no muzzle flash and nobody in the beam makes the picture pump, and a dark department stays dark; the picture itself only counts when it is more than one and a half times as bright as the place should be. Settled after 1.5 s. Without a level: key .085, range .55 to 4.0; film curve in `tonemap.frag` (tuned against docs/ref/1-hud_look.jpg: how the brightness is spread, not only the mean); `SKY_RADIANCE` .11; glow .055, sharpen .13, haze .008 x `weather.fog`, haze height 5 m (`scene_build`).

## Baked light
`tools/bake.sh` starts `blackfriday --bake store`, which calls `gfx_bake_lighting()` in `bake.cpp`: about 5 s on an RTX 3060, on a card with ray tracing only. When to bake again and what must never be in it: `docs/changes/gfx_light.md`.
1. **Who gets a lightmap.** Instances with `INST_LIGHTMAPPED` whose mesh has lightmap UVs. Things in small pieces are left out (`crumbs()`: goods on shelves, wire racks): pieces smaller than a lightmap pixel would only show noise, the probes suit them better. One scale for all of them is searched until they just fill a 2048 atlas; `lm_density` in the map gives single things more or less. At the moment: 318 things, 8 cm per pixel, 88 % full.
2. **Pixels** (`bake_uv.*`): the level is drawn into the atlas, so every pixel learns its place and normal. 13 times, a little shifted, the exact one last: pixels that a piece only touches belong to it too, and there are no dark seams.
3. **Lamps** (`bake_direct.comp`): rays to many points of every lamp, so the edge of a shadow is as soft as the lamp is large.
4. **Bounces** (`bake_gather.comp`, `bake_probe.comp`): six rounds. Each one starts from the complete light of the round before, lightmaps and probes alike, because half of the store gets its light from the probes. Few rays at first, many in the last round. `bake_filter.comp` smooths the bounced light only, only on the same surface, and then gives pixels inside of walls the light of their neighbours. Pixels and probes that look at the back of something solid stand inside of it: they do not count.
5. **File**: the format is in `src/asset/formats.h`, read by `load_bake()` in `map.cpp`. Written beside the old one and then swapped, so a running game never reads half a file. `map_hash` is that of the level: with another level the light is refused and the quick solution takes over.
- Everything is one number per group, without color. `BakeWorld::weight` only decides which group rules the main direction.
- The jobs are cut into pieces of at most .2 s (`Runner`), because the desktop uses the same card.
- **To tune**: `SKY_RADIANCE` (sky, skylights, front windows), `W.ambient` (a little moonlight that finds its way everywhere, group 0, only in the last round: without it corners in a blackout are pure black), `over` (what a hanging lamp gives to the roof, .17), `lamp_gap()` (a lamp's own housing throws no shadow). After a change of groups 0 or 12 look at `MOON_AT_NIGHT` and `RED_AT_NIGHT` in `src/client/world_lights.cpp`, and let `tests/scripts/tour.sh` decide.
- **Steel doors** (`door` markers with `c` = 1) stand in the bake as plates 8 cm outside of their place: the lamps over the outside doors do not shine into the store, and the door itself still gets the light of its room.
- **Memory**: 2048 x 2048 x 5 layers RGBA8 = 80 MB, probes (86 x 10 x 104, 1.6 m apart) 46 MB on disk. The probes are mixed again whenever a lamp flickers (`probe light` in the timings). A 4096 atlas would need 320 MB, too much for the laptop.

## Ray tracing
`GfxSettings::rt`. Rays start in compute shaders (`rayQueryEXT`), there are no ray tracing pipelines. `Off`, and every card without ray tracing, gets the same effects from other sources.
| | Off | Medium | High |
|---|---|---|---|
| reflections | what is in the picture (`ssr.comp`) | a ray per pixel at half size | full size |
| shadows of people, dogs and carts in the light of the store | balls and boxes in place of the bodies (`contact.comp`) | rays (`rt_contact.comp`) | same |
| light thrown back by torches | yes | yes | yes |

- **Two structures** (`rt.cpp`): the level, built at load and again only when `hidden_instances` changes, and everything that moves within 45 m, built in every frame. At most 24 bodies, the nearest; their triangles are those of the second level of detail, and of the last one from 10 m on. They follow the skinned vertices (`bodies_build`): every frame up to 10 m, every second one up to 20 m, every third beyond. Each body gets completely new triangles about once a second (never two in one frame), because those that only follow fit worse and worse.
- **In a shader**: `#include "rt.glsl"` with `PUSH(PushRt)`, then `rt_trace(moving, from, direction, near, far, mask, hit)` or `rt_blocked(...)`. Cut-outs (leaves, wire) let rays through their holes, hidden parts of an outfit are not there. `DRAW_NO_REFLECT` and `DRAW_NO_SHADOW` become masks (`RT_REFLECT`, `RT_SHADOW`). The player's own body (`DRAW_ONLY_REFLECT_SHADOW`) takes part, the arms and the gun in front of the eye do not.
- **Reflections**: where the ray lands on something that the camera sees too, last frame's picture knows best how it looks. Everywhere else `light_there()` lights the place: image, baked light, black spots, torches, glow. `ssr_filter.comp` smooths both versions. It fetches the old picture from where the mirror image was, not the surface. Roughness above .62 has no mirror image. `shade()` mixes the four results around a pixel; where they reach differently far, it takes only those of a surface that faces the same way, otherwise the floor gets a bright rim along everything that stands on it.
- **Contact shadows** (`contact.glsl`): the store's light is baked and knows nothing of what moves. `casters()` notes for every square meter around the camera who can throw a shadow there; where nobody can, the pass ends at once. Elsewhere one lamp per pixel is picked by chance, with the weight it has there; a ray to one point of it says whether something that moves is in between, a second one whether the level hides that lamp anyway. `contact_filter.comp` makes a soft shadow from it. The result is *lost light* in the unit of the lightmap, and `shade()` takes it off the baked light, so it is never darker than the lamp that is hidden.
- What it needs: 95 MB (level 43, bodies 21 to 30, the rest images), .04 to .6 s when a level is loaded.
- **For your own rays or tables**: geometry is in `R.pos`, `R.index`, `R.meshes[i].lods[k]` (`first_sub`, `sub_count`), `R.subs`. Bodies: `f.skins`, vertices at `R.static_verts + job.dst`, ready at `Stage::Geometry`. All these buffers may be build inputs when `gpu.rt`; `rt.h` builds structures. Instances: `R.map.inst` (same order as the .bfmap) and `f.in->draws`.

## For atmosphere, image quality and effects
- **The picture sheet** `data/fx_atlas.json`: `{"texture": "fx_atlas_a", "normal": "fx_atlas_m", "size": 2048, "sprites": [{"name": "smoke", "rect": [x, y, w, h], "cols": 8, "rows": 8, "frames": 64}, ...]}`, first row on top. `_a`: color already multiplied by alpha. `_m`: R, G normal (OpenGL style, .5 = flat), B how much of the picture glows by itself, A how thin it is (light from behind comes through). `fx_sprite(name)` gives the number; a name that does not exist is named once in the log, returns `0xffff` and draws nothing. `"film": {"of": "fire", "glow": "fx_blaze_glow", "cover": "fx_blaze_cover", "cols": 6, "frames": 36}` (may be missing) names a large film of one sprite, two pictures with one channel each: glow and cover of its first `frames` pictures come from there, so that flames right before the eyes show tongues and not pixels.
- **Particles** (`FrameInput::sprites`, 8192 a frame, the farthest are left out): `size` = full width in meters. `SPRITE_LIT` things get their light once per particle (`fx_light.comp`) and look round through their normals; `SPRITE_ADDITIVE` adds light; `SPRITE_SOFT` has no hard edge where it touches something and fades between 0.5 and 0.15 m in front of the eye; `SPRITE_STRETCH`: `axis` is the direction of its u axis, `size` its width, `size * stretch` its length; `SPRITE_FLAT` lies in the plane across `axis` (rings, target marks); `SPRITE_VIEWMODEL` belongs to the gun. `heat` makes the glowing part of the picture shine in fire colors. `frame` may have a fraction, two pictures are blended. **No need to sort.**
- **Beams**: full width in meters, never thinner than 1.6 pixels (then paler instead), turned towards the eye. `SPRITE_LIT` on a beam makes it a rope or cable with light on it.
- **Marks** (`gfx_add_decal`, 1024, the oldest go first): the box is `size` (x, y across the surface, z = depth), z of `rot` points out of the surface. They change color, bumps and roughness (`rough` below 0 = leave it) of what stands still, never of people, carts or the gun. They fade in the last quarter of their `life`, 6 s at most. `bullet_glass` and `crack` stick to panes as well.
- See them without the game: `--decal "scorch@.5,.8,1.2;bullet_concrete@.6,.4" --sprite "smoke@.5,.5,4,1.5,8"` (place in the picture; `--help`).
- **The air** (`volumetric.cpp`): solid things and the sky take haze, cones and moonlight from `air_between()` in `haze.glsl`; see-through things and particles only get dimmed (`haze_over`), the light in front of them is already part of what is behind. `apply_haze()` is the simple version for places without a pixel of their own (reflections).
- A spot light with `LIGHT_VOLUMETRIC` shows its cone in the air, with the shadows that people and shelves throw into it if it has `LIGHT_SHADOW`; the 12 nearest are drawn. Narrow spot lights of the map (cars with their headlights on) do the same by themselves. Your own torch and one that shines into your eyes from close by are turned down, so that the picture stays clear. Nothing in the air remembers the last frame, so it never lags behind.
- A lamp that shines at you (`glare()` in `vol_beams.comp`): a narrow bright glare around the lamp and only a thin veil over the rest, so you can still see who holds it.
- `AIR_GLOW` in `haze.glsl` is how much of the light it takes the haze gives back. It is the one number that decides between clear and milky: at 1.0 the darkest tenth of the lit store was 18 of 255 and the picture looked veiled, at 0.46 it is 13, close to the picture that the user likes (11).
- Moonlight falls through every thing with `INST_SKYLIGHT_GLASS` for which the map has a spot light of group 0, and ends on shelves and floors where the baked patch of light lies. Its strength follows `group_light[0]`, so lightning flashes through the hall. Where the lamps around it are on, a shaft steps back to 40 % (the baked light in its middle decides: about 0.1 in a blackout, 0.25 and more in the lit store). How much dust hangs in these beams: `TORCH_GAIN`, `HEADLIGHT_GAIN`, `MOON_GAIN`.
- **Upscaling** (`post.cpp`, `taa*.comp`): the scene is drawn at `render_scale` (`R.w` x `R.h`), the anti-aliasing collects the shifted frames at window size. The jitter is `G.jitter` in pixels, 8 positions at full size, more below (8 / scale squared); `f.history` is false after a cut. A place keeps its history unless it was hidden, a thing that moves by itself stood there, particles covered it (`fx_fresh()`), or the light changed (`taa_small.comp`: only when both the average and the middle brightness of an 8 x 8 block move; a glint that some frames hit moves the average alone, fine stripes the middle alone). While nothing moves, up to 40 frames are averaged, in motion few. Where the gathered picture lags behind over a whole block (the soft shadow of a foot that has gone, lightning in the clouds), the new one counts more. When a lamp jumps on or off, the whole remembered picture is changed with it (`relight()` in `taa.glsl`: brightness as a factor, color as a shift, one value for every 8 x 8 pixels, the middle one of nine neighbours). Three things that did not work, so nobody has to try them again: a factor for every color (in green light there is no red, single red specks grow from frame to frame); comparing with the gathered picture instead of the last raw one (small errors add up to stripes); no memory of how restless a block is (a wire fence changes its brightness with every shift of the samples). **Everything that moves needs correct motion vectors** (`DrawItem::prev_xform`, `prev_bones`), or it smears.
- How good is it? Measured against 3840 x 2160 pictures brought down to size (PSNR, higher is better): standing still 40.2 at scale .85 (the old anti-aliasing at full size: 35.6), at the end of a 3 m/s side step 35.6, of a 6 m/s sprint 34.5, of a 120 degrees per second turn 32.4. `--film 8` in the viewer writes the last frames one by one, `--move "3,0,0,0,0;0,0,6,0,0"` takes one picture per movement.
- **Sights.** Dot and ring are light from far away along the axis of the sight (-Z of its mesh): they need nothing from the game, are drawn after the film curve at window size, and show only through the glass. A new sight: give its mesh name a number in `kind_of()` and draw its mark in `post_reticle.glsl`. **Scopes**: `PostParams::scope` 0..1 (the eye is behind it), `scope_power` 4 or 8 picks the mark, `scope_at` = where the rear lens is on the screen; when it wanders off, a dark crescent comes in from the side as in a real one. The aim mark always stays in the middle of the screen, because the bullets go there.
- `PostParams::droplets` = how hard it rains on the lens right now. Drops land, merge, run and leave beads. As soon as the number falls, no new ones come and the old ones are gone within three seconds. `dof_viewmodel` = how soft the parts of the gun closer than 6 to 20 cm get.
- `dof_focus` (m): while aiming at something farther than 2.5 to 6 m, the corner or shelf within arm's length gets soft, too. Nothing farther away than 1 m ever does, so an enemy is never hidden. `flash` burns the picture out (exposure up to eight times) before it turns white. `GfxSettings::motion_blur`: film shutter of 1/150 s, the gun stays sharp; off costs nothing.
- **Rain** needs only `Weather::rain` (0..1) and `Weather::wind`. When a level is loaded, it is drawn once from straight above (`G.tex_rain`, 1024 x 1024 heights): it rains wherever nothing is overhead, so also through a hole in the roof, on cars and on the canopy, and water runs off the edges of roofs between 2.3 and 7.4 m. When a skylight is in `FrameInput::hidden_instances`, the picture is drawn again and it rains in there too. The floor below gets wet (`Globals::leak`, `leak_at()` in `mesh_in.glsl`): a puddle that spreads for half a minute by the clock of the game, with rings, and dries for minutes when the rain stops. Places with a `leak` marker in the level are wet from the start. Nothing on the processor per drop; all of it costs about 0.05 ms.
- **Wet things.** Floors get darker, puddles mirror and show rings (`wet` of the material, `Weather::wetness`). Metal, plastic and glass of the first-person gun carry beads and running drops as strong as `DrawItem::wet`; in the lot, car paint (`clearcoat` above 0.3) and car glass do, as long as it rains on them.

## Maps other than the store
**The store pays nothing for them and does not change.** Everything new hangs on `MAP_KIND` in `common.glsl`, a number that is built into the shaders: bit 1 `OPEN_SKY`, bit 2 `THIN_LIGHT` (its light file is a BLT3). `pipes_kind()` in `vk_frame.cpp` builds the shaders that ask for it once more for every kind of level, when a level is loaded. The proof after every change: pictures of the store from a program without and with the change are equal, byte for byte (same card, same command line, the same views in the same order).
- **What a map loads.** `data/shared.txt`: `[shared]` for every map, `[<id>]` for one map alone; a map also gets everything its .bfmap places and what those things can turn into (`<mesh>_...`). The store takes all that is not another map's own. `gfx_load_map` throws out what the new map does not need. A model that the game asks for by name and that no list has shows as a magenta box: add it to the list.
- **The card of a map** (`data/map/<id>_card.json`) is read by `map.cpp` for `floors` (the haze and the mirror lamps stand on the floor below the camera), `weather` (rain only for "storm"), `hours` (an open sky) and `look.light_size` (2048, up to 4096).
- **Open sky** (`FrameInput::sky`, kind 1): colors, sun, stars, haze and clouds come from an hour of the card, the shape of the clouds and the waves from two pictures of our own (`art/sky/make.sh`). `sky_blend()` goes from one hour to the next, `sky_light()` fills the groups `LIGHT_SKY` and `LIGHT_SUN`. The sea is 600 m below (`SEA_LEVEL` in `scene.cpp`); it fades into the air, so it has no edge. `sky_eye()`: while the eye is used to the dark, the sky gets darker by the same amount, or an evening would turn white in a blackout.
- **Land far away**: things with `INST_EXTERIOR` that lie 100 m below the lowest floor or are larger than 400 m (`IF_FAR`). `far_land()` lights them with sky and sun, adds surf and shallow water at the coast and the haze of the distance. No shadow, no rays, no lightmap.
- **The sun** (`sun.cpp`): one direction for a whole match, because its bounced light is baked (lamp type 3, group `LIGHT_SUN`). Two shadow pictures: what stands still is drawn once, what moves in every frame. `sun_seen()` for surfaces, `sun_quick()` for air and mirrors. Beams in the haze are made in `vol_air.comp`. The haze of the level ends where the probes end (marker `light_box`).
- **Light file BLT3** (`formats.h`): two groups per layer in BC5, one BC7 with the main direction, and for every thing the layers it needs. Half the memory of a BLT2, and a thing in the shade of most lamps reads two or three textures instead of five. Every map with hours gets one from the same baker (`--bake <id>`).
- **Glowing parts** take the color of their light group (`G.group_tone`), and lose more of their brightness than the light around them: bells that sink to embers.
- **Black spots** have heights there (`FrameInput::black_tall`), so that a dark lower deck leaves the hall above alone.
- **Gratings** (`arch_grating`, `grate.glsl`): over a bright sea a picture with holes flickers with every step. Under an open sky its holes close as soon as a bar is finer than three pixels, and what fills them is the mean of steel and of what one would see through them.
- **How the eye sees it**: `exposure.comp` counts the sun as a quarter of its strength on what one looks at. Look at all hours, with power and without, before you change it.

## Settings
| | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| `shadows` | 1024, 2 torches, hard edge | 1024, 4 torches, soft | 2048, softer | 2048, softest |
| `textures` (largest size, anisotropy) | 512, 2x | 1024, 4x | 4096, 8x | 4096, 8x |
| `effects` | details switch 35 % earlier | - | - | finer occlusion and reflections |

`rt`: see "Ray tracing". Low has it off, Medium and High use `Medium`, Ultra uses `High`.

## Materials
`data/materials/*.json` are merged; the keys are documented in `src/asset/formats.h`. Extra keys: `tint_from` (`all`, `vertex`, `alpha`, `off`: where an instance's tint applies), `cutoff` (cut-out threshold), `detail_scale`.
UV 1.0 is 1 m on building surfaces and cardboard, 0.5 m on metal, plastic and fabric (list in `docs/changes/textures.md`).

## The gun in your hands
`DRAW_VIEWMODEL` things are placed in the world like everything else, but drawn with `Camera::viewmodel_fov_y`, a near plane of 1 cm and the front tenth of the depth range, so they never poke into walls. They cast no shadow and do not appear in reflections.

## When the card is short of memory
The budget comes from the driver (`VK_EXT_memory_budget`), other programs count. While loading, `assets.cpp` keeps 600 MB free for pictures, shadows and what comes later; if that does not work out, the largest allowed texture is halved, up to three times (`R.tex_less`, one warning each). What still does not fit goes to system memory, which is slow but works (`Alloc::spilled`, `gpu_memory_spilled()`, one warning). Images that depend on the picture size matter more than sharp textures: when they do not fit, `make_room` shrinks the textures and creates them again. Create yours in `Part::size`, and they are included. Tested with cards of 2000, 1700, 1300, 1000 and 120 MB.

**Images that rest.** Guns, equipment and machines bring the largest images, and there are more and more of them. Those whose names begin with a word in `RESTING` (`assets.cpp`) come in with 512 pixels at most (`mips_to_skip()`). `textures_rest()` looks through the moving things (and those of the level) before every picture: what is larger than `WAKE_PIXELS` or in your own hands gets its full images, read by a thread and put into the same slots between two pictures. `REST_ROOM` is what they may use together; when it is full, those that have not been large for the longest time, at least 8 s, become small again. Without a window everything comes at once, so pictures of tests and scripts are always sharp.

**Blocks** (`alloc_from()` in `vk_mem.cpp`). Pieces up to 8 MB share blocks of 32 MB (16 MB on small cards), everything larger has a block of exactly its size. With shared blocks of 64 MB for all, 177 MB lay empty at Ultra; now it is about 32 MB. `gfx_memory_list()` says how much in its first line: when that number grows, look here first.

## Limits
4096 moving things, 600,000 animated vertices, 256 lights in view, 4 shadows, 1024 decals, 8 detail levels, 256 materials per mesh, 12 MB of frame data. Beyond a limit the rest is left out and named once in the log.

## Measured (RTX 3060, 1920 x 1080, flashlight on, undisturbed, 07:01 on the 26th)
| ms on the card | hero | electronics | grocery | checkout | lot | memory |
|---|---|---|---|---|---|---|
| Low | 2.6 | 3.2 | 2.9 | 3.0 | 2.3 | 1.00 GB |
| Medium | 4.2 | 5.0 | 4.5 | 4.8 | 3.4 | 1.56 GB |
| High | 4.4 | 5.3 | 4.7 | 5.1 | 3.6 | 1.56 GB |

Medium by pass: shading 1.42 to 2.27, reflections 0.26 to 0.81, prepass 0.45 to 0.62, shadows 0.13 to 0.23, anti-aliasing 0.22 to 0.23, lamp tiles 0.17 to 0.22, tone 0.17 to 0.17, occlusion 0.11 to 0.14, see-through 0.03 to 0.13, glow 0.12 to 0.12, culling 0.11 to 0.11, light grid 0.04 to 0.08. The processor needs 0.5 to 0.8 ms per frame. The goal for Medium is 5.0 ms with everything, and this is already 3.4 to 5.0 without ray tracing and effects: they need the time that a render scale of about .85 frees once upscaling exists.
Memory: the textures of the materials in use are about 1.05 GB of it, the models 0.2 GB, everything else (pictures, shadows, tables) 0.3 GB. The goal is 2.0 GB, and baked light and ray tracing still need about 0.3 GB, so new textures should stay small.
