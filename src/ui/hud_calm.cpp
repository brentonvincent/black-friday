// Black Friday - what all calm HUD styles have in common: everything that comes when it changes or is needed, and fades out again.
// News of a break, one message at a time, prompts, pockets, call-ins, power, being down. What is always on the screen belongs to the style the player picked, see hud_style.h.
// Limits checked by tests/test_ui.cpp: a normal fight shows at most 6 groups and 14 words, the busiest moment at most 9 groups and 24 words.
#include "ui/words.h"
#include "ui/hud_style.h"
namespace bf {
constexpr f32 BIG = 50, MID = 30, SMALL = 24, EDGE = 40;

// ---- one message line for everything: one at a time, the important one first ----
static void say(HudState& h, std::string text, const char* icon, Color color, int rank) {      // rank 3 danger, 2 important, 1 good to know, 0 small things
    if (h.msg_t < 2.f && h.msg.text == text) { h.msg_t = std::min(h.msg_t, .3f); return; }
    for (auto& q : h.queue) if (q.text == text) { q.wait = 0; return; }
    h.queue.push_back({std::move(text), icon, color, rank, 0}); if (h.queue.size() > 6) { size_t low = 0; for (size_t i = 1; i < h.queue.size(); i++) if (h.queue[i].rank < h.queue[low].rank) low = i; h.queue.erase(h.queue.begin() + (long)low); }
}
std::string rounds_text(const SimEvent& e, const Sim& s, int me) {
    std::string t = e.c ? strf("+%u round%s", e.c, e.c == 1 ? "" : "s") : std::string("Ammo"); const WeaponId g = e.f >= 0 && e.f < (f32)WeaponId::COUNT ? (WeaponId)(int)e.f : WeaponId::None; if (g != WeaponId::None && me >= 0 && me < SIM_PLAYERS && s.players[me].held().id != g) { std::string kind = weapon_kind(g); if (!kind.empty()) kind[0] = (char)std::tolower((unsigned char)kind[0]); t += ", " + kind; } return t;
}
void hud_say(HudState* h, std::string_view text) {
    if (!h || text.empty()) return;
    say(*h, std::string(text), nullptr, pal::white, 2);
    for (auto& n : h->notes) if (n.text == text) { n.t = std::min(n.t, .15f); return; }       // the style "everything" has a list of its own
    h->notes.push_back({std::string(text), pal::white, 0, nullptr}); if (h->notes.size() > 3) h->notes.erase(h->notes.begin());
}
void hud_announce(HudState& h, const std::string& line) {
    if (line.empty()) return; say(h, line, "speaker", pal::white, 3);      /* 3: a break is full of words already, but nobody is busy */ for (auto& n : h.notes) if (n.text == line) return;
    h.notes.push_back({line, pal::white, 0, "speaker"}); if (h.notes.size() > 3) h.notes.erase(h.notes.begin());
}
void calm_event(HudState& h, const SimEvent& e, const Sim& s, int me) {
    auto mate = [&](int i) { return i != me && i >= 0 && i < SIM_PLAYERS && s.players[i].name[0]; }; auto name = [&](int i) { return s.players[i].name; };
    switch (e.type) {
    case Ev::Money: if (e.a == me && (i32)e.c > 0) { h.gain = (h.gain_t < 1.5f ? h.gain : 0) + (i32)e.c; h.gain_t = 0; } break;
    case Ev::PlayerDown: if (const int k = h.style_was, floor = (int)std::count_if(s.players, s.players + SIM_PLAYERS, [](const Player& q) { return q.active && q.stance == Stance::Downed; }); mate(e.a) && k != 1 && k != 4 && k != 5 && floor < 2) say(h, says("%s is down", name(e.a)), "health", pal::red, 3); break;      // in "One line", "Price tags" and "One corner" the sign over the friend says it in the same words, and with two on the floor the signs are enough
    case Ev::PlayerRevived: if (mate(e.a)) say(h, says("%s is back up", name(e.a)), "health", pal::white, 1); break;
    case Ev::PlayerDead: if (mate(e.a)) say(h, says("%s is out this wave", name(e.a)), "health", pal::red, 2); break;
    case Ev::PickupTaken: if (e.a != me) break;
        switch ((PickupKind)e.b) { case PickupKind::Ammo: say(h, rounds_text(e, s, me), "ammo", pal::white, 0); break; case PickupKind::Plate: say(h, "Armor plate", "plate", pal::white, 0); break; case PickupKind::Bolt: say(h, "Bolt recovered", "ammo", pal::white, 0); break; case PickupKind::Gun: h.slots_t = 0; break;      /* its name stands over the pockets */ case PickupKind::Medicine: say(h, "Medicine", "pills", pal::white, 0); break; case PickupKind::Drink: say(h, "Rush Hour: run faster, jump higher", "drink", pal::white, 1); break; case PickupKind::Shield: say(h, "Riot shield", "shield", pal::white, 0); break; default: break; } break;
    case Ev::ShieldBreak: if (e.a == me) say(h, "Your shield is broken", "shield_broken", pal::white, 2); break;
    case Ev::Denied: if (e.a == me && *deny_text((Deny)e.b)) say(h, deny_text((Deny)e.b), nullptr, pal::white, 3); break;
    case Ev::Tracked: if (e.b != me) break; h.ping_from = e.pos; h.ping_t = 0; if (h.ping_said > 40) { h.ping_said = 0; say(h, "Their scanner has found you.", "warning", pal::amber, 3); } break;      // a specialist scans every 13 seconds: the words come once in a while, the direction every time
    case Ev::Announce: { Line l = (Line)e.c; if (e.c >= (u32)Line::COUNT) break;
        int rank = 1; const char* ic = "speaker"; Color k = pal::white; switch (l) {
        case Line::None: case Line::PrepStart: case Line::WaveStart: case Line::WaveClear: case Line::TeammateDown: case Line::Victory: case Line::Defeat: rank = -1; break;      // shown elsewhere already
        case Line::Saboteur0: case Line::Saboteur1: case Line::Saboteur2: case Line::Saboteur3: ic = "toolbox"; k = pal::red; rank = 3; break;
        case Line::Juggernaut: ic = "warning"; k = pal::red; rank = 3; break; case Line::Blackout: ic = "bolt"; k = pal::red; rank = 3; break; case Line::Airstrike: ic = "warning"; k = pal::red; rank = 3; break;
        case Line::Failing0: case Line::Failing1: case Line::Failing2: case Line::Failing3: case Line::Dark0: case Line::Dark1: case Line::Dark2: case Line::Dark3: ic = "bolt"; k = pal::amber; rank = 2; break;
        case Line::PowerBack: ic = "bolt"; rank = 2; break; case Line::LongBlackout: ic = "bolt"; k = pal::red; rank = 3; break; case Line::PowerReady: ic = "bolt"; k = pal::good; rank = 3; break; case Line::FlashSale: ic = "vc_tag"; k = pal::amber; rank = 2; break; case Line::Helicopter: ic = "warning"; k = pal::amber; rank = 2; break;
        case Line::HeliAttack: case Line::HeliDrops: ic = "icon_gunheli"; k = pal::amber; rank = 3; break; case Line::TankHere: ic = "icon_tank"; k = pal::amber; rank = 3; break; case Line::HeliDown: case Line::TankDown: rank = 2; break; case Line::SentryEmpty: ic = "warning"; k = pal::amber; rank = 3; break; case Line::DogLost: case Line::DroneLost: rank = 2; break; default: break; }
        if (rank >= 0) say(h, line_text(l), ic, k, rank);
        break; }
    default: break;
    }
}

// ---- helpers ----
f32 show(Ctx& c, HudState::Part p, bool want, f32 in, f32 out) { f32& v = c.h.vis[p]; v = damp(v, want ? 1.f : 0.f, want ? in : out, c.dt); if (!want && v < .015f) v = 0; return v; }
void group(Ctx& c, f32 k) { if (k > .3f) c.h.groups++; }
void shade(UiDrawList& d, Rect r, f32 k, f32 spread) { soft_box(d, r, spread, rgba(0x000000, .34f * k)); }
static TextStyle big(Color k = pal::white, int align = -1) { return num(tx(Font::Bold, BIG, k, align, .75f)); }
static TextStyle mid_t(Color k = pal::white, int align = -1) { return tx(Font::Medium, MID, k, align, .8f); }
static TextStyle small(Color k = pal::soft, int align = -1) { return tx(Font::Medium, SMALL, k, align, .85f); }
static Color face(f32 a) { return rgba(0xE9ECEA, a); }      // key caps
void extras(Ctx& c, vec2 at, int to) {
    const Player& p = c.p; UiDrawList& d = c.d; const bool up = p.can_fight(); f32 x = at.x; auto room = [&](f32 w, f32 k) { const f32 l = to > 0 ? x - w : x; x += (to > 0 ? -1 : 1) * (w + 24) * k; return l; };
    if (f32 k = show(c, HudState::Medkit, up && p.medkits > 0 && p.health <= 60 && p.act != Act::Medkit); k > .02f) { const std::string key = key_label(key_for(c.cfg, "medkit")); const bool tell = key_helps(c, KeyHint::Heal) && c.cfg.show_hints < 2; const TextStyle word = tx(Font::Medium, 26, fade(pal::white, k), -1, .8f); const f32 kw = key_cap_w(key, 28), tw = tell ? 10 + text_w(word, "Heal") : 0.f, l = room(kw + 42 + tw, k); shade(d, {l, at.y - 14, kw + 42 + tw, 28}, .8f * k, 34); if (tell) text_mid(d, word, {l + kw + 52, at.y}, "Heal"); key_cap(d, {l + kw * .5f, at.y}, key, 28, face(k)); icon(d, "medkit", around({l + kw + 26, at.y}, 32, 32), fade(pal::white, k), .7f); group(c, k); }
    if (f32 k = show(c, HudState::Drink, up && p.drink_t > 0); k > .02f) { const f32 l = room(36, k); shade(d, {l, at.y - 16, 36, 32}, .8f * k, 30); ring(d, {l + 18, at.y}, 17, 3, p.drink_t / DRINK_S, fade(pal::amber, k), rgba(0xffffff, .2f * k)); icon(d, "drink", around({l + 18, at.y}, 20, 20), fade(pal::white, k), .5f); }
    if (f32 k = show(c, HudState::Light, up && c.h.light_t < 1.5f); k > .02f) { const f32 l = room(32, k); icon(d, "flashlight", around({l + 16, at.y}, 30, 30), fade(p.flashlight ? pal::white : rgba(0xffffff, .45f), k), .7f); }
}

// Whoever is out reads three lines below the middle: a message and your own walkie-talkie stand above them then, wherever this style has them otherwise
static f32 over_out(const Ctx& c, f32 y, f32 up) { const f32 top = c.H * .5f + 160; return c.h.dead_k > .02f && c.p.stance == Stance::Dead && y > top - up && y < top + 150 ? top - up : y; }
// ---- walkie-talkie ----
// Who is talking: at the left edge, at most three, gone right after the voice. Your own line stands under the crosshair, where you notice it: bars while your voice goes out, a small steady lamp while the line is only open.
void voices(Ctx& c, vec2 at, f32 mine, bool names) {
    HudState& h = c.h; UiDrawList& d = c.d; const UiRadio& r = ui_env().radio; const bool on = c.cfg.radio && r.here; f32 y = at.y + std::min(0.f, (c.H - 1080) * .5f), any = 0;      /* large letters: three names still end above everything that stands under the crosshair */
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Player& q = c.s.players[i]; const bool talks = on && q.active && (i == c.me ? r.mine : (r.talking >> i & 1) && !(r.muted >> i & 1)); const f32 v = talks ? sat(r.level[i]) : 0; h.voice[i] = damp(h.voice[i], v, v > h.voice[i] ? 45.f : 14.f, c.dt);
        h.voice_t[i] = talks ? 0 : h.voice_t[i] + c.dt; const bool lately = h.voice_t[i] < .25f; f32& k = h.voice_k[i]; k = damp(k, lately ? 1.f : 0.f, lately ? 22.f : 9.f, c.dt); if (!lately && k < .015f) k = 0; if (i == c.me || k <= 0 || !names) continue;
        const TextStyle t = tx(Font::Medium, 28, fade(pal::player[i], k), -1, .85f); const f32 w = std::min(text_w(t, q.name), 300.f); shade(d, {at.x, y - 14, 66 + w, 28}, k, 40); radio_icon(d, {at.x + 14, y - 1}, 38, fade(pal::white, k), false, .7f); voice_bars(d, {at.x + 33, y}, 24, h.voice[i], h.time, fade(pal::white, k)); text_fit(d, t, {at.x + 68, y}, 300, q.name); y += 46 * k; any = std::max(any, k); }
    if (any > 0) group(c, any);
    if (on && r.trouble && h.trouble != r.trouble) {           // he pressed the key and nothing came of it: say why, once
        h.trouble = r.trouble; std::string why = r.trouble; if (!why.empty() && why.back() == '.') why.pop_back();
        if (c.cfg.hud_style == HUD_FULL) h.notes.push_back({why, pal::white, 0, "radio_off"}); else say(h, why, "radio_off", pal::white, 2);
    }
    const f32 live = c.me >= 0 && c.me < SIM_PLAYERS ? h.voice_k[c.me] : 0; h.line_k = damp(h.line_k, on && r.open ? 1.f : 0.f, 10, c.dt); if (h.line_k < .015f && !(on && r.open)) h.line_k = 0; const f32 a = std::max(live, .7f * h.line_k); if (a <= .02f) return;
    vec2 m{c.W * .5f - 14 * live, std::max(over_out(c, c.H - mine, 92), c.H * .5f + 76)}; if (const Rect& q = h.said_box; q.w > 0 && m.y + 20 > q.y && m.y - 20 < q.y + q.h && m.x - 24 < q.x + q.w) m.x = q.x + q.w + 34;      /* never on the crosshair, and beside the message when both want one place */ const f32 s = lerpf(32, 38, live); shade(d, around(m, 40, 20), a, 36); radio_icon(d, m, s, fade(pal::white, a), false, .7f); if (live > .02f) voice_bars(d, {m.x + 19, m.y + 1}, 24, h.voice[c.me], h.time, fade(pal::white, live));
    if (h.line_k > .02f) { const vec2 q{m.x - s * .099f, m.y - s * .43f}; soft_dot(d, q, 13, fade(pal::player[c.me], .75f * h.line_k)); ui_round(d, around(q, 8, 8), 4, fade(pal::player[c.me], h.line_k)); }      // the lamp at the tip of the antenna
    group(c, a);
}

