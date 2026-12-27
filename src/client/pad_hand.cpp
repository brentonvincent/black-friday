#include "client/pad_hand.h"
#include "game/rules.h"
namespace bf {
static f32 bell(Rng& r) { f32 s = 0; for (int i = 0; i < 6; i++) s += r.range(-1.f, 1.f); return s * .7071f; }      // about a normal distribution, spread 1
static vec2 bell2(Rng& r) { const f32 x = bell(r); return {x, bell(r)}; }
static vec2 drift(vec2 v, Rng& r, f32 spread, f32 tau, f32 dt) { const f32 k = std::exp(-dt / tau); return v * k + bell2(r) * (spread * std::sqrt(1 - k * k)); }        // noise that forgets itself after tau seconds
static vec2 turn_of(vec2 a, vec2 b) { return {wrap_pi(a.x - b.x), a.y - b.y}; }

static vec2 way_to(vec3 eye, vec3 at) { const vec3 d = at - eye; return {yaw_from_dir(d), pitch_from_dir(d)}; }

void hand_look(Hand& h, InputFrame& in, const Settings& cfg, const Controls& c, const Player& p, vec3 at, int id, f32 wide, f32 dt) {
    h.now += dt; const vec2 mine{c.yaw, c.pitch}, view{c.yaw + p.recoil_y, c.pitch + p.recoil_p}; if (!h.started) { h.started = true; h.last_view = mine; } h.judge = drift(h.judge, h.rng, h.kind == Hand::Mouse ? .04f : .26f, .4f, dt);
    const vec2 did = turn_of(mine, h.last_view); h.own = h.own + vec2{did.x * (1 + h.judge.x), did.y * (1 + h.judge.y)}; h.last_view = mine;      // how far his own hand has turned the view he feels at once, though not exactly, and with a thumb less exactly than with an arm. The kick of the gun he only sees
    h.seen[(size_t)(h.count++ % (int)h.seen.size())] = {h.now, at, view, h.own, id};
    auto glance = [&](f32 t) { const Hand::Glance* g = nullptr; for (const auto& q : h.seen) if (q.t <= t && (!g || q.t > g->t)) g = &q; return g; };
    const f32 late = id >= 0 ? h.delay : h.delay * .4f;     // where the way goes he has known for a while
    const Hand::Glance* g = glance(h.now - late); if (!g || g->t < 0) g = &h.seen[(size_t)((h.count - 1) % (int)h.seen.size())]; const Hand::Glance* e = glance(g->t - .10f);
    // The other one he sees late. That he walks himself, and where to, he knows.
    const vec3 way = e && e->id == g->id && g->t > e->t ? (g->at - e->at) * (1.f / (g->t - e->t)) : vec3{}; if (g->id != h.id) h.speed = {}; h.speed = h.speed + ((length(way) < 15.f ? way : vec3{}) - h.speed) * std::min(1.f, dt * 10); h.id = g->id;
    const vec3 eye = p.eye_pos(), there = g->at + h.speed * (late * .8f); h.error = turn_of(way_to(eye, there), g->view + h.own - g->own); h.off = length(h.error); h.goes = turn_of(way_to(eye + p.body.vel * .05f, there + h.speed * .05f), way_to(eye, there)) * 20.f; if (h.id < 0 || length(h.goes) > 4.f) h.goes = {};

    if (h.kind == Hand::Mouse) {                            // a quick movement that covers the distance, a short look, a smaller one that corrects. A moving target is followed all the while
        vec2 turn = h.goes * (.85f * dt); h.rest -= dt;
        if (!h.moving && h.rest <= 0 && h.off > wide * .55f) { h.moving = true; h.move_t = 0; h.move_s = .10f + .045f * std::log2(h.off / DEG + 1.f); const vec2 side{-h.error.y, h.error.x}; h.way = h.error * (1.f + bell(h.rng) * .07f - .03f) + side * (bell(h.rng) * .05f); }
        if (h.moving) { auto part = [](f32 x) { x = sat(x); return x * x * x * (10 + x * (6 * x - 15)); }; const f32 a = part(h.move_t / h.move_s); h.move_t += dt; turn = turn + h.way * (part(h.move_t / h.move_s) - a); if (h.move_t >= h.move_s) { h.moving = false; h.rest = .10f + .03f * std::fabs(bell(h.rng)); } }
        const vec2 was = h.shiver; h.shiver = drift(h.shiver, h.rng, .05f * DEG, .05f, dt); turn = turn + h.shiver - was;
        const f32 k = LOOK_PER_COUNT * cfg.sens * lerpf(1.f, cfg.ads_sens, sat(p.ads)) / std::max(1.f, player_zoom(p)); in.look = in.look + vec2{-turn.x, (cfg.invert_y ? 1.f : -1.f) * turn.y} * (1.f / k); return;
    }
    // Stick: the thumb says how fast the view turns. He knows how his stick answers, not exactly, and the thumb needs a moment and trembles.
    const f32 slow = lerpf(1.f, .55f * cfg.pad_ads, sat(p.ads)) / std::max(1.f, player_zoom(p)); vec2 want = h.goes * .85f + (h.off < wide * .5f ? vec2{} : h.error * 3.4f);
    const vec2 full{PAD_YAW * cfg.pad_sens * slow, PAD_PITCH * cfg.pad_sens_up * slow}; const vec2 part{-want.x / full.x, want.y / full.y * (cfg.pad_invert ? -1.f : 1.f)}; const f32 l = length(part); f32 push = 0; if (l > .002f) { f32 lo = 0, hi = 1; for (int i = 0; i < 12; i++) { const f32 m = (lo + hi) * .5f; (pad_curve(m) < l ? lo : hi) = m; } push = hi; }
    const f32 dead = clampf(cfg.pad_dead, .02f, .6f); h.slip = drift(h.slip, h.rng, .16f, .35f, dt); vec2 goal = l > .002f ? part * ((dead + push * (.96f - dead)) / l) : vec2{}; goal = {goal.x * (1 + h.slip.x), goal.y * (1 + h.slip.y) + goal.x * .05f};
    const vec2 step = (goal - h.thumb) * (1.f - std::exp(-dt / .07f)); const f32 most = 8.f * dt, sl = length(step); h.thumb = h.thumb + (sl > most ? step * (most / sl) : step); h.wobble = drift(h.wobble, h.rng, .018f + .05f * length(h.thumb), .06f, dt);
    vec2 v = h.thumb; if (length(v) > .03f) v = v + h.wobble; if (const f32 m = length(v); m > 1) v = v * (1.f / m); (cfg.pad_swap ? in.pad.left : in.pad.right) = v; if (length(v) > .2f) in.pad.last = true;
}

// ---- fingers ----
void hand_play(Hand& h, InputFrame& in, const Settings& cfg, const Controls& c, const Sim& s, int me, bool plays, f32 dt) {
    const Player& p = s.players[me]; const bool stick = h.kind == Hand::Stick; if (h.kind == Hand::Off) return; const auto acts = key_actions();
    auto code_of = [&](std::string_view id) { return stick ? pad_for(cfg, id) & (PAD_LONG - 1) : key1_for(cfg, id); };
    auto put = [&](int code, bool on) { if (code == CODE_PAD_LT) in.pad.lt = on; else if (code == CODE_PAD_RT) in.pad.rt = on; else if (code > 0) in.key(code, on); };
    if (!plays || !p.alive()) { for (size_t i = 0; i < acts.size() && i < 64; i++) if (h.finger[i].down) { put(code_of(acts[i].id), false); h.finger[i] = {}; } if (stick) in.pad.left = in.pad.right = {}; h.thumb = {}; h.before = 0; h.id = -1; return; }
    // The bot thinks, but with the eyes of a person: what it believes about its aim is what the hand believes.
    const vec3 eye = p.eye_pos(); const vec2 view{c.yaw + p.recoil_y, c.pitch + p.recoil_p};
    const bool knows = h.bot.target && h.id == h.bot.target; const vec2 aims = h.bot.target ? way_to(eye, h.bot.at) : view; const vec2 thinks = h.bot.target ? (knows ? aims - h.error : aims + vec2{1.f, 0}) : view; h.bot.yaw = thinks.x; h.bot.pitch = thinks.y; h.bot.looks = false;
    const PlayerCmd q = bot_think(h.bot, s, me, dt); const vec3 at = h.bot.looks ? h.bot.at : eye + dir_from_yaw_pitch(view.x, view.y) * 5.f; const f32 d = std::max(1.f, dist(h.bot.at, eye));
    const Enemy* e = h.bot.target ? enemy_by_id(s, h.bot.target) : nullptr; hand_look(h, in, cfg, c, p, at, e ? (int)h.bot.target : -1, e ? std::max(.012f, edef(e->type).radius * .8f / d) : .06f, dt);
    if (stick) in.pad.last = true;
    if (e) {                                                // the truth about his aim, not what he believes: is the middle of the body within its own width?
        const f32 miss = length(turn_of(way_to(eye, at), view)); const bool on = miss < std::max(.012f, edef(e->type).radius / d); h.tally.sight += dt; if (on) h.tally.onto += dt; if (h.bot.target != h.last) { h.since = 0; h.there = on; } h.since += dt; if (on && !h.there) { h.there = true; h.tally.first.push_back(h.since); }
    } h.last = h.bot.target; if (h.kills < 0) h.kills = p.kills; h.tally.kills = p.kills - h.kills;
    // walking: the bot said it for the view it believed in
    const f32 a = wrap_pi(h.bot.yaw - view.x); vec2 walk{q.move_x * std::cos(a) - q.move_y * std::sin(a), q.move_y * std::cos(a) + q.move_x * std::sin(a)}; h.walk_x = damp(h.walk_x, walk.x, 14, dt); h.walk_y = damp(h.walk_y, walk.y, 14, dt);
    if (stick) (cfg.pad_swap ? in.pad.right : in.pad.left) = vec2{h.walk_x, h.walk_y}; else { in.key(key1_for(cfg, "forward"), h.walk_y > .38f); in.key(key1_for(cfg, "back"), h.walk_y < -.38f); in.key(key1_for(cfg, "right"), h.walk_x > .38f); in.key(key1_for(cfg, "left"), h.walk_x < -.38f); }

    u32 down = q.down, pressed = q.pressed; if (e && d < (e->type == EnemyType::Dog ? 2.1f : 1.5f) && h.off < 60 * DEG && h.now > h.knife_t && (p.act == Act::None || p.act == Act::Fire)) { h.knife_t = h.now + .6f; pressed |= BTN_MELEE; down = (down | BTN_MELEE) & ~(u32)BTN_FIRE; pressed &= ~(u32)BTN_FIRE; }      // at arm's length everybody uses the knife
    if (e && d > 3.f && h.off > (p.ads > .1f ? 24.f : 12.f) * DEG) { down &= ~(u32)BTN_ADS; pressed &= ~(u32)BTN_ADS; }         // a big turn is made from the hip, he takes aim when he is nearly there
    if (stick) { auto same = [&](u32 from, u32 to) { if (down & from) down = (down & ~from) | to; if (pressed & from) pressed = (pressed & ~from) | to; }; same(BTN_WEAPON_1 | BTN_WEAPON_2, BTN_WEAPON_NEXT); }
    const bool sprints = down & BTN_SPRINT; if (stick) { down &= ~(u32)BTN_SPRINT; if (sprints && !c.run && h.walk_y > .8f && h.now > h.trigger_t) { pressed |= BTN_SPRINT; h.trigger_t = h.now + .5f; } }          // one press, then he runs until he stops
    for (size_t i = 0; i < acts.size() && i < 64; i++) if (const u32 b = acts[i].button) {
        if (stick && !pad_for(cfg, acts[i].id)) continue; Hand::Finger& f = h.finger[i]; const int code = code_of(acts[i].id); const bool is_long = stick && pad_for(cfg, acts[i].id) & PAD_LONG;
        const bool shot = b == BTN_FIRE && pressed & b; if (pressed & b && h.now >= f.free) { f.until = h.now + (is_long ? .30f : .07f); f.free = h.now + (shot ? .14f : .20f); }          // a tap has a length, and a finger cannot tap faster than about seven times a second
        const bool want = (down & b && !(pressed & b)) || h.now < f.until; if (want != f.down) { f.down = want; put(code, want); }
    }
    h.before = down;
}
std::string Hand::report() {
    std::vector<f32>& f = tally.first; std::sort(f.begin(), f.end()); const f32 mid = f.empty() ? 0 : f[f.size() / 2]; std::string o = strf("hand %s: %d kills, %.1f s with somebody in sight, %.1f s of it on him, on him after %.2f s (middle of %zu)", kind == Mouse ? "mouse" : "stick", tally.kills, (f64)tally.sight, (f64)tally.onto, (f64)mid, f.size());
    kills = -1; tally = {}; return o;
}
} // namespace bf
