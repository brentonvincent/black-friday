#include "client/pad.h"
namespace bf {
namespace {
int index_of(std::string_view action) { static const std::unordered_map<std::string_view, int> AT = [] { std::unordered_map<std::string_view, int> o; int i = 0; for (const KeyAction& a : key_actions()) o[a.id] = i++; return o; }(); const auto it = AT.find(action); return it == AT.end() ? -1 : it->second; }
// Medkit and walkie-talkie share a button. Whoever is hurt and carries a medkit gets it at once, however long he presses: a finger that stays a moment too long used to talk instead.
bool heals(const Player& p, const Settings& cfg) { return p.can_fight() && p.medkits > 0 && p.health < PLAYER_HP && pad_for(cfg, "medkit") == (pad_for(cfg, "radio") & (PAD_LONG - 1)); }
// Is there anything a long press could do right now? If not, the short one need not wait for the finger to come up.
bool worth(std::string_view id, const Sim* s, int me, const Settings& cfg) {
    if (!s) return id != "use" && id != "ready" && id != "sentry" && id != "smoke"; const Player& p = s->players[me];
    if (id == "use") return p.cart >= 0 || sim_use_target(*s, me) >= 0;
    if (id == "ready") return s->wave.phase == Phase::Prep || s->wave.phase == Phase::Victory;
    if (id == "sentry") return p.sentries > 0;
    if (id == "smoke") return p.smokes > 0;
    if (id == "claymore") return p.claymores > 0;
    if (id == "medkit") return p.medkits > 0;
    if (id == "radio") return cfg.radio && ui_env().radio.here && !heals(p, cfg);
    if (id == "callin_q" || id == "callin_e") return p.callins[id == "callin_e"] != CallinId::None;
    return true;
}
}

void pad_buttons(PadHands& h, const InputFrame& in, const Settings& cfg, const Sim* s, int me, bool hands, f32 dt) {
    h.held = h.hit = 0; if (!in.pad.on || !hands) { h.run = false; for (int i = 0; i < CODE_PAD_END - CODE_PAD; i++) { auto& b = h.button[i]; b = {}; b.spent = in.pad.on && in.held(CODE_PAD + i); }
        // the walkie-talkie works in the lobby and in the pause, too: held like in the match. What a short press does there belongs to the menu
        const int a = index_of("radio"), k = pad_for(cfg, "radio") & (PAD_LONG - 1); const bool down = in.pad.on && a >= 0 && a < 64 && code_is_pad(k) && k < CODE_PAD_LS && in.held(k); const f32 was = h.talk_t; h.talk_t = down ? was + dt : 0;
        if (h.talk_t >= PAD_LONG_S) { h.held |= 1ull << a; if (was < PAD_LONG_S) h.hit |= 1ull << a; } return; }
    h.talk_t = 0;
    const auto acts = key_actions(); u64 quick[CODE_PAD_END - CODE_PAD] = {}, slow[CODE_PAD_END - CODE_PAD] = {};
    for (int i = 0; i < (int)acts.size() && i < 64; i++) if (const int c = pad_for(cfg, acts[(size_t)i].id), k = c & (PAD_LONG - 1); code_is_pad(k) && k < CODE_PAD_LS) (c & PAD_LONG ? slow : quick)[k - CODE_PAD] |= 1ull << i;
    for (int i = 0; i < CODE_PAD_END - CODE_PAD; i++) {
        auto& b = h.button[i]; const int code = CODE_PAD + i; const bool down = in.held(code), went = in.hit(code); b.tap = std::max(0.f, b.tap - dt); if (b.spent) { if (down && !went) continue; b.spent = false; }
        const u64 q = quick[i] ? quick[i] : slow[i], l = quick[i] ? slow[i] : 0; if (!q) { b = {}; continue; }      // a long press with nothing on the short one has the button to itself
        if (went) {
            b.on = true; b.late = false; b.t = 0; b.tap = 0; bool can = false; for (u64 m = l; m; m &= m - 1) can |= worth(acts[(size_t)std::countr_zero(m)].id, s, me, cfg);
            b.waits = l && can; if (!b.waits) h.hit |= q;                       // only one of the two makes sense: it answers at once
        }
        if (!b.on) { if (b.tap > 0) h.held |= q; continue; }
        b.t += dt; if (!down) { if (b.waits && !b.late) { h.hit |= q; h.held |= q; b.tap = .05f; } b.on = b.waits = b.late = false; continue; }                                                    // let go in time: the short one, and it counts as held for a moment, because the rules look at it only sixty times a second
        if (l && !b.late && b.t >= PAD_LONG_S) for (u64 m = l; m; m &= m - 1) { const int a = std::countr_zero(m); const std::string_view id = acts[(size_t)a].id; if (b.waits || id == "use" || worth(id, s, me, cfg)) { b.late = true; h.hit |= 1ull << a; } }      // use: whoever runs to a friend with the button held starts as soon as he is there
        if (b.late) h.held |= l; if (!b.waits) h.held |= q; if (b.late) b.waits = true;
    }
}
bool pad_action(const PadHands& h, std::string_view action, bool went) { const int i = index_of(action); return i >= 0 && i < 64 && ((went ? h.hit : h.held) >> i & 1); }

// ---- sticks ----
// A round dead zone: inside of it nothing, behind it from zero on, so that the first bit of movement is a slow one. The last few percent of the way count as the edge, because an old stick does not get further.
static vec2 stick_of(vec2 v, f32 dead, f32& r) { const f32 l = length(v); r = sat((l - dead) / (.96f - dead)); return l > 1e-4f && r > 0 ? v * (1.f / l) : vec2{}; }
static f32 dead_of(const Settings& cfg) { return clampf(cfg.pad_dead, .02f, .6f); }
f32 pad_curve(f32 r) { return .30f * r + .70f * r * r * std::sqrt(r); }      // fine in the middle: half the way is a quarter of the speed
vec2 pad_walk(const InputFrame& in, const Settings& cfg) { f32 r; const vec2 d = stick_of(cfg.pad_swap ? in.pad.right : in.pad.left, dead_of(cfg), r); return d * std::min(1.f, r * 1.12f); }
vec2 pad_turn(PadHands& h, const InputFrame& in, const Settings& cfg, const Player& p, f32 dt) {
    f32 r; vec2 d = stick_of(cfg.pad_swap ? in.pad.left : in.pad.right, dead_of(cfg), r); if (r <= 0) { h.edge = std::max(0.f, h.edge - dt * 6.f); return {}; }
    // At the edge the turn gets faster while he keeps it there, for turning round on a dog. Aiming keeps most of that away.
    const f32 aim = sat(p.ads); h.edge = r > .97f ? std::min(1.f, h.edge + dt) : std::max(0.f, h.edge - dt * 6.f); const f32 more = 1.f + lerpf(.75f, .25f, aim) * smooth01((h.edge - .10f) / .32f);
    if (std::fabs(d.y) < .16f && r > .5f) d.y *= lerpf(1.f, smooth01(std::fabs(d.y) / .16f), (r - .5f) * 2.f);          // a quick turn to the side stays level, a thumb never pushes exactly sideways
    const f32 speed = pad_curve(r) * lerpf(1.f, .55f * cfg.pad_ads, aim) / std::max(1.f, player_zoom(p));                  // the same rule for scopes as with the mouse
    return {-d.x * PAD_YAW * cfg.pad_sens * speed * more * dt, d.y * PAD_PITCH * cfg.pad_sens_up * speed * (1.f + (more - 1.f) * .4f) * (cfg.pad_invert ? -1.f : 1.f) * dt};
}
} // namespace bf