// ---- what everybody has to do right now ----
static const char* why_of(const auto& o) { if constexpr (requires { o.why; }) return o.why; else return nullptr; }
// First the announcer says it, below the crosshair; then it goes up and stays: "Shoot down the helicopters  2 left" as long as it lasts, and below it one thin bar for each machine. A second line says why: for the first ten seconds, and again whenever men come down a rope. When a machine is gone its bar goes, and the others move up; nothing else moves.
void goals(Ctx& c, f32 y, bool panel) {
    HudState& h = c.h; UiDrawList& d = c.d; const Objective o = sim_objective(c.s); const char* why = why_of(o); const f32 x = c.W * .5f;
    if (o.text) { if (h.goal_text != o.text || (why && h.goal_why != why) || h.vis[HudState::Goals] <= 0) h.goal_t = 0; h.goal_text = o.text; h.goal_left = o.left; if (why) h.goal_why = why; } bool more = !panel && (h.vis[HudState::Prompt] > .3f || !c.p.can_fight()); int floor = 0; for (const Player& q : c.s.players) floor += q.active && q.stance == Stance::Downed; more |= !panel && (floor || h.full); if (!more) h.goal_t += c.dt;      /* one thing to read at a time: a friend on the floor comes first, and on a screen full of words the second line waits until it is quiet again */ if (why && h.goal_t > 6) for (const Enemy& e : c.s.enemies) if (e.hostile() && e.state == EState::Rappel) { h.goal_t = 6; break; }      // and four seconds more
    for (auto& g : h.goal) g.here = false;
    for (int i = 0; i < std::min(o.count, (int)std::size(h.goal)); i++) { HudState::Goal* g = nullptr; for (auto& q : h.goal) if (q.k > 0 && q.id == o.at[i].id) g = &q; if (!g) for (auto& q : h.goal) if (q.k <= 0 && !q.here) { g = &q; *g = {}; g->id = o.at[i].id; g->type = o.at[i].type; g->hp = g->lag = o.at[i].health; break; } if (!g) continue;
        g->here = true; if (o.at[i].health < g->hp - 1e-4f) g->still = 0; g->hp = o.at[i].health; }
    auto machine = [](const HudState::Msg& q) { return q.icon && (!std::strcmp(q.icon, "icon_gunheli") || !std::strcmp(q.icon, "icon_tank")); }; if (!panel && o.text && h.vis[HudState::Goals] > .5f) std::erase_if(h.queue, [&](const HudState::Msg& q) { return machine(q) && q.text != line_text(Line::HeliDrops); });      /* the line stands there already: the voice is enough. Only the men on the ropes are news */ bool said = h.msg_t < 2.5f && machine(h.msg); for (auto& q : h.queue) said |= machine(q); h.goal_on = o.text ? h.goal_on + c.dt : 0;      // never the same thing twice at once
    const f32 a = show(c, HudState::Goals, o.text && !h.tab && (panel || (h.vis[HudState::Begins] < .05f && ((!said && h.goal_on > .6f) || h.vis[HudState::Goals] > .05f))), 9, 5); f32 wide = 0; constexpr f32 BAR = 128, SIGN = 26, GAP = 30;
    for (auto& g : h.goal) { g.k = g.here ? damp(std::max(g.k, .01f), 1, 9, c.dt) : damp(g.k, 0, 5, c.dt); if (!g.here) { g.hp = 0; if (g.k < .02f) g.k = 0; } g.still += c.dt; if (g.still > .35f || !g.here) g.lag = damp(g.lag, g.hp, 7, c.dt); g.lag = std::max(g.lag, g.hp); wide += (SIGN + 8 + BAR + GAP) * g.k; } wide -= GAP;
    h.goal_box = {}; if (a < .02f || h.goal_text.empty()) return;
    const f32 w2 = show(c, HudState::Why, !h.goal_why.empty() && why && !more && (h.goal_t < 10 || o.go), 9, 5); const TextStyle t = tx(Font::Medium, panel ? 27.f : MID, pal::white, -1, .8f), s = tx(Font::Medium, panel ? 21.f : SMALL, pal::soft, 0, .85f); const Str left("%d left", h.goal_left); const bool many = h.goal_left > 1; const f32 tw = text_w(t, h.goal_text), all = tw + (many ? 18 + text_w(num(t), left) : 0.f), said_k = show(c, HudState::GoalText, panel || floor < (h.full ? 1 : 2), 9, h.full ? 14.f : 5.f), widest = lerpf(wide, std::max({all, wide, w2 > .02f ? text_w(s, h.goal_why) : 0.f}), said_k);
    h.goal_box = {x - widest * .5f - 24, y, widest + 48, (panel ? 78 : 60) + 30 * w2 - 30 * (1 - said_k)}; Group g(d); if (panel) { const Rect r = h.goal_box; glass(d, r, 4, .56f, .10f); ui_rect(d, {r.x, r.y, r.w, 2.5f}, pal::amber); y += 14; } else { shade(d, {x - widest * .5f, y, widest, 54 + 34 * w2 - 30 * (1 - said_k)}, 1, 70); group(c, a); }
    if (said_k > .02f) { text_mid(d, t.c(fade(pal::white, said_k)), {x - all * .5f, y + 13}, h.goal_text); if (many) text_mid(d, num(t.c(fade(ink::amber, said_k))), {x - all * .5f + tw + 18, y + 13}, left); }      // two are down, or one while there is much to read: only the bars stay
    f32 e = x - wide * .5f; const f32 by = y + 46 - 30 * (1 - said_k); for (auto& q : h.goal) if (q.k > .02f) { const Rect b{e + SIGN + 8, by - 2.5f, BAR, 5}; icon(d, enemy_icon(q.type), around({e + SIGN * .5f, by}, SIGN, SIGN), fade(pal::white, q.k), .7f); ui_rect(d, inset(b, -1), rgba(0, .4f * q.k)); ui_rect(d, b, rgba(0xffffff, .3f * q.k)); if (q.lag > q.hp + .002f) ui_rect(d, {b.x, b.y, b.w * q.lag, b.h}, fade(pal::white, q.k)); ui_rect(d, {b.x, b.y, b.w * sat(q.hp), b.h}, fade(ink::amber, q.k)); e += (SIGN + 8 + BAR + GAP) * q.k; }
    if (w2 > .02f) text_mid(d, s.c(fade(pal::soft, w2)), {x, y + 78}, h.goal_why);
    g.end({x, y}, 1, {0, -8 * (1 - a)}, a);
}

