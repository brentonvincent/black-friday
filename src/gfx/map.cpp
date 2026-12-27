// The level: static instances for the GPU, baked light when a matching .bflight file exists, otherwise a quick light solution computed here at load time.
#include "gfx/internal.h"
namespace bf {

// ---- collision boxes as an occluder for light ------------------------------------------------------------------------------------
void BoxWorld::build() {
    nodes.clear(); if (boxes.empty()) return;
    auto bounds = [&](i32 a, i32 n) { aabb b; for (i32 i = a; i < a + n; i++) { const Box& x = boxes[(size_t)i]; vec3 e{std::fabs(x.cs) * x.h.x + std::fabs(x.sn) * x.h.z, x.h.y, std::fabs(x.sn) * x.h.x + std::fabs(x.cs) * x.h.z}; b.add(x.c - e); b.add(x.c + e); } return b; };
    struct Job { i32 node, a, n; }; std::vector<Job> st; std::vector<f32> right; nodes.push_back({}); st.push_back({0, 0, (i32)boxes.size()});
    while (!st.empty()) {
        Job j = st.back(); st.pop_back(); aabb b = bounds(j.a, j.n); nodes[(size_t)j.node].b = b; if (j.n <= 2) { nodes[(size_t)j.node].first = j.a; nodes[(size_t)j.node].count = j.n; continue; }
        int ax = 0; i32 mid = j.a + j.n / 2; f32 best = 1e30f; right.resize((size_t)j.n);      // split where surface x number of both halves is least. In the middle, one roof slab among the shelves would make every branch as large as the store
        auto sort_by = [&](int a) { std::sort(boxes.begin() + j.a, boxes.begin() + j.a + j.n, [a](const Box& x, const Box& y) { return x.c[a] < y.c[a]; }); };
        auto cost = [](const aabb& q, i32 n) { vec3 e = q.hi - q.lo; return (e.x * e.y + e.y * e.z + e.z * e.x) * (f32)n; };
        for (int a = 0; a < 3; a++) {
            sort_by(a); aabb l, r; for (i32 i = j.n - 1; i > 0; i--) { aabb q = bounds(j.a + i, 1); r.add(q.lo); r.add(q.hi); right[(size_t)i] = cost(r, j.n - i); }
            for (i32 i = 1; i < j.n; i++) { aabb q = bounds(j.a + i - 1, 1); l.add(q.lo); l.add(q.hi); f32 c = cost(l, i) + right[(size_t)i]; if (c < best) { best = c; ax = a; mid = j.a + i; } }
        }
        sort_by(ax);
        i32 k = (i32)nodes.size(); nodes[(size_t)j.node].first = k; nodes[(size_t)j.node].count = 0; nodes.push_back({}); nodes.push_back({}); st.push_back({k, j.a, mid - j.a}); st.push_back({k + 1, mid, j.a + j.n - mid});
    }
}
static bool ray_box(const BoxWorld::Box& b, vec3 o, vec3 d, f32 tmax, f32& t, vec3& n) {      // rays that start inside a box ignore it
    vec3 p = o - b.c, lo{b.cs * p.x - b.sn * p.z, p.y, b.sn * p.x + b.cs * p.z}, ld{b.cs * d.x - b.sn * d.z, d.y, b.sn * d.x + b.cs * d.z}; f32 t0 = -1e30f, t1 = 1e30f; int ax = 0;
    for (int a = 0; a < 3; a++) { if (std::fabs(ld[a]) < 1e-9f) { if (std::fabs(lo[a]) > b.h[a]) return false; continue; } f32 i = 1.f / ld[a], q0 = (-b.h[a] - lo[a]) * i, q1 = (b.h[a] - lo[a]) * i; if (q0 > q1) std::swap(q0, q1); if (q0 > t0) { t0 = q0; ax = a; } t1 = std::min(t1, q1); }
    if (t0 > t1 || t0 <= 1e-4f || t0 >= tmax) return false;
    vec3 ln{0, 0, 0}; ln[ax] = ld[ax] > 0 ? -1.f : 1.f; t = t0; n = {b.cs * ln.x + b.sn * ln.z, ln.y, -b.sn * ln.x + b.cs * ln.z}; return true;
}
template <bool ANY> static bool trace(const BoxWorld& w, vec3 o, vec3 d, f32 tmax, f32& t, vec3& n) {
    if (w.nodes.empty()) return false;
    vec3 inv{1.f / (std::fabs(d.x) > 1e-9f ? d.x : 1e-9f), 1.f / (std::fabs(d.y) > 1e-9f ? d.y : 1e-9f), 1.f / (std::fabs(d.z) > 1e-9f ? d.z : 1e-9f)}; i32 st[64]; int sp = 0; st[sp++] = 0; bool hit = false; f32 best = tmax;
    while (sp) { const BoxWorld::Node& k = w.nodes[(size_t)st[--sp]]; f32 tn; if (!ray_aabb(o, inv, k.b, best, tn)) continue; if (!k.count) { if (sp < 62) { st[sp++] = k.first; st[sp++] = k.first + 1; } continue; } for (i32 i = k.first; i < k.first + k.count; i++) { f32 q; vec3 m; if (ray_box(w.boxes[(size_t)i], o, d, best, q, m)) { best = q; n = m; hit = true; if (ANY) return true; } } }
    t = best; return hit;
}
bool BoxWorld::ray(vec3 o, vec3 d, f32 tmax, f32& t, vec3& n) const { return trace<false>(*this, o, d, tmax, t, n); }
bool BoxWorld::blocked(vec3 o, vec3 d, f32 tmax) const { f32 t; vec3 n; return trace<true>(*this, o, d, tmax, t, n); }
bool BoxWorld::inside(vec3 q) const { for (const Box& b : boxes) { vec3 p = q - b.c; if (std::fabs(p.y) < b.h.y && std::fabs(b.cs * p.x - b.sn * p.z) < b.h.x && std::fabs(b.sn * p.x + b.cs * p.z) < b.h.z) return true; } return false; }

// ---- which lamps can show in the floor? ---------------------------------------------------------------------------------------------------
static BoxWorld g_walls;                                    // only what is taller than any shelf
static void walls_build() { g_walls = {}; for (const MapCollider& c : R.map.file.colliders) if (c.flags & COL_BLOCKS_SIGHT && c.half[1] * 2 > 3.2f) g_walls.boxes.push_back({{c.center[0], c.center[1], c.center[2]}, {c.half[0], c.half[1], c.half[2]}, std::cos(c.yaw), std::sin(c.yaw)}); g_walls.build(); R.map.lamp_seen.assign(R.map.lights.size(), -1.f); }
f32 lamp_mirror_visible(size_t k, vec3 cam, f32 floor, f32 dt) {
    if (k >= R.map.lamp_seen.size()) return 0;
    vec3 l = R.map.lights[k].pos; const f32 up = l.y - floor; f32 h = std::max(cam.y - floor, .05f), t = h / std::max(h + up, .1f); vec3 p{cam.x + (l.x - cam.x) * t, floor + .02f, cam.z + (l.z - cam.z) * t}, d = l - p, e = cam - p; f32 dl = std::max(length(d), .1f), de = std::max(length(e), .1f);      // the floor spot that mirrors this lamp to the eye
    f32 want = up > .1f && !g_walls.blocked(p, d / dl, dl - .3f) && !g_walls.blocked(p, e / de, de) ? 1.f : 0.f; f32& v = R.map.lamp_seen[k]; v = v < 0 ? want : v + (want - v) * (1.f - std::exp(-dt * 7.f)); return v;
}

// ---- light solution for maps without a bake ------------------------------------------------------------------------------------------
// A coarse grid of probes gets the direct light of every lamp (with shadows from the collision boxes) and three bounces. Same data layout as a real bake,
// so everything after this point does not care where the light came from. One gray value per light group; color comes from FrameInput::group_light.
static f32 sq_(f32 v) { return v * v; }
// Only what blocks the view blocks light: glass and wire fences let it through.
static BoxWorld opaque_boxes() { BoxWorld w; for (const MapCollider& c : R.map.file.colliders) if (c.flags & COL_BLOCKS_SIGHT) w.boxes.push_back({{c.center[0], c.center[1], c.center[2]}, {c.half[0], c.half[1], c.half[2]}, std::cos(c.yaw), std::sin(c.yaw)}); w.build(); return w; }
// Where walls run through the cells of the probe grid, four bytes per cell: x, y, z, unused. A cell is split along an axis if at least two of its four edges in that direction are blocked. Read by own_side() below; wall_image() makes from it what probe_uvw() in lighting.glsl reads.
static std::vector<u8> grid_walls(const BoxWorld& w, vec3 lo, vec3 step, const u32 n[3]) {
    const size_t cnt = (size_t)n[0] * n[1] * n[2], stride[3] = {1, n[0], (size_t)n[0] * n[1]}; std::vector<u8> edge(cnt * 3, 0), cell(cnt * 4, 0); if (w.boxes.empty()) return cell;
    auto at = [&](size_t i, u32 c[3]) { c[0] = (u32)(i % n[0]); c[1] = (u32)(i / n[0] % n[1]); c[2] = (u32)(i / n[0] / n[1]); };
    parallel_for((int)cnt, 256, [&](int a, int b) { for (int i = a; i < b; i++) { u32 c[3]; at((size_t)i, c); const vec3 p = lo + vec3{(f32)c[0], (f32)c[1], (f32)c[2]} * step; for (int k = 0; k < 3; k++) {
        if (c[k] + 1 >= n[k]) continue;
        vec3 d, m; d[k] = step[k]; const vec3 q = p + d; d[k] = 1; f32 t0 = 0, t1 = 0; const bool h0 = w.ray(p, d, step[k], t0, m), h1 = w.ray(q, d * -1.f, step[k], t1, m);      // from both ends: a probe inside the wall does not see the wall
        if (h0 || h1) edge[(size_t)i * 3 + (size_t)k] = (u8)(1.f + 126.f * sat(((h0 ? t0 : 0.f) + (h1 ? step[k] - t1 : step[k])) * .5f / step[k])); } } });
    for (size_t i = 0; i < cnt; i++) { u32 c[3]; at(i, c); if (c[0] + 1 >= n[0] || c[1] + 1 >= n[1] || c[2] + 1 >= n[2]) continue; for (size_t k = 0; k < 3; k++) {
        const size_t u = stride[(k + 1) % 3], v = stride[(k + 2) % 3]; u32 hit = 0, sum = 0; for (size_t e : {i, i + u, i + v, i + u + v}) if (const u8 x = edge[e * 3 + k]) { hit++; sum += x; }
        if (hit >= 2) cell[i * 4 + k] = (u8)((hit >= 3 ? 128u : 0u) | std::clamp(sum / hit, 1u, 127u)); } }
    return cell;
}
static void own_side(const u8* wall, f32 f[3]) { for (int k = 0; k < 3; k++) if (wall[k]) { const f32 s = f[k] >= (f32)(wall[k] & 127) / 127.f ? 1.f : 0.f; f[k] = wall[k] & 128 ? s : (f[k] + s) * .5f; } }      // like probe_uvw() in lighting.glsl, without its soft change next to doors
// Two bytes per cell: how much of it is closed, where the wall stands (0 = lower probe, 255 = upper one). Walls across x, then y, then z, one volume behind the other in z. The card blends neighbouring cells, so an open cell next to a wall takes over that wall's place.
static std::vector<u8> wall_image(const std::vector<u8>& cell, const u32 n[3]) {
    const size_t cnt = (size_t)n[0] * n[1] * n[2]; const int st[3] = {1, (int)n[0], (int)(n[0] * n[1])}; std::vector<u8> out(cnt * 6, 0);
    for (size_t i = 0; i < cnt; i++) { const int c[3] = {(int)(i % n[0]), (int)(i / n[0] % n[1]), (int)(i / n[0] / n[1])}; for (int k = 0; k < 3; k++) {
        const u8 v = cell[i * 4 + (size_t)k]; u32 at = v & 127u, found = v != 0; const int a = (k + 1) % 3, b = (k + 2) % 3;
        if (!v) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) if (c[a] + x >= 0 && c[a] + x < (int)n[a] && c[b] + y >= 0 && c[b] + y < (int)n[b]) if (const u8 q = cell[(size_t)((int)i + x * st[a] + y * st[b]) * 4 + (size_t)k]) { at += q & 127u; found++; }
        u8* o = &out[((size_t)k * cnt + i) * 2]; o[0] = v & 128 ? 255 : v ? 128 : 0; o[1] = (u8)(found ? at * 255 / (found * 127) : 128); } }
    return out;
}
static void probe_images(u32 nx, u32 ny, u32 nz, const std::vector<u8>& walls) {
    for (Image& i : R.probe) { if (i) img_destroy(i); ImageDesc d{VK_FORMAT_R16G16B16A16_SFLOAT, nx, ny}; d.d = nz; d.usage = VK_IMAGE_USAGE_STORAGE_BIT; d.name = "light probes"; i = img_create(d); }
    if (R.probe_walls) img_destroy(R.probe_walls);
    const u32 n[3] = {nx, ny, nz}; const std::vector<u8> image = wall_image(walls, n); ImageDesc w{VK_FORMAT_R8G8_UNORM, nx, ny}; w.d = nz * 3; w.usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT; w.name = "walls between probes"; R.probe_walls = img_create(w);
    const std::vector<UploadRegion> all{{0, 0, nx, ny, nz * 3, image.data(), image.size()}}; upload_image(R.probe_walls, all); upload_flush();
    gpu_once([](VkCommandBuffer c) { for (Image& i : R.probe) Barriers(c).add(i, use::sample, true); }); R.relight_needed = true;
}
void lights_fallback() {
    MapState& m = R.map; f64 t0 = time_now(); constexpr u32 N = 4 * LIGHT_GROUPS; vec3 lo{-1, 0, -1}, hi{1, 2, 1};
    if (m.loaded && m.bounds.valid()) { lo = m.bounds.lo; hi = m.bounds.hi; }
    const f32 ground = m.look.floors.front(); lo.y = std::max(lo.y, ground) + .3f; hi.y = std::min(hi.y, m.look.floors.back() + 14.f) - .3f; vec3 step{1.6f, 1.5f, 1.6f}; u32 n[3]; size_t cnt;
    for (const MapMarker& k : m.file.markers) if (!std::strncmp(k.kind, "light_box", sizeof k.kind)) { const vec3 at{k.pos[0], k.pos[1], k.pos[2]}, half{std::max(k.a, 1.f), std::max(k.b, 1.f), std::max(k.c, 1.f)}; lo = at - half; hi = at + half; }      // the map says where there is air to light: with far land around it its bounds are of no use
    if (m.loaded && m.look.floors.size() > 1) {             // probes inside of a floor slab would take light from both of its sides: the height at which the fewest of them get stuck
        const BoxWorld w = opaque_boxes(); size_t least = ~size_t(0); f32 down = 0; for (f32 d = 0; d < step.y; d += .15f) { size_t stuck = 0; for (f32 y = lo.y - d; y <= hi.y; y += step.y) for (f32 z = lo.z; z <= hi.z; z += 3.1f) for (f32 x = lo.x; x <= hi.x; x += 3.1f) stuck += w.inside({x, y, z}); if (stuck < least) { least = stuck; down = d; } }
        lo.y -= down;
    }
    do { for (int a = 0; a < 3; a++) n[a] = (u32)std::max(2.f, std::ceil((hi[a] - lo[a]) / step[a]) + 1.f); cnt = (size_t)n[0] * n[1] * n[2]; if (cnt > 100000) step = step * 1.15f; } while (cnt > 100000);
    if (!m.loaded || (m.lights.empty() && !m.look.open_sky)) for (u32& v : n) v = 2;     // no lamps at all: an even, slightly top-lit surrounding
    cnt = (size_t)n[0] * n[1] * n[2]; if (cnt == 8) step = (hi - lo);
    std::vector<f32> direct(cnt * N, 0.f), cur, nxt; std::vector<u8> valid(cnt, 1), walls(cnt * 4, 0); auto pos = [&](size_t i) { return lo + vec3{(f32)(i % n[0]), (f32)(i / n[0] % n[1]), (f32)(i / n[0] / n[1])} * step; };
    if (cnt == 8) { for (size_t i = 0; i < cnt; i++) { direct[i * N] = 1.f; direct[i * N + LIGHT_GROUPS * 2] = .45f; } cur = direct; }
    else {
        const BoxWorld w = opaque_boxes(); walls = grid_walls(w, lo, step, n); constexpr f32 SKY = SKY_RADIANCE;
        std::vector<GpuLight> lamps; for (const GpuLight& l : m.lights) {                       // a light box of 18 m is not a point: large lamps become a row of small ones, or the sign they light gets a bright spot in the middle
            const bool rect = l.flags & LF_RECT; const int a = rect ? std::clamp((int)std::ceil(l.half_w * 2 / 1.6f), 1, 12) : 1, b = rect ? std::clamp((int)std::ceil(l.half_h * 2 / 1.6f), 1, 4) : 1; const vec3 up = cross(l.dir, l.right);
            for (int y = 0; y < b; y++) for (int x = 0; x < a; x++) { GpuLight q = l; q.color.x /= (f32)(a * b); if (a * b > 1) q.pos += l.right * (l.half_w * ((f32)(2 * x + 1) / (f32)a - 1.f)) + up * (l.half_h * ((f32)(2 * y + 1) / (f32)b - 1.f)); lamps.push_back(q); } }
        parallel_for((int)cnt, 64, [&](int a, int b) {
            for (int ii = a; ii < b; ii++) {
                size_t i = (size_t)ii; vec3 p = pos(i); f32* s = &direct[i * N]; if (w.inside(p)) { valid[i] = 0; continue; }
                s[0] = .030f; s[LIGHT_GROUPS * 2] = .012f;      // moonlight that finds its way into every corner: with all lamps out you must still see shelves, walls and people
                for (const GpuLight& l : lamps) {
                    vec3 d = l.pos - p; f32 d2 = length2(d); if (d2 > l.radius * l.radius) continue;
                    f32 dl = std::sqrt(d2); vec3 u = d / std::max(dl, 1e-3f); f32 k = sat(1.f - sq_(d2 / (l.radius * l.radius))), e = l.color.x * k * k / std::max(d2, .3f), c = -dot(u, l.dir); if (l.flags & LF_SPOT) { f32 q = sat((c - l.cos_outer) * l.cos_scale); e *= q * q; } if (l.flags & LF_RECT) e *= sat(c);
                    if (e < 1e-4f || w.blocked(p, u, dl - .35f)) continue;
                    u32 g = l.group; s[g] += e * .25f; s[LIGHT_GROUPS + g] += e * .5f * u.x; s[LIGHT_GROUPS * 2 + g] += e * .5f * u.y; s[LIGHT_GROUPS * 3 + g] += e * .5f * u.z;
                }
            }
        });
        // Hit::sun: how much sunlight falls on a place. Its first hit is drawn directly (sun.cpp), so the probes only get what comes back from there.
        constexpr int RAYS = 40; vec3 dirs[RAYS]; for (int i = 0; i < RAYS; i++) { f32 y = 1.f - 2.f * ((f32)i + .5f) / RAYS, r = std::sqrt(1.f - y * y), a = (f32)i * 2.39996323f; dirs[i] = {r * std::cos(a), y, r * std::sin(a)}; }
        const vec3 to_sun = m.sun_dir * -1.f; struct Hit { f32 t; vec3 n; f32 sun = 0; }; std::vector<Hit> hits(cnt * RAYS); parallel_for((int)cnt, 64, [&](int a, int b) {
            for (int i = a; i < b; i++) if (valid[(size_t)i]) for (int r = 0; r < RAYS; r++) { vec3 p = pos((size_t)i), d = dirs[r]; Hit& h = hits[(size_t)i * RAYS + (size_t)r]; h = {1e9f, {}}; f32 t; vec3 nn; f32 far = 80.f; if (d.y < 0 && !m.look.open_below) { f32 tf = (p.y - ground) / -d.y; if (tf < far) { h = {tf, {0, 1, 0}}; far = tf; } } if (w.ray(p, d, far, t, nn)) h = {t, nn}; if (const f32 c = dot(h.n, to_sun); m.has_sun && h.t < 1e8f && c > 0 && !w.blocked(p + d * h.t + h.n * .03f, to_sun, 300.f)) h.sun = c; }
        });
        cur = direct; constexpr f32 ALBEDO = .32f;
        for (int bounce = 0; bounce < 3; bounce++) {
            nxt = direct; parallel_for((int)cnt, 64, [&](int a, int b) {
                for (int ii = a; ii < b; ii++) {
                    size_t i = (size_t)ii; if (!valid[i]) continue;
                    f32* s = &nxt[i * N]; vec3 p = pos(i); constexpr f32 W = 4.f * PI / RAYS;
                    for (int r = 0; r < RAYS; r++) {
                        const Hit& h = hits[i * RAYS + (size_t)r]; vec3 d = dirs[r]; if (h.t > 1e8f) { f32 e = SKY * W * (d.y > 0 ? 1.f : m.look.open_below ? .5f : .2f); s[0] += e * .25f; s[LIGHT_GROUPS] += e * .5f * d.x; s[LIGHT_GROUPS * 2] += e * .5f * d.y; s[LIGHT_GROUPS * 3] += e * .5f * d.z; continue; }
                        vec3 q = (p + d * h.t + h.n * .8f - lo); u32 c[3]; f32 f[3]; for (int k = 0; k < 3; k++) { f32 v = clampf(q[k] / step[k], 0.f, (f32)n[k] - 1.001f); c[k] = (u32)v; f[k] = v - (f32)c[k]; } own_side(&walls[(c[0] + n[0] * (c[1] + (size_t)n[1] * c[2])) * 4], f);
                        f32 L[LIGHT_GROUPS] = {}, wt = 0; for (u32 k = 0; k < 8; k++) { size_t j = (c[0] + (k & 1)) + (size_t)n[0] * ((c[1] + (k >> 1 & 1)) + (size_t)n[1] * (c[2] + (k >> 2))); if (!valid[j]) continue; f32 ww = ((k & 1) ? f[0] : 1 - f[0]) * ((k & 2) ? f[1] : 1 - f[1]) * ((k & 4) ? f[2] : 1 - f[2]); const f32* o = &cur[j * N]; wt += ww; for (int g = 0; g < LIGHT_GROUPS; g++) L[g] += ww * std::max(o[g] + o[LIGHT_GROUPS + g] * h.n.x + o[LIGHT_GROUPS * 2 + g] * h.n.y + o[LIGHT_GROUPS * 3 + g] * h.n.z, 0.f); }
                        if (wt < 1e-3f) continue;
                        L[LIGHT_SUN] += h.sun * wt; f32 sc = ALBEDO / PI * W / wt; for (int g = 0; g < LIGHT_GROUPS; g++) { f32 e = L[g] * sc; s[g] += e * .25f; s[LIGHT_GROUPS + g] += e * .5f * d.x; s[LIGHT_GROUPS * 2 + g] += e * .5f * d.y; s[LIGHT_GROUPS * 3 + g] += e * .5f * d.z; }
                    }
                }
            });
            std::swap(cur, nxt);
        }
        for (int it = 0; it < 3; it++) {                    // probes inside shelves and walls borrow from their neighbours, otherwise dark spots bleed out of them
            std::vector<u8> v2 = valid; for (size_t i = 0; i < cnt; i++) if (!valid[i]) { i32 x = (i32)(i % n[0]), y = (i32)(i / n[0] % n[1]), z = (i32)(i / n[0] / n[1]); f32 k = 0; f32 acc[N] = {}; for (auto [dx, dy, dz] : {std::array<i32, 3>{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}}) { i32 a = x + dx, b = y + dy, c = z + dz; if (a < 0 || b < 0 || c < 0 || a >= (i32)n[0] || b >= (i32)n[1] || c >= (i32)n[2]) continue; size_t j = (size_t)a + n[0] * ((size_t)b + (size_t)n[1] * (size_t)c); if (!valid[j]) continue; k++; for (u32 q = 0; q < N; q++) acc[q] += cur[j * N + q]; } if (k > 0) { for (u32 q = 0; q < N; q++) cur[i * N + q] = acc[q] / k; v2[i] = 1; } }
            valid.swap(v2);
        }
    }
    std::vector<u16> half(cnt * N); for (size_t i = 0; i < cnt; i++) for (u32 g = 0; g < (u32)LIGHT_GROUPS; g++) for (u32 k = 0; k < 4; k++) half[(i * LIGHT_GROUPS + g) * 4 + k] = half_of(cur[i * N + k * LIGHT_GROUPS + g]);
    m.probes = buf_create(half.size() * 2, Mem::Gpu, "probe data"); upload_buffer(m.probes, 0, half.data(), half.size() * 2); upload_flush(); for (int a = 0; a < 3; a++) m.probe_n[a] = n[a];
    m.probe_lo = lo; m.probe_step = step; probe_images(n[0], n[1], n[2], walls); if (cnt > 8) LOGI("no baked lighting: solved %zu probes with %zu lamps in %.2f s", cnt, m.lights.size(), time_now() - t0);
}

