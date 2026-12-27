// Somebody on a ladder. No clip: every hand and every foot has a place in the world, a rung, a rail or the edge of the floor above, and stays there until the next one is in reach. The body follows them.
//   Which rung comes next follows from how high he is, so it fits `Player::step_phase` and the sound of the rungs on every machine: a hand and the foot across from it go together, two rungs at a time.
//   Sliding, palms and insteps lie on the rails. Above the floor there are no rungs, there his hands go up the two tubes that are left of the rails, and his feet step onto the edge.
//   The model: art/map/upper_look.py, ladder(). Rungs every RUNG meters, rails .25 m to each side, above the floor .3125 m, up to a meter high.
#include "client/characters_internal.h"
namespace bf::people {
namespace {
constexpr f32 REACH = 1.72f, STEP_UP = .50f, HAND_X = .135f, FOOT_X = .105f, RAIL = .25f, ROD = .0145f, HANDS_UP = .97f;      // REACH, STEP_UP: how high above his place a hand takes hold and a foot comes down
constexpr int FREE = -1, FLOOR = 900, RAILS = 901;          // what a hand or a foot holds on to, if it is no rung (0 = the floor below)
inline quat rx(f32 a) { return {std::sin(a * .5f), 0, 0, std::cos(a * .5f)}; } inline quat rz(f32 a) { return {0, 0, std::sin(a * .5f), std::cos(a * .5f)}; }
inline quat turn_from(vec3 v) { const f32 a = length(v), k = a > 1e-6f ? std::sin(a * .5f) / a : .5f; return normalize(quat{v.x * k, v.y * k, v.z * k, std::cos(a * .5f)}); }
constexpr u8 LIMB[4][3] = {{ARM_R, FORE_R, HAND_R}, {ARM_L, FORE_L, HAND_L}, {THIGH_R, CALF_R, FOOT_R}, {THIGH_L, CALF_L, FOOT_L}};
inline quat mirrored(quat q) { return {q.x, -q.y, -q.z, q.w}; }
inline f32 tube_x(f32 above) { return RAIL + .0625f * sat((above - .10f) / .25f); }
// The highest rung of this limb (every second one is its own) that is not above x, counted in rungs.
inline int rung_for(f32 x, int own) { return 2 * (int)std::floor((x - (f32)own) * .5f) + own; }
}

// Where hands and feet go, and what that does to hips, chest and head.
void ladder_frame(const Rig& r, Person& p, const Ask& k, Frame& f, f32 dt) {
    const Ladder& q = k.rungs; const quat turn = ry_free(q.yaw); const vec3 dir = rotate(turn, {0, 0, -1}), side = rotate(turn, {1, 0, 0}), v = k.pos - q.foot; const f32 in = dot(v, dir), h = v.y, size = k.size;
    const bool known = !p.fresh && p.model.size() == r.sk.bones.size(), first = !p.climbs || !known; const int top = (int)(q.height / RUNG); auto spot = [&](f32 x, f32 y, f32 z) { return q.foot + side * x + dir * z + vec3{0, y, 0}; };
    p.rise = first ? k.vel.y : damp(p.rise, k.vel.y, 24.f, dt); const f32 go = p.rise, fast = std::fabs(go); p.slides = go < (p.slides && !first ? -4.6f : -5.1f) && h < q.height - .5f;
    if (first) { p.perch = 0; for (int i = 0; i < 4; i++) { Grab& g = p.hold[i]; g = Grab{}; if (known) { g.at = mul_point(p.x, p.model[(size_t)r.b[LIMB[i][2]]].pos()); g.q = ry_free(p.root) * quat_from_mat(p.model[(size_t)r.b[LIMB[i][2]]]); } g.on = known && i >= 2 && in > -.16f && h > q.height - .4f ? FLOOR : FREE; } }
    const f32 len = clampf(.25f / std::max(.4f, fast), .085f, .19f); f32 low = 1e9f;
    for (int i = 0; i < 4; i++) {
        Grab& g = p.hold[i]; const bool foot = i >= 2; const int own = foot ? i == 2 ? 1 : 0 : i; const f32 s = i & 1 ? -1.f : 1.f, reach = foot ? STEP_UP : REACH, lead = go * len * (foot ? .6f : .9f);      // own: his right hand and his left foot take the even rungs, the other two the odd ones
        int on; if (p.slides) on = RAILS;
        else if (foot && in > -.12f && h > q.height - .35f) on = FLOOR;
        else if (!foot && in > .22f) on = FREE;             // he is through: hands off
        else if (i == 0 && p.sling + dt * STOW < 1.f) on = FREE;       // this hand still puts his gun on his back
        else if (!foot && std::fabs(wrap_pi(p.root - q.yaw)) > 1.5f) on = FREE;      // not yet turned around
        else {
            on = rung_for((h + reach + lead) / RUNG, own); const f32 rel = (f32)g.on * RUNG - h;
            if (g.on >= 0 && g.on < FLOOR && (go > .2f ? on < g.on && rel < reach + .2f : go < -.2f ? on > g.on && rel > reach - .75f : rel > reach - .70f && rel < reach + .13f)) on = g.on;      // nobody goes back a rung because he stops, and a hand that is still well placed stays
            if (foot) { while (on < 0) on += 2; if (on > top) on = h > q.height - 1.0f ? FLOOR : on - 2; } else while ((f32)on * RUNG > q.height + HANDS_UP) on -= 2;
        }
        if (on != g.on) { g.from = g.at; g.from_q = g.q; g.t = on == FREE && g.on == FREE ? 1.f : 0.f; g.len = on == RAILS || g.on == RAILS ? .13f : on == FLOOR ? .14f : first ? .15f : len; g.rides = on == RAILS; if (g.rides) g.from -= k.pos; g.on = on;
            if (on == FLOOR) { const Grab& o = p.hold[i ^ 1]; const f32 z = std::max(in + .20f, .12f) + (o.on == FLOOR ? .10f : 0.f); g.to = spot(s * .11f, q.height, std::min(z, .75f)); } }
        else if (g.on == FLOOR && first) { g.to = {g.at.x, q.foot.y + q.height, g.at.z}; g.from = g.at; g.from_q = g.q; g.t = 0; g.len = .15f; }
        // The place itself: for a hand the middle of what its fingers close around, for a foot the point of the sole that carries it.
        vec3 at; quat to; f32 clear = 0;
        if (foot) {
            const int n = i - 2; const f32 out = i & 1 ? 1.f : -1.f; f32 yaw = -.16f * -out, tilt = .10f, share = .80f; clear = .15f;
            if (on == RAILS) { at = spot(s * (RAIL + .055f), h + .045f + (n ? .05f : 0.f), -.015f); tilt = .26f; yaw = out * -.10f; share = .45f; clear = 0; }
            else if (on == FLOOR) { at = g.to; tilt = 0; share = .35f; clear = 0; }
            else if (on == 0) { at = spot(s * FOOT_X, 0, -.10f); tilt = 0; share = 1.f; } else at = spot(s * FOOT_X, (f32)on * RUNG + ROD, .01f);
            to = turn * ry_free(yaw) * rx(tilt) * ry_free(-r.toe_out[n]) * r.rest[FOOT_R - (n ? FOOT_R - FOOT_L : 0)]; at -= rotate(to, lerp(r.heel[n], r.ball[n], share)) * size;
        } else {
            const f32 high = (on >= 0 && on < FLOOR ? (f32)on * RUNG : h + 1.4f) - h; const vec3 fist{i ? FIST_L.x : -FIST_L.x, FIST_L.y, FIST_L.z};
            if (on == RAILS) { at = spot(s * RAIL, h + (i ? 1.36f : 1.50f), 0); to = turn * rx(.42f); }
            else if (on > top) { const f32 above = (f32)on * RUNG - q.height; at = spot(s * tube_x(above), q.height + above, 0); to = turn * rx(clampf((high - 1.0f) * .9f, -.55f, .6f)); }
            else { const f32 a = clampf(.35f + (high - 1.30f) * 1.5f, .10f, 1.05f), ca = std::cos(a), sa = std::sin(a); mat4 m; const f32 e = i ? 1.f : -1.f; m.m[0][0] = 0; m.m[0][1] = -ca * e; m.m[0][2] = -sa * e; m.m[1][0] = e; m.m[1][1] = 0; m.m[1][2] = 0; m.m[2][0] = 0; m.m[2][1] = -sa; m.m[2][2] = ca; to = turn * quat_from_mat(m); at = spot(s * HAND_X, (f32)on * RUNG, 0); clear = .07f; }      // over the rung from below: thumbs toward each other, fingers ahead and up
            at -= rotate(to, fist) * size;
        }
        if (first && !known) { g.at = at; g.q = to; g.t = 1; }
        g.t = std::min(1.f, g.t + dt / std::max(.02f, g.len)); const f32 e = smooth01(g.t), arc = std::sin(g.t * PI);
        if (on != FREE) { const vec3 from = g.from + (g.rides ? k.pos : vec3{}); g.at = lerp(from, at, e) - dir * (clear * arc * size); g.q = slerp(g.from_q, to, e); }
        else if (known) { g.at = mul_point(p.x, p.model[(size_t)r.b[LIMB[i][2]]].pos()); g.q = ry_free(p.root) * quat_from_mat(p.model[(size_t)r.b[LIMB[i][2]]]); g.t = 1; }      // it goes on from where it is
        g.w = on == FREE ? (first ? known && i == 1 ? 1.f : 0.f : std::max(0.f, g.w - dt / .14f)) : 1.f; g.shut = on == FREE ? 0.f : 1 - .75f * std::pow(arc, .6f);
        if (foot) low = std::min(low, (g.at.y - k.pos.y) / size - r.sole);
    }
    // The body: hips close to the rungs, shoulders a little further out. The side whose hand goes up comes up with it, the weight is on the lower foot.
    const f32 lift = clampf(p.hold[0].at.y - p.hold[1].at.y, -.6f, .6f), step = clampf(p.hold[2].at.y - p.hold[3].at.y, -.6f, .6f), dist = -in, over = smooth01((in + .36f) / .55f) * (h > q.height - 1.2f ? 1.f : 0.f), slide = p.slid = first ? (f32)p.slides : damp(p.slid, p.slides ? 1.f : 0.f, 12.f, dt);
    const f32 perch = clampf(low + .90f, .76f, .935f); p.perch = first ? (known ? clampf((mul_point(p.x, p.model[(size_t)r.b[PELVIS]].pos()).y - k.pos.y) / size, .6f, 1.f) : perch) : damp(p.perch, perch, 14.f, dt);
    frame_take(r, r.clip[IDLE_PISTOL], 0, f); const f32 pitch = clampf(k.pitch, -1.25f, 1.15f), back = lerpf(lerpf(.09f + std::max(0.f, pitch) * .10f, .30f, slide), -.20f, over);
    const f32 face = wrap_pi(q.yaw - p.root); const quat y = ry_free(face);
    f.at = {0, p.perch, 0}; f.at += rotate(y, vec3{-step * .11f, 0, -clampf(dist - lerpf(.36f, .44f, slide), 0.f, .10f) * (1 - over)});
    f.hips = y * ry_free(step * .16f) * rz(step * .24f) * rx(back * .25f - .04f); f.chest = y * ry_free(lift * .28f + p.glance * .22f) * rz(lift * .22f) * rx(back); f.head = ry_free(face + p.glance) * rx(clampf(pitch * .85f, -.95f, .80f));
    f.hips = turn_from(p.flinch.x * .25f) * f.hips; f.chest = turn_from(p.flinch.x * .8f) * f.chest; p.climbs = true;
}

// Hands (feet = false) or feet are brought to where ladder_frame() wants them. busy: how much of the right arm something else has.
void ladder_limbs(const Rig& r, Person& p, const Ask& k, Pose& pose, std::vector<mat4>& M, bool feet, f32 busy) {
    const quat rot = ry_free(p.root), back = conj(rot), y = ry_free(wrap_pi(k.rungs.yaw - p.root)); const vec3 pos = p.x.pos(); auto B = [&](u8 i) { return (size_t)r.b[i]; };
    for (int i = feet ? 2 : 0; i < (feet ? 4 : 2); i++) {
        const Grab& g = p.hold[i]; const f32 w = g.w * (i == 0 ? 1 - busy : 1.f), s = i & 1 ? -1.f : 1.f; if (w <= .001f) continue;
        const vec3 to = rotate(back, g.at - pos) / k.size, a = M[B(LIMB[i][0])].pos(); const quat q = back * g.q;
        const vec3 pole = feet ? lerp(a, to, .5f) + rotate(y, vec3{s * .80f, .15f, -.95f}) : lerp(a, to, .5f) + rotate(y, vec3{s * .55f, -.70f, .25f});
        ik_two_bone(r.sk, pose, M, r.b[LIMB[i][0]], r.b[LIMB[i][1]], r.b[LIMB[i][2]], to, pole, w, &q);
        if (feet) { pose[B(i & 1 ? TOE_L : TOE_R)].r = r.sk.bones[B(i & 1 ? TOE_L : TOE_R)].bind.r; pose_to_model(r.sk, pose, M, r.b[i & 1 ? TOE_L : TOE_R]); }
        else if (r.iron.own) { const f32 c = g.shut * w; quat& fingers = pose[B(i ? FINGERS_L : FINGERS_R)].r; quat& thumb = pose[B(i ? THUMB_L : THUMB_R)].r; fingers = nlerp(fingers, i ? r.iron.fingers : mirrored(r.iron.fingers), c); thumb = nlerp(thumb, i ? r.iron.thumb : mirrored(r.iron.thumb), c); pose_to_model(r.sk, pose, M, r.b[LIMB[i][2]]); }
    }
}
} // namespace bf::people