// ---- the middle of the upper edge: what comes next, how a wave begins and ends, the blackout ----
constexpr f32 S_CAP = 34 * CAP;
CrowdRow::CrowdRow(Crowd& q, bool dark, TextStyle& name, f32 least, f32 most) {
    const int n = q.count + dark; f32 gap = 26; auto measure = [&] { all = 0; for (int i = 0; i < n; i++) all += w[i] = std::max(least, text_w(name, i < q.count ? q.name(i) : "Blackout") + gap); };
    measure(); if (all > most) { q.brief = true; measure(); } if (all > most) { name.size *= std::max(.8f, most / all); gap = 15; least = std::min(least, 82.f); measure(); }
    const f32 k = all > most ? most / all : 1.f; all *= k; f32 x = -all * .5f; for (int i = 0; i < n; i++) { w[i] *= k; at[i] = x + w[i] * .5f; x += w[i]; }
}
static void news(Ctx& c, const Now& n, const Layout& l, bool prompt) {
    HudState& h = c.h; UiDrawList& d = c.d; const WaveState& w = c.s.wave; const f32 x = c.W * .5f, y = l.news; h.wave_t += c.dt; int on = 0; for (auto& q : c.s.circuits) on += q.state == CircuitState::On;
    const bool prep = w.phase == Phase::Prep, cleared = h.wave_clear && h.wave_t < 2.4f && prep, begins = n.fight && !h.wave_clear && h.wave_t < 2.8f && h.wave_title > 0;
    // Six seconds of news, then the break is quiet: the style itself shows the time that is left. Nothing here while you stand at something you can use.
    int ready = 0; const int team = player_count(c.s); for (auto& m : c.s.players) ready += m.active && m.ready; if (ready != h.ready_n) { h.ready_n = ready; h.ready_t = 0; } h.ready_t += c.dt; h.prep_t = prep && !cleared ? h.prep_t + (prompt ? 0.f : c.dt) : 0;       // whoever stands at a counter first gets his six seconds afterwards
    const f32 a = show(c, HudState::Card, prep && !cleared && (l.all || (h.prep_t < 6 && !prompt)) && !h.tab, 9, 5), clock = show(c, HudState::Clock, n.hot && l.clock && !h.tab, 9, 9) * sat(1 - 3 * a), team_a = show(c, HudState::Ready, !l.all && prep && team > 1 && ready && !prompt && !h.tab && !n.hot && (h.ready_t < 4 || h.prep_t < 6), 9, 5);
    if (a > .02f && prep) {
        Group g(d); const WaveDef def = wave_def(w.number, team); Crowd q(def); const int count = q.count + def.blackout; TextStyle nt = small(pal::soft, 0); nt.size = 21; const CrowdRow cols(q, def.blackout, nt, 116, l.wide > 0 ? l.wide : std::max(800.f, c.W - 900)); shade(d, {x - 260, y, 520, l.title ? 130.f : 90.f}, .9f, 90); group(c, a); const f32 y0 = y + S_CAP, up = l.title ? 0.f : 42.f; if (!l.title) {} else if (l.wave) row(d, x, y0, 0, {{med(34, ink::amber), Str("Wave %d", w.number)}, {med(34), def.title, 14}}); else put(d, med(34, pal::white, 0), x, y0, def.title);
        for (int i = 0; i < count; i++) { const f32 e = x + cols.at[i];
            if (i == q.count) { const TextStyle t = num(tx(Font::Bold, 28, pal::white, -1, .8f)); const f32 tw = n.dark_for.empty() ? 0.f : text_w(t, n.dark_for) + 3, s = e - (32 + tw) * .5f; icon(d, "bolt", around({s + 16, y + 62 - up}, 32, 32), pal::amber, .7f); if (tw > 0) text_mid(d, t, {s + 35, y + 62 - up}, n.dark_for); text_mid(d, nt.c(pal::amber), {e, y + 95 - up}, "Blackout"); break; }      // with a time: so long the breakers stay locked
            const Str num_s("%d", q.l[i].n); const TextStyle t = tx(Font::Bold, 28, pal::white, -1, .8f); const f32 all = 32 + 9 + text_w(t, num_s), s = e - all * .5f; icon(d, line_icon(q.l[i]), around({s + 16, y + 62 - up}, 32, 32), pal::white, .7f); text_mid(d, t, {s + 41, y + 62 - up}, num_s); text_fit(d, nt, {e, y + 95 - up}, cols.w[i] - 10, q.name(i)); }
        if (!l.all) { if (!ready) key_text(d, small(pal::soft, 0), {x, y + 136}, team > 1 ? "Hold N when ready" : "Hold N to start now", c.cfg, -1.f); }
        else {                                              // the key stands there until he is ready himself, and beside it how many are
            const TextStyle s = small(pal::soft, 0); const char* what = team > 1 ? "Hold N when ready" : "Hold N to start now"; const std::string some = team > 1 && ready ? strf("%d of %d ready", ready, team) : ""; const f32 yy = y + 136 - up, w1 = c.p.ready ? 0.f : key_text_w(s, what, c.cfg), w2 = some.empty() ? 0.f : text_w(s, some), all = w1 + w2 + (w1 > 0 && w2 > 0 ? 30.f : 0.f);
            if (w1 > 0) key_text(d, s, {x - all * .5f + w1 * .5f, yy}, what, c.cfg, -1.f); if (w2 > 0) text_mid(d, s.a(1).c(c.p.ready ? pal::amber : pal::white), {x + all * .5f, yy}, some); }
        g.end({x, y}, 1, {0, -10 * (1 - a)}, a);
    }
    if (team_a > .02f) { const f32 k = y + lerpf(l.ready, 136, a); shade(d, {x - 70, k - 12, 140, 24}, team_a * (1 - a), 50); text_mid(d, small(fade(c.p.ready ? pal::amber : pal::white, team_a), 0), {x, k}, Str("%d of %d ready", ready, team)); group(c, team_a * (1 - a)); }
    if (clock > .02f) { shade(d, {x - 60, y, 120, 46}, clock, 70); text(d, num(tx(Font::Bold, 64, fade(ink::amber, clock), 0, .75f)), {x, y}, clock_text(w.timer)); group(c, clock); }
    if (f32 k = show(c, HudState::Sale, prep && w.flash_sale && !h.tab, 9, 6); k > .02f) { const TextStyle t = small(fade(ink::amber, k), l.sale_to); const f32 tw = text_w(t, "25% off everything"), left = l.sale_to < 0 ? l.sale.x : l.sale_to > 0 ? l.sale.x - tw : l.sale.x - tw * .5f; shade(d, {left - 28, l.sale.y - 10, tw + 28, 20}, k, 40); text_mid(d, t.a(-1), {left, l.sale.y}, "25% off everything"); icon(d, "vc_tag", around({left - 18, l.sale.y}, 24, 24), fade(ink::amber, k), .7f); }
    f32 k = show(c, HudState::Cleared, cleared, 14, 12); if (k > .02f) { shade(d, {x - 150, y, 300, 38}, k, 80); group(c, k); text(d, big(fade(pal::white, k), 0), {x, y}, Str("Wave %d cleared", h.wave_title)); }
    k = show(c, HudState::Begins, begins && !w.blackout, 14, 5); if (k > .02f && n.fight) { shade(d, {x - 150, y, 300, 76}, k, 80); group(c, k); const char* title = wave_def(std::max(1, h.wave_title), 1).title; if (l.wave) { text(d, big(fade(pal::white, k), 0), {x, y}, Str("Wave %d", h.wave_title)); text(d, mid_t(fade(pal::soft, k), 0), {x, y + 52}, title); } else text(d, big(fade(pal::white, k), 0), {x, y}, title); }
    goals(c, y + 44 * h.vis[HudState::Dark], false);
    // the blackout: when it begins, when a breaker works again, and shortly before the time is over. In between the lamps and the dark say enough
    const bool dark = n.fight && w.blackout && on < CIRCUITS, cut = w.blackout_t < 0; const f32 left = FLASH_SALE_LIMIT_S - w.blackout_t; const int state = dark ? 1 + on + (cut ? 10 : 0) : 0; if (state != h.dark_was) { h.dark_t = h.dark_was < 0 && w.blackout_t > 8 ? 99.f : h.dark_was > 0 ? 3.f : 0.f; h.dark_was = state; } h.dark_t += c.dt;
    k = show(c, HudState::Dark, dark && !h.told && (l.all || h.dark_t < 8 || (cut ? w.blackout_t > -11 : left < 20 && left > 0)), 9, 6); if (k > .02f && dark) {
        // locked: "Blackout  breakers locked  1:09". Afterwards the clock is the one of the sale and says so: "1 of 4 breakers  Flash Sale 1:39"
        const bool brief = n.downs || n.busy > .5f, sale = !cut && left > 0; const TextStyle b = mid_t(fade(pal::white, k)), s = mid_t(fade(pal::soft, k)), q = num(mid_t(fade(sale && left < 20 ? pal::amber : pal::white, k)));
        const std::string some = cut ? brief ? "locked" : "breakers locked" : strf(brief ? "%d/%d" : "%d of %d breakers", on, CIRCUITS), time = cut ? clock_text(-w.blackout_t) : sale ? clock_text(left) : ""; const std::string_view first = cut ? "Blackout" : "", tag = sale && !brief ? "Flash Sale" : "";
        const f32 all = 38 + (first.empty() ? 0 : text_w(b, first) + 18) + text_w(cut ? s : b, some) + (time.empty() ? 0 : 18 + text_w(q, time)) + (sale ? 34 + (tag.empty() ? 0 : text_w(s, tag) + 10) : 0), my = y + 13; f32 e = x - all * .5f; shade(d, {e, my - 13, all, 26}, k, 60); group(c, k);
        icon(d, "bolt", around({e + 13, my}, 30, 30), fade(ink::amber, k), .7f); e += 38; if (!first.empty()) e += text_mid(d, b, {e, my}, first) + 18; e += text_mid(d, cut ? s : b, {e, my}, some) + 18;
        if (sale) { icon(d, "vc_tag", around({e + 12, my}, 25, 25), fade(ink::amber, k), .7f); e += 34; if (!tag.empty()) e += text_mid(d, s, {e, my}, tag) + 10; }
        if (!time.empty()) text_mid(d, q, {e, my}, time); }
    k = show(c, HudState::Won, w.phase == Phase::Victory && !w.over && !h.tab, 9, 12); if (k > .02f) { shade(d, {x - 140, y, 280, 80}, k, 80); group(c, k); text(d, big(fade(pal::white, k), 0), {x, y}, "Shift complete"); text(d, num(mid_t(fade(pal::soft, k), 0)), {x, y + 52}, clock_text(w.timer)); }
}