// ---- loading ---------------------------------------------------------------------------------------------------------------------------
void lists_rebuild() {                                      // draw list sizes follow the number of static things
    for (Buffer* b : {&R.inst, &R.visible, &R.cmds, &R.draws}) buf_destroy(*b);
    u32 at = 0; for (u32 b = 0; b < BUCKET_COUNT; b++) { R.bucket_first[b] = at; R.bucket_cap[b] = R.map.bucket_cap[b] + DYNAMIC_DRAWS[b]; at += R.bucket_cap[b]; }
    R.view_cap = at; R.map_count = (u32)R.map.inst.size(); R.inst = buf_create((u64)(R.map_count + MAX_DYNAMIC) * sizeof(GpuInst), Mem::Gpu, "instances"); R.visible = buf_create(std::max(1u, R.map_count) * 4ull, Mem::Gpu, "visible last frame");
    R.cmds = buf_create((u64)at * VIEW_COUNT * sizeof(GpuDrawCmd), Mem::Gpu, "draw commands"); R.draws = buf_create((u64)at * VIEW_COUNT * sizeof(GpuDraw), Mem::Gpu, "draw data");
    for (Buffer* b : {&R.inst, &R.cmds, &R.draws}) buf_clear(*b);
    if (R.map_count) { upload_buffer(R.inst, 0, R.map.inst.data(), R.map.inst.size() * sizeof(GpuInst)); std::vector<u32> zero(R.map_count, 0); upload_buffer(R.visible, 0, zero.data(), zero.size() * 4); }
    upload_flush(); R.have_prev = false;
}
void map_unload() { if (R.map.loaded) parts_map(false); if (R.map.lightmap) img_destroy(R.map.lightmap); if (R.map.light_way) img_destroy(R.map.light_way); buf_destroy(R.map.probes); R.map = MapState{}; for (vec3& c : R.map.group_color) c = {1, 1, 1}; }
static bool load_bake(const char* name) {
    MapState& m = R.map; std::string path = strf("map/%s.bflight", name), err; std::vector<u8> d; if (!vfs_read(path, d)) return false;
    LightFile l; if (!lightfile_read(std::move(d), l, err)) { LOGE("%s: %s", path.c_str(), err.c_str()); return false; }
    if (l.head.map_hash != m.file.hash || l.rects.size() != m.inst.size() || !l.head.probe_n[0] || !l.head.probe_n[1] || !l.head.probe_n[2]) { LOGW("%s belongs to an older version of the map; run --bake %s. Using the quick light solution.", path.c_str(), name); return false; }
    const u32 layers = l.thin ? l.head.layers - 1 : 5; ImageDesc id{l.thin ? VK_FORMAT_BC5_UNORM_BLOCK : VK_FORMAT_R8G8B8A8_UNORM, l.head.atlas_size, l.head.atlas_size}; id.layers = layers; id.array_view = true; id.usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT; id.name = "lightmap"; m.lightmap = img_create(id);
    std::vector<UploadRegion> r; for (u32 i = 0; i < layers; i++) r.push_back({0, i, id.w, id.h, 1, l.atlas[i].data(), l.atlas[i].size()}); upload_image(m.lightmap, r); m.thin = l.thin; std::memcpy(m.group_of, l.group_of, 16);
    if (l.thin) { id.fmt = VK_FORMAT_BC7_UNORM_BLOCK; id.layers = 1; id.array_view = false; id.name = "direction of the light"; m.light_way = img_create(id); const std::vector<UploadRegion> way{{0, 0, id.w, id.h, 1, l.atlas[layers].data(), l.atlas[layers].size()}}; upload_image(m.light_way, way); }
    m.probes = buf_create(l.probes.size() * 2, Mem::Gpu, "probe data"); upload_buffer(m.probes, 0, l.probes.data(), l.probes.size() * 2); for (int a = 0; a < 3; a++) { m.probe_n[a] = l.head.probe_n[a]; m.probe_lo[a] = l.head.probe_lo[a]; m.probe_step[a] = l.head.probe_step[a]; }
    for (size_t i = 0; i < m.inst.size(); i++) { const LightmapRect& q = l.rects[i]; if (q.scale[0] <= 0 || q.scale[1] <= 0) { m.inst[i].flags &= ~IF_LIGHTMAP; continue; } m.inst[i].lm = {q.scale[0], q.scale[1], q.offset[0], q.offset[1]}; if (l.thin) m.inst[i].flags |= (u32)l.needs[i] << IF_LAYERS_SHIFT; }
    upload_flush(); m.baked = true; probe_images(m.probe_n[0], m.probe_n[1], m.probe_n[2], grid_walls(opaque_boxes(), m.probe_lo, m.probe_step, m.probe_n)); return true;
}
static MapLook look_read(const char* name) {               // heights and weather of the level, from the same card that game/map_card.cpp reads
    MapLook l; const std::string path = strf("map/%s_card.json", name); if (std::string_view(name) == "store" || !vfs_exists(path)) return l;
    Json j; if (!json_load(path, j)) return l;
    if (const Json& f = j["floors"]; f.size()) { l.floors.clear(); for (size_t i = 0; i < f.size() && i < 64; i++) l.floors.push_back(clampf(f[i].num(), -1000.f, 1000.f)); std::sort(l.floors.begin(), l.floors.end()); }
    l.rain = j["weather"].str("storm") == "storm"; l.open_below = j["lost_y"].type == Json::Number; l.open_sky = j["hours"].size() > 0; if (l.open_sky) l.sun_side = j["hours"][0]["sun_side"].num(); l.light_size = std::clamp(j["look"]["light_size"].integer(0), 0, 8192); return l;
}
bool map_load_render(const char* name, const std::function<void(f32)>& building) {
    map_unload(); MapState& m = R.map; bool ok = true; f64 t0 = time_now(); if (name && *name) { ok = mapfile_load(name, m.file); m.loaded = ok; if (ok) m.look = look_read(name); }
    if (m.loaded) {
        std::vector<u32> mesh; for (const std::string& n : m.file.meshes) mesh.push_back(gfx_mesh(n));
        for (const MapInstance& s : m.file.instances) {
            GpuInst g{}; const f32* x = s.xform; u32 id = mesh[s.mesh]; const MeshRec& mr = R.meshes[id]; g.r0 = {x[0], x[1], x[2], x[3]}; g.r1 = {x[4], x[5], x[6], x[7]}; g.r2 = {x[8], x[9], x[10], x[11]}; g.tint = {s.tint[0], s.tint[1], s.tint[2], 1.f}; g.emissive = s.tint[3];
            vec3 c0{x[0], x[4], x[8]}, c1{x[1], x[5], x[9]}, c2{x[2], x[6], x[10]}; g.scale = std::max({length(c0), length(c1), length(c2)}); if (dot(cross(c0, c1), c2) < 0) g.flags |= IF_MIRRORED;
            vec3 bc = mr.info.bounds.center(); g.center = {dot(g.r0, vec4{bc, 1}), dot(g.r1, vec4{bc, 1}), dot(g.r2, vec4{bc, 1})}; g.radius = length(mr.info.bounds.half()) * g.scale; g.mesh = id; g.prev = NONE; g.sub_mask_lo = g.sub_mask_hi = ~0u; g.lod = NONE; g.key = (u32)m.inst.size();
            if ((s.flags & INST_LIGHTMAPPED) && !(s.flags & INST_PROBE_LIT) && mr.lightmap_uv) g.flags |= IF_LIGHTMAP;
            if (s.flags & INST_EXTERIOR) g.flags |= IF_EXTERIOR;
            if (m.look.open_sky && (s.flags & INST_EXTERIOR) && (g.center.y < m.look.floors.front() - 100.f || g.radius > 400.f)) g.flags |= IF_FAR | IF_NO_SHADOW;
            if (s.flags & INST_SKYLIGHT_GLASS) g.flags |= IF_SKYLIGHT;
            g.group = s.light_group ? s.light_group : NONE;      // group 0 is the sky: things in it are ordinary, their glow must not follow the lightning
            u32 most[BUCKET_COUNT] = {}; for (const MeshLodRec& l : mr.lods) { u32 n[BUCKET_COUNT] = {}; for (u32 k = 0; k < l.sub_count; k++) { u32 f = R.mats[R.subs[l.first_sub + k].material].gpu.flags; if (f & MF_SEE_THROUGH) continue; n[((f & MF_MASK) ? BUCKET_MASK : BUCKET_OPAQUE) + (((f & MF_TWO_SIDED) || (g.flags & IF_MIRRORED)) ? 1 : 0)]++; } for (u32 b = 0; b < BUCKET_COUNT; b++) most[b] = std::max(most[b], n[b]); }
            for (u32 b = 0; b < BUCKET_COUNT; b++) m.bucket_cap[b] += most[b];
            if (mr.see_through) m.see_through.push_back((u32)m.inst.size());
            m.inst.push_back(g); if (id > 1) { m.bounds.add(g.center - vec3{1, 1, 1} * g.radius); m.bounds.add(g.center + vec3{1, 1, 1} * g.radius); }
        }
        const MapHeader& h = m.file.head; if (h.lo[0] < h.hi[0] && h.lo[1] < h.hi[1] && h.lo[2] < h.hi[2]) m.bounds = {{h.lo[0], h.lo[1], h.lo[2]}, {h.hi[0], h.hi[1], h.hi[2]}};
        if (m.look.open_sky) { const f32 a = m.look.sun_side * PI / 180.f, h = 6.f * PI / 180.f; m.sun_dir = {std::sin(a) * std::cos(h), -std::sin(h), std::cos(a) * std::cos(h)}; m.has_sun = true; }      // unless the map says something else: from the side of the first hour, 6 degrees high
        for (const MapLight& s : m.file.lights) if (s.type == 3) { m.sun_dir = normalize(vec3{s.dir[0], s.dir[1], s.dir[2]}); m.has_sun = length2(m.sun_dir) > .5f; }
        for (const MapLight& s : m.file.lights) {           // color.x carries the plain intensity here; the group color is multiplied in every frame
            if (s.type == 3) continue;
            GpuLight l{}; l.pos = {s.pos[0], s.pos[1], s.pos[2]}; l.dir = normalize(vec3{s.dir[0], s.dir[1], s.dir[2]}); if (length2(l.dir) < .5f) l.dir = {0, -1, 0};
            l.radius = std::max(s.radius, .5f); l.color = vec3{1, 1, 1} * std::max(s.intensity, 0.f); l.group = s.group; l.shadow = -1; l.flags = LF_SPEC_ONLY; l.cos_outer = -1; l.cos_scale = 0; l.source_radius = std::max(.02f, s.type == 2 ? .02f : s.size[0] * .5f); if (l.source_radius > 1.f) l.source_radius = .05f;
            if (s.type == 1) { l.flags |= LF_SPOT; l.cos_outer = s.cos_outer; l.cos_scale = 1.f / std::max(s.cos_inner - s.cos_outer, .01f); }
            if (s.type == 2) { l.flags |= LF_RECT; vec3 r = cross(l.dir, vec3{0, 1, 0}); l.right = length2(r) > 1e-4f ? normalize(r) : vec3{1, 0, 0}; l.half_w = s.size[0] * .5f; l.half_h = s.size[1] * .5f; }
            f32 area = s.type == 2 ? std::max(s.size[0] * s.size[1], 1e-4f) : PI * l.source_radius * l.source_radius; if (l.color.x / area > 25.f) l.flags |= LF_BRIGHT;      // screens and shop windows stay below this and are visible in the reflected picture itself
            if (!m.group_known[s.group]) { m.group_known[s.group] = true; m.group_color[s.group] = {s.color[0], s.color[1], s.color[2]}; }
            m.lights.push_back(l);
        }
        if (!load_bake(name)) for (GpuInst& g : m.inst) g.flags &= ~IF_LIGHTMAP;
    }
    if (m.look.open_sky) for (auto [slot, file] : {std::pair{&m.look.tex_clouds, "sky_clouds_m"}, std::pair{&m.look.tex_sea, "sky_sea_m"}}) if (const u32 i = texture_load(file)) *slot = R.textures[i].img.tex;
    pipes_kind((m.look.open_sky ? 1u : 0u) | (m.thin ? 2u : 0u), building);
    lists_rebuild(); walls_build(); textures_rest_map(); if (!m.baked) lights_fallback();
    if (m.loaded) { parts_map(true); upload_flush(); }
    if (m.loaded) LOGI("map %s: %zu things, %zu lamps, %s light, %.2f s", name, m.inst.size(), m.lights.size(), m.baked ? "baked" : "quick", time_now() - t0);
    return ok;
}
} // namespace bf
