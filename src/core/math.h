// Black Friday - math. Right-handed, Y up, meters. Forward is -Z, right is +X.
// yaw = rotation about +Y (0 looks down -Z, positive turns left / counter-clockwise from above).
// pitch = positive looks up. Matrices are column-major (m[col][row]); vectors are columns: p' = M * p.
#pragma once
#include <cmath>
#include "core.h"
namespace bf {
constexpr f32 PI = 3.14159265358979f, TAU = 6.28318530717959f, DEG = PI / 180.f;
inline f32 clampf(f32 v, f32 a, f32 b) { return v < a ? a : (v > b ? b : v); }
inline f32 sat(f32 v) { return clampf(v, 0.f, 1.f); }
inline f32 lerpf(f32 a, f32 b, f32 t) { return a + (b - a) * t; }
inline f32 smooth01(f32 t) { t = sat(t); return t * t * (3.f - 2.f * t); }
inline f32 damp(f32 a, f32 b, f32 lambda, f32 dt) { return lerpf(a, b, 1.f - std::exp(-lambda * dt)); }   // frame-rate independent
inline f32 wrap_pi(f32 a) { a = std::fmod(a + PI, TAU); if (a < 0) a += TAU; return a - PI; }
inline f32 approach(f32 a, f32 b, f32 step) { return a < b ? std::min(a + step, b) : std::max(a - step, b); }

struct vec2 { f32 x = 0, y = 0; };
inline vec2 operator+(vec2 a, vec2 b) { return {a.x + b.x, a.y + b.y}; } inline vec2 operator-(vec2 a, vec2 b) { return {a.x - b.x, a.y - b.y}; }
inline vec2 operator*(vec2 a, f32 s) { return {a.x * s, a.y * s}; } inline f32 dot(vec2 a, vec2 b) { return a.x * b.x + a.y * b.y; }
inline f32 length(vec2 a) { return std::sqrt(dot(a, a)); }

struct vec3 { f32 x = 0, y = 0, z = 0; f32& operator[](int i) { return (&x)[i]; } const f32& operator[](int i) const { return (&x)[i]; } };
inline vec3 operator+(vec3 a, vec3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; } inline vec3 operator-(vec3 a, vec3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline vec3 operator*(vec3 a, f32 s) { return {a.x * s, a.y * s, a.z * s}; } inline vec3 operator*(f32 s, vec3 a) { return a * s; }
inline vec3 operator*(vec3 a, vec3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; } inline vec3 operator/(vec3 a, f32 s) { return a * (1.f / s); }
inline vec3 operator-(vec3 a) { return {-a.x, -a.y, -a.z}; }
inline vec3& operator+=(vec3& a, vec3 b) { a = a + b; return a; } inline vec3& operator-=(vec3& a, vec3 b) { a = a - b; return a; } inline vec3& operator*=(vec3& a, f32 s) { a = a * s; return a; }
inline f32 dot(vec3 a, vec3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline vec3 cross(vec3 a, vec3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline f32 length2(vec3 a) { return dot(a, a); } inline f32 length(vec3 a) { return std::sqrt(dot(a, a)); }
inline vec3 normalize(vec3 a) { f32 l = length(a); return l > 1e-8f ? a * (1.f / l) : vec3{0, 0, 0}; }
inline vec3 lerp(vec3 a, vec3 b, f32 t) { return a + (b - a) * t; }
inline vec3 damp(vec3 a, vec3 b, f32 lambda, f32 dt) { return lerp(a, b, 1.f - std::exp(-lambda * dt)); }
inline vec3 vmin(vec3 a, vec3 b) { return {std::min(a.x, b.x), std::min(a.y, b.y), std::min(a.z, b.z)}; }
inline vec3 vmax(vec3 a, vec3 b) { return {std::max(a.x, b.x), std::max(a.y, b.y), std::max(a.z, b.z)}; }
inline f32 dist(vec3 a, vec3 b) { return length(a - b); } inline f32 dist_xz(vec3 a, vec3 b) { f32 x = a.x - b.x, z = a.z - b.z; return std::sqrt(x * x + z * z); }
inline vec3 reflect(vec3 d, vec3 n) { return d - n * (2.f * dot(d, n)); }

struct vec4 { f32 x = 0, y = 0, z = 0, w = 0; vec4() = default; constexpr vec4(f32 a, f32 b, f32 c, f32 d) : x(a), y(b), z(c), w(d) {} vec4(vec3 v, f32 s) : x(v.x), y(v.y), z(v.z), w(s) {} vec3 xyz() const { return {x, y, z}; } };
inline vec4 operator+(vec4 a, vec4 b) { return {a.x + b.x, a.y + b.y, a.z + b.z, a.w + b.w}; } inline vec4 operator*(vec4 a, f32 s) { return {a.x * s, a.y * s, a.z * s, a.w * s}; }
inline f32 dot(vec4 a, vec4 b) { return a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w; }

inline vec3 dir_from_yaw_pitch(f32 yaw, f32 pitch) { f32 c = std::cos(pitch); return {-std::sin(yaw) * c, std::sin(pitch), -std::cos(yaw) * c}; }
inline f32 yaw_from_dir(vec3 d) { return std::atan2(-d.x, -d.z); }
inline f32 pitch_from_dir(vec3 d) { return std::asin(clampf(normalize(d).y, -1.f, 1.f)); }

struct quat { f32 x = 0, y = 0, z = 0, w = 1; };
inline quat operator*(quat a, quat b) { return {a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y, a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x, a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w, a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z}; }
inline quat conj(quat q) { return {-q.x, -q.y, -q.z, q.w}; }
inline f32 dot(quat a, quat b) { return a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w; }
inline quat normalize(quat q) { f32 l = std::sqrt(dot(q, q)); if (l < 1e-8f) return {}; f32 s = 1.f / l; return {q.x * s, q.y * s, q.z * s, q.w * s}; }
inline vec3 rotate(quat q, vec3 v) { vec3 u{q.x, q.y, q.z}; vec3 t = cross(u, v) * 2.f; return v + t * q.w + cross(u, t); }
inline quat quat_axis(vec3 axis, f32 angle) { f32 s = std::sin(angle * .5f); vec3 a = normalize(axis); return {a.x * s, a.y * s, a.z * s, std::cos(angle * .5f)}; }
inline quat quat_yaw(f32 yaw) { return quat_axis({0, 1, 0}, yaw); }
inline quat quat_yaw_pitch_roll(f32 yaw, f32 pitch, f32 roll) { return quat_axis({0, 1, 0}, yaw) * quat_axis({1, 0, 0}, pitch) * quat_axis({0, 0, 1}, roll); }
inline quat nlerp(quat a, quat b, f32 t) { f32 s = dot(a, b) < 0 ? -1.f : 1.f; return normalize(quat{lerpf(a.x, b.x * s, t), lerpf(a.y, b.y * s, t), lerpf(a.z, b.z * s, t), lerpf(a.w, b.w * s, t)}); }
inline quat slerp(quat a, quat b, f32 t) { f32 d = dot(a, b); if (d < 0) { b = {-b.x, -b.y, -b.z, -b.w}; d = -d; } if (d > .9995f) return nlerp(a, b, t); f32 th = std::acos(d), s = std::sin(th), wa = std::sin((1 - t) * th) / s, wb = std::sin(t * th) / s; return {a.x * wa + b.x * wb, a.y * wa + b.y * wb, a.z * wa + b.z * wb, a.w * wa + b.w * wb}; }
inline quat quat_from_to(vec3 a, vec3 b) { a = normalize(a); b = normalize(b); f32 d = dot(a, b); if (d < -.9999f) { vec3 ax = std::fabs(a.x) < .9f ? vec3{1, 0, 0} : vec3{0, 1, 0}; return quat_axis(cross(a, ax), PI); } vec3 c = cross(a, b); return normalize(quat{c.x, c.y, c.z, 1.f + d}); }

struct mat4 { f32 m[4][4] = {{1, 0, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 0}, {0, 0, 0, 1}}; vec3 col3(int c) const { return {m[c][0], m[c][1], m[c][2]}; } vec3 pos() const { return col3(3); } };
inline mat4 operator*(const mat4& a, const mat4& b) { mat4 r; for (int c = 0; c < 4; c++) for (int i = 0; i < 4; i++) r.m[c][i] = a.m[0][i] * b.m[c][0] + a.m[1][i] * b.m[c][1] + a.m[2][i] * b.m[c][2] + a.m[3][i] * b.m[c][3]; return r; }
inline vec4 operator*(const mat4& a, vec4 v) { return {a.m[0][0] * v.x + a.m[1][0] * v.y + a.m[2][0] * v.z + a.m[3][0] * v.w, a.m[0][1] * v.x + a.m[1][1] * v.y + a.m[2][1] * v.z + a.m[3][1] * v.w, a.m[0][2] * v.x + a.m[1][2] * v.y + a.m[2][2] * v.z + a.m[3][2] * v.w, a.m[0][3] * v.x + a.m[1][3] * v.y + a.m[2][3] * v.z + a.m[3][3] * v.w}; }
inline vec3 mul_point(const mat4& a, vec3 p) { return (a * vec4{p, 1}).xyz(); }
inline vec3 mul_dir(const mat4& a, vec3 d) { return (a * vec4{d, 0}).xyz(); }
inline mat4 mat_translate(vec3 t) { mat4 r; r.m[3][0] = t.x; r.m[3][1] = t.y; r.m[3][2] = t.z; return r; }
inline mat4 mat_scale(vec3 s) { mat4 r; r.m[0][0] = s.x; r.m[1][1] = s.y; r.m[2][2] = s.z; return r; }
inline mat4 mat_from_quat(quat q) { mat4 r; f32 x = q.x, y = q.y, z = q.z, w = q.w; r.m[0][0] = 1 - 2 * (y * y + z * z); r.m[0][1] = 2 * (x * y + w * z); r.m[0][2] = 2 * (x * z - w * y); r.m[1][0] = 2 * (x * y - w * z); r.m[1][1] = 1 - 2 * (x * x + z * z); r.m[1][2] = 2 * (y * z + w * x); r.m[2][0] = 2 * (x * z + w * y); r.m[2][1] = 2 * (y * z - w * x); r.m[2][2] = 1 - 2 * (x * x + y * y); return r; }
inline mat4 mat_trs(vec3 t, quat q, vec3 s = {1, 1, 1}) { mat4 r = mat_from_quat(q); for (int i = 0; i < 3; i++) { r.m[0][i] *= s.x; r.m[1][i] *= s.y; r.m[2][i] *= s.z; } r.m[3][0] = t.x; r.m[3][1] = t.y; r.m[3][2] = t.z; return r; }
inline quat quat_from_mat(const mat4& a) { // assumes orthonormal upper 3x3
    f32 t = a.m[0][0] + a.m[1][1] + a.m[2][2]; quat q;
    if (t > 0) { f32 s = std::sqrt(t + 1.f) * 2; q = {(a.m[1][2] - a.m[2][1]) / s, (a.m[2][0] - a.m[0][2]) / s, (a.m[0][1] - a.m[1][0]) / s, .25f * s}; }
    else if (a.m[0][0] > a.m[1][1] && a.m[0][0] > a.m[2][2]) { f32 s = std::sqrt(1.f + a.m[0][0] - a.m[1][1] - a.m[2][2]) * 2; q = {.25f * s, (a.m[1][0] + a.m[0][1]) / s, (a.m[2][0] + a.m[0][2]) / s, (a.m[1][2] - a.m[2][1]) / s}; }
    else if (a.m[1][1] > a.m[2][2]) { f32 s = std::sqrt(1.f + a.m[1][1] - a.m[0][0] - a.m[2][2]) * 2; q = {(a.m[1][0] + a.m[0][1]) / s, .25f * s, (a.m[2][1] + a.m[1][2]) / s, (a.m[2][0] - a.m[0][2]) / s}; }
    else { f32 s = std::sqrt(1.f + a.m[2][2] - a.m[0][0] - a.m[1][1]) * 2; q = {(a.m[2][0] + a.m[0][2]) / s, (a.m[2][1] + a.m[1][2]) / s, .25f * s, (a.m[0][1] - a.m[1][0]) / s}; }
    return normalize(q); }
inline mat4 inverse_affine(const mat4& a) { // general affine (any invertible 3x3)
    vec3 c0 = a.col3(0), c1 = a.col3(1), c2 = a.col3(2), t = a.col3(3); vec3 r0 = cross(c1, c2), r1 = cross(c2, c0), r2 = cross(c0, c1); f32 d = dot(r2, c2); f32 id = std::fabs(d) > 1e-20f ? 1.f / d : 0.f; r0 *= id; r1 *= id; r2 *= id;
    mat4 r; for (int i = 0; i < 3; i++) { r.m[i][0] = r0[i]; r.m[i][1] = r1[i]; r.m[i][2] = r2[i]; r.m[i][3] = 0; } r.m[3][0] = -dot(r0, t); r.m[3][1] = -dot(r1, t); r.m[3][2] = -dot(r2, t); r.m[3][3] = 1; return r; }
mat4 inverse(const mat4& a);                                                    // general 4x4 (core/math.cpp)
inline mat4 transpose(const mat4& a) { mat4 r; for (int c = 0; c < 4; c++) for (int i = 0; i < 4; i++) r.m[c][i] = a.m[i][c]; return r; }
inline mat4 mat_zero() { mat4 r; for (auto& c : r.m) for (f32& v : c) v = 0; return r; }
// Vulkan clip space: x right, y DOWN, z in [0,1], REVERSED depth (near = 1, infinity = 0).
inline mat4 perspective_vk(f32 fov_y, f32 aspect, f32 znear) { f32 f = 1.f / std::tan(fov_y * .5f); mat4 r = mat_zero(); r.m[0][0] = f / aspect; r.m[1][1] = -f; r.m[2][2] = 0; r.m[2][3] = -1; r.m[3][2] = znear; return r; }
inline mat4 perspective_vk_far(f32 fov_y, f32 aspect, f32 zn, f32 zf) { f32 f = 1.f / std::tan(fov_y * .5f); mat4 r = mat_zero(); r.m[0][0] = f / aspect; r.m[1][1] = -f; r.m[2][2] = zn / (zf - zn); r.m[2][3] = -1; r.m[3][2] = zf * zn / (zf - zn); return r; }
inline mat4 view_from(vec3 eye, quat rot) { return inverse_affine(mat_trs(eye, rot)); }
inline mat4 look_at(vec3 eye, vec3 at, vec3 up) { vec3 b = normalize(eye - at), r = normalize(cross(up, b)), u = cross(b, r); mat4 m; m.m[0][0] = r.x; m.m[0][1] = r.y; m.m[0][2] = r.z; m.m[1][0] = u.x; m.m[1][1] = u.y; m.m[1][2] = u.z; m.m[2][0] = b.x; m.m[2][1] = b.y; m.m[2][2] = b.z; m.m[3][0] = eye.x; m.m[3][1] = eye.y; m.m[3][2] = eye.z; return inverse_affine(m); }

struct aabb { vec3 lo{1e30f, 1e30f, 1e30f}, hi{-1e30f, -1e30f, -1e30f}; void add(vec3 p) { lo = vmin(lo, p); hi = vmax(hi, p); } void add(const aabb& b) { lo = vmin(lo, b.lo); hi = vmax(hi, b.hi); } vec3 center() const { return (lo + hi) * .5f; } vec3 half() const { return (hi - lo) * .5f; } bool valid() const { return lo.x <= hi.x; } };
inline aabb transform(const mat4& m, const aabb& b) { vec3 c = mul_point(m, b.center()), h = b.half(); vec3 e{std::fabs(m.m[0][0]) * h.x + std::fabs(m.m[1][0]) * h.y + std::fabs(m.m[2][0]) * h.z, std::fabs(m.m[0][1]) * h.x + std::fabs(m.m[1][1]) * h.y + std::fabs(m.m[2][1]) * h.z, std::fabs(m.m[0][2]) * h.x + std::fabs(m.m[1][2]) * h.y + std::fabs(m.m[2][2]) * h.z}; return {c - e, c + e}; }
inline bool ray_aabb(vec3 o, vec3 inv_d, const aabb& b, f32 tmax, f32& t) { vec3 a = (b.lo - o) * inv_d, c = (b.hi - o) * inv_d; vec3 mn = vmin(a, c), mx = vmax(a, c); f32 t0 = std::max({mn.x, mn.y, mn.z, 0.f}), t1 = std::min({mx.x, mx.y, mx.z, tmax}); t = t0; return t0 <= t1; }
} // namespace bf