// ---- things that come and go ----
static void slots(Ctx& c, const Layout& l) {                // what is in the pockets: for two seconds after switching or picking something up, and between waves
    HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; HudState::Had now{}; for (int i = 0; i < 2; i++) { now.gun[i] = p.weapons[i].id; now.tier[i] = p.weapons[i].tier; now.call[i] = p.callins[i]; } now.cur = p.cur; now.frags = p.frags; now.claymores = p.claymores; now.sentries = p.sentries; now.smokes = p.smokes;
    h.slots_t += c.dt; h.callin_t += c.dt; if (h.has_last) { const auto& o = h.had; if (o.cur != now.cur || o.gun[0] != now.gun[0] || o.gun[1] != now.gun[1] || o.tier[0] != now.tier[0] || o.tier[1] != now.tier[1] || o.frags != now.frags || o.claymores != now.claymores || o.sentries != now.sentries || o.smokes != now.smokes) h.slots_t = 0; for (int i = 0; i < 2; i++) if (o.call[i] != now.call[i] && now.call[i] != CallinId::None) h.callin_t = 0; } h.had = now; h.has_last = true;
    const bool fight = c.s.wave.phase == Phase::Fight && !h.tab; const f32 a = show(c, HudState::Slots, (h.tab || (!l.all && (h.slots_t < 2.f || (!fight && h.prep_t < 6)))) && p.can_fight() && p.reviving < 0, 16, 6); if (a < .02f) return;
    const auto bag = bag_of(p); bool gear = false; for (auto& o : bag) gear |= o.on; auto on = [&](int i) { return i < 2 ? !gear && p.cur == i : bag[(size_t)i - 2].on; }; const int n = bag.back().n > 0 || bag.back().on ? 6 : 5; const f32 step = 118, y = c.H - lerpf(l.slots, 84, h.tab_k), x0 = c.W * .5f - (n - 1) * .5f * step; f32 x = x0; const Rect& ask = h.prompt_box; const f32 free = ask.w > 0 ? 1 - h.vis[HudState::Prompt] : 1.f, row = ask.y < y + 50 && ask.y + ask.h > y - 24 ? free : 1.f, word = ask.y < y - 26 && ask.y + ask.h > y - 50 ? free : 1.f;      /* two or three friends on the floor lift this row into the prompt: the prompt is more important */ Group g(d); shade(d, {x - 30, y - 16, (n - 1) * step + 60, 56}, .9f, 70); group(c, a);
    for (int i = 0; i < n; i++, x += step) { const f32 k = h.slot[i] = damp(h.slot[i], on(i) ? 1.f : 0.f, 18, c.dt); const Color q = rgba(0xF2F4F3, lerpf(.58f, 1.f, k));
        if (i < 2) { const WeaponSlot& s = p.weapons[i]; if (s.id == WeaponId::None) ui_rect(d, around({x, y}, 15, 2.5f), rgba(0xffffff, .3f)); else weapon_icon(d, s.id, around({x, y}, 94, 40), q, .6f); }
        else { const Pouch& o = bag[(size_t)i - 2]; const int n = o.n; const Color t = n ? q : rgba(0xffffff, .28f); icon(d, o.icon, around({x - 11, y}, 36, 36), t, .6f); text_mid(d, small(t), {x + 13, y + 7}, Str("%d", n)); }
        if (!fight) text_mid(d, small(rgba(0xF2F4F3, lerpf(.55f, 1.f, k)), 0), {x, y + 37}, key_label(key_for(c.cfg, i > 1 ? bag[(size_t)i - 2].act : i ? "weapon2" : "weapon1")));
        if (k > .02f) ui_rect(d, around({x, y + (fight ? 31.f : 55.f)}, 34 * k, 3), pal::amber); }
    const WeaponSlot& q = p.held(); const Rect& news = h.said_box; const f32 nx = x0 + (p.cur ? step : 0.f); const bool under = news.w > 0 && y - 24 > news.y && y - 52 < news.y + news.h && nx + 100 > news.x && nx - 100 < news.x + news.w;      /* a message comes in where the name of the gun stands: the name goes */ const f32 name = show(c, HudState::Kind, !h.full && !under, 9, 20) * (gear ? 0.f : word * smooth01((2.f - h.slots_t) / .3f)); if (q.id != WeaponId::None && name > .02f) { std::string t = weapon_kind(q.id); if (q.tier) t += std::string(" ") + tier_name(q.tier); text_mid(d, small(fade(pal::white, name), 0), {x0 + (p.cur ? step : 0.f), y - 38}, t); }
    g.end({c.W * .5f, c.H}, 1, {0, 14 * (1 - a)}, a * row);
}
static void callins(Ctx& c, const Layout& l) {              // only the ones in the pocket, between waves and for a moment after getting one
    HudState& h = c.h; const Player& p = c.p; const f32 a = show(c, HudState::Callins, p.can_fight() && p.reviving < 0 && (h.tab || (!l.all && (c.s.wave.phase != Phase::Fight || h.callin_t < 3.f || p.marking)))); if (a < .02f) return;
    const vec2 at{lerpf(l.calls.x, c.W - EDGE, h.tab_k), lerpf(l.calls.y, c.H - 178, h.tab_k)}; f32 x = at.x - 20; Group g(c.d); for (int i = 1; i >= 0; i--) { const CallinId id = p.callins[i]; if (id == CallinId::None || id >= CallinId::COUNT) continue; shade(c.d, around({x, at.y + 12}, 20, 40), .8f, 40); icon(c.d, CALLINS[(int)id].icon, around({x, at.y}, 42, 42), pal::white, .7f); text_mid(c.d, small(pal::soft, 0), {x, at.y + 37}, key_label(key_for(c.cfg, i ? "callin_e" : "callin_q"))); x -= 74; } g.end({}, 1, {}, a);
}
static void lamps(Ctx& c, const Layout& l) {                // four light tubes, only while something is dark
    bool bad = false; for (auto& q : c.s.circuits) bad |= q.state != CircuitState::On; const f32 a = show(c, HudState::Lamps, bad); if (a < .02f) return;
    const f32 col = 47; for (int i = 0; i < CIRCUITS; i++) { const Circuit& q = c.s.circuits[i]; const f32 on = q.state == CircuitState::On ? 1.f : q.state == CircuitState::Off ? 0.f : (std::sin(c.h.time * 31.0) + std::sin(c.h.time * 17.3 + 1.7) > -.3 ? .9f : .15f), k = c.h.lamp[i] = damp(c.h.lamp[i], on, 28, c.dt); const Rect t{l.lamps.x + (i - 2) * col + 5, l.lamps.y, col - 10, 5}; if (k > .05f) soft_box(c.d, t, 9, rgba(0xFFF0C4, .4f * k * a)); ui_round(c.d, inset(t, -1.5f), 4, rgba(0x000000, .5f * a)); ui_round(c.d, t, 2.5f, fade(mix(rgba(0x6E5B2E), rgba(0xFFF3D2), k), a)); }
}
static void place(Ctx& c, const Layout& l) {                // where you are: the store at the start, a department when you walk into it
    HudState& h = c.h; h.start_t += c.dt; h.zone_t += c.dt; const int z = c.s.map ? (int)c.s.map->zone_at(c.p.body.pos) : -1; if (z != h.zone_new) { h.zone_new = z; h.still_t = 0; } h.still_t += c.dt; if (h.zone == -2) h.zone = z; if (h.still_t > .5f && z != h.zone) { h.zone = z; h.zone_t = 0; }
    const bool start = h.start_t < 4.f, tight = c.W < 1500 && h.vis[HudState::Card] > .02f;      /* on a 4:3 screen the row of the next wave reaches over here */ const f32 a = show(c, HudState::Place, !tight && (start || (h.zone_t < 2.f && !h.full && h.zone >= 0 && h.zone < (int)Zone::COUNT)), 9, 5); if (a < .02f) return; const f32 x = l.place.x, y = l.place.y;
    if (start || h.zone_t > 90) { shade(c.d, {x, y, 160, 48}, a); text(c.d, mid_t(fade(pal::white, a)), {x, y}, places(c.s).title); text(c.d, small(fade(pal::soft, a)), {x, y + 34}, player_count(c.s) > 1 ? "Team survival" : "Solo survival"); } else if (h.zone >= 0 && h.zone < (int)Zone::COUNT) { const TextStyle t = mid_t(fade(pal::white, a)); const char* where = area_name(c.s, (Zone)h.zone, c.p.body.pos.y); const Rect r{x, y, text_w(t, where) + 24, 24}; for (const Rect& q : h.fixed_was) if (q.x > x + 40 && q.x < r.x + r.w && q.y < r.y + r.h && q.y + q.h > r.y) return; shade(c.d, {x, y, 120, 22}, a); text(c.d, t, {x, y}, where); }      // on a narrow screen the news in the middle reach as far as this
}
static void message(Ctx& c, const Layout& l, bool prompt) {
    HudState& h = c.h; h.msg_t += c.dt; if (const int i = c.p.reviving; i >= 0 && i < SIM_PLAYERS) { const std::string old = says("%s is down", c.s.players[i].name); std::erase_if(h.queue, [&](const HudState::Msg& q) { return q.text == old; }); if (h.msg.text == old) h.msg_t = std::max(h.msg_t, 2.2f); }      // you are with them already
    for (size_t i = 0; i < h.queue.size();) { auto& q = h.queue[i]; q.wait += c.dt; if (q.wait > (q.rank >= 2 ? 8.f : q.rank ? 3.5f : 1.f)) h.queue.erase(h.queue.begin() + (long)i); else i++; }
    int best = -1; for (int i = 0; i < (int)h.queue.size(); i++) if ((!prompt || h.queue[(size_t)i].rank >= 2) && (best < 0 || h.queue[(size_t)i].rank > h.queue[(size_t)best].rank)) best = i;
    if (best >= 0 && (h.msg_t > 2.6f || (h.queue[(size_t)best].rank > h.msg.rank && h.msg_t > .6f))) { const HudState::Msg& q = h.queue[(size_t)best]; if (q.rank > 2 || h.words + 1 + std::count(q.text.begin(), q.text.end(), ' ') <= 32) { h.msg = q; h.queue.erase(h.queue.begin() + best); h.msg_t = 0; h.msg_high = false; } }      // only danger comes in while the screen is full; what is not worth waiting for is forgotten
    f32 a = smooth01(h.msg_t / .12f) * (1.f - smooth01((h.msg_t - 2.2f) / .35f)); h.said_box = {}; if (a < .02f || h.msg.text.empty()) return;
    TextStyle t = mid_t(fade(pal::white, a)); const bool sign = h.msg.icon && h.msg.rank == 3; const f32 iw = sign ? 41.f : 0.f, w = std::min(text_w(t, h.msg.text), c.W * .5f) + iw; f32 y = over_out(c, c.H - l.say, 42), x = c.W * .5f - w * .5f; if (const Rect& q = h.down_box; q.w > 0 && c.p.stance == Stance::Downed && y + 20 > q.y && y - 20 < q.y + q.h && x < q.x + q.w) x = q.x + q.w + 16;      /* beside your own sign */ if (const Rect& q = h.prompt_box; q.w > 0 && y + 20 > q.y && y - 20 < q.y + q.h && x < q.x + q.w) h.msg_high = true; if (h.reload_top > 0 && !h.msg_high && y + 14 > h.reload_top && y - 14 < h.reload_top + 28) y = h.reload_top + 48; if (h.msg_high && h.prompt_top > 0) { y = h.prompt_top - 26; x = std::min(x, c.W * .5f - 56 - w); if (h.reload_top > 0 && h.reload_y < 80) { a *= 1 - h.vis[HudState::Reload]; t.color = fade(pal::white, a); } }      /* and above the prompt, left of the gun like it */ h.said_box = {x, y - 20, w, 40}; shade(c.d, {x, y - 13, w, 26}, 1.25f * a, 60); group(c, a); if (sign) icon(c.d, h.msg.icon, around({x + 14, y}, 30, 30), fade(h.msg.color, a), .7f); text_fit(c.d, t, {x + iw, y}, w - iw + 1, h.msg.text);
}
std::string prompt_note(const Ctx& c, int target) {
    constexpr int ENEMY = 3000, PICKUP = 4000; if (target >= ENEMY && target < ENEMY + MAX_ENEMIES) { const Enemy& e = c.s.enemies[(size_t)(target - ENEMY)]; return e.state == EState::Knocked && e.team == TEAM_PLAYERS ? "It works only once." : ""; }
    const bool machine = target >= 0 && target < (int)c.s.interacts.size() && c.s.interacts[(size_t)target].kind == Interact::Vending && c.s.interacts[(size_t)target].cooldown <= 0, can = target >= PICKUP && target < PICKUP + MAX_PICKUPS && c.s.pickups[target - PICKUP].kind == PickupKind::Drink;
    if (machine || can) return c.h.drank ? "" : "Free. Run faster, jump twice as high.";      // $2.49 stands on the machine. Whoever has had one knows it
    if (target < PICKUP || target >= PICKUP + MAX_PICKUPS) return {}; const Pickup& q = c.s.pickups[target - PICKUP]; const WeaponSlot (&w)[2] = c.p.weapons; if (q.kind != PickupKind::Gun || w[0].id == WeaponId::None || w[1].id == WeaponId::None || w[0].id == q.gun.id || w[1].id == q.gun.id) return {};      // room for it, or the same gun in better shape
    std::string k = weapon_kind(c.p.held().id); if (k.empty()) return {}; k[0] = (char)std::tolower((unsigned char)k[0]); return "Your " + k + " stays here";
}
static bool prompts(Ctx& c) {
    HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; const f32 x = c.W * .5f, my = c.H * .5f, y = my + 112; std::string now; int target = p.reviving >= 0 || p.marking || p.stance == Stance::Downed ? -1 : sim_use_target(c.s, c.me, &now); if (target < 0) now.clear(); if (!now.empty()) { h.prompt = now; h.prompt_more = prompt_note(c, target); }
    const WeaponSlot& g = p.held(); const int size = weapon_mag_size(g); const bool busy = p.act == Act::Reload || p.act == Act::ReloadEmpty || p.act == Act::ShellIn, dry = size > 0 && p.can_fight() && p.reviving < 0 && !busy && !p.marking && g.mag <= size / 6 && c.s.wave.phase == Phase::Fight;
    const bool fight = c.s.wave.phase == Phase::Fight; bool ladder = false; if (const std::string l = ladder_prompt(c, !now.empty() || dry || p.marking || p.reviving >= 0 || (fight && h.full)); !l.empty()) { h.prompt = now = l; h.prompt_more.clear(); ladder = true; }
    h.told = c.s.wave.blackout && c.s.wave.blackout_t < 0 && target >= 0 && target < (int)c.s.interacts.size() && c.s.interacts[(size_t)target].kind == Interact::Breaker;
    Rect mark; if (p.marking) { const std::string key = key_label(key_for(c.cfg, "fire")); const TextStyle t = mid_t(); const f32 k = key_cap_w(key, 33), w = text_w(t, "Mark the target"), l = clear_of_gun(x, w + 14 + k) - (w + 14 + k) * .5f; shade(d, {l, y - 14, w + 14 + k, 28}, .9f, 50); group(c, 1); text_mid(d, t, {l, y}, "Mark the target"); key_cap(d, {l + w + 14 + k * .5f, y}, key, 33); mark = {l, y - 22, w + 14 + k, 44}; }
    f32 a = show(c, HudState::Prompt, !now.empty(), 20, 14); h.prompt_box = mark; if (mark.w > 0) h.prompt_top = mark.y; if (a > .02f && !h.prompt.empty()) { const TextStyle t = mid_t(fade(h.prompt.find(" F ") == std::string::npos && h.prompt[0] != '^' ? mix(pal::soft, pal::white, .6f) : pal::white, a), 0); const f32 w = key_text_w(t, h.prompt, c.cfg), px = clear_of_gun(x, w); h.prompt_box = {px - w * .5f, y - 22, w, 44}; h.prompt_top = y - 22; shade(d, {px - w * .5f, y - 14, w, 28}, 1.45f * a, 56); group(c, a); key_text(d, t, {px, y}, h.prompt, c.cfg, p.use_target >= 0 && p.use_t > 0 ? p.use_t : h.prompt.rfind("Hold", 0) == 0 ? 0.f : -1.f);
        if (const f32 a2 = a * show(c, HudState::More, !h.full, 9, 9); a2 > .02f && !h.prompt_more.empty()) { const f32 a = a2; const TextStyle u = small(fade(pal::soft, a), 0); const f32 uw = text_w(u, h.prompt_more); shade(d, {px - uw * .5f, y + 24, uw, 22}, 1.2f * a, 46); text_mid(d, u, {px, y + 36}, h.prompt_more); h.prompt_box.h += 32; } }
    a = show(c, HudState::Reload, dry && now.empty(), 14, 14);
    if (a < .05f) h.reload_y = h.said_box.w > 0 && h.said_box.y < my + 92 && h.said_box.y + h.said_box.h > my + 60 ? 112.f : 76.f; h.reload_top = 0;      /* a message that stands there already keeps its place: then below it, where a prompt would be */
    if (a > .03f) { const f32 r = my + h.reload_y; h.reload_top = r - 14; if (g.reserve == 0) { if (g.mag == 0) text_mid(d, small(fade(ink::red, a), 0), {clear_of_gun(x, text_w(small(), "No ammo")), r}, "No ammo"); } else { const std::string key = key_label(key_for(c.cfg, "reload")); const f32 k = key_cap_w(key, 27), w = text_w(small(), "Reload"), l = clear_of_gun(x, k + 10 + w) - (k + 10 + w) * .5f; key_cap(d, {l + k * .5f, r}, key, 27, face(a)); text_mid(d, small(fade(pal::white, a)), {l + k + 10, r}, "Reload"); } }
    if (p.cook > 0) { const f32 left = sat(1.f - p.cook / FRAG_FUSE_S); ring(d, {x, my}, 27, 3.5f, left, left < .35f ? ink::red : pal::white, rgba(0x000000, .3f)); }
    return !now.empty() && (fight || !ladder);              // in a break the next wave and the list of keys stay while somebody walks past a ladder
}
// The same ring your friends see over you, and two short lines. Left of the gun like everything under the crosshair: while you aim the pistol stands in the middle. In "Nothing but the gun" the number on it stands out to the left then.
static std::string more_kills(const Player& p) {            // two the first time in a wave, one more every time after that
    static const char* N[] = {"", "One", "Two", "Three", "Four", "Five"}; const int all = stand_kills(p.falls), left = std::clamp((int)std::ceil((1.f - p.redeem) * (f32)all - 1e-2f), 1, all);
    return std::string(N[left]) + (left == all ? " kills save you" : left == 1 ? " more kill" : " more kills");
}
void down_sign(Ctx& c, f32 a, f32 left) {
    Group whole(c.d); HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; const Player* by = nullptr; for (int i = 0; i < SIM_PLAYERS; i++) if (i != c.me && c.s.players[i].active && c.s.players[i].reviving == c.me) by = &c.s.players[i]; h.alone_t = sim_nobody_to_shoot(c.s, c.me) ? h.alone_t + c.dt : 0; const bool rest = c.s.wave.phase != Phase::Fight || h.alone_t > 1.5f;
    bool friend_up = false; for (int i = 0; i < SIM_PLAYERS; i++) friend_up |= i != c.me && c.s.players[i].active && c.s.players[i].can_fight();
    const bool self = p.second_wind && !by, using_it = self && p.use_target >= 0 && p.use_t > 0; constexpr f32 R = 44; const f32 y = c.H * .5f + 132, end = c.W * .5f - (c.cfg.hud_style == 2 ? 184.f : 74.f), lead = 2 * R + 22;
    const TextStyle t1 = med(36, fade(pal::white, a)), t2 = med(30, fade(mix(pal::soft, pal::white, .6f), a), self ? 0 : -1); const std::string one = by ? std::string(by->name) : "You're down", two = by ? "is helping you" : self ? "Hold F to get back up" : rest ? "Getting back up" : !c.s.two_kills ? (friend_up ? "Wait for help" : "Hold out until the wave ends") : more_kills(p); const bool pips = !by && !self && !rest && c.s.two_kills; constexpr f32 PIP = 30;
    const f32 w2 = self ? key_text_w(t2, two, c.cfg) : text_w(t2, two) + (pips ? 12 + stand_kills(p.falls) * PIP : 0.f), w1 = std::min(text_w(t1, one), end - lead - 40), w = std::max(w1, w2), l = std::max(end - w, left + lead), dy = two.empty() ? 0.f : 21.f; shade(d, {l - lead, y - 40, lead + w, 80}, a, 80); group(c, a);
    {   const vec2 m{l - 22 - R, y}; ui_round(d, around(m, 2 * R, 2 * R), R, rgba(0x0C0F10, .6f * a));
        if (by || using_it) { ui_arc(d, m, R, 3, 0, TAU, rgba(0xffffff, .35f * a)); ui_arc(d, m, R, 10, 0, TAU * std::max(.01f, by ? sat(p.revive_t) : p.use_t), rgba(0xffffff, a)); } else time_ring(d, m, R, 6, p.bleed / down_s(c.s), ink::red, a); text_mid(d, big(fade(pal::white, a), 0), m, Str("%d", (int)std::ceil(p.bleed))); }
    text_fit(d, t1, {l, y - dy}, w1 + 1, one); if (self) key_text(d, t2, {l + w2 * .5f, y + dy}, two, c.cfg, using_it ? p.use_t : 0.f); else if (!two.empty()) text_mid(d, t2, {l, y + dy}, two);
    if (pips) for (int k = 0, n = stand_kills(p.falls); k < n; k++) { const Rect b{l + w2 - (f32)(n - k) * PIP + 6, y + dy - 5, PIP - 6, 10}; const f32 full = sat(p.redeem * (f32)n - (f32)k); ui_round(d, b, 5, rgba(0xffffff, .38f * a)); if (full > .02f) ui_round(d, {b.x, b.y, std::max(10.f, b.w * full), b.h}, 5, rgba(0xffffff, a)); }      // one mark for every kill
    h.down_box = {l - lead - 8, y - 56, lead + w + 16, 112};
    // "One corner" and "Everything" have a column on the left that reaches up to this height on a narrow screen or with a large display: then the sign gets smaller instead of lying on it
    const f32 column = c.cfg.hud_style == 5 || c.cfg.hud_style == 6 ? 293.f : 0.f, need = end - h.down_box.x, room = end - column;
    if (column > 0 && need > room) { const f32 k = std::max(.6f, room / need); whole.end({end, y}, k); Rect& b = h.down_box; b = {end + (b.x - end) * k, y + (b.y - y) * k, b.w * k, b.h * k}; }
}
static void lives(Ctx& c, const Layout& at) {               // being down, being helped, being out. Helping somebody else belongs to the style
    HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; const f32 x = c.W * .5f, my = c.H * .5f; const bool down = p.stance == Stance::Downed, dead = p.stance == Stance::Dead; h.down_k = damp(h.down_k, down ? 1.f : 0.f, 12, c.dt); h.dead_k = damp(h.dead_k, dead ? 1.f : 0.f, 6, c.dt);
    if (down) down_sign(c, h.down_k, at.left); else if (dead && h.dead_k > .02f) {
        const f32 a = h.dead_k, y = at.all ? std::min(my + 160, c.H - at.say - 60) : my + 160; shade(d, {x - 220, y, 440, 120}, 1.2f * a, 110); group(c, a); text(d, big(fade(pal::white, a), 0), {x, y}, "You're out"); if (!sim_lost(c.s)) text_mid(d, mid_t(fade(pal::soft, a), 0), {x, y + 64}, "Back when the wave is cleared"); int alive = 0; for (int i = 0; i < SIM_PLAYERS; i++) alive += i != c.me && c.s.players[i].alive();
        if (alive > 1) {                                    // three or four play: whose view this is, and how to change it
            const int who = watched_player(c); const std::string k1 = key_label(key_for(c.cfg, "fire")), k2 = key_label(key_for(c.cfg, "aim")), name = who >= 0 ? c.s.players[who].name : ""; const f32 w1 = key_cap_w(k1, 27), w2 = key_cap_w(k2, 27), w = text_w(small(), "Switch view"), wn = who >= 0 ? text_w(small(), "Watching") + 7 + text_w(small(), name) + 30 : 0.f; f32 l = x - (wn + w1 + w2 + w + 18) * .5f, r = y + 106;
            if (who >= 0) { const f32 k = text_mid(d, small(fade(pal::soft, a)), {l, r}, "Watching") + 7; text_mid(d, small(fade(pal::player[who], a)), {l + k, r}, name); l += wn; }
            key_cap(d, {l + w1 * .5f, r}, k1, 27, face(a)); key_cap(d, {l + w1 + 6 + w2 * .5f, r}, k2, 27, face(a)); text_mid(d, small(fade(pal::white, a)), {l + w1 + w2 + 18, r}, "Switch view"); }
    }
}

