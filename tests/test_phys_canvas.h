// A tiny anti-aliased drawing surface for the physics, animation and navigation tests, so their results can be looked at. Writes PPM (convert with: magick x.ppm x.png).
#pragma once
#include "core/math.h"
namespace bf {
struct Canvas {
    int w, h; std::vector<vec3> px; f32 scale = 10; vec2 at{0, 0};                        // world x,z -> pixel: (x - at.x) * scale, (z - at.y) * scale
    Canvas(int w_, int h_, vec3 bg = {}) : w(w_), h(h_), px((size_t)w_ * h_, bg) {}
    static vec3 rgb(u32 c) { return {(c >> 16 & 255) / 255.f, (c >> 8 & 255) / 255.f, (c & 255) / 255.f}; }
    vec2 to(f32 x, f32 z) const { return {(x - at.x) * scale, (z - at.y) * scale}; }
    void blend(int x, int y, vec3 c, f32 a) { if (a > 0 && x >= 0 && y >= 0 && x < w && y < h) { vec3& p = px[(size_t)y * w + x]; p = lerp(p, c, std::min(a, 1.f)); } }
    // Convex polygon in pixels, any winding. Coverage from the distance to the nearest edge.
    void poly(std::span<const vec2> v, vec3 c, f32 a = 1) {
        f32 area = 0; vec2 lo{1e9f, 1e9f}, hi{-1e9f, -1e9f}; const size_t n = v.size(); for (size_t i = 0; i < n; i++) { const vec2 p = v[i], q = v[(i + 1) % n]; area += p.x * q.y - q.x * p.y; lo = {std::min(lo.x, p.x), std::min(lo.y, p.y)}; hi = {std::max(hi.x, p.x), std::max(hi.y, p.y)}; }
        const f32 s = area < 0 ? -1.f : 1.f;
        for (int y = std::max(0, (int)lo.y - 1); y <= std::min(h - 1, (int)hi.y + 1); y++) for (int x = std::max(0, (int)lo.x - 1); x <= std::min(w - 1, (int)hi.x + 1); x++) {
            f32 d = 1e9f; for (size_t i = 0; i < n; i++) { const vec2 p = v[i], e = v[(i + 1) % n] - p; const f32 l = length(e); if (l < 1e-5f) continue; d = std::min(d, s * (e.x * (y + .5f - p.y) - e.y * (x + .5f - p.x)) / l); }
            blend(x, y, c, a * sat(d + .5f));
        }
    }
    void line(vec2 a, vec2 b, f32 width, vec3 c, f32 alpha = 1) {
        const f32 r = width * .5f; const vec2 d = b - a; const f32 l2 = std::max(dot(d, d), 1e-8f);
        for (int y = std::max(0, (int)(std::min(a.y, b.y) - r - 1)); y <= std::min(h - 1, (int)(std::max(a.y, b.y) + r + 1)); y++) for (int x = std::max(0, (int)(std::min(a.x, b.x) - r - 1)); x <= std::min(w - 1, (int)(std::max(a.x, b.x) + r + 1)); x++) {
            const vec2 p{x + .5f, y + .5f}; const f32 t = sat(dot(p - a, d) / l2); blend(x, y, c, alpha * sat(r + .5f - length(p - (a + d * t))));
        }
    }
    void disc(vec2 p, f32 r, vec3 c, f32 a = 1) { line(p, p, r * 2, c, a); }
    void ring(vec2 p, f32 r, f32 width, vec3 c, f32 a = 1) { for (int y = std::max(0, (int)(p.y - r - width - 1)); y <= std::min(h - 1, (int)(p.y + r + width + 1)); y++) for (int x = std::max(0, (int)(p.x - r - width - 1)); x <= std::min(w - 1, (int)(p.x + r + width + 1)); x++) blend(x, y, c, a * sat(width * .5f + .5f - std::fabs(length(vec2{x + .5f, y + .5f} - p) - r))); }
    void turned_box(f32 cx, f32 cz, f32 hx, f32 hz, f32 yaw, vec3 c, f32 a = 1, f32 grow = 0) {
        const f32 cs = std::cos(yaw), sn = std::sin(yaw); vec2 v[4]; int k = 0; for (auto [u, w2] : {std::pair{-1.f, -1.f}, {1.f, -1.f}, {1.f, 1.f}, {-1.f, 1.f}}) { const f32 x = u * (hx + grow), z = w2 * (hz + grow); v[k++] = to(cx + x * cs + z * sn, cz - x * sn + z * cs); }
        poly(v, c, a);
    }
    Canvas cut(vec2 lo, vec2 hi) const {                    // the part between two world positions
        const vec2 a = to(lo.x, lo.y), b = to(hi.x, hi.y); const int x0 = std::clamp((int)a.x, 0, w - 1), y0 = std::clamp((int)a.y, 0, h - 1), x1 = std::clamp((int)b.x, x0 + 1, w), y1 = std::clamp((int)b.y, y0 + 1, h);
        Canvas c(x1 - x0, y1 - y0); c.scale = scale; c.at = {at.x + x0 / scale, at.y + y0 / scale}; for (int y = 0; y < c.h; y++) std::copy_n(&px[(size_t)(y + y0) * w + x0], c.w, &c.px[(size_t)y * c.w]); return c;
    }
    bool save(const std::string& path) const {
        std::string o = strf("P6\n%d %d\n255\n", w, h); o.reserve(o.size() + px.size() * 3); for (const vec3& p : px) for (int i = 0; i < 3; i++) o += (char)(u8)(sat(p[i]) * 255.f + .5f);
        return file_write(path, o.data(), o.size());
    }
};

// A small ray tracer for figures made of capsules standing among boxes, with sun shadows: enough to judge poses, falls and weight.
struct Capsule { vec3 a, b; f32 r; vec3 color; bool ghost = false; };                      // ghost = only casts its shadow (stands in for a mesh)
struct SceneBox { vec3 center, half; f32 yaw; vec3 color; };
struct Stage {
    struct Tri { vec3 p[3], n[3]; vec3 color; };
    std::vector<Capsule> caps; std::vector<SceneBox> boxes; std::vector<Tri> tris; vec3 eye{0, 1.3f, 4}, at{0, .8f, 0}; f32 fov = 36 * DEG;
    static bool hit_capsule(vec3 o, vec3 d, const Capsule& c, f32& t, vec3& n) {
        const vec3 ab = c.b - c.a, m = o - c.a; const f32 l2 = std::max(length2(ab), 1e-8f), md = dot(m, ab) / l2, nd = dot(d, ab) / l2; const vec3 q = m - ab * md, e = d - ab * nd; f32 best = t; bool hit = false;
        const f32 A = length2(e), B = dot(q, e), C = length2(q) - c.r * c.r; if (A > 1e-9f) if (const f32 D = B * B - A * C; D > 0) { const f32 k = (-B - std::sqrt(D)) / A, s = md + nd * k; if (k > 1e-4f && k < best && s >= 0 && s <= 1) { best = k; n = normalize(o + d * k - (c.a + ab * s)); hit = true; } }
        for (vec3 p : {c.a, c.b}) { const vec3 v = o - p; const f32 b = dot(v, d), D = b * b - length2(v) + c.r * c.r; if (D > 0) { const f32 k = -b - std::sqrt(D); if (k > 1e-4f && k < best) { best = k; n = normalize(o + d * k - p); hit = true; } } }
        t = best; return hit;
    }
    static bool hit_box(vec3 o, vec3 d, const SceneBox& b, f32& t, vec3& n) {
        const f32 c = std::cos(b.yaw), s = std::sin(b.yaw); const vec3 p = o - b.center, l{p.x * c - p.z * s, p.y, p.x * s + p.z * c}, e{d.x * c - d.z * s, d.y, d.x * s + d.z * c}; f32 t0 = 1e-4f, t1 = t; int ax = -1;
        for (int i = 0; i < 3; i++) { if (std::fabs(e[i]) < 1e-9f) { if (std::fabs(l[i]) > b.half[i]) return false; continue; } f32 u = (-b.half[i] - l[i]) / e[i], v = (b.half[i] - l[i]) / e[i]; if (u > v) std::swap(u, v); if (u > t0) { t0 = u; ax = i; } t1 = std::min(t1, v); if (t0 > t1) return false; }
        if (ax < 0) return false;
        vec3 m; m[ax] = e[ax] > 0 ? -1.f : 1.f; n = {m.x * c + m.z * s, m.y, -m.x * s + m.z * c}; t = t0; return true;
    }
    void draw(Canvas& out, int x0, int y0, int w, int h) const {
        const vec3 f = normalize(at - eye), r = normalize(cross(f, {0, 1, 0})), u = cross(r, f), sun = normalize(vec3{.45f, .85f, .5f}); const f32 k = std::tan(fov * .5f);
        // Triangles first, at twice the resolution: depth along the view axis and lit color.
        const int W = w * 2, H = h * 2; std::vector<f32> zb(tris.empty() ? 0 : (size_t)W * H, 1e9f); std::vector<vec3> cb(zb.size());
        for (const Tri& t : tris) {
            vec2 q[3]; f32 z[3]; bool front = true; for (int i = 0; i < 3; i++) { const vec3 v = t.p[i] - eye; z[i] = dot(v, f); if (z[i] < .05f) front = false; q[i] = {(dot(v, r) / (z[i] * k * w / h) + 1) * .5f * W, (1 - dot(v, u) / (z[i] * k)) * .5f * H}; } if (!front) continue;
            const f32 area = (q[1].x - q[0].x) * (q[2].y - q[0].y) - (q[2].x - q[0].x) * (q[1].y - q[0].y); if (std::fabs(area) < 1e-9f) continue;
            const int xa = std::max(0, (int)std::min({q[0].x, q[1].x, q[2].x})), xb = std::min(W - 1, (int)std::max({q[0].x, q[1].x, q[2].x}) + 1), ya = std::max(0, (int)std::min({q[0].y, q[1].y, q[2].y})), yb = std::min(H - 1, (int)std::max({q[0].y, q[1].y, q[2].y}) + 1);
            for (int y = ya; y <= yb; y++) for (int x = xa; x <= xb; x++) {
                const f32 sx = x + .5f, sy = y + .5f, b1 = ((sx - q[0].x) * (q[2].y - q[0].y) - (q[2].x - q[0].x) * (sy - q[0].y)) / area, b2 = ((q[1].x - q[0].x) * (sy - q[0].y) - (sx - q[0].x) * (q[1].y - q[0].y)) / area, b0 = 1 - b1 - b2; if (b0 < 0 || b1 < 0 || b2 < 0) continue;
                const f32 zz = 1 / (b0 / z[0] + b1 / z[1] + b2 / z[2]); f32& old = zb[(size_t)y * W + x]; if (zz >= old) continue;
                old = zz; vec3 n = normalize(t.n[0] * b0 + t.n[1] * b1 + t.n[2] * b2); if (dot(n, f) > .2f) n = -n; const f32 rim = std::pow(1 - std::max(0.f, -dot(n, f)), 3.f); cb[(size_t)y * W + x] = t.color * (.26f + .13f * n.y + .85f * std::max(0.f, dot(n, sun))) + vec3{.10f, .13f, .18f} * rim;
            }
        }
        parallel_for(h, 4, [&](int ya, int yb) { for (int y = ya; y < yb; y++) for (int x = 0; x < w; x++) {
            vec3 sum; for (int aa = 0; aa < 4; aa++) {
                const f32 px = ((x + (aa & 1 ? .75f : .25f)) / w * 2 - 1) * k * w / h, py = (1 - (y + (aa & 2 ? .75f : .25f)) / h * 2) * k; const vec3 d = normalize(f + r * px + u * py); f32 t = 60; vec3 n, col{.055f, .06f, .075f}; bool hit = false;
                for (auto& c : caps) if (!c.ghost && hit_capsule(eye, d, c, t, n)) { hit = true; col = c.color; }
                for (auto& b : boxes) if (hit_box(eye, d, b, t, n)) { hit = true; const vec3 p = eye + d * t; const f32 grid = std::fabs(n.y) > .5f && (std::fabs(p.x - std::round(p.x)) < .008f || std::fabs(p.z - std::round(p.z)) < .008f) ? .82f : 1.f; col = b.color * grid; }
                if (hit) { const vec3 p = eye + d * t + n * 1e-3f; f32 lit = std::max(0.f, dot(n, sun)); f32 ts = 20; vec3 m; if (lit > 0) { for (auto& c : caps) if (hit_capsule(p, sun, c, ts, m)) { lit = 0; break; } if (lit > 0) for (auto& b : boxes) if (hit_box(p, sun, b, ts, m)) { lit = 0; break; } } f32 close = 1; for (auto& c : caps) { const vec3 ab = c.b - c.a; const f32 s = sat(dot(p - c.a, ab) / std::max(length2(ab), 1e-8f)), q = length(p - (c.a + ab * s)) - c.r; if (q > .002f) close = std::min(close, .45f + .55f * sat(q / .22f)); } col = col * (.22f + .10f * n.y + .8f * lit) * (n.y > .9f ? close : 1.f); }
                if (!zb.empty()) { const size_t i = (size_t)(y * 2 + (aa >> 1)) * W + x * 2 + (aa & 1); if (zb[i] < (hit ? t * dot(d, f) : 1e8f)) col = cb[i]; }
                sum += col; }
            sum = sum * .25f; out.px[(size_t)(y0 + y) * out.w + x0 + x] = {std::pow(sum.x, .4545f), std::pow(sum.y, .4545f), std::pow(sum.z, .4545f)};
        } });
    }
};
} // namespace bf
