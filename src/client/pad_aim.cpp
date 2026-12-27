// The aim help of the controller. A thumb cannot do what a wrist can. So near an enemy a push towards him counts a little more and one away from him a little less, the view goes along with him a little, and whoever takes aim close beside him ends on him.
// Only for enemies the player sees himself: not through walls, shelves or smoke, not in the dark outside of any light, never for friends. It never turns faster than a hand could, and it does nothing at all while his thumbs rest.
#include "client/pad.h"
#include "game/rules.h"
namespace bf {
namespace {
struct Level { f32 slow, draw, follow, cone, share, speed; };       // slow: how much of the speed is gone on the way off him. draw: how much is added on the way to him. follow: how much of his movement the view goes along with. cone: how far beside him all this begins; share: how much of the way is done by itself when taking aim, speed: how fast at most
constexpr Level LEVEL[3] = {{}, {.30f, .5f, .20f, 5.f * DEG, .60f, 90 * DEG}, {.44f, 1.0f, .34f, 7.f * DEG, .80f, 130 * DEG}};
constexpr f32 FOLLOW_MOST = 55 * DEG, SEES = .22f;          // the view never goes along faster than this; below this light one sees nobody, with .30 the parking lot at night is just above it

bool in_light(const Sim& s, const Enemy& e) { return zone_light_level(s, enemy_center(e)) >= SEES || (e.flags & EF_LIGHT_ON) || sim_beam_on(s, e) >= 0; }
f32 body_height(const Enemy& e) { return edef(e.type).height * (e.type == EnemyType::Dog || is_machine(e.type) ? .55f : .68f); }
vec2 way_to(vec3 eye, vec3 at) { const vec3 d = at - eye; return {yaw_from_dir(d), pitch_from_dir(d)}; }
// How far the crosshair is from his body, 0 = on it: a person is a standing capsule, so that somebody who aims at the head is not told that he is wrong.
f32 beside(const Enemy& e, vec3 eye, f32 yaw, f32 pitch, f32& half) {
    const EnemyDef& d = edef(e.type); const f32 far = std::max(.8f, dist(enemy_center(e), eye)); half = d.radius * .85f / far; const vec2 low = way_to(eye, e.pos + vec3{0, e.rope_y + d.radius * .6f, 0}), high = way_to(eye, e.pos + vec3{0, e.rope_y + d.height - d.radius * .35f, 0});
    const vec2 q{wrap_pi(yaw - low.x), pitch - low.y}, a{wrap_pi(high.x - low.x), high.y - low.y}; const f32 t = sat((q.x * a.x + q.y * a.y) / std::max(1e-6f, a.x * a.x + a.y * a.y)); return std::max(0.f, length(q - a * t) - half);
}
}
vec2 pad_help(PadHands& h, const InputFrame& in, const Settings& cfg, const Sim& s, int me, f32 yaw, f32 pitch, vec2 turn, bool aims, f32 dt) {
    auto& a = h.help; const Level& k = LEVEL[std::min<int>(cfg.pad_help, 2)]; const Player& p = s.players[me]; const bool took_aim = aims && !a.aimed; a.aimed = aims;
    if (!cfg.pad_help || !p.can_fight() || dt <= 0) { const bool was = a.aimed; a = {}; a.aimed = was; return turn; }
    // Who is meant? The one closest to the crosshair, and the one of before stays it for a little longer.
    const vec3 eye = p.eye_pos(); const vec3 look = dir_from_yaw_pitch(yaw, pitch); const f32 cone = k.cone / std::max(1.f, player_zoom(p) * .8f), reach = lerpf(45.f, 90.f, sat(p.ads)); const Enemy* who = nullptr; f32 best = cone, half = 0;
    for (const Enemy& e : s.enemies) if (e.hostile() && e.type != EnemyType::Tank) {
        const vec3 to = enemy_center(e) - eye; const f32 far = length(to); if (far > reach || far < .5f || dot(to, look) < far * .85f) continue;
        f32 w; const f32 off = beside(e, eye, yaw, pitch, w), cost = e.id == a.id ? off * .7f - 1e-4f : off; if (cost >= best) continue;
        const vec3 at = e.pos + vec3{0, e.rope_y + body_height(e), 0}; if (!sim_sight(s, eye, at) && !sim_sight(s, eye, e.pos + vec3{0, e.rope_y + edef(e.type).height * .92f, 0})) continue; if (!in_light(s, e)) continue; best = cost; who = &e; half = w;
    }
    if (!who) { a.grip = std::max(0.f, a.grip - dt * 8.f); a.pull = 0; a.id = 0; return turn; }
    const f32 off = beside(*who, eye, yaw, pitch, half); const vec3 at = who->pos + vec3{0, who->rope_y + body_height(*who), 0}; const vec2 way = way_to(eye, at), miss{wrap_pi(way.x - yaw), way.y - pitch};
    vec2 moved{}; if (who->id != a.id) { a.id = who->id; a.grip = std::min(a.grip, .3f); a.pull = 0; } else moved = {wrap_pi(way.x - a.was.x), way.y - a.was.y}; a.was = way; a.at = at;
    // It takes hold within a quarter of a second, about as long as he needs to see somebody himself: full on the body, nothing at the end of the cone.
    const f32 near = 1.f - smooth01(off / cone); a.grip = damp(a.grip, near, near > a.grip ? 9.f : 16.f, dt);
    f32 r1 = length(cfg.pad_swap ? in.pad.left : in.pad.right), r2 = length(cfg.pad_swap ? in.pad.right : in.pad.left); const bool thumbs = std::max(r1, r2) > clampf(cfg.pad_dead, .02f, .6f) + .03f;
    // His own push: a little more on the way to him, never past him, less on every other way. Not for a thumb at the edge, he wants to turn away. And not for somebody who stands right in front of him, or a dog at his legs would hold his view.
    const f32 close = 1.f - smooth01((half - 5.f * DEG) / (6.f * DEG)), hard = smooth01((r1 - .80f) / .18f), want = length(miss), hold = 1.f - k.slow * a.grip * close * (1.f - .75f * hard); vec2 out = turn * hold;
    if (want > 1e-4f) if (const vec2 to = miss * (1.f / want); turn.x * to.x + turn.y * to.y > 0) { const f32 part = turn.x * to.x + turn.y * to.y, more = part * (1.f + k.draw * a.grip * close); out = (turn - to * part) * hold + to * std::max(part * hold, std::min(more, want * .6f)); }
    // Along with him: a share of how far he has moved across the view since the last frame. Not with a dog that circles at his feet: there the help would be better than any wrist.
    if (thumbs || aims) { vec2 go = moved * (k.follow * a.grip * close); const f32 l = length(go), most = FOLLOW_MOST * dt; if (l > most) go = go * (most / l); out = out + go; }
    // Taking aim beside him: the view goes over to him for a moment, unless the thumb pulls away.
    if (took_aim && off > 0 && off < k.cone) a.pull = .24f;
    if (a.pull > 0) {
        a.pull -= dt; if (turn.x * miss.x + turn.y * miss.y < -.2f * want * length(turn) && r1 > .3f) a.pull = 0;
        if (off > 0 && a.pull > 0) { vec2 go = miss * ((1.f - std::exp(-dt * 13.f)) * k.share); const f32 l = length(go), most = k.speed * dt; if (l > most) go = go * (most / l); out = out + go; }
    }
    return out;
}
} // namespace bf