// ---- center ----
// The watching camera hangs up to 2.5 m behind the shoulder of a teammate and looks where he looks (watch_view() in client/camera.cpp): it belongs to the one whose back it is closest to
int watched_player(const Ctx& c) {
    if (!c.view || !c.view->third_person || c.p.stance != Stance::Dead) return -1;
    int best = -1; f32 least = 1.1f; const vec3 look = rotate(c.view->rot, {0, 0, -1});
    for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& q = c.s.players[i]; i != c.me && q.active && q.stance != Stance::Dead) {
        const vec3 head = q.body.pos + vec3{0, q.eye + .12f, 0}, back = dir_from_yaw_pitch(q.yaw, clampf(q.pitch, -.9f, .7f)) * -2.5f + vec3{std::cos(q.yaw), 0, -std::sin(q.yaw)} * .45f, d = c.view->eye - head; const f32 t = sat(dot(d, back) / dot(back, back)), off = length(d - back * t) + (1 - dot(look, dir_from_yaw_pitch(q.yaw, clampf(q.pitch, -.9f, .7f))));
        if (off < least) { least = off; best = i; } }
    return best;
}
static void aim_dot(UiDrawList& d, vec2 m, f32 r, f32 a) { soft_dot(d, m, r * 4, rgba(0, .55f * a)); ui_round(d, around(m, 2 * r + 5, 2 * r + 5), r + 2.5f, rgba(0, .6f * a)); ui_round(d, around(m, 2 * r, 2 * r), r, rgba(0xffffff, a)); }

