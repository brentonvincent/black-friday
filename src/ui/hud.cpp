// Black Friday - heads-up display. Everything is laid out for 1920 x 1080 points and pinned to the nearest screen edge, so wide screens only get more view.
#include "ui/hud_style.h"
#include "ui/words.h"
#include "game/falls.h"
namespace bf {
HudState* hud_create() { return new HudState; }
void hud_destroy(HudState* h) { delete h; }
void hud_keys(HudState* h, bool tab, bool hints, bool light) { if (h) { h->tab = tab; h->hints = hints; h->light_key = light; } }

vec2 Lens::held(vec3 p, bool& edge, f32 mx, f32 my, f32 in) const {
    vec3 c = rotate(inv, p - eye); f32 z = -c.z; vec2 o, m{W * .5f, H * .5f}; edge = false;
    if (z > .05f) { o = m + vec2{c.x / (z * t * asp) * m.x, -c.y / (z * t) * m.y}; if (std::fabs(o.x - m.x) < m.x - mx - in && std::fabs(o.y - m.y) < m.y - my - in) return o; }
    edge = true; vec2 v{c.x, -c.y + (z < 0 ? -z * .55f : 0)}; f32 l = length(v); v = l > 1e-4f ? v * (1.f / l) : vec2{0, 1}; return m + vec2{v.x * (m.x - mx), v.y * (m.y - my)};
}

// ---- events ----
// Our robot dog, drone, sentry gun and gunship hit in the name of their owner. A mark at his crosshair would say that he did it himself. His own bullets start at his eye: whatever stands at the other end of the line of the shot, closer to it than he does, has fired it. Its picture, or nothing if it was himself.
const char* fired_by(const SimEvent& e, const Sim& s, int who) {
    if (who < 0 || who >= SIM_PLAYERS) return nullptr;
    const auto off = [&](vec3 at) { const vec3 way = e.pos - at; const f32 far = dot(way, e.dir); return far < .3f ? 1e9f : length(way - e.dir * far); }; const Player& p = s.players[who]; const f32 own = off(p.body.pos + vec3{0, p.eye, 0}); f32 best = std::min(own, .9f); const char* by = nullptr;
    for (const Enemy& q : s.enemies) if (q.active() && q.team == TEAM_PLAYERS && q.owner == who) if (const f32 k = off(q.pos + vec3{0, q.type == EnemyType::Drone ? .1f : .75f, 0}); k < best) { best = k; by = q.type == EnemyType::Sentry ? "icon_sentry" : CALLINS[(int)(q.type == EnemyType::Drone ? CallinId::Drone : CallinId::RoboDog)].icon; }
    if (!by && own > 3 && e.dir.y < -.15f) for (const ActiveCallin& c : s.callins) if (c.id == CallinId::Gunship && c.owner == who) by = CALLINS[(int)CallinId::Gunship].icon;      // from above, through a skylight
    return by;
}
static const char* const FELL = "fell";                        // Feed::by of an enemy who went over an edge: no weapon, a line and an arrow that points down
const char* HudState::Feed::name() const { return diver ? "Kamikaze" : rusher ? "Maniac" : edef(type).name; }
const char* HudState::Feed::picture() const { return diver ? "en_kamikaze" : rusher ? "en_maniac" : enemy_icon(type); }
void hud_event(HudState* h, const SimEvent& e, const Sim& s, int me) {
    if (!h || me < 0 || me >= SIM_PLAYERS) return;
    calm_event(*h, e, s, me); keys_event(*h, e, s, me);
    auto name = [&](int i) { return i >= 0 && i < SIM_PLAYERS ? s.players[i].name : ""; }; auto note = [&](std::string t, Color c, const char* ic = nullptr) { if (!h->notes.empty() && h->notes.back().text == t && h->notes.back().t < 1.5f) { h->notes.back().t = std::min(h->notes.back().t, .15f); return; } h->notes.push_back({std::move(t), c, 0, ic}); if (h->notes.size() > 3) h->notes.erase(h->notes.begin()); };
    switch (e.type) {
    case Ev::BloodHit: case Ev::ArmorHit: case Ev::ShieldHit: if ((int)e.c != me || fired_by(e, s, me)) break;
        {   h->hit_on = e.a; const u8 kind = e.type == Ev::ShieldHit || e.b == HIT_SHIELD ? HudState::Stopped : e.b == HIT_HEAD || e.b == HIT_WEAK ? HudState::Head : e.b == HIT_LEG ? HudState::Leg : e.type == Ev::ArmorHit ? HudState::Plated : HudState::Body;
            if (h->hit_t > 0 || kind > h->hit_kind) h->hit_kind = kind; h->hit_t = 0; if (kind == HudState::Plated) for (const Enemy& q : s.enemies) if (q.id == e.a && q.type == EnemyType::Tank && q.alive()) h->goal_t = std::min(h->goal_t, 6.f); } break;      // a shotgun hits with many pellets at once: the best one counts. Whoever shoots at the hull of the tank is told once more, for four seconds, where it is weak
    case Ev::Kill: { EnemyType t = (EnemyType)(e.c & 255); u8 part = (u8)(e.c >> 8 & 255); WeaponId g = (WeaponId)(e.c >> 16 & 255); if (t >= EnemyType::COUNT || g >= WeaponId::COUNT) break;
        const char* by = g == WeaponId::None && e.dir.y < -.9f && falls_on(s) ? FELL : e.a == me && h->hit_on == e.b && h->hit_t < .4f ? nullptr : fired_by(e, s, e.a); if (e.a == me && (!by || by == FELL)) { h->kill_t = 0; h->kill_head = part == HIT_HEAD || part == HIT_WEAK; }
        const Enemy* dead = nullptr; for (const Enemy& q : s.enemies) if ((int)q.id == e.b) dead = &q; h->feed.push_back({(i8)e.a, t, g, part, 0, -1, by, dead && dead->type == t && dives(*dead), dead && dead->type == t && rushes(*dead)}); if (h->feed.size() > 6) h->feed.erase(h->feed.begin()); break; }
    case Ev::PlayerHurt: if (e.a != me) break;
        for (auto& q : h->hurt) if (q.t < .5f && length2(q.from - e.pos) < 4.f) { q.amount = std::min(60.f, q.amount + e.f); q.t = 0; q.from = e.pos; return; }
        h->hurt.push_back({e.pos, e.f, 0}); if (h->hurt.size() > 8) h->hurt.erase(h->hurt.begin()); break;
    case Ev::PlateBreak: if (e.a == me) h->plate_break_t = 0; break;
    case Ev::Melee: if (e.a == me) { if (h->knife_t > .3f) h->knife_hit = false; h->knife_t = 0; h->knife_hit |= e.b == 1; } break;
    case Ev::ShieldBlock: if (e.a == me) h->guard_hit_t = h->guard_t = 0; break;
    case Ev::ShieldBreak: if (e.a == me) { h->guard_break_t = h->guard_t = 0; note("Your shield is broken", pal::white, "shield_broken"); } break;
    case Ev::Money: if (e.a == me && (i32)e.c) { i32 v = (i32)e.c; h->money_t = 0; for (auto& q : h->pops) if (q.why == (u8)e.b && q.t < .35f && (q.amount > 0) == (v > 0) && e.b != (int)Pay::Headshot && e.b != (int)Pay::Kill) { q.amount += v; q.t = 0; return; } h->pops.push_back({v, (u8)std::clamp<int>(e.b, 0, 255), 0}); if (h->pops.size() > 4) h->pops.erase(h->pops.begin()); } break;
    case Ev::PlayerDown: break;                             // the announcer, the team list and the mark over the friend say it; a note would lie on that mark
    case Ev::PlayerRevived: if (e.a != me && *name(e.a)) note(says("%s is back up", name(e.a)), pal::good, "health"); break;
    case Ev::PlayerDead: if (e.a != me && *name(e.a)) note(says("%s is out until the wave is cleared", name(e.a)), pal::red, "health"); break;
    case Ev::PickupTaken: if (e.a != me) break;
        switch ((PickupKind)e.b) { case PickupKind::Ammo: note(rounds_text(e, s, me), pal::white, "ammo"); break; case PickupKind::Plate: note("Armor plate", pal::white, "plate"); break; case PickupKind::Bolt: note("Bolt recovered", pal::white, "ammo"); break; case PickupKind::Gun: break;       /* its name comes up over the ammo */ case PickupKind::Medicine: note("Medicine", pal::white, "pills"); break; case PickupKind::Drink: note("Rush Hour", pal::amber, "drink"); break; case PickupKind::Shield: note("Riot shield", pal::white, "shield"); h->guard_t = 0; break; default: break; } break;
    case Ev::Denied: if (e.a == me && *deny_text((Deny)e.b)) note(deny_text((Deny)e.b), pal::red); break;
    case Ev::Announce: h->line = e.c < (u32)Line::COUNT ? (Line)e.c : Line::None; h->line_t = 0; if (h->line == Line::PrepStart && !theme().lines.empty()) h->joke_t = 6.4f; break;
    case Ev::WaveStart: h->wave_title = e.a; h->wave_t = 0; h->wave_clear = false; break;
    case Ev::WaveClear: h->wave_title = e.a; h->wave_t = 0; h->wave_clear = true; h->bonus = (int)e.c; break;
    case Ev::FlashSale: h->sale_t = 0; break;
    case Ev::Ping: if (e.a < 0) break; for (size_t i = 0; i < h->marks.size(); i++) if (h->marks[i].player == e.a) { h->marks.erase(h->marks.begin() + (long)i); break; }     // one ping per player
        h->marks.push_back({e.pos, (i8)e.a, e.b, 0}); break;
    default: break;
    }
}

// ---- center of the screen ----
// Half of all shots land inside the middle of the lines (weapons.cpp spreads them with a power of .65), so the crosshair shows the real gun and still stays small.
f32 cross_radius(const Ctx& c, f32 share) { f32 t = c.lens.on ? c.lens.t : std::tan(.5f); return std::max(4.f, std::tan(c.h.spread * DEG) * share / t * c.H * .5f); }
// How far a rocket's blast goes, before it is fired: a ring on the floor around the wall, the floor or the person it would meet, as wide as the blast. Pieces behind shelves are only a hint. When he stands in it himself, it is amber and says so.
static void blast_ring(Ctx& c, f32 want) {
    HudState& h = c.h; HudState::Reach& q = h.reach; const Player& p = c.p; const WeaponSlot& g = p.held(); constexpr int N = 48; if (!c.lens.on || g.id == WeaponId::None || wdef(g.id).cls != WeaponClass::Launcher) { q.k = 0; q.said = {}; return; }
    const CollisionWorld& w = c.s.world; const BlastDef& b = BLASTS[(int)(weapon_mag_size(g) > 1 ? Boom::SmallRocket : Boom::Rocket)]; const vec3 eye = c.lens.eye, dir = rotate(conj(c.lens.inv), {0, 0, -1}); const RayHit wall = w.ray(eye, dir, 130, COL_BLOCKS_BULLETS); f32 far = wall.hit ? std::max(.1f, wall.t - .1f) : 130; bool met = wall.hit;
    for (const Enemy& e : c.s.enemies) if (e.alive() && e.hostile()) { const vec3 mid = e.pos + vec3{0, e.rope_y + edef(e.type).height * .5f, 0}; const f32 wide = is_vehicle(e.type) ? 7.f : 1.6f, t = dot(mid - eye, dir); if (t < 0 || t - wide > far || length2(mid - eye - dir * t) > wide * wide) continue;
        HitShape body[8]; const int n = enemy_hit_shapes(e, body); for (int i = 0; i < n; i++) for (const f32 k : {0.f, .5f, 1.f}) { const vec3 at = body[i].a + (body[i].b - body[i].a) * k; const f32 near = dot(at - eye, dir), r = body[i].r + .12f; if (near > 0 && near < far && length2(at - eye - dir * near) < r * r) { far = near; met = true; } } }
    const vec3 from = eye + dir * far + vec3{0, .12f, 0}, me = p.body.pos + vec3{0, p.body.height * .5f, 0}; const RayHit floor = met ? w.ray(from, {0, -1, 0}, b.radius, COL_BLOCKS_MOVE) : RayHit{}; const bool ready = g.mag > 0 && p.act != Act::Reload && p.act != Act::ReloadEmpty; const bool near = met && ready && length(me - from) - .3f < b.radius && !w.blocked(from, me, COL_BLOCKS_BULLETS);
    q.close = damp(q.close, near ? 1.f : 0.f, 14, c.dt); q.k = damp(q.k, floor.hit ? want * (ready ? 1.f : .35f) : 0.f, 14, c.dt); if (floor.hit) { const vec3 at = floor.pos + vec3{0, .03f, 0}; const f32 r = std::sqrt(std::max(.2f, b.radius * b.radius - floor.t * floor.t)); if (q.k < .06f || q.r <= 0) { q.at = at; q.r = r; } else { const f32 s = 1 - std::exp(-30 * c.dt); q.at += (at - q.at) * s; q.r += (r - q.r) * s; } } if (q.k < .02f) { q.said = {}; return; }
    vec2 at[N]; bool on[N]; q.turn = (u8)(q.turn + 1); for (int i = 0; i < N; i++) { const f32 a = TAU * i / N; const vec3 v = q.at + vec3{std::sin(a) * q.r, 0, std::cos(a) * q.r}; on[i] = c.lens.at(v, at[i]); if (on[i] && (i & 1) == (q.turn & 1)) q.edge[i] = damp(q.edge[i], w.blocked(eye, v + vec3{0, .06f, 0}, COL_BLOCKS_SIGHT) ? .16f : 1.f, 16, c.dt * 2); }
    const Color k = mix(rgba(0xF4F7F6), pal::amber, q.close); for (int pass = 0; pass < 2; pass++) for (int i = 0; i < N; i++) { const int j = (i + 1) % N; if (!on[i] || !on[j] || std::fabs(at[i].x - at[j].x) + std::fabs(at[i].y - at[j].y) > c.W) continue; const f32 a = q.k * .5f * (q.edge[i] + q.edge[j]) * lerpf(.62f, .95f, q.close); ui_line(c.d, at[i], at[j], pass ? 2.2f : 4.4f, pass ? fade(k, a) : rgba(0, .32f * a)); }
    q.said = {}; if (const f32 a = q.close * want; a > .03f) { q.said = around({c.W * .5f, c.H * .5f - 58}, 110, 22); text_mid(c.d, tx(Font::Medium, 23, fade(pal::amber, a), 0, .8f), mid(q.said), "Too close"); }
}
void crosshair(Ctx& c, f32 strength) {
    HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; const WeaponDef& w = wdef(p.held().id); vec2 m{c.W * .5f, c.H * .5f}; if (c.cfg.crosshair == 3) return;
    bool busy = p.act == Act::Medkit || p.act == Act::Use || p.act == Act::Revive || p.act == Act::Inspect; f32 speed = std::sqrt(p.body.vel.x * p.body.vel.x + p.body.vel.z * p.body.vel.z), want = !p.can_fight() && p.stance != Stance::Downed ? 0.f : p.marking ? 0.f : busy ? .15f : speed > 5.6f * w.move_speed && p.body.grounded && p.ads < .1f && p.stance != Stance::Slide ? .30f : 1.f;
    h.cross_k = damp(h.cross_k, want, 16, c.dt); const bool other = p.act == Act::Melee || p.act == Act::Throw || p.act == Act::ThrowSmoke || p.act == Act::Place || p.act == Act::PlaceSentry || p.act == Act::Holster || p.act == Act::Draw; blast_ring(c, other ? 0 : strength * h.cross_k); f32 k = strength * h.cross_k * (w.cls == WeaponClass::Shotgun || w.spin_s > 0 ? 1.f - .35f * p.ads : 1.f - smooth01(p.ads * 1.7f)); if (k < .02f) return;      // the circle of a shotgun stays while aiming: everybody inside it is hit. A minigun has no sights, so it keeps its cross
    h.spread = damp(h.spread, player_spread(p), 26, c.dt); f32 r = cross_radius(c, .42f); Color ink = rgba(0xF4F7F6, .95f * k), dark = rgba(0x000000, .50f * k); const f32 u = 2 * std::max(1.f, std::round(1.5f / px_size())) * px_size();      // an even number of pixels, so that the lines stand exactly in the middle
    auto bar = [&](f32 x, f32 y, f32 a, f32 b) { Rect q{std::round((m.x + x - a * .5f) / px_size()) * px_size(), std::round((m.y + y - b * .5f) / px_size()) * px_size(), a, b}; ui_rect(d, inset(q, -1), dark); return q; };
    auto dot = [&](f32 s) { Rect q = bar(0, 0, s, s); ui_rect(d, q, ink); };
    auto cross = [&](f32 gap, f32 len, f32 wide, bool top = true) { Rect q[4]; int n = 0; q[n++] = bar(-gap - len * .5f, 0, len, wide); q[n++] = bar(gap + len * .5f, 0, len, wide); q[n++] = bar(0, gap + len * .5f, wide, len); if (top) q[n++] = bar(0, -gap - len * .5f, wide, len); for (int i = 0; i < n; i++) ui_rect(d, q[i], ink); };
    if (c.cfg.crosshair == 2) { dot(4); return; }
    if (c.cfg.crosshair == 1) { cross(r + 2, 12, u); return; }
    switch (w.cls) {
    case WeaponClass::Melee: dot(4); break;
    case WeaponClass::Shotgun: { f32 q = std::max(cross_radius(c, 1.f), 18.f); for (int i = 0; i < 4; i++) { f32 a = PI * .25f + i * PI * .5f; ui_arc(d, m, q, 4.5f, a - .52f, a + .52f, dark); } for (int i = 0; i < 4; i++) { f32 a = PI * .25f + i * PI * .5f; ui_arc(d, m, q, 2.5f, a - .5f, a + .5f, ink); } dot(3); break; }
    case WeaponClass::Lmg: cross(r + 2, 14, u + .6f); dot(3); for (int i = 0; i < 4; i++) { f32 sx = i & 1 ? 1.f : -1.f, sy = i & 2 ? 1.f : -1.f, q = r + 11; ui_line(d, m + vec2{sx * q, sy * q}, m + vec2{sx * (q - 7), sy * q}, u, ink); ui_line(d, m + vec2{sx * q, sy * q}, m + vec2{sx * q, sy * (q - 7)}, u, ink); } break;
    case WeaponClass::Sniper: cross(r + 4, 20, u); break;
    case WeaponClass::Crossbow: { cross(std::max(r, 10.f) + 4, 12, u, false); for (int i = 1; i <= 2; i++) { Rect q = bar(0, 4 + i * 11.f, 16 - i * 4.f, u); ui_rect(d, q, ink); } dot(3); break; }
    case WeaponClass::Wonder: if (w.beam()) { const f32 q = r + 15; const Color red = rgba(0xFF5A3C, .95f * k); for (const f32 s : {-1.f, 1.f}) { ui_rect(d, bar(s * q, 0, 2.5f, 13), dark); ui_rect(d, bar(s * q, 0, 1.6f, 11), ink); ui_rect(d, bar(s * (q * .5f + 3), 0, q - 9, 1.6f), red); } dot(3.5f); break; }      /* the red line of a scanner between two posts */
        { Color glow = rgba(0x8FE3F2, .95f * k); f32 a0 = (f32)std::fmod(h.time * .5, 1.0) * TAU / 3; for (int i = 0; i < 3; i++) { f32 a = a0 + i * TAU / 3; ui_arc(d, m, r + 12, 5, a - .72f, a + .72f, dark); ui_arc(d, m, r + 12, 2.5f, a - .7f, a + .7f, glow); } dot(4); break; }
    case WeaponClass::Launcher: {                           // two arrow heads under the point the rocket flies to
        Color own = mix(ink, fade(pal::amber, .95f * k), h.reach.close); for (int pass = 0; pass < 2; pass++) for (int i = 0; i < 2; i++) { const f32 y = 9 + 10.f * i, x = 11 + 5.f * i; const Color q = pass ? own : dark; const f32 t = pass ? u : u + 2; ui_line(d, m + vec2{0, y}, m + vec2{-x, y + x * .72f}, t, q); ui_line(d, m + vec2{0, y}, m + vec2{x, y + x * .72f}, t, q); }
        ink = own; for (const f32 s : {-1.f, 1.f}) ui_rect(d, bar(s * 24, 0, 12, u), ink); dot(3.5f); break; }
    case WeaponClass::Pistol: cross(r + 3, 10, u); dot(2.5f); break;
    default: cross(r + 2, 12, u); dot(2.5f); break;
    }
}
// What a shot did, at a glance and in every style. Body: four short white strokes. Leg: only the two lower ones. Head: gold, twice as big, four wedges that point at the middle and a ring that runs outward. Stopped by a shield: short and gray. Dead: the same shape in red.
void hit_marker(Ctx& c) {
    HudState& h = c.h; UiDrawList& d = c.d; const vec2 m{c.W * .5f, c.H * .5f}; h.hit_t += c.dt; h.kill_t += c.dt; const bool kill = h.kill_t < .5f, head = kill ? h.kill_head : h.hit_kind == HudState::Head, calm = c.cfg.hud_style < HUD_FULL; const f32 t = kill ? h.kill_t : h.hit_t, life = kill ? .5f : head ? .42f : calm ? .22f : .28f; if (t > life) return;
    const f32 a = 1 - smooth01((t - life * .45f) / (life * .55f)), pop = 1 - ease_out(t / .1f); const Color gold = rgba(0xFFC93C), red = rgba(0xFF3B2E), k = fade(kill ? red : head ? gold : h.hit_kind == HudState::Stopped ? pal::dim : h.hit_kind == HudState::Plated && !calm ? rgba(0x9CCBEF) : pal::white, a); auto way = [](int i) { return vec2{i & 1 ? .7071f : -.7071f, i & 2 ? .7071f : -.7071f}; };
    if (head) {
        const f32 r0 = 11 + 7 * pop, r1 = r0 + 19; for (int pass = 0; pass < 2; pass++) for (int i = 0; i < 4; i++) { const vec2 v = way(i), n{-v.y, v.x}; const f32 o = pass ? 0.f : 1.6f; const vec2 q[3] = {m + v * (r0 - 2.5f * o), m + v * (r1 + o) + n * (4.4f + o), m + v * (r1 + o) - n * (4.4f + o)}; poly(d, q, pass ? k : rgba(0, .5f * a)); }
        const f32 u = sat(t / .26f); if (u < 1) { ui_arc(d, m, 15 + 25 * ease_out(u), 4, 0, TAU, rgba(0, .3f * (1 - u))); ui_arc(d, m, 15 + 25 * ease_out(u), 2.2f, 0, TAU, fade(gold, .9f * (1 - u))); } return; }
    const bool leg = !kill && h.hit_kind == HudState::Leg, stopped = !kill && h.hit_kind == HudState::Stopped; const f32 r0 = (calm ? 7.f : 8.f) + pop * 4, len = kill ? 12.f : stopped ? 5.f : leg ? 10.f : calm ? 7.f : 9.f, w = kill ? 3.f : calm ? 2.f : 2.4f;
    for (int pass = 0; pass < 2; pass++) for (int i = leg ? 2 : 0; i < 4; i++) { const vec2 v = way(i); const f32 o = pass ? 0.f : 1.f; ui_line(d, m + v * (r0 - o), m + v * (r0 + len + o), w + 2 * o, pass ? k : rgba(0, .5f * a)); }
    if (!calm && !kill && h.hit_kind == HudState::Plated) icon(d, "plate", around(m + vec2{26, -24}, 15, 15), k, .6f); else if (!calm && stopped) icon(d, "shield", around(m + vec2{26, -24}, 16, 16), k, .6f);
}
// The knife: its picture for a moment, whenever he has used it; with a small push when it met somebody.
void knife_sign(Ctx& c, vec2 at) {
    HudState& h = c.h; h.knife_t += c.dt; const f32 t = h.knife_t, a = smooth01(t / .05f) * (1 - smooth01((t - .5f) / .3f)); if (a < .02f || !c.p.can_fight()) return; const f32 s = 46 * (h.knife_hit ? 1 + .22f * (1 - ease_out(t / .22f)) : 1); soft_oval(c.d, at, 70, 44, rgba(0, .4f * a)); icon(c.d, "knife", around(at, s, s), fade(h.knife_hit ? pal::white : rgba(0xDDE2E0), a), .7f);
}
// A specialist's scanner has found him: amber waves come in from where the man with the scanner stands. Who follows them can get rid of him first.
void scanned(Ctx& c) {
    HudState& h = c.h; h.ping_t += c.dt; h.ping_said += c.dt; constexpr f32 LIFE = 2.1f; const vec3 to = h.ping_from - c.p.body.pos; if (h.ping_t > LIFE || to.x * to.x + to.z * to.z < .25f) return; f32 yaw = c.p.yaw; if (c.lens.on) { const vec3 f = rotate(conj(c.lens.inv), {0, 0, -1}); if (f.x * f.x + f.z * f.z > .01f) yaw = yaw_from_dir(f); }
    const vec2 m{c.W * .5f, c.H * .5f}; const f32 dir = wrap_pi(yaw - yaw_from_dir(to)); for (int i = 0; i < 3; i++) { const f32 t = h.ping_t - i * .14f, a = t < 0 ? 0.f : (t < 1.f ? smooth01(t / .1f) * (1 - smooth01((t - .3f) / .55f)) : smooth01((t - 1) / .1f) * (1 - smooth01((t - 1.3f) / .55f))), r = 158.f - i * 15; if (a < .02f) continue; ui_arc(c.d, m, r, 5, dir - .24f, dir + .24f, rgba(0, .35f * a)); ui_arc(c.d, m, r, 3, dir - .23f, dir + .23f, rgba(0xF6CE46, .95f * a)); }
}
static void damage_arcs(Ctx& c) {
    HudState& h = c.h; vec2 m{c.W * .5f, c.H * .5f}; f32 yaw = c.p.yaw; if (c.lens.on) { vec3 f = rotate(conj(c.lens.inv), {0, 0, -1}); yaw = yaw_from_dir(f); }
    for (size_t i = 0; i < h.hurt.size();) { auto& q = h.hurt[i]; q.t += c.dt; if (q.t > 1.5f) { h.hurt.erase(h.hurt.begin() + (long)i); continue; } i++;
        f32 a = (1.f - smooth01((q.t - .5f) / 1.f)) * lerpf(.6f, 1.f, sat(q.amount / 22.f)), dir = wrap_pi(yaw - yaw_from_dir(q.from - c.p.body.pos)), big = lerpf(.75f, 1.25f, sat(q.amount / 30.f)), r = 196 - 14 * (1.f - ease_out(q.t / .14f)); if (length2(vec3{q.from.x - c.p.body.pos.x, 0, q.from.z - c.p.body.pos.z}) < .04f) { ui_arc(c.d, m, r, 6, 0, TAU, rgba(0xE5281C, .5f * a)); continue; }
        // a crescent that points at the shooter: sharp inside, fading outwards
        constexpr int N = 33; vec2 p0[N], p1[N], p2[N], p3[N]; Color none[N], line[N], body[N]; for (int k = 0; k < N; k++) { f32 u = 2.f * k / (N - 1) - 1.f, w = 1.f - u * u, q = dir + u * .42f * big; vec2 n{std::sin(q), -std::cos(q)}; p0[k] = m + n * (r - px_size()); p1[k] = m + n * r; p2[k] = m + n * (r + 1.2f + 2.6f * w); p3[k] = m + n * (r + 2.5f + 27.f * w); none[k] = rgba(0xF0261A, 0); line[k] = rgba(0xFF5644, a * std::min(1.f, w * 1.6f)); body[k] = rgba(0xF0261A, a * .78f * w); }
        strip(c.d, p0, p1, none, line); strip(c.d, p1, p2, line, body); strip(c.d, p2, p3, body, none); }
}
static void prompts(Ctx& c) {
    HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; f32 x = c.W * .5f, y = from_middle(c, 652);
    std::string now; int target = p.reviving >= 0 || p.marking || p.stance == Stance::Downed ? -1 : sim_use_target(c.s, c.me, &now); if (target < 0) now.clear();
    const WeaponSlot& g = p.held(); const int size = weapon_mag_size(g); const bool shooting = p.act == Act::Reload || p.act == Act::ReloadEmpty || p.act == Act::ShellIn, dry_soon = size > 0 && p.can_fight() && !shooting && !p.marking && g.mag <= size / 4 && (size > 1 || g.mag == 0) && c.s.wave.phase != Phase::Lobby;
    if (const std::string l = ladder_prompt(c, !now.empty() || (dry_soon && c.s.wave.phase == Phase::Fight) || p.marking || p.reviving >= 0); !l.empty()) now = l;
    h.prompt_k = damp(h.prompt_k, now.empty() ? 0.f : 1.f, now.empty() ? 16.f : 22.f, c.dt); if (!now.empty()) h.prompt = now;
    if (h.prompt_k > .02f && !h.prompt.empty()) {
        TextStyle t = tx(Font::Medium, 27, fade(pal::white, h.prompt_k), 0, .8f); bool plain = h.prompt.find(" F ") == std::string::npos && h.prompt[0] != '^'; f32 w = key_text_w(t, h.prompt, c.cfg) + 40, px = clear_of_gun(x, w); plate_back(d, around({px, y}, w, 50), .46f * h.prompt_k);
        if (plain) t.color = fade(pal::soft, h.prompt_k);
        if (!now.empty()) h.prompt_more = prompt_note(c, target); if (!h.prompt_more.empty()) { const TextStyle u = tx(Font::Medium, 22, fade(pal::soft, h.prompt_k), 0, .8f); const f32 uw = text_w(u, h.prompt_more) + 32; plate_back(d, around({px, y + 46}, uw, 34), .40f * h.prompt_k); text_mid(d, u, {px, y + 46}, h.prompt_more); }
        key_text(d, t, {px, y}, h.prompt, c.cfg, p.use_target >= 0 && p.use_t > 0 ? p.use_t : h.prompt.rfind("Hold", 0) == 0 ? 0.f : -1.f);
    }
    if (p.marking) { std::string key = key_label(key_for(c.cfg, "fire")); TextStyle t = tx(Font::Medium, 25, pal::white, -1, .8f); f32 a = key_cap_w(key, 28), w0 = text_w(t, "Point at the target, then press"), all = w0 + 12 + a, px = clear_of_gun(x, all + 44), l = px - all * .5f; plate_back(d, around({px, y}, all + 44, 48), .5f);      /* left of the ring that marks the target */ text_mid(d, t, {l, y}, "Point at the target, then press"); key_cap(d, {l + w0 + 12 + a * .5f, y}, key, 28); }
    // reload reminder: only when the magazine runs low and nothing more important is shown
    const bool low = dry_soon && now.empty();
    h.reload_k = damp(h.reload_k, low ? 1.f : 0.f, 14, c.dt); if (h.reload_k > .03f) { bool dry = g.reserve == 0; Color k = fade(dry && g.mag == 0 ? pal::red : pal::white, h.reload_k); f32 yy = c.H * .5f + clampf(cross_radius(c, wdef(g.id).cls == WeaponClass::Shotgun ? 1.f : .62f) + 44, 68, 92); if (dry) { const char* line = g.mag ? "Last rounds" : "No ammo"; text_mid(d, tx(Font::Medium, 23, k, 0, .8f), {clear_of_gun(x, text_w(tx(Font::Medium, 23), line)), yy}, line); } else { std::string key = key_label(key_for(c.cfg, "reload")); f32 a = key_cap_w(key, 25), w = text_w(tx(Font::Medium, 23), "Reload"), l = clear_of_gun(x, a + 10 + w) - (a + 10 + w) * .5f; key_cap(d, {l + a * .5f, yy}, key, 25, fade(rgba(0xE9ECEA), h.reload_k)); text_mid(d, tx(Font::Medium, 23, k, -1, .8f), {l + a + 10, yy}, "Reload"); } }
    if (p.cook > 0) { f32 left = sat(1.f - p.cook / FRAG_FUSE_S); vec2 m{x, c.H * .5f}; ring(d, m, 34, 4, left, left < .35f ? pal::red : pal::amber, rgba(0x000000, .35f)); }        // a live grenade in the hand: how long until it goes off
    f32 yy = std::max(from_middle(c, 730), h.prompt_k > .02f && !h.prompt.empty() && !h.prompt_more.empty() ? y + 82 : 0.f); if (h.down_box.w > 0) yy = std::max(yy, h.down_box.y + h.down_box.h + 14); const f32 most = c.H - 250 + std::max(0.f, 1080 - c.H) * .096f; for (size_t i = 0; i < h.notes.size();) { auto& n = h.notes[i]; if (i && yy > most && n.t <= 0) { i++; continue; }      /* no room above the announcer: it waits until the ones before it are gone */ n.t += c.dt; if (n.t > 2.4f) { h.notes.erase(h.notes.begin() + (long)i); continue; } f32 a = smooth01(n.t / .10f) * (1.f - smooth01((n.t - 2.f) / .4f)); TextStyle t = tx(Font::Medium, 23, fade(n.color, a), 0, .8f); f32 w = text_w(t, n.text), iw = n.icon ? 31.f : 0.f, l = x - (w + iw) * .5f; plate_back(d, around({x, yy}, w + iw + 32, 36), .45f * a); if (n.icon) icon(d, n.icon, around({l + 11, yy}, 22, 22), fade(n.color, a)); text_mid(d, t.a(-1), {l + iw, yy}, n.text); yy += 41 * smooth01(n.t / .12f) * (1.f - smooth01((n.t - 2.15f) / .25f)); i++; }
}
static void lives(Ctx& c) {                                 // being down, being helped, helping, being out
    HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; f32 x = c.W * .5f; bool down = p.stance == Stance::Downed, dead = p.stance == Stance::Dead;
    h.down_k = damp(h.down_k, down ? 1.f : 0.f, 12, c.dt); h.dead_k = damp(h.dead_k, dead ? 1.f : 0.f, 6, c.dt); if (!down) h.down_box = {};
    if (down) down_sign(c, h.down_k); else if (p.reviving >= 0 && p.reviving < SIM_PLAYERS) {
        const Player& q = c.s.players[p.reviving]; vec2 m{x, from_middle(c, 650)}; soft_dot(d, m, 74, rgba(0, .5f)); ring(d, m, 42, 7, p.revive_t, pal::good, rgba(0xffffff, .18f)); icon(d, "health", around(m, 34, 34), pal::white); text_mid(d, tx(Font::Medium, 25, pal::white, 0, .8f), {x, m.y + 70}, Str("Helping %s up", q.name));
    } else if (h.dead_k > .02f && dead) {
        f32 a = h.dead_k; const f32 y = from_middle(c, 706); grad_v(d, {0, c.H * .55f, c.W, c.H * .45f}, rgba(0, 0), rgba(0, .6f * a)); text_mid(d, tx(Font::Bold, 52, fade(pal::white, a), 0, .8f), {x, y}, "You're out"); if (!sim_lost(c.s)) text_mid(d, tx(Font::Medium, 26, fade(pal::soft, a), 0, .8f), {x, y + 50}, "You come back when the wave is cleared.");
        int alive = 0; for (int i = 0; i < SIM_PLAYERS; i++) alive += i != c.me && c.s.players[i].alive(); if (alive > 1) {
            const TextStyle t = tx(Font::Medium, 22, fade(pal::soft, a), -1, .8f); const int who = watched_player(c); const std::string k1 = key_label(key_for(c.cfg, "fire")), k2 = key_label(key_for(c.cfg, "aim")), name = who >= 0 ? c.s.players[who].name : ""; const f32 w1 = key_cap_w(k1, 26), w2 = key_cap_w(k2, 26), wn = who >= 0 ? text_w(t, "Watching") + 7 + text_w(t, name) + 30 : 0.f; f32 l = x - (wn + w1 + w2 + 18 + text_w(t, "Switch view")) * .5f;
            if (who >= 0) { const f32 k = text_mid(d, t, {l, y + 100}, "Watching") + 7; text_mid(d, tx(Font::Medium, 22, fade(pal::player[who], a), -1, .8f), {l + k, y + 100}, name); l += wn; }
            key_cap(d, {l + w1 * .5f, y + 100}, k1, 26, rgba(0xE9ECEA, a)); key_cap(d, {l + w1 + 6 + w2 * .5f, y + 100}, k2, 26, rgba(0xE9ECEA, a)); text_mid(d, t, {l + w1 + w2 + 18, y + 100}, "Switch view"); }
    }
}

// ---- corners ----
static void title_block(Ctx& c) {
    UiDrawList& d = c.d; bool solo = player_count(c.s) <= 1; int zone = c.s.map ? (int)c.s.map->zone_at(c.p.body.pos) : -1; TextStyle t = tx(Font::Medium, 22.5f); Str mode("%s SURVIVAL – WAVE %d", solo ? "SOLO" : "TEAM", c.wave_now);
    const char* where = zone >= 0 ? area_name(c.s, (Zone)zone, c.p.body.pos.y) : ""; const std::string name = places(c.s).store ? "VALUE CENTER" : upper(places(c.s).title); TextStyle z = tx(Font::Regular, 20.5f, pal::soft); f32 w = std::max({text_w(t, mode), text_w(t, name), text_w(z, where)}); plate_back(d, {266, 14, w + 22, *where ? 96.f : 70.f}, .46f);
    text(d, t, {276, 23}, name); text(d, t, {276, 51}, mode); if (*where) text(d, z, {276, 80}, where);
}
static void timer(Ctx& c) {
    const WaveState& w = c.s.wave; bool count = w.phase == Phase::Prep || w.phase == Phase::Victory; f32 t = count ? w.timer : w.elapsed; if (w.phase == Phase::Lobby || w.phase == Phase::Defeat) return;
    bool hot = count && t <= 10.f; Color k = hot ? mix(pal::amber, pal::white, .6f * pulse(c.h.time, 1.f)) : pal::white; TextStyle s = num(tx(Font::Medium, 43, k, 0, .6f)); std::string v = clock_text(t, t < 3600); f32 ww = text_w(s, v) + 38; plate_back(c.d, around({c.W * .5f, 42}, std::max(147.f, ww), 57), .46f); text_mid(c.d, s, {c.W * .5f, 42}, v);
}
static void money(Ctx& c) {
    HudState& h = c.h; UiDrawList& d = c.d; f32 x = c.W - 41, target = (f32)c.p.money; if (h.money < 0) h.money = target; h.money_t += c.dt;
    f32 gap = target - h.money; h.money += gap * (1.f - std::exp(-11.f * c.dt)); if (std::fabs(target - h.money) < 1.f) h.money = target;          // counts up or down quickly instead of jumping
    int v = h.money == target ? c.p.money : (int)std::lround(h.money / 10.f) * 10; bool spend = gap < -5; Color k = spend ? mix(pal::money, pal::red, .55f * sat(-gap / 200.f)) : mix(pal::money, pal::white, .5f * (1.f - smooth01(h.money_t / .35f)));
    TextStyle t = num(tx(Font::Bold, 45, k, 1, .7f)); std::string s = money_text(v); f32 w = text_w(t, s); h.money_w = damp(h.money_w, w, 18, c.dt); text(d, t, {x, 27}, s);
    f32 y = 27 + CAP * 22.5f, px = x - h.money_w - 26; static const char* WHY[] = {"", "", "Headshot", "Knife kill", "Assist", "Power restored", "Wave cleared", "Shift complete", "", "Sold", "Cash transfer", ""};
    for (size_t i = h.pops.size(); i-- > 0;) { auto& q = h.pops[i]; q.t += c.dt; if (q.t > 2.f) { h.pops.erase(h.pops.begin() + (long)i); continue; } f32 in = ease_out(q.t / .14f), a = in * (1.f - smooth01((q.t - 1.5f) / .5f)) * (1 - h.tab_k); TextStyle n = tx(Font::Bold, 28, fade(q.amount > 0 ? pal::money : rgba(0xF08A6A), a), 1, .7f); std::string m = (q.amount > 0 ? "+" : "") + money_text(q.amount); f32 xx = px + 16 * (1 - in), nw = text_mid(d, n, {xx, y}, m); const char* why = q.why < 12 && q.amount > 0 ? WHY[q.why] : ""; if (*why) text_mid(d, tx(Font::Medium, 21, fade(pal::soft, a), 1, .7f), {xx - nw - 10, y}, why); y += 35 * in; }
}
static void wave_panel(Ctx& c) {
    HudState& h = c.h; UiDrawList& d = c.d; const WaveState& w = c.s.wave; if (w.phase == Phase::Lobby) return; bool prep = w.phase == Phase::Prep, fight = w.phase == Phase::Fight; int left = w.to_spawn + w.alive; f32 r = c.W - 36; struct Row { const char* label; std::string value; Color k; }; Row rows[2]; int n = 0;
    if (h.tab_k > .98f) return;                             // the open table tells it
    Group g(d); if (fight) rows[n++] = {"Enemies:", strf("%d", left), pal::white}; else if (prep) rows[n++] = {"Next Wave:", clock_text(w.timer), pal::white}; else if (w.phase == Phase::Victory) rows[n++] = {"Next Shift:", clock_text(w.timer), pal::white};
    f32 want = 46 + n * 32.f; h.wave_h = damp(h.wave_h, want, 16, c.dt); Str head("Wave %d / %d", c.wave_now, shift_end(c.wave_now)); TextStyle a = tx(Font::Medium, 23.5f, pal::wave, 1), lab = tx(Font::Regular, 23, pal::soft, 1), val = num(tx(Font::Medium, 23.5f, pal::white, 1)); f32 wide = text_w(a, head); for (int i = 0; i < n; i++) wide = std::max(wide, text_w(val, rows[i].value) + 9 + text_w(lab, rows[i].label));
    wide = h.map.px > 0 ? std::max(wide, 151.f) : wide; glass(d, {r + 14 - wide - 30, 86, wide + 32, h.wave_h}, 3, .50f, .07f); text_mid(d, a, {r, 112}, head); for (int i = 0; i < n; i++) { f32 y = 144 + i * 32.f, vw = text_mid(d, val.c(rows[i].k), {r, y}, rows[i].value); text_mid(d, lab, {r - vw - 9, y}, rows[i].label); }
    g.end({}, 1, {}, 1 - h.tab_k);
}
static void kill_feed(Ctx& c) {
    HudState& h = c.h; UiDrawList& d = c.d; f32 y = 86 + h.wave_h + 26, r = c.W - 22; f32 dim = (1.f - (h.hints ? h.hints_k : 0)) * (1.f - h.tab_k); if (c.W < 1700 && h.wave_title > 0) dim *= 1 - smooth01(h.wave_t / .2f) * (1 - smooth01((h.wave_t - 2.8f) / .4f));      /* less room: the big words reach over here */
    for (size_t i = 0; i < h.feed.size();) { auto& q = h.feed[i]; q.t += c.dt; if (q.t > 5.5f) { h.feed.erase(h.feed.begin() + (long)i); continue; } if (q.y < 0) q.y = y + 14; q.y = damp(q.y, y, 16, c.dt); f32 a = smooth01(q.t / .12f) * (1.f - smooth01((q.t - 4.8f) / .7f)) * dim; if (h.keys_box.w > 0) a *= 1 - smooth01((q.y + 40 - h.keys_box.y) / 14); i++; y += 34; if (a < .02f) continue;
        bool mine = q.killer == c.me, player = q.killer >= 0 && q.killer < SIM_PLAYERS; const char* who = player ? c.s.players[q.killer].name : ""; TextStyle t = tx(Font::Medium, 20.5f, fade(pal::white, a), -1, .6f); f32 nw = std::min(190.f, text_w(t, who)), ew = text_w(t, q.name()), gw = 66, hw = q.part == HIT_HEAD || q.part == HIT_WEAK ? 26.f : 0.f, w = (*who ? nw + 12 : 0) + gw + 12 + hw + ew + 22; f32 x = r - w;
        plate_back(d, {x, q.y - 15, w, 30}, .5f * a); if (mine) ui_rect(d, {x, q.y - 15, 2.5f, 30}, fade(pal::amber, a)); x += 12; if (*who) { text_fit(d, t.c(fade(player ? pal::player[q.killer] : pal::white, a)), {x, q.y}, 190, who); x += nw + 12; }
        if (q.by == FELL) { const vec2 o{x + gw * .5f, q.y}; ui_rect(d, {o.x - 19, o.y - 8, 20, 2.5f}, fade(pal::white, a)); floor_arrow(d, {o.x + 11, o.y + 1}, 19, -1, fade(pal::white, a)); } else if (q.by) icon(d, q.by, around({x + gw * .5f, q.y}, 26, 26), fade(pal::white, a)); else if (q.gun == WeaponId::BoxCutter) icon(d, "knife", around({x + gw * .5f, q.y}, 24, 24), fade(pal::white, a)); else if (!weapon_icon(d, q.gun, around({x + gw * .5f, q.y}, gw, 25), fade(pal::white, a), 0)) icon(d, "icon_frag", around({x + gw * .5f, q.y}, 22, 22), fade(pal::white, a)); x += gw + 12; if (hw > 0) { icon(d, "headshot", around({x + 9, q.y}, 20, 20), fade(pal::amber, a)); x += hw; } text_mid(d, t.c(fade(rgba(0xE8A79B), a)), {x, q.y}, q.name()); }
}
void key_list(Ctx& c) {                                     // every key: while F1 is held
    HudState& h = c.h; UiDrawList& d = c.d; h.hints_k = damp(h.hints_k, h.hints && !h.tab ? 1.f : 0.f, 12, c.dt); if (h.hints_k < .02f) { h.list_at = {}; return; }
    constexpr int n = (int)std::size(KEY_LINES), rows = (n / 4 + 1) / 2 * 4; const TextStyle lab = tx(Font::Medium, 21); constexpr f32 PITCH = 33, GAP = 12, H = 25; f32 caps[2] = {}, wide[2] = {};
    for (int i = 0; i < n; i++) { const KeyLine q = key_line(i); const int k = i / rows; caps[k] = std::max(caps[k], key_row(nullptr, {}, q.act, c.cfg, H)); wide[k] = std::max(wide[k], text_w(lab, q.label)); }
    const f32 pad = 20, W = pad * 2 + caps[0] + 12 + wide[0] + 30 + caps[1] + 12 + wide[1], tall = rows * PITCH + (rows / 4 - 1) * GAP + 22, x = c.W - W - 14 + (1.f - h.hints_k) * 40, y0 = std::round(c.H * .5f - tall * .5f + 10), fit = std::min({1.f, (c.W * .5f - 189) / W, (c.H - 377) / tall}), my = std::min(c.H * .5f + 10, c.H - 205 - tall * fit * .5f); h.list_at = {c.W - 14 - W * fit, my - tall * fit * .5f, W * fit, tall * fit}; Group g(d); glass(d, {x, y0, W, tall}, 4, .62f, .12f);      // fit, my: beside what stands in the middle, below the money and above pockets and ammo, also on a narrow screen and with large letters
    for (int i = 0; i < n; i++) { const KeyLine q = key_line(i); const int k = i / rows, r = i % rows; const f32 left = x + pad + (k ? caps[0] + 12 + wide[0] + 30 : 0.f), y = y0 + 11 + (r + .5f) * PITCH + r / 4 * GAP, kw = key_row(nullptr, {}, q.act, c.cfg, H); key_row(&d, {left + caps[k] - kw, y}, q.act, c.cfg, H); text_mid(d, lab, {left + caps[k] + 12, y}, q.label); }
    g.end({c.W - 14, y0 + tall * .5f}, fit, {0, my - y0 - tall * .5f}, h.hints_k);
}
void follow_vitals(Ctx& c) {                                // smoothed numbers both styles use
    HudState& h = c.h; const Player& p = c.p; f32 hp = p.can_fight() ? p.health : 0; h.hp = damp(h.hp, hp, 22, c.dt); h.hp_lag = hp > h.hp_lag ? hp : p.since_hurt > .5f ? approach(h.hp_lag, hp, 70 * c.dt) : h.hp_lag; h.plate = damp(h.plate, p.plate_hp, 20, c.dt); h.plate_break_t += c.dt; h.light_t += c.dt; h.guard_t = shield_up(p) ? 0 : h.guard_t + c.dt; h.guard_hit_t += c.dt; h.guard_break_t += c.dt; if (p.shield > 0) h.guard = h.guard > 0 ? damp(h.guard, p.shield / SHIELD_HP, 20, c.dt) : p.shield / SHIELD_HP; else if (h.vis[HudState::Guard] < .02f) h.guard = 0; h.guard_up = damp(h.guard_up, shield_up(p) ? 1.f : 0.f, 16, c.dt);
    if (p.flashlight != h.light) { h.light = p.flashlight; h.light_t = 0; }
}
static void vitals(Ctx& c) {
    HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; bool down = p.stance == Stance::Downed || p.stance == Stance::Dead; f32 hp = down ? 0 : p.health; follow_vitals(c);
    Color k = hp <= 25 ? mix(pal::red, rgba(0xFF9A8C), pulse(h.time, 1.6f)) : hp <= LOW_HP ? pal::amber : pal::white; f32 x = 25, y = c.H - 95; bool plates = h.plate > .5f || p.plates > 0; grad_h(d, {0, y - 18, 420, 78}, rgba(0x000000, .42f), rgba(0x000000, 0));
    icon(d, "health", {x, y + 1, 40, 40}, k, .6f); TextStyle n = num(tx(Font::Medium, 43, k, 1, .6f)); int shown = (int)std::ceil(std::max(0.f, hp) - .01f); text(d, n, {x + 128, y + 2}, Str("%d", shown));
    Rect bar{x + 50, y + 41, 80, 5}; ui_rect(d, inset(bar, -1), rgba(0, .45f)); ui_rect(d, bar, rgba(0xffffff, .20f)); if (h.hp_lag > h.hp + .5f) ui_rect(d, {bar.x, bar.y, bar.w * sat(h.hp_lag / PLAYER_HP), bar.h}, rgba(0xE5342B, .9f)); ui_rect(d, {bar.x, bar.y, bar.w * sat(h.hp / PLAYER_HP), bar.h}, k);
    for (int i = 0; i < MAX_PLATES; i++) { Rect q{x + 138 + i * 91.f, y + 21, 84, 17}; f32 v = sat(h.plate / PLATE_HP - i); ui_round(d, q, 1.5f, rgba(0x000000, .38f)); frame(d, q, 1.5f, 1, rgba(0xffffff, plates ? .20f : .12f)); if (v > .01f) { f32 flash = h.plate_break_t < .3f ? 1.f - h.plate_break_t / .3f : 0; ui_round(d, {q.x, q.y, q.w * v, q.h}, 1.5f, mix(rgba(0xEDF0EE), rgba(0xFF6A58), flash)); }
        ui_rect(d, {q.x, bar.y, q.w, bar.h}, rgba(0xffffff, .16f)); if (v > .01f) ui_rect(d, {q.x, bar.y, q.w * v, bar.h}, rgba(0xEDF0EE, .85f)); if (h.plate_break_t < .45f) frame(d, inset(q, -3 - 6 * ease_out(h.plate_break_t / .45f)), 3, 2, rgba(0xFF6A58, .8f * (1.f - h.plate_break_t / .45f))); }
    // breath: only while it is not full
    h.stamina_k = damp(h.stamina_k, p.stamina < .985f && p.drink_t <= 0 && !down ? 1.f : 0.f, 9, c.dt); if (h.stamina_k > .02f) { Rect q{x + 50, y + 54, 263, 3}; ui_rect(d, q, rgba(0xffffff, .13f * h.stamina_k)); ui_rect(d, {q.x, q.y, q.w * sat(p.stamina), q.h}, fade(p.stamina < .25f ? pal::amber : rgba(0xBFE3F5), h.stamina_k)); }
    f32 mx = x + 138 + 2 * 91.f + 12; if (const f32 a = show(c, HudState::Guard, guard_shows(c), 13, 7); a > .02f) { guard_icon(d, h, mx, y + 8, 40, pal::white, a); if (p.shield > 0) text_mid(d, num(tx(Font::Medium, 22, fade(p.shield < SHIELD_HP * .3f ? pal::amber : pal::white, a), -1, .6f)), {mx + 28, y + 30}, Str("%d%%", std::max(1, (int)std::lround(p.shield / SHIELD_HP * 100)))); mx += 82 * a; }
    h.medkit_k = damp(h.medkit_k, p.medkits > 0 || p.second_wind ? 1.f : 0.f, 12, c.dt);
    if (h.medkit_k > .02f) { f32 a = h.medkit_k; if (p.medkits) { icon(d, "medkit", {mx, y + 14, 29, 29}, fade(pal::white, a), .6f); text_mid(d, tx(Font::Bold, 24, fade(pal::white, a)), {mx + 36, y + 31}, Str("%d", p.medkits)); key_cap(d, {mx + 66, y + 31}, key_label(key_for(c.cfg, "medkit")), 22, rgba(0xE9ECEA, .92f * a)); mx += 98; } if (p.second_wind) { const bool tight = p.medkits && c.W < 1500; icon(d, "revive", {tight ? mx - 98 : mx, tight ? y - 21 : y + 15, 28, 28}, fade(rgba(0xFF8A7A), a), .6f); } }
    // things that run out
    f32 py = y - 34; h.battery_k = damp(h.battery_k, h.light_t < 1.5f ? 1.f : 0.f, 10, c.dt); h.drink_k = damp(h.drink_k, p.drink_t > 0 ? 1.f : 0.f, 10, c.dt); f32 pxx = x;
    if (h.battery_k > .02f) { f32 a = h.battery_k; plate_back(d, {pxx - 4, py - 15, 34, 30}, .40f * a); icon(d, "flashlight", around({pxx + 13, py}, 24, 24), fade(p.flashlight ? pal::amber : pal::dim, a)); pxx += 42 * a; }      // for a moment after it was switched
    if (h.drink_k > .02f) { f32 a = h.drink_k; plate_back(d, {pxx - 4, py - 15, 164, 30}, .40f * a); icon(d, "drink", around({pxx + 11, py}, 25, 25), fade(pal::amber, a)); meter(d, {pxx + 30, py - 3, 84, 6}, p.drink_t / DRINK_S, fade(pal::amber, a), rgba(0xffffff, .16f * a)); text_mid(d, num(tx(Font::Medium, 20, fade(pal::white, a), 1)), {pxx + 152, py}, Str("%d s", (int)std::ceil(p.drink_t))); }
    // teammates, from the bottom up
    if (h.tab_k > .98f) return;
    Group g(d); f32 ty = y - 34 - 40 * std::max(h.battery_k, h.drink_k) - 2; for (int i = SIM_PLAYERS - 1; i >= 0; i--) { const Player& q = c.s.players[i]; if (i == c.me || !q.active) continue; bool low = q.stance == Stance::Downed, out = q.stance == Stance::Dead; h.mate_hp[i] = damp(h.mate_hp[i], low || out ? 0.f : q.health, 16, c.dt); Color t = pal::player[i];
        plate_back(d, {x - 4, ty - 22, 262, 42}, .36f); ui_rect(d, {x - 4, ty - 22, 3, 42}, q.connected ? t : pal::faint); auto name = [&](f32 room) { const f32 v = h.voice_k[i], w = text_fit(d, tx(Font::Medium, 20.5f, out ? pal::dim : pal::white), {x + 9, ty - 8}, room - 48 * v, q.name); if (v > .02f) { radio_icon(d, {x + 24 + w, ty - 9}, 26, fade(t, v)); voice_bars(d, {x + 37 + w, ty - 8}, 17, h.voice[i], h.time, fade(t, v)); } };
        if (low) { Color k2 = mix(pal::red, rgba(0xffffff), .4f * pulse(h.time, 1.6f)); icon(d, "health", around({x + 240, ty - 7}, 18, 18), k2); name(200 - text_mid(d, tx(Font::Medium, 19, k2, 1), {x + 226, ty - 8}, Str("Down  %d s", (int)std::ceil(q.bleed)))); meter(d, {x + 9, ty + 8, 240, 4}, q.bleed / down_s(c.s), pal::red); }
        else if (out || !q.connected) name(228 - text_mid(d, tx(Font::Medium, 19, pal::dim, 1), {x + 250, ty - 8}, out ? "Out" : "Reconnecting")); else { name(228 - text_mid(d, num(tx(Font::Regular, 19, rgba(0xA5E64B, .85f), 1)), {x + 250, ty - 8}, money_text(q.money))); meter(d, {x + 9, ty + 8, 160, 4}, h.mate_hp[i] / PLAYER_HP, q.health <= 25 ? pal::red : q.health <= LOW_HP ? pal::amber : pal::white); for (int j = 0; j < MAX_PLATES; j++) meter(d, {x + 175 + j * 38.f, ty + 8, 35, 4}, q.plate_hp / PLATE_HP - j, rgba(0xBFD8E8)); }
        ty -= 48; }
    g.end({}, 1, {}, 1 - h.tab_k);                          // the open scoreboard lists them anyway
}
static void slots(Ctx& c) {
    HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; const auto bag = bag_of(p); bool gear = p.act == Act::UseCallin; for (auto& o : bag) gear |= o.on; auto on = [&](int i) { return i < 2 ? !gear && p.cur == i : bag[(size_t)i - 2].on; }; const int n = bag.back().n > 0 || bag.back().on ? 6 : 5; f32 total = 11.f * (n - 1); for (int i = 0; i < n; i++) { h.slot[i] = damp(h.slot[i], on(i) ? 1.f : 0.f, 20, c.dt); total += lerpf(103, 118, h.slot[i]); }
    const f32 left = 345 + 98 * h.medkit_k + 82 * h.vis[HudState::Guard] + 8, right = c.W - 521 - 16, tight = std::min(1.f, (right - left) / total); total *= tight; f32 x = std::round(std::max(left, std::min(c.W * .5f - 5 - total * .5f, right - total))), y0 = c.H - 126;       // on a 4:3 screen further left, and narrower when there is more to carry, so the ammo covers nothing
    for (int i = 0; i < n; i++) {
        f32 k = h.slot[i], w = lerpf(103, 118, k) * tight, hh = lerpf(70, 73, k); Rect r{x, y0 + (73 - hh) * .5f, w, hh}; ui_round(d, r, 4, rgba(0x0A0C0C, lerpf(.48f, .56f, k))); if (k > .02f) grad_v(d, inset(r, 3), rgba(0xF6CE46, .02f * k), rgba(0xF6CE46, .14f * k)); frame(d, r, 4, lerpf(1.4f, 3.f, k), mix(rgba(0xE8ECEA, .42f), rgba(0xFFD93D), k)); Rect in = inset(r, 9, 12); Color ink = mix(rgba(0xF2F4F3, .86f), pal::white, k);
        if (i < 2) { const WeaponSlot& g = i == p.cur && p.last_stand() ? p.backup : p.weapons[i]; if (g.id == WeaponId::None) ui_rect(d, around(mid(r), 16, 2.5f), rgba(0xffffff, .28f)); else { const bool gun = wdef(g.id).mag > 0, dry = gun && g.mag == 0 && g.reserve == 0, other = gun && i != p.cur; if (other) { const TextStyle t = num(tx(Font::Medium, 20, dry ? pal::red : pal::white, 1, .6f)), s = num(tx(Font::Regular, 18, dry ? pal::red : pal::dim, 1, .6f)); const Str rest("%d", g.reserve); const f32 by = r.y + r.h - 13; text_mid(d, s, {r.x + r.w - 8, by}, rest); text_mid(d, t, {r.x + r.w - 14 - text_w(s, rest), by}, Str("%d", g.mag)); in.y -= 7; in.h -= 6; }      /* what is left in the one on his back */ weapon_icon(d, g.id, in, dry ? mix(pal::red, pal::white, .25f) : ink, .4f); if (g.tier) text(d, tx(Font::Bold, 17, pal::amber, 1, .6f), {r.x + r.w - 7, r.y + 7}, tier_name(g.tier)); } }
        else { const Pouch& o = bag[(size_t)i - 2]; const int n = o.n; Color q = n ? ink : rgba(0xffffff, .26f); icon(d, o.icon, around({r.x + r.w * .5f, r.y + r.h * .5f - 1}, 44, 44), q, .4f); text_mid(d, tx(Font::Medium, 25, n ? pal::white : rgba(0xffffff, .34f), 1, .6f), {r.x + r.w - 8, r.y + r.h - 16}, Str("%d", n)); }
        key_cap(d, {r.x + r.w * .5f, c.H - 41}, key_label(key_for(c.cfg, i > 1 ? bag[(size_t)i - 2].act : i ? "weapon2" : "weapon1")), 29); x += w + 11 * tight;
    }
}
static void callins(Ctx& c) {
    HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; for (int i = 0; i < 2; i++) { Rect r{c.W - 166 + i * 78.f, c.H - 235, 68, 62}; CallinId id = p.callins[i]; bool have = id != CallinId::None && id < CallinId::COUNT; f32 a = have ? 1.f : .45f; ui_rect(d, r, rgba(0x0A0C0C, .52f * (have ? 1.f : .8f))); ui_rect(d, {r.x, r.y, r.w, 3}, rgba(0xF2F4F3, .92f * a)); ui_rect(d, {r.x, r.y + 3, 1, r.h - 3}, rgba(0xffffff, .16f)); ui_rect(d, {r.x + r.w - 1, r.y + 3, 1, r.h - 3}, rgba(0xffffff, .16f));
        if (have) icon(d, CALLINS[(int)id].icon, around(mid({r.x, r.y - 2, r.w, r.h}), 43, 43), p.marking ? pal::amber : pal::white, .5f); else ui_rect(d, around({r.x + r.w * .5f, r.y + 28}, 14, 2.5f), rgba(0xffffff, .28f)); key_cap(d, {r.x + r.w * .5f, r.y + r.h + 9}, key_label(key_for(c.cfg, i ? "callin_e" : "callin_q")), 29, have ? rgba(0xE9ECEA) : rgba(0xE9ECEA, .5f)); }
    // running call-ins of the whole team, as small chips with the time that is left
    f32 y = c.H - 262; auto chip = [&](int slot, const char* ic, f32 left, f32 total, int owner) { f32& k = h.chip[slot]; k = damp(k, left > 0 ? 1.f : 0.f, 14, c.dt); if (k < .03f || left <= 0) return; Rect r{c.W - 166, y - 24, 146, 27}; ui_round(d, r, 3, rgba(0x0A0C0C, .55f * k)); icon(d, ic, around({r.x + 16, r.y + 13.5f}, 21, 21), fade(owner >= 0 && owner < SIM_PLAYERS ? pal::player[owner] : pal::amber, k)); meter(d, {r.x + 33, r.y + 11.5f, 68, 4}, left / total, fade(pal::amber, k)); text_mid(d, num(tx(Font::Medium, 18, fade(pal::white, k), 1)), {r.x + r.w - 8, r.y + 13.5f}, Str("%d s", (int)std::ceil(left))); y -= 32 * k; };
    chip(3, "icon_scan", c.s.scan_t, CALLINS[(int)CallinId::Scan].duration, -1); for (int i = 0; i < 3; i++) { const ActiveCallin& q = c.s.callins[i]; bool timed = q.id == CallinId::Gunship || q.id == CallinId::Drone; if (timed) chip(i, CALLINS[(int)q.id].icon, CALLINS[(int)q.id].duration - q.t, CALLINS[(int)q.id].duration, q.owner); else h.chip[i] = 0; }
}
static void ammo(Ctx& c) {
    HudState& h = c.h; const Player& p = c.p; UiDrawList& d = c.d; const WeaponSlot& g = p.held(); Rect r{c.W - 521, c.H - 130, 503, 90}; if (g.id != h.last_gun || p.cur != h.last_slot) { h.last_gun = g.id; h.last_slot = p.cur; h.name_t = 0; } h.name_t += c.dt;
    glass(d, r, 4, .48f, .06f); f32 cy = r.y + r.h * .5f; if (g.id == WeaponId::None) { text_mid(d, tx(Font::Medium, 26, pal::dim, 1), {r.x + r.w - 28, cy}, "No weapon"); return; }
    int size = weapon_mag_size(g); bool reload = p.act == Act::Reload || p.act == Act::ReloadEmpty || p.act == Act::ShellIn; f32 mx = c.W - 123; weapon_icon(d, g.id, {r.x + 16, r.y + 11, 206, 68}, pal::white, .5f); if (g.tier) { Rect q{r.x + 14, r.y + 10, 30, 22}; ui_round(d, q, 2, rgba(0xF6CE46, .95f)); text_mid(d, tx(Font::Bold, 18, pal::ink, 0, 0), mid(q), tier_name(g.tier)); }
    if (size > 0) { bool low = g.mag <= size / 4; Color k = g.mag == 0 ? mix(pal::red, rgba(0xFFB0A6), pulse(h.time, 1.8f)) : low ? pal::amber : pal::white; TextStyle big = num(tx(Font::Bold, 57, k, 1, .6f)); Now n; n.mag = g.mag; n.rockets = wdef(g.id).cls == WeaponClass::Launcher ? size : 0; put_rounds(d, big, mx, cy + 57 * CAP * .5f, n); ui_rect(d, {c.W - 104, cy - 22, 2, 44}, rgba(0xffffff, .34f)); TextStyle rs = num(tx(Font::Regular, 35, g.reserve ? rgba(0xC3C8C6) : pal::red, -1, .6f)); Str rest("%d", g.reserve); rs.size *= std::min(1.f, 60.f / std::max(1.f, text_w(rs, rest))); text_mid(d, rs, {c.W - 90, cy + 16.5f - rs.size * CAP * .45f}, rest); }
    if (reload && p.act_len > .05f) { f32 v = sat(p.act_t / p.act_len); meter(d, {r.x, r.y + r.h - 3, r.w, 3}, v, pal::amber, rgba(0xffffff, .12f)); }
    f32 a = smooth01(h.name_t / .15f) * (1.f - smooth01((h.name_t - 2.2f) / .6f)) * (1.f - h.tab_k) * (c.H < 1000 ? 1 - h.hints_k : 1.f); if (a > .02f) { TextStyle t = tx(Font::Medium, 24, fade(pal::white, a), 1, .8f); std::string kind = weapon_kind(g.id); if (g.tier) kind += std::string(" ") + tier_name(g.tier); f32 tw = text_w(t, kind), x = c.W - 192; plate_back(d, {x - tw - 14, r.y - 46, tw + 28, 34}, .42f * a); text_mid(d, t, {x, r.y - 29}, kind); }
}

// ---- top center: what is next, blackout, sale ----
constexpr f32 ROW_MOST = 724; static TextStyle row_name() { return tx(Font::Regular, 16.5f, pal::soft, 0); }
static void enemy_row(Ctx& c, vec2 center, Crowd& q, const WaveDef& def) { TextStyle nt = row_name();           // icon and number, the name below; a blackout comes last, with the time the breakers stay locked
    const CrowdRow cols(q, def.blackout, nt, 96, ROW_MOST); if (def.blackout) { const f32 at = center.x + cols.at[q.count]; const TextStyle t = num(tx(Font::Bold, 22, pal::amber)); const std::string s = def.no_power_s > 0 ? clock_text(def.no_power_s) : ""; const f32 tw = s.empty() ? 0.f : 5 + text_w(t, s), l = at - (29 + tw) * .5f; icon(c.d, "bolt", around({l + 14.5f, center.y}, 29, 29), pal::amber, .5f); if (tw > 0) text_mid(c.d, t, {l + 34, center.y}, s); text_mid(c.d, nt.c(pal::amber), {at, center.y + 27}, "Blackout"); }
    for (int i = 0; i < q.count; i++) { const f32 x = center.x + cols.at[i]; Color k = q.l[i].t == EnemyType::Juggernaut ? pal::red : pal::white; Str n("%d", q.l[i].n); TextStyle t = tx(Font::Bold, 22, k); f32 all = 29 + 8 + text_w(t, n), l = x - all * .5f; icon(c.d, line_icon(q.l[i]), around({l + 14.5f, center.y}, 29, 29), k, .5f); text_mid(c.d, t, {l + 37, center.y}, n); text_fit(c.d, nt, {x, center.y + 27}, cols.w[i] - 8, q.name(i)); }
}
static void banners(Ctx& c) {
    goals(c, 84 + 84 * c.h.dark_k, true); HudState& h = c.h; UiDrawList& d = c.d; const WaveState& w = c.s.wave; f32 x = c.W * .5f; bool prep = w.phase == Phase::Prep, vic = w.phase == Phase::Victory && !w.over, dark = w.phase == Phase::Fight && w.blackout; int on = 0; for (auto& q : c.s.circuits) on += q.state == CircuitState::On; bool all_on = on == CIRCUITS;
    // the big "cleared" words come first, then the card
    const f32 big_k = std::min({1.f, c.H / 1080, (c.W - 560) / 880});      /* the big words keep their size when everything else gets bigger, and stay off the map */ bool cleared = h.wave_clear && h.wave_t < (big_k < .97f || w.flash_sale || c.W < 1856 ? 3.05f : 2.7f); h.prep_k = damp(h.prep_k, (prep || vic) && !cleared ? 1.f : 0.f, prep || vic ? 9.f : 14.f, c.dt); h.dark_k = damp(h.dark_k, dark && !(all_on && !w.flash_sale_next) ? 1.f : 0.f, 9, c.dt); h.sale_t += c.dt;
    if (h.prep_k > .02f && (prep || vic)) {
        f32 a = h.prep_k; Group g(d); int number = w.number; WaveDef def = wave_def(vic ? number + 1 : number, player_count(c.s)); Crowd crowd(def); const TextStyle hint = tx(Font::Medium, 21.5f, def.blackout ? rgba(0xFF9A7A) : pal::soft, 0); TextStyle nt = row_name(); f32 y = 84, wide = std::max({524.f, CrowdRow(crowd, def.blackout, nt, 96, ROW_MOST).all + 36.f, vic ? 0.f : std::min(760.f, text_w(hint, def.hint) + 44)}); if (x - wide * .5f < 548) y = 116;      /* a wide card on a narrow screen: below the name of the store and of the area */ const f32 top = y; Rect r{x - wide * .5f, y, wide, vic ? 146.f : 182.f}; f32 reach = r.y + r.h > h.list_at.y ? r.x + r.w : 0; glass(d, r, 4, .56f, .10f); ui_rect(d, {r.x, r.y, r.w, 2.5f}, vic ? pal::good : pal::amber);
        if (vic) { text_mid(d, tx(Font::Bold, 36, pal::white, 0), {x, y + 34}, "Shift complete"); text_mid(d, tx(Font::Medium, 21.5f, pal::soft, 0), {x, y + 70}, "Shops stay open. Leave with the win, or stay for the next shift."); Str v("Stay  %d      Leave  %d", w.votes_stay, w.votes_leave); text_mid(d, tx(Font::Bold, 25, pal::amber, 0), {x, y + 109}, v); }
        else { text_mid(d, tx(Font::Medium, 19, pal::amber, 0), {x, y + 22}, Str("UP NEXT – WAVE %d", number)); text_mid(d, tx(Font::Bold, 37, pal::white, 0), {x, y + 54}, def.title); text_fit(d, hint, {x, y + 88}, wide - 24, def.hint); enemy_row(c, {x, y + 125}, crowd, def); }
        y += r.h + 26; // ready line
        if (prep) { std::string key = key_label(key_for(c.cfg, "ready")); TextStyle t = tx(Font::Medium, 21, pal::white, -1, .7f); int n = player_count(c.s), ok = 0; for (auto& q : c.s.players) ok += q.active && q.ready; Str tail(n > 1 ? "when ready   %d / %d" : "to start now", ok, n); f32 k = key_cap_w(key, 25), a0 = text_w(t, "Hold"), a1 = text_w(t, tail), all = a0 + a1 + k + 20, l = x - all * .5f; bool mine = c.p.ready; reach = std::max(reach, l + all + 16); plate_back(d, {l - 16, y - 18, all + 32, 36}, .42f); text_mid(d, t, {l, y}, "Hold"); key_cap(d, {l + a0 + 10 + k * .5f, y}, key, 25, mine ? pal::amber : rgba(0xE9ECEA)); text_mid(d, t.c(mine ? pal::amber : pal::white), {l + a0 + k + 20, y}, tail); y += 40; }
        if (w.flash_sale) { f32 q = 1.f + .012f * pulse(h.time, .8f); Group s(d); Rect b{x - 205, y - 14, 410, 42}; ui_round(d, b, 3, pal::orange); icon(d, "vc_tag", {b.x + 12, b.y + 7, 28, 28}, pal::white); text_mid(d, tx(Font::Bold, 25, pal::white, -1, .25f), {b.x + 52, b.y + 21}, "FLASH SALE"); text_mid(d, tx(Font::Medium, 22, pal::white, 1, .25f), {b.x + b.w - 14, b.y + 21}, "25% off everything"); s.end(mid(b), q); }
        g.end({x, top}, 1, {0, -14 * (1 - a)}, a * (h.list_at.w > 0 && (c.H < 1000 || reach + 8 > h.list_at.x) ? 1 - h.hints_k : 1.f));      // where the list of all keys reaches up here the card steps back
    }
    if (h.dark_k > .02f) {
        f32 a = h.dark_k, left = FLASH_SALE_LIMIT_S - w.blackout_t; bool cut = w.blackout_t < 0, won = w.flash_sale_next, sale = left > 0 && !won; Group g(d); Rect r{x - 262, 84, 524, 74}; glass(d, r, 4, .60f, .10f); Color k = won ? pal::orange : pal::red; ui_rect(d, {r.x, r.y, 5, r.h}, k); icon(d, won ? "vc_tag" : "bolt", around({r.x + 38, r.y + 37}, 38, 38), won ? pal::orange : mix(pal::red, pal::white, .35f * pulse(h.time, 1.2f)));
        text_mid(d, tx(Font::Bold, 31, pal::white), {r.x + 70, r.y + 25}, won ? "FLASH SALE" : "BLACKOUT"); text_mid(d, tx(Font::Medium, 20, pal::soft), {r.x + 70, r.y + 53}, won ? std::string_view("25% off everything in the next break") : cut ? std::string_view("The street power is cut") : (std::string_view)Str("Breakers restored: %d of %d", on, CIRCUITS)); if (cut) left = -w.blackout_t;
        if (sale) { text_mid(d, tx(Font::Medium, 19, pal::orange, 1), {r.x + r.w - 18, r.y + 20}, cut ? "Breakers work again in" : "Flash Sale if fixed in"); text_mid(d, num(tx(Font::Bold, 34, left < 20 ? mix(pal::red, pal::white, pulse(h.time, 1)) : pal::white, 1)), {r.x + r.w - 18, r.y + 48}, clock_text(left)); const f32 whole = cut ? std::max(left, wave_def(w.number, player_count(c.s)).no_power_s) : FLASH_SALE_LIMIT_S; ui_rect(d, {r.x + 5, r.y + r.h - 3, (r.w - 5) * sat(left / whole), 3}, cut ? pal::red : pal::orange); }
        g.end({x, 84}, 1, {0, -14 * (1 - a)}, a);
    }
    // big words when a wave begins or ends
    h.wave_t += c.dt; f32 t = h.wave_t, life = h.wave_clear ? 3.2f : 3.6f; if (t < life && h.wave_title > 0) {
        f32 a = smooth01(t / .22f) * (1.f - smooth01((t - life + .6f) / .6f)), grow = 1.f + .10f * (1.f - ease_out(t / .3f)) + .012f * t; Group g(d); f32 y = from_middle(c, 316); TextStyle big = tx(Font::Display, 92 * big_k, rgba(0xF0EDE6), 0, .8f); big.slant = .16f; big.snap = false; Str s(h.wave_clear ? "WAVE %d CLEARED" : "WAVE %d", h.wave_title); soft_box(d, around({x, y + 40 * big_k}, (h.wave_clear ? 640 : 420) * big_k, 60), 110 * big_k, rgba(0, .42f)); text_mid(d, big, {x, y}, s); f32 lw = text_w(big, s) * .5f * ease_out(t / .5f); ui_rect(d, {x - lw, y + 46 * big_k, 2 * lw, 4}, pal::blood);
        if (h.wave_clear) text_mid(d, tx(Font::Bold, 33, pal::money, 0, .8f), {x, y + 28 + 54 * big_k}, Str("+%s", money_text(h.bonus).c_str())); else { WaveDef def = wave_def(h.wave_title, 1); text_mid(d, tx(Font::Bold, 36, pal::white, 0, .8f), {x, y + 28 + 54 * big_k}, def.title); } g.end({x, y}, grow, {}, a * (1 - h.hints_k));      // whoever holds the key for the list wants to read the list
    }
    // announcer
    h.line_t += c.dt; const char* line = h.line == Line::TeammateDown ? "" : line_text(h.line);      // the red row in the list of the team says who it is, and how long he has left
    f32 len = 2.6f + .045f * (f32)std::strlen(line); if (c.cfg.subtitles && *line && h.line_t < len) { f32 a = smooth01(h.line_t / .12f) * (1.f - smooth01((h.line_t - len + .35f) / .35f)); TextStyle q = tx(Font::Medium, 25.5f, fade(pal::white, a), -1, .8f); f32 tw = text_w(q, line), all = tw + 34, l = x - all * .5f, y = c.H - 208 + std::max(0.f, 1080 - c.H) * .096f;      /* above the pockets, with room for his own walkie-talkie between them */ plate_back(d, {l - 18, y - 22, all + 36, 44}, .50f * a); icon(d, "speaker", around({l + 11, y}, 23, 23), fade(pal::amber, a)); text_mid(d, q, {l + 34, y}, line); }
}

// On other maps than the store the announcer has a line of his own for every break. The text comes when he begins to murmur (soundscape.cpp: five seconds after "Stock up", and a chime before it).
static void joke(Ctx& c) {
    HudState& h = c.h; if (h.joke_t <= 0) return; if (c.s.wave.phase != Phase::Prep) { h.joke_t = 0; return; }
    if ((h.joke_t -= c.dt) <= 0 && c.cfg.subtitles && c.s.wave.timer > 3 && !theme().lines.empty()) hud_announce(h, theme().lines[(size_t)std::max(0, c.s.wave.number) % theme().lines.size()]);
}

// ---- over the edge ----
// Whoever falls out of the map (game/falls.h) sees the picture go dark and two short lines until he stands on a deck again; the others read who it was.
static void fell(Ctx& c) {
    HudState& h = c.h; const f32 gone = fall_gone(c.s, c.me); h.fell_k = gone > 0 ? std::max(h.fell_k, smooth01(sat((gone - .20f) / .80f))) : damp(h.fell_k, 0, 5, c.dt);
    for (int i = 0; i < SIM_PLAYERS; i++) { const Player& q = c.s.players[i]; const bool out = q.active && fall_gone(c.s, i) > 0; if (out && !h.mate_fell[i] && i != c.me && q.name[0]) hud_say(&h, says("%s fell", q.name)); h.mate_fell[i] = out; }
    if (h.fell_k < .004f) return;
    ui_rect(c.d, {-4, -4, c.W + 8, c.H + 8}, rgba(0x020304, h.fell_k)); if (gone <= 0) return;
    const f32 a = smooth01(sat((gone - .45f) / .35f)), y = c.H * .5f; text_mid(c.d, tx(Font::Bold, 52, fade(pal::white, a), 0), {c.W * .5f, y - 8}, "You fell"); if (c.p.stance != Stance::Downed) text_mid(c.d, tx(Font::Medium, 26, fade(pal::soft, a), 0), {c.W * .5f, y + 40}, Str("%d health lost", (int)FALL_COSTS));
}

// ---- all together ----
void fps_line(Ctx& c) { const UiEnv& e = ui_env(); if (!c.cfg.show_fps || e.fps <= 0) return; Str t = e.ping_ms[c.me] >= 0 ? Str("%.0f fps   %.0f ms", (f64)e.fps, (f64)e.ping_ms[c.me]) : Str("%.0f fps", (f64)e.fps); text(c.d, tx(Font::Mono, 15, rgba(0xC9CECC, .9f), -1, .8f), {25, c.H - 24}, t); }
void hud_draw(HudState* hp, const Sim& s, int me, const View* view, const Settings& cfg, f32 dt, UiDrawList& d) {
    struct Used { ~Used() { f32& v = ui_env().gun_fov; if (v > 0) v = 0; } } gun_used; const f32 cover = sat(std::exchange(ui_cover, 0.f)); if (!hp || me < 0 || me >= SIM_PLAYERS) return;
    HudState& h = *hp; dt = clampf(dt, 0, .1f); h.time += dt; const f32 k = clampf(cfg.hud_scale, .7f, hud_size_most(cfg.hud_style, d.width)), old_px = d.px; const Player& p = s.players[me]; if (!p.active || s.wave.phase == Phase::Lobby) { h.money = -1; return; }
    if (s.tick < h.last_tick) { MapPicture m = std::move(h.map); bool tab = h.tab, hints = h.hints; h = HudState{}; h.map = std::move(m); h.tab = tab; h.hints = hints; h.hp = h.hp_lag = p.health; } h.last_tick = s.tick; h.drank |= p.drink_t > 0;      // a new match began
    UiCmd first; first.first_index = (u32)d.indices.size(); size_t v0 = d.verts.size(), c0 = d.cmds.size(); (void)v0; (void)c0; d.px = old_px * k; set_scale(d); Group all(d);                                       // draw at the chosen size, sharp on the real pixels
    Ctx c{h, d, s, me, p, view, cfg, dt, d.width / k, d.height / k, {}, 0}; c.wave_now = std::max(1, s.wave.number); c.lens.W = c.W; c.lens.H = c.H; c.lens.asp = c.W / c.H; if (view) { c.lens.on = true; c.lens.eye = view->eye; c.lens.inv = conj(view->rot); c.lens.t = std::tan(clampf(view->fov_y, .05f, 2.6f) * .5f); }
    h.tab_k = damp(h.tab_k, h.tab ? 1.f : 0.f, 18, dt); map_prepare(h, s, d.px); follow_floors(c); for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].active) h.mates[i].push(s.tick, s.players[i].body.pos, s.players[i].yaw); if (s.wave.phase == Phase::Fight) h.match_wave = std::max(h.match_wave, s.wave.number);
    if (cfg.hud_style != h.style_was || cfg.hud_info != h.info_was) { h.style_was = cfg.hud_style; h.info_was = cfg.hud_info; for (f32& x : h.slide) x = -1; for (bool& x : h.sign_set) x = false; for (f32& x : h.fold) x = 1; }       // another style: nothing slides in from where the old one had it
    if (cfg.hud_style < HUD_FULL) { Group under(d); joke(c); age_news(h, dt); if (cfg.hud_info) { info_draw(c); dark_edges(d, c0); } else calm_draw(c); under.end({}, 1, {}, 1 - sat(h.fell_k * 2.2f)); /* whoever falls sees only that */ fell(c); all.end({}, k, {}, 1 - cover); d.px = old_px; set_scale(d); return; }
    bool dead = p.stance == Stance::Dead; h.placed_n = 0; hang_words(h); { Group g(d); world_markers(c); sentry_signs(c); if (!dead) { damage_arcs(c); crosshair(c); hit_marker(c); scanned(c); } g.end({}, 1, {}, (1 - h.tab_k) * (1 - sat(h.fell_k * 2.2f))); }      // the open scoreboard gets the middle of the screen for itself
    joke(c); h.fixed.clear(); ui_ink = &h.fixed; follow_enemies(c); if (h.tab_k < .98f) { Group g(d); minimap(c, {22, 22, 232, 232}); power_lamps(c, {22, 259, 232, 28}); title_block(c); g.end({}, 1, {}, 1 - h.tab_k); } timer(c); money(c); wave_panel(c); kill_feed(c); key_list(c); keys(c, h.prompt_k > .3f); vitals(c); if (!dead) { slots(c); knife_sign(c, {c.W * .5f, c.H - 178}); { Group g(d); callins(c); g.end({}, 1, {}, c.H < 1000 ? 1 - h.hints_k : 1.f); } ammo(c); } { Group g(d); if (!dead) prompts(c); shield_hint(c); lives(c); banners(c); voices(c, {40, 470}, 158 - std::max(0.f, 1080 - c.H) * .064f); g.end({}, 1, {}, 1 - h.tab_k); } if (h.tab_k > .02f) scoreboard(c);
    fps_line(c); ui_ink = nullptr; fell(c);
    all.end({}, k, {}, 1 - cover); d.px = old_px; set_scale(d);
}
} // namespace bf