void calm_draw(Ctx& c) {
    HudState& h = c.h; const Player& p = c.p; h.groups = 0; ui_words = 0; h.placed_n = 0; const HudStyle& st = HUD_STYLE[c.cfg.hud_style < HUD_CALM ? c.cfg.hud_style : 0]; const bool first = &st == HUD_STYLE, dead = p.stance == Stance::Dead; const f32 tab = h.tab_k; Now n; hud_now(c, n); h.floor_n = n.downs; h.full = h.words > (h.full ? 23 : 32); follow_enemies(c); const Layout l = st.layout(c);
    if (p.stance != Stance::Downed) h.down_box = {}; else if (h.down_box.w > 0) keep_free(h, h.down_box);      // the signs of friends make room for your own
    for (const Rect& r : {h.prompt_box, h.said_box, h.keys_box, h.shield_box, h.list_at}) if (r.w > 0) keep_free(h, inset(r, -10, -6));
    if (tab < .02f) for (const Rect& r : h.fixed) keep_free(h, inset(r, -8, -6));      // and for every text that stood on the screen a moment ago
    hang_words(h); { Group g(c.d); ui_ink = &h.hung; st.world(c, n); ui_ink = nullptr; markers_calm(c); sentry_signs(c); if (!dead) {           // in a break and while your hands are busy only a dot is left of the crosshair; it comes back when you shoot
        const f32 quiet = c.cfg.crosshair ? 0.f : l.dot > 4 && wdef(p.held().id).cls != WeaponClass::Shotgun && wdef(p.held().id).cls != WeaponClass::Launcher ? 1.f : std::max(n.busy, n.rest * (1 - sat(p.bloom * 4))); crosshair(c, 1 - (l.dot > 0 ? quiet : .45f * quiet)); if (h.cross_k > .3f) group(c, 1); if (quiet > .02f && l.dot > 0) aim_dot(c.d, {c.W * .5f, c.H * .5f}, l.dot, (l.dot > 4 ? 1 - n.busy : .8f) * (l.dot_busy ? 1 : 1 - n.busy) * quiet * std::max(h.cross_k, n.busy) * (wdef(p.held().id).spin_s > 0 ? 1.f : 1.f - smooth01(p.ads * 1.7f))); hit_marker(c); scanned(c); } g.end({}, 1, {}, 1 - tab); }
    h.fixed_was.swap(h.fixed); h.fixed.clear(); ui_ink = &h.fixed; if (tab < .98f) { Group g(c.d); if (first) { minimap_round(c, {EDGE + MAP_R, EDGE + MAP_R}, MAP_R, lerpf(1, FAINT, n.rest), false, 3); group(c, 1); } else st.panel(c, n); lamps(c, l); place(c, l); extras(c, l.extras, l.extras_to); g.end({}, 1, {}, 1 - tab); }      // the open Tab view has the big map, the power and the store name itself
    if (first || tab > .02f) { Group g(c.d); corners(c, n, false); g.end({}, 1, {}, first ? 1.f : tab); }
    slots(c, l); if (!dead) knife_sign(c, {c.W * .5f, c.H - l.slots - 62}); callins(c, l); { Group g(c.d); h.told = false; const bool use = !dead && prompts(c); shield_hint(c); news(c, n, l, use); lives(c, l); message(c, l, use); keys(c, use); voices(c, l.voices, l.mine); g.end({}, 1, {}, 1 - tab); }
    key_list(c); h.words = ui_words; if (tab > .02f) scoreboard(c); fps_line(c); ui_ink = nullptr;
}
// "All information": the moments are the same as above, but what is always there is everything there is, drawn by the style (hud_info.cpp). Its words do not count for the limits of the moment: they never change place, nobody has to look for them.
void info_draw(Ctx& c) {
    HudState& h = c.h; const Player& p = c.p; h.placed_n = 0; for (int i = 0; i < h.shown_n; i++) if (h.shown[i].what == (u8)Fact::Map && h.tab_k < .02f) keep_free(h, inset(h.shown[i].at, -8, -8));      /* the map is a picture and not a text: the signs of friends stay beside it, too */
    h.shown_n = 0; const HudStyle& st = HUD_STYLE[c.cfg.hud_style < HUD_CALM ? c.cfg.hud_style : 0]; const bool dead = p.stance == Stance::Dead; const f32 tab = h.tab_k; Now n; hud_now(c, n); Info q; hud_info(c, n, q); h.floor_n = n.downs; h.full = h.words > (h.full ? 14 : 20); follow_enemies(c); const Layout l = st.all_layout(c);
    if (p.stance != Stance::Downed) h.down_box = {}; else if (h.down_box.w > 0) keep_free(h, h.down_box); for (const Rect& r : {h.prompt_box, h.said_box, h.keys_box, h.shield_box, h.list_at}) if (r.w > 0) keep_free(h, inset(r, -10, -6)); if (tab < .02f) for (const Rect& r : h.fixed) keep_free(h, inset(r, -8, -6));
    hang_words(h); { Group g(c.d); ui_ink = &h.hung; st.world(c, n); ui_ink = nullptr; markers_calm(c); sentry_signs(c); if (!dead) {
        const f32 quiet = c.cfg.crosshair ? 0.f : l.dot > 4 && wdef(p.held().id).cls != WeaponClass::Shotgun && wdef(p.held().id).cls != WeaponClass::Launcher ? 1.f : std::max(n.busy, n.rest * (1 - sat(p.bloom * 4))); crosshair(c, 1 - (l.dot > 0 ? quiet : .45f * quiet)); if (quiet > .02f && l.dot > 0) aim_dot(c.d, {c.W * .5f, c.H * .5f}, l.dot, (l.dot > 4 ? 1 - n.busy : .8f) * (l.dot_busy ? 1 : 1 - n.busy) * quiet * std::max(h.cross_k, n.busy) * (wdef(p.held().id).spin_s > 0 ? 1.f : 1.f - smooth01(p.ads * 1.7f))); hit_marker(c); scanned(c); } g.end({}, 1, {}, 1 - tab); }
    h.fixed_was.swap(h.fixed); h.fixed.clear(); ui_ink = &h.fixed; ui_words = 0; const f32 stay = sat(1 - tab * 2.2f), come = sat(tab * 2.2f - 1.2f); if (stay > .01f) { Group g(c.d); st.all(c, n, q); g.end({}, 1, {}, stay); } h.kept_words = ui_words; h.groups = 0; ui_words = 0; if (come > .01f) { Group g(c.d); corners(c, n, false); g.end({}, 1, {}, come); }      /* one arrangement goes before the other comes */
    { Group g(c.d); slots(c, l); callins(c, l); g.end({}, 1, {}, come); } if (!dead) knife_sign(c, {c.W * .5f, c.H - l.slots - 62}); { Group g(c.d); h.told = false; const bool use = !dead && prompts(c); shield_hint(c); news(c, n, l, use); lives(c, l); message(c, l, use); keys(c, use); voices(c, l.voices, l.mine, false); g.end({}, 1, {}, 1 - tab); }
    key_list(c); h.words = ui_words; if (tab > .02f) scoreboard(c); fps_line(c); ui_ink = nullptr;
}
} // namespace bf
