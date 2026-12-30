// Black Friday - the six calm HUD styles: the list, the facts and shapes they share, and the styles Four corners, One line and One corner.
#include "ui/words.h"
#include "ui/hud_style.h"
namespace bf {

// ---- the facts of this frame ----
void put_rounds(UiDrawList& d, const TextStyle& t, f32 x, f32 base, const Now& n) {
    if (!n.rockets) { put(d, t, x, base, Str("%d", n.mag)); return; }
    const Rockets r(n.rockets, t.size * CAP); x -= t.align > 0 ? r.w : t.align < 0 ? 0 : r.w * .5f; for (int i = 0; i < n.rockets; i++) icon(d, i < n.mag ? "rocket_full" : "rocket_used", {x + r.step * (f32)i - r.side * .25f, base - r.side * .955f, r.side, r.side}, i < n.mag ? t.color : fade(t.color, .5f), t.shadow);
}
void hud_now(Ctx& c, Now& n) {
    HudState& h = c.h; const Player& p = c.p; const WaveState& w = c.s.wave; using H = HudState; follow_vitals(c); const f32 al = c.view ? c.view->alpha : 1;
    f32 yaw = p.yaw; vec3 eye = p.body.pos; if (c.lens.on) { eye = c.lens.eye; vec3 f = rotate(conj(c.lens.inv), {0, 0, -1}); if (f.x * f.x + f.z * f.z > .01f) yaw = yaw_from_dir(f); } auto turn = [&](vec3 to) { return wrap_pi(yaw - yaw_from_dir(to)); };
    n.fight = w.phase == Phase::Fight; n.clock = w.timer; n.hot = w.phase == Phase::Prep && w.timer <= 10; n.rest = show(c, H::Rest, !n.fight && !h.tab, 4, 9); n.busy = show(c, H::Busy, p.reviving >= 0 && p.reviving < SIM_PLAYERS, 11, 7); n.up = show(c, H::Health, p.can_fight(), 12, 14); n.key = key_label(key_for(c.cfg, "use"));
    n.hp = (int)std::ceil(std::max(0.f, p.health) - .01f); n.life = sat(h.hp / PLAYER_HP); n.lost = sat(h.hp_lag / PLAYER_HP); n.hp_ink = p.health <= 25 ? mix(ink::red, rgba(0xFFC2BA), .7f * pulse(h.time, 1.1f)) : p.health <= LOW_HP ? ink::amber : ink::white; n.plate = h.plate / PLATE_HP; n.plates = show(c, H::Armor, h.plate > .5f || (h.plate_break_t < 1.5f && p.can_fight()), 13, 5); n.guard = show(c, H::Guard, guard_shows(c), 13, 7);
    const WeaponSlot& g = p.held(); n.size = weapon_mag_size(g); n.gun = show(c, H::Gun, g.id != WeaponId::None && n.size > 0 && p.stance != Stance::Dead, 14, 14); n.mag = g.mag; n.reserve = g.reserve; n.rockets = g.id != WeaponId::None && wdef(g.id).cls == WeaponClass::Launcher ? n.size : 0; n.ammo = n.size > 0 ? sat((f32)g.mag / n.size) : 0; n.mag_ink = g.mag == 0 ? ink::red : g.mag <= n.size / 4 ? ink::amber : ink::white; if ((p.act == Act::Reload || p.act == Act::ReloadEmpty || p.act == Act::ShellIn) && p.act_len > .05f) n.reload = sat(p.act_t / p.act_len);
    n.bar = show(c, H::Bars, n.fight || h.tab || p.health < PLAYER_HP - .5f || g.mag < n.size, 9, 4);
    // money runs up to its new value; what was just earned stands next to it for a second
    const f32 target = (f32)p.money; if (h.money < 0) h.money = target; h.gain_t += c.dt; h.money += (target - h.money) * (1.f - std::exp(-11.f * c.dt)); if (std::fabs(target - h.money) < 1.f) h.money = target; n.money = money_text(h.money == target ? p.money : (int)std::lround(h.money / 10.f) * 10); n.gain = "+" + money_text(h.gain); n.gain_a = h.gain > 0 ? smooth01(h.gain_t / .10f) * (1.f - smooth01((h.gain_t - 1.4f) / .5f)) * (1 - h.tab_k) : 0.f;
    const int left = w.to_spawn + w.alive; if (left != h.left || p.money != h.purse) { if (h.left >= 0) h.left_t = 0; h.left = left; h.purse = p.money; } h.left_t += c.dt;
    n.wave = says("Wave %d", c.wave_now); n.info = n.fight || w.phase == Phase::Defeat ? says("%d left", left) : w.phase == Phase::Prep ? "in " + clock_text(w.timer) : std::string("cleared");
    if (w.phase == Phase::Prep && w.number != h.next_wave) { const WaveDef next = wave_def(w.number, player_count(c.s)); h.next_wave = w.number; h.next_dark = next.blackout ? next.no_power_s : -1; } n.goes_dark = w.phase == Phase::Prep && h.next_dark >= 0; if (n.goes_dark && h.next_dark > 0) n.dark_for = clock_text(h.next_dark); n.dark_a = n.goes_dark ? sat(1 - 3 * h.vis[H::Card]) : 0;
    // friends on the floor, the most urgent first; helping one of them up. When nobody can help any more, no sign may promise it
    const bool lost = sim_lost(c.s);
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Player& q = c.s.players[i]; if (i == c.me) continue; const bool want = q.active && q.stance == Stance::Downed && p.reviving != i && !lost; f32& a = h.mate_k[i]; a = damp(a, want ? 1.f : 0.f, want ? 12.f : 9.f, c.dt); if (want) h.mate_left[i] = q.bleed; if (a < .02f) continue;
        Fallen f; f.i = i; f.name = q.name; f.at = (h.mates[i].any ? h.mates[i].pos(al) : q.body.pos) + vec3{0, .45f, 0}; f.left = h.mate_left[i]; f.v = sat(f.left / down_s(c.s)); f.help = q.stance == Stance::Downed ? sat(q.revive_t) : 0.f; f.far = length(f.at - eye); f.turn = turn(f.at - eye); f.a = a; f.rise = mate_rise(c, i); int k = n.downs++; for (; k > 0 && n.down[k - 1].left > f.left; k--) n.down[k] = n.down[k - 1]; n.down[k] = f; }
    h.rows = n.busy; for (int i = 0; i < n.downs; i++) h.rows += n.down[i].a;
    if (p.reviving >= 0 && p.reviving < SIM_PLAYERS) { const Player& q = c.s.players[p.reviving]; h.help = q.name; h.help_t = sat(p.revive_t); h.help_at = (h.mates[p.reviving].any ? h.mates[p.reviving].pos(al) : q.body.pos) + vec3{0, .08f, 0}; }
    n.help = h.help; n.help_t = h.help_t; n.help_at = h.help_at;
    // the two strongest hits of the last moment
    auto force = [](const HudState::Hurt& q) { return (1.f - smooth01((q.t - .55f) / .75f)) * lerpf(.6f, 1.f, sat(q.amount / 25.f)); }; for (size_t i = 0; i < h.hurt.size();) { h.hurt[i].t += c.dt; if (h.hurt[i].t > 1.3f) h.hurt.erase(h.hurt.begin() + (long)i); else i++; }
    int best[2] = {-1, -1}; for (int i = 0; i < (int)h.hurt.size(); i++) { const auto& q = h.hurt[(size_t)i]; if (dist_xz(q.from, p.body.pos) < .2f) continue; const f32 f = force(q); if (best[0] < 0 || f > force(h.hurt[(size_t)best[0]])) { best[1] = best[0]; best[0] = i; } else if (best[1] < 0 || f > force(h.hurt[(size_t)best[1]])) best[1] = i; }
    for (int b : best) if (b >= 0) { const auto& q = h.hurt[(size_t)b]; n.shot[n.shots++] = {turn(q.from - p.body.pos), sat((q.amount - 5.f) / 25.f), force(q), (u32)(std::fabs(q.from.x) * 977.f) * 31u + (u32)(std::fabs(q.from.z) * 977.f) + (u32)(q.amount * 8.f) + 1u}; }
    h.full_t = p.health < PLAYER_HP - .5f ? 0 : h.full_t + c.dt; if (std::fabs(p.plate_hp - h.armor) > .5f) { if (h.armor >= 0) h.armor_t = 0; h.armor = p.plate_hp; } h.armor_t += c.dt;
}

// ---- shapes ----
f32 row_w(std::span<const Bit> b) { f32 w = 0; bool any = false; for (auto& q : b) if (!q.s.empty()) { w += (any ? q.gap : 0) + text_w(q.t, q.s); any = true; } return w; }
f32 row(UiDrawList& d, f32 x, f32 base, int align, std::initializer_list<Bit> b) { const f32 w = row_w({b.begin(), b.size()}); x -= align == 0 ? w * .5f : align > 0 ? w : 0; bool any = false; for (auto& q : b) if (!q.s.empty()) { if (any) x += q.gap; x += put(d, q.t.a(-1), x, base, q.s); any = true; } return w; }
f32 dark_sign(UiDrawList* d, f32 x, f32 base, const TextStyle& t, const Now& n, f32 a) {
    a *= n.dark_a; if (n.dark_a < .02f) return 0;
    const f32 s = t.size * .84f, tw = n.dark_for.empty() ? 0.f : text_w(t, "Long blackout"); if (d) { icon(*d, "bolt", around({x + s * .5f, base - t.size * CAP * .5f}, s, s), fade(ink::amber, a), .7f); if (tw > 0) put(*d, t.a(-1).c(fade(ink::amber, a)), x + s + 6, base, "Long blackout"); } return s + (tw > 0 ? 6 + tw : 0);
}
void corner_shade(UiDrawList& d, vec2 corner, f32 w, f32 h, f32 k) {
    if (k < .01f) return;
    static constexpr vec2 FALL[6] = {{0, 1}, {.2f, .86f}, {.4f, .6f}, {.6f, .33f}, {.8f, .11f}, {1, 0}}; constexpr int N = 13; const f32 sx = corner.x > 1 ? -w : w, sy = corner.y > 1 ? -h : h; vec2 a[N], b[N]; Color ca[N], cb[N];
    for (int r = 0; r + 1 < 6; r++) { for (int i = 0; i < N; i++) { const f32 t = PI * .5f * i / (N - 1); const vec2 v{std::cos(t) * sx, std::sin(t) * sy}; a[i] = corner + v * FALL[r].x; b[i] = corner + v * FALL[r + 1].x; ca[i] = rgba(0, FALL[r].y * k); cb[i] = rgba(0, FALL[r + 1].y * k); } strip(d, a, b, ca, cb); }
}
void shot_mark(UiDrawList& d, vec2 m, f32 dir, f32 r, f32 half, f32 thin, f32 thick, f32 power, std::span<const vec2> fade_in, f32 glow, f32 a) {
    constexpr int N = 45; vec2 in2[N], in1[N], out1[N], out2[N], far[N]; Color none[N], dark[N], hot[N], deep[N], halo[N], clear[N]; const f32 e = px_size();
    for (int i = 0; i < N; i++) {
        const f32 u = 2.f * i / (N - 1) - 1, t = 1 - std::fabs(u); f32 s = 1; for (size_t j = 0; j + 1 < fade_in.size(); j++) if (t >= fade_in[j].x && t <= fade_in[j + 1].x) s = lerpf(fade_in[j].y, fade_in[j + 1].y, (t - fade_in[j].x) / std::max(1e-4f, fade_in[j + 1].x - fade_in[j].x));
        const f32 w = thin + (thick - thin) * std::pow(std::max(0.f, 1 - u * u), power), q = dir + u * half; const vec2 v{std::sin(q), -std::cos(q)}; s *= a;
        in2[i] = m + v * (r - 5); in1[i] = m + v * (r - e * .5f); out1[i] = m + v * (r + w); out2[i] = m + v * (r + w + e); far[i] = m + v * (r + w + glow * (.35f + .65f * (1 - u * u))); none[i] = rgba(0, 0); dark[i] = rgba(0, .42f * s); hot[i] = rgba(0xFF5A4C, s); deep[i] = rgba(0xFF3429, s); halo[i] = rgba(0xFF2A20, .42f * s); clear[i] = rgba(0xFF2A20, 0); }
    strip(d, in2, in1, none, dark); strip(d, out1, far, halo, clear); strip(d, in1, out1, hot, deep); strip(d, out1, out2, deep, clear);
}
void time_ring(UiDrawList& d, vec2 at, f32 r, f32 w, f32 v, Color c, f32 a) { ui_arc(d, at, r, w, 0, TAU, fade(c, .3f * a)); if (v > .002f) ui_arc(d, at, r, w, TAU * (1 - sat(v)), TAU, fade(c, a)); }
void tip(UiDrawList& d, vec2 at, f32 far, f32 turn, f32 w, f32 h, Color c) { const vec2 v{std::sin(turn), -std::cos(turn)}, s{-v.y, v.x}, b = at + v * far; const vec2 t[3] = {b + v * h, b - s * (w * .5f), b + s * (w * .5f)}; poly(d, t, c); }
void plate_icons(UiDrawList& d, f32 x, f32 y, f32 h, f32 step, f32 plate, Color c, f32 a) {
    for (int i = 0; i < MAX_PLATES; i++, x += step) { const Rect r{x, y, h, h}; const f32 v = sat(plate - i); icon(d, "plate_empty", r, fade(c, .55f * a), .8f); if (v > .02f) { ClipTo cut(d, {r.x - 1, r.y + r.h * (1 - v), r.w + 2, r.h * v + 1}); icon(d, "plate", r, fade(c, a)); } }
}
void guard_icon(UiDrawList& d, const HudState& h, f32 x, f32 y, f32 s, Color c, f32 a) {
    const f32 w = s * .56f, up = h.guard_up, hit = h.guard_hit_t < .25f ? 1 - h.guard_hit_t / .25f : 0.f, gone = h.guard_break_t < .55f ? h.guard_break_t / .55f : 0.f, v = gone > 0 ? 1.f : h.guard, r = s * .15f; const Rect q{x, y, w, s}, in = inset(q, s * .085f); const vec2 m{x + w * .5f, y + s * .5f}; const Color k = gone <= 0 && v < .3f && c.g > 110 ? fade(ink::amber, c.a / 255.f) : c;      // nearly broken: running low
    auto body = [&](f32 b) {
        ui_round(d, inset(q, -s * .03f), r, rgba(0, .34f * b)); frame(d, q, r, s * .055f, fade(k, b * lerpf(.75f, 1.f, up))); if (v > .01f) { ClipTo cut(d, {q.x, in.y + in.h * (1 - v), q.w, in.h * v + 1}); ui_round(d, in, r * .6f, fade(k, b * lerpf(.62f, 1.f, up))); }
        const Rect eye{q.x + w * .2f, q.y + s * .16f, w * .6f, s * .17f}; ui_round(d, eye, s * .035f, rgba(0x0C1012, .82f * b)); };
    if (gone > 0) { for (int i = 0; i < 2; i++) { Group g(d); { ClipTo cut(d, i ? Rect{m.x, y - 2, w, s + 4} : Rect{m.x - w, y - 2, w, s + 4}); body(1); } g.end(m, 1, {(i ? 1.f : -1.f) * s * .3f * gone, s * .55f * gone * gone}, a * (1 - gone)); } return; }
    if (hit > 0) frame(d, inset(q, -s * .16f * (1 - hit) - 1), r * 1.4f, s * .06f, fade(c, .8f * hit * a));
    Group g(d); body(1); g.end(m, 1 + .12f * up, {std::sin(hit * 19) * s * .07f * hit, 0}, a);
}
void cross_icon(UiDrawList& d, f32 x, f32 y, f32 s, Color c) { icon(d, "health", {x - s * .09f, y - s * .59f, s * 1.18f, s * 1.18f}, c, .75f); }
void keep_free(HudState& h, Rect r) { if (h.placed_n < (int)std::size(h.placed)) h.placed[h.placed_n++] = r; }
void at_edge(HudState& h, const Fallen& f, vec2 own, bool edge) { const int i = f.i; if (h.sign_set[i] && f.a >= .3f && edge != h.sign_edge[i]) h.sign_at[i] = h.sign_at[i] + h.sign_own[i] - own; h.sign_own[i] = own; h.sign_edge[i] = edge; }
vec2 make_room(Ctx& c, const Fallen& f, Rect b, f32 top, f32 gap) {
    HudState& h = c.h; vec2 &to = h.sign_to[f.i], &at = h.sign_at[f.i]; const bool fresh = !h.sign_set[f.i] || f.a < .3f; struct Spot { vec2 v; f32 cost = 1e5f; } any, safe;
    auto in_way = [&](vec2 v, f32 spare) { const Rect q = inset({b.x + v.x, b.y + v.y, b.w, b.h}, -spare); for (int i = 0; i < h.placed_n; i++) { const Rect& o = h.placed[i]; if (q.x < o.x + o.w && o.x < q.x + q.w && q.y < o.y + o.h && o.y < q.y + q.h) return &o; } return (const Rect*)nullptr; };
    auto push = [&](vec2 v, int side, f32 spare) {          // left, right, up or down until nothing is in the way
        const f32 g = gap + spare; for (int go = 0; go < 10; go++) { const Rect* o = in_way(v, spare); if (!o) break; switch (side) { case 0: v.x = o->x - g - b.w - b.x; break; case 1: v.x = o->x + o->w + g - b.x; break; case 2: v.y = o->y - g - b.h - b.y; break; default: v.y = o->y + o->h + g - b.y; } } return v; };
    auto fits = [&](vec2 v, f32 aside) { return !in_way(v, 0) && std::fabs(v.x) <= aside && (v.x == 0 || (b.x + v.x >= 20 && b.x + b.w + v.x <= c.W - 20)) && (v.y >= 0 || b.y + v.y >= top) && (v.y <= 0 || b.y + b.h + v.y <= c.H - 40); };
    auto cost = [](vec2 v) { return std::fabs(v.x) + (v.y > 0 ? 2 * v.y : -v.y); };                      // up is better than down: there the pole still leads to the friend
    for (int i = 0; i < 8; i++) {                           // the nearest place with room to spare, and the nearest one at all
        const bool roomy = i < 4; vec2 v = push({}, i & 3, roomy ? 24.f : 0.f); if ((i & 3) < 2) v.y -= .6f * std::fabs(v.x); if (!fits(v, 48)) continue;
        const f32 k = cost(v); if (roomy && k < safe.cost) safe = {v, k}; if (k + (roomy ? 0 : 20) < any.cost) any = {v, k + (roomy ? 0 : 20)}; }
    // Only far away? Something big covers the friend, the map for example. Then beside it and up from there: high above him the sign would point at somebody else.
    if (any.cost > 160) for (int side = 0; side < 2; side++) { const Rect* o = in_way({}, 12); if (!o) break; const vec2 v = push({side ? o->x + o->w + gap + 12 - b.x : o->x - gap - 12 - b.w - b.x, 0}, 2, 12); if (!fits(v, 260)) continue; const f32 k = cost(v) + 40; if (k < safe.cost) safe = {v, k}; if (k < any.cost) any = {v, k}; }
    const f32 most = std::fabs(to.x) > 70 ? 260.f : 70.f; bool stay = false; if (!fresh) {                        // where it was, a little closer to its own place, or pushed by a few points
        vec2 v = to * std::max(0.f, 1 - 3 * c.dt); if (length(v) < 1) v = {}; if (!fits(v, most)) v = to; if (!fits(v, most)) { const vec2 from = v; f32 least = 40; for (int i = 0; i < 4; i++) { const vec2 q = push(from, i, 0); const f32 k = length(q - from); if (k < least && fits(q, most)) { least = k; v = q; } } }
        stay = fits(v, most) && cost(v) <= safe.cost + 60; if (stay) to = v; }
    if (!stay) { to = any.v; if (any.cost > 9e4f) {        // no room near its place, the list of all keys is open for example: beside whatever stands there, and never off the screen
        to = push({}, 3, 0); to.y = std::min(to.y, c.H - 40 - b.h - b.y); f32 least = 1e5f; for (int i = 0; i < 2; i++) { const vec2 v = push({}, i, 0); if (fits(v, 1e5f) && std::fabs(v.x) < least) { least = std::fabs(v.x); to = v; } } } }
    keep_free(h, {b.x + to.x, b.y + to.y, b.w, b.h}); at = fresh ? to : vec2{damp(at.x, to.x, 14, c.dt), damp(at.y, to.y, 14, c.dt)}; h.sign_set[f.i] = true; h.sign_far[f.i] = length(to - at); return at;
}
void leader(UiDrawList& d, vec2 from, vec2 to, Color c, f32 a, bool cut) {
    if (to.y - from.y < 12) return;
    if (cut) { for (int i = 0; i < 8; i++) { const f32 k = a * (1 - i / 8.f); const vec2 p = between(from, to, i / 8.f), q = between(from, to, (i + 1) / 8.f); ui_line(d, p, q, 4, rgba(0, .3f * k)); ui_line(d, p, q, 2, fade(c, .85f * k)); } return; }
    ui_line(d, from, to, 4, rgba(0, .3f * a)); ui_line(d, from, to, 2, fade(c, .85f * a)); ui_round(d, around(to, 9, 9), 4.5f, fade(c, a)); }
vec2 body_spot(Ctx& c, vec3 at, Rect keep) { vec2 p; if (!c.lens.at(at, p)) p = {c.W * .5f, keep.y + keep.h}; p = {clampf(p.x, keep.x, keep.x + keep.w), clampf(p.y, keep.y, keep.y + keep.h)};
    return p; }
bool pole_end(const HudState& h, int n, f32 top, vec2& to) { bool cut = false; for (int i = 0; i < n; i++) if (const Rect& q = h.placed[i]; to.x > q.x - 6 && to.x < q.x + q.w + 6 && q.y >= top - 1 && q.y - 8 < to.y) { to.y = q.y - 8; cut = true; } return cut; }

// ---- Four corners: map, money, health and ammo each get a corner ----
static constexpr f32 M = 40, XL = 76, L = 50, S = 34;       // margin; three text sizes
void corners(Ctx& c, const Now& n, bool map) {
    UiDrawList& d = c.d; const f32 W = c.W, H = c.H, base = H - 62, calm = lerpf(1, FAINT, n.rest);
    if (map) { minimap_round(c, {M + MAP_R, M + MAP_R}, MAP_R, calm, false, 3); group(c, 1); }
    { Group g(d); corner_shade(d, {W, 0}, 760, 320, .64f); const f32 mw = put(d, num(bold(L, ink::green, 1)), W - M, M + L * CAP, n.money); if (n.gain_a > .02f) put(d, num(med(S, fade(ink::green, .85f * n.gain_a), 1)), W - M - mw - 16, M + L * CAP, n.gain); const f32 low = M + L * CAP + 11 + S * CAP, ww = row(d, W - M, low, 1, {{med(S, ink::amber), n.wave}, {num(med(S)), n.info, n.fight ? 18.f : 12.f}}); if (const f32 b = dark_sign(nullptr, 0, 0, med(S), n, 1); b > 0) dark_sign(&d, W - M - ww - 26 - b, low, med(S), n, 1); g.end({}, 1, {}, lerpf(1, FAINT, n.busy)); group(c, 1); }
    auto bar = [&](f32 x, f32 share, Color k, bool right, f32 lost) { const Rect r{x, H - M - 6, 240, 6}; ui_rect(d, inset(r, -1), rgba(0, .30f * n.bar)); ui_rect(d, r, rgba(0xffffff, .3f * n.bar)); if (lost > share + .004f) ui_rect(d, {x, r.y, r.w * lost, r.h}, fade(ink::red, .9f * n.bar)); const f32 w = r.w * sat(share); ui_rect(d, {right ? x + r.w - w : x, r.y, w, r.h}, fade(k, n.bar)); };
    if (n.up > .02f) {
        Group g(d); corner_shade(d, {0, H}, 620, 320, .5f); put(d, bold(XL, n.hp_ink), M, base, Str("%d", n.hp)); bar(M, n.life, n.hp_ink, false, n.lost); if (n.plates > .02f) plate_icons(d, M + 172, base - 34, 34, 38, n.plate, ink::white, n.plates); if (n.guard > .02f) guard_icon(d, c.h, M + 175 + 78 * n.plates, base - 37, 39, ink::white, n.guard);
        if (f32 b = show(c, HudState::Breath, c.p.stamina < .5f && c.p.drink_t <= 0); b > .02f) { ui_rect(d, {M, H - M + 5, 240, 2}, rgba(0xffffff, .16f * b)); ui_rect(d, {M, H - M + 5, 240 * sat(c.p.stamina), 2}, rgba(0xffffff, .75f * b)); } g.end({}, 1, {}, n.up * calm); group(c, n.up); }
    if (n.gun > .02f) {
        Group g(d); corner_shade(d, {W, H}, 620, 320, .4f); const f32 rw = put(d, med(S, n.reserve ? rgba(0xffffff, .8f) : ink::red, 1), W - M, base, Str("%d", n.reserve)); put_rounds(d, bold(XL, n.reload >= 0 ? fade(n.mag_ink, .6f) : n.mag_ink, 1), W - M - rw - 18, base, n);
        if (n.reload >= 0) bar(W - M - 240, n.reload, ink::amber, false, 0); else bar(W - M - 240, n.ammo, n.mag_ink, true, 0); g.end({}, 1, {}, n.gun * std::min(calm, lerpf(1, FAINT, n.busy))); group(c, n.gun); }
}
static Layout corners_layout(const Ctx& c) { Layout l; l.lamps = {M + MAP_R, 2 * MAP_R + 58}; l.place = {M + 2 * MAP_R + 26, M}; l.calls = {c.W - M, c.H - 184}; l.extras = {M + 268, c.H - 62 - XL * CAP * .5f}; l.sale = {c.W - M, 142}; return l; }
// A friend is down: one sign over them, or at the edge of the screen when they are out of sight. The red ring is the time that is left, the tip points at them. White as soon as somebody helps.
void friend_sign(Ctx& c, const Fallen& f, SignLook look) {
    UiDrawList& d = c.d; const bool above = look == SignLook::Bare, dial = look == SignLook::Dial; bool edge = false; const f32 R = dial ? 43.f : above ? 42.f : 44.f; vec2 p = c.lens.held(f.at, edge, 190, 210, edge_hold(c.h, f)); if (!edge) p.y -= R + 22; at_edge(c.h, f, p, edge); const vec2 m{c.W * .5f, c.H * .5f};
    TextStyle t = above || dial ? med(S) : bold(S); const bool helped = f.help > .01f, say = dial && !helped && c.h.floor_n < 2; const Str far_s("%.0f m", (f64)f.far); const std::string_view second = helped ? std::string_view("getting help") : (std::string_view)far_s; const f32 nw = std::min(text_w(t, f.name), 260.f), aw = helped ? 0.f : 25 * rise_k(f.rise), sw = text_w(med(S), second) + aw, tw = above ? nw + 17 + sw : std::max(nw + (say ? 15 + text_w(med(S), "down") : 0.f), sw), reach = R + 26 + tw; const f32 hold = sign_hold(c.h, f); const bool left = c.h.sign_turn[f.i] = p.x + reach > c.W - 24 ? p.x - reach > 24 : p.x - reach < 24 ? false : p.x > c.W * .72f - hold || (p.x < m.x + hold && p.x + reach > m.x - 80 - hold && std::fabs(p.y - m.y) < 250 + hold); t.align = above ? 0 : left ? 1 : -1;      // the name stands on the side that has room for it and leaves the crosshair free
    const f32 half = above ? std::max(tw * .5f, R) + 10 : R + 10; if (above) p.x = clampf(p.x, half + 14, c.W - half - 14); Rect box = above ? Rect{p.x - half, p.y - R - 50, 2 * half, 2 * R + 76} : Rect{left ? p.x - R - 26 - tw : p.x - R - 10, p.y - R - 10, 2 * R + 36 + tw, 2 * R + 40};
    vec2 spot{p.x, p.y + R + 22}; const int fixed = c.h.placed_n; p = p + make_room(c, f, box, 40); const bool cut = pole_end(c.h, fixed, p.y + R, spot);                    // the middle stays free, and two signs never cover each other
    const Color k = helped ? ink::white : ink::red; const f32 a = f.a * settled(c.h, f) * lerpf(1, .6f, c.p.ads); soft_dot(d, p, R * 1.7f, rgba(0, .5f * a)); ui_round(d, around(p, 2 * R, 2 * R), R, rgba(0x0C0F10, .6f * a)); if (!edge && p.y + R + 30 < spot.y) leader(d, {p.x, p.y + R + 20}, spot, k, a, cut);
    if (helped) { ui_arc(d, p, R, 3, 0, TAU, rgba(0xffffff, .35f * a)); ui_arc(d, p, R, 9, 0, TAU * f.help, fade(k, a)); } else if (dial) { ui_arc(d, p, R, 3, TAU * f.v, TAU, rgba(0xffffff, .4f * a)); ui_arc(d, p, R, 9, 0, TAU * f.v, fade(k, a)); } else if (above) { ui_arc(d, p, R, 6, 0, TAU, rgba(0xffffff, .26f * a)); ui_arc(d, p, R, 6, 0, TAU * f.v, fade(k, a)); } else time_ring(d, p, R, 6, f.v, k, a);
    tip(d, p, R + 8, edge ? std::atan2(p.x - m.x, m.y - p.y) : PI, 22, 14, fade(k, a)); text_mid(d, num(above || dial ? med(L, fade(ink::white, a), 0) : bold(L, fade(ink::white, a), 0)), p, Str("%d", (int)std::ceil(f.left))); t.color = fade(ink::white, a);
    if (above) { const TextStyle u = reg(S, rgba(0xffffff, .85f * a)); const f32 all = nw + 17 + sw, x = p.x - all * .5f, y = p.y - 74; shade(d, {x, y - 14, all, 28}, .8f * a, 44); text_fit(d, t.a(-1), {x, y}, 260, f.name); text_mid(d, u, {x + nw + 17, y}, second); if (aw > 0) floor_arrow(d, {x + all - 9, y}, 20, f.rise, rgba(0xffffff, a)); group(c, a); return; }
    const f32 x = p.x + (left ? -62.f : 62.f); shade(d, {left ? x - nw : x, p.y - 30, nw, 62}, .8f * a, 44); const TextStyle u = med(S, fade(ink::white, a), left ? 1 : -1); const f32 dw = say && left ? text_w(u, "down") + 15 : 0; text_fit(d, t, {x - dw, p.y - 19}, 260, f.name); if (say) text_mid(d, u, {left ? x : x + nw + 15, p.y - 19}, "down"); text_mid(d, med(S, rgba(0xffffff, (dial ? 1.f : .85f) * a), left ? 1 : -1), {x, p.y + 19}, second); if (aw > 0) floor_arrow(d, {left ? x - sw + 9 : x + sw - 9, p.y + 19}, 20, f.rise, rgba(0xffffff, a)); group(c, a);
}
// Helping somebody up: white only, so red stays free for the shots. Thick is done, thin is still to do.
void help_ring(Ctx& c, const Now& n, vec2 p, f32 R, f32 key) {
    UiDrawList& d = c.d; const f32 a = n.busy; soft_dot(d, p, R * 2.3f, rgba(0, .42f * a)); ui_arc(d, p, R, 5, 0, TAU, rgba(0, .3f * a)); ui_arc(d, p, R, 3, 0, TAU, rgba(0xffffff, .35f * a)); if (n.help_t > .002f) ui_arc(d, p, R, 12, 0, TAU * n.help_t, rgba(0xffffff, a)); key_cap(d, p, n.key, key, rgba(0xffffff, a), ink::dark); group(c, a);
}
static constexpr vec2 SOFT_END[] = {{0, 0}, {.4f, .85f}, {.68f, 1}, {1, 1}};
static void corners_world(Ctx& c, const Now& n) {
    const vec2 m{c.W * .5f, c.H * .5f}; for (int i = 0; i < n.shots; i++) { const Shot& s = n.shot[i]; const f32 half = std::asin((58 + 50 * s.hard) / 234); shot_mark(c.d, m, s.dir, 234, half, 0, 9 + 17 * s.hard, 1, SOFT_END, 16, s.a); }
    keep_free(c.h, around(m, 170, 150)); for (int i = 0; i < n.downs; i++) friend_sign(c, n.down[i], SignLook::Corner);
    if (n.busy > .02f) { const f32 a = n.busy; const vec2 p = body_spot(c, n.help_at, {c.W * .3f, c.H * .42f, c.W * .4f, c.H * .28f}); shade(c.d, {p.x - 110, p.y + 108, 220, 74}, .9f * a, 50); help_ring(c, n, p, 82, 56); put(c.d, bold(S, rgba(0xffffff, a), 0), p.x, p.y + 134, "Reviving " + n.help); put(c.d, med(S, rgba(0xffffff, .75f * a), 0), p.x, p.y + 176, "Timer paused"); }
}
static void corners_panel(Ctx& c, const Now& n) { corners(c, n, true); }

// ---- One line: a single thin line at the lower edge. Under it you, above it only a friend who needs help: who, where, how long. Sizes and gaps glide between a fight and a break ----
static constexpr f32 LINE = 111.5f, ROW = 76;               // height of the line above the lower edge; each friend who is down gets a row of his own
static void line_ends(const Ctx& c, f32& a, f32& b) { a = std::max(M, c.W * .5f - 592); b = std::min(c.W - M, a + 808); }
static void floor_shade(UiDrawList& d, f32 x0, f32 x1, f32 side, f32 H, f32 h, f32 k) {         // soft darkness along the lower edge
    static constexpr f32 F[6] = {0, .2f, .4f, .6f, .8f, 1}, UP[8] = {0, .25f, .37f, .5f, .62f, .75f, .87f, 1}; constexpr int N = 12; f32 X[N], q[N]; for (int i = 0; i < 6; i++) { X[i] = x0 - side + F[i] * side; q[i] = smooth01(F[i]); X[6 + i] = x1 + F[i] * side; q[6 + i] = smooth01(1 - F[i]); }
    for (int r = 0; r + 1 < 8; r++) { vec2 a[N], b[N]; Color ca[N], cb[N]; const f32 u = 1 - smooth01((UP[r] - .25f) / .75f), v = 1 - smooth01((UP[r + 1] - .25f) / .75f); for (int i = 0; i < N; i++) { a[i] = {X[i], H - h * UP[r]}; b[i] = {X[i], H - h * UP[r + 1]}; ca[i] = rgba(0x060809, k * u * q[i]); cb[i] = rgba(0x060809, k * v * q[i]); } strip(d, a, b, ca, cb); }
}
static void way_arrow(UiDrawList& d, vec2 at, f32 turn, Color k) {                          // points at a friend: up is straight ahead
    const f32 s = std::sin(turn), q = std::cos(turn); auto go = [&](std::initializer_list<vec2> p) { vec2 o[8]; int n = 0; for (vec2 v : p) o[n++] = at + vec2{v.x * q - v.y * s, v.x * s + v.y * q}; poly(d, {o, (size_t)n}, k); };
    go({{-.8f, -26.9f}, {19.6f, -4.9f}, {14.4f, 0}, {-.8f, -16.6f}}); go({{.8f, -26.9f}, {-19.6f, -4.9f}, {-14.4f, 0}, {.8f, -16.6f}}); go({{-3.5f, -19}, {3.5f, -19}, {3.5f, 25}, {-3.5f, 25}});
}
static void line_rows(Ctx& c, const Now& n, f32 x0, f32 x1, f32 line);
static void line_panel(Ctx& c, const Now& n) {
    HudState& h = c.h; UiDrawList& d = c.d; f32 x0, x1; line_ends(c, x0, x1); const f32 line = c.H - LINE, base = c.H - 44, r = n.rest, some = sat(h.rows), W = x1 - x0; floor_shade(d, x0, x1, 200, c.H, lerpf(220, 290, some) + ROW * std::max(0.f, h.rows - 1), lerpf(.6f, .52f, r * (1 - some)));
    // under the line: health, money, wave, ammo, spread evenly. What matters this moment is large
    const size_t cut = n.info.find(' '); const std::string_view info = n.info, one = info.substr(0, cut), two = cut == std::string::npos ? std::string_view{} : info.substr(cut + 1), wave = n.wave; const std::string wide_hp(std::to_string(n.hp).size(), '0'), wide_mag(std::to_string(n.size).size(), '0'), wide_spare(std::to_string(std::max(n.reserve, 100)).size(), '0');
    f32 k = lerpf(.945f, 1, r), w[4], dw = 0, gain_w = 0, hs = 0, ms = 0, ws = 0, as = 0, ss = 0; TextStyle hp, cash, plain, strong, mag, spare, more; auto bits = [&](Bit* b) { b[0] = {plain.c(ink::amber), "Wave", 0}; b[1] = {strong.c(ink::amber), wave.substr(5), ws * .31f}; const bool head = n.fight; b[2] = {head ? strong : plain, one, ws * (head ? .55f : .33f)}; b[3] = {head ? plain : strong, two, ws * .31f}; };
    for (int go = 0; go < 3; go++) {
        hs = lerpf(50, S, r) * k; ms = lerpf(S, 50, r) * k; ws = ms; as = lerpf(50, S, r) * k; ss = S * k; hp = bold(hs, mix(n.hp_ink, ink::red, 5 * (n.lost - n.life))); cash = num(med(ms, ink::green)); more = num(med(ss, ink::green)); plain = num(reg(ws)); strong = num(bold(ws)); mag = bold(as, n.mag_ink, 1); spare = num(reg(ss, n.reserve ? rgba(0xffffff, .85f) : ink::red, 1));
        for (TextStyle* t : {&hp, &cash, &more, &plain, &strong, &mag, &spare}) t->snap = r < .01f || r > .99f;
        Bit b[4]; bits(b); w[0] = hs * .7f + hs * .27f + text_w(num(hp), wide_hp) + (hs * .3f + 80 * k) * n.plates + (hs * .3f + 25 * k) * n.guard; w[1] = text_w(cash, n.money); dw = dark_sign(nullptr, 0, 0, plain, n, 1); w[2] = row_w(b) + (dw > 0 ? 18 * k + dw : 0); w[3] = rounds_w(mag, n, wide_mag) + 13 * k + text_w(spare, wide_spare); gain_w = go ? 0.f : (15 + text_w(more, n.gain)) * (1 - r); const f32 all = w[0] + w[1] + gain_w + w[2] + w[3]; if (all + (go ? 72 : 54) <= W) break; if (go) k *= (W - 72) / all; }
    const f32 gap = (W - w[0] - w[1] - gain_w - w[2] - w[3]) / 3, want[2] = {x0 + w[0] + gap, x0 + w[0] + w[1] + gain_w + 2 * gap}; for (int i = 0; i < 2; i++) h.slide[i] = h.slide[i] < 0 || h.tab ? want[i] : damp(h.slide[i], want[i], 14, c.dt);
    if (n.up > .02f) {
        const f32 a = n.up * lerpf(1, .8f, r); cross_icon(d, x0, base - .35f * hs, .7f * hs, fade(ink::white, a)); f32 x = x0 + hs * .97f; put(d, hp.c(fade(hp.color, a)), x, base, Str("%d", n.hp)); x += text_w(num(hp), wide_hp); if (n.plates > .02f) plate_icons(d, x + hs * .3f - 4 * k, base - .35f * hs - 21 * k, 42 * k, 40 * k, n.plate, ink::white, a * n.plates); if (n.guard > .02f) guard_icon(d, h, x + hs * .3f + (hs * .3f + 78 * k) * n.plates, base - .35f * hs - 21 * k, 42 * k, ink::white, a * n.guard);
        if (f32 b = show(c, HudState::Breath, c.p.stamina < .5f && c.p.drink_t <= 0); b > .02f) { ui_rect(d, {x0, base + 11, w[0], 2}, rgba(0xffffff, .16f * b * a)); ui_rect(d, {x0, base + 11, w[0] * sat(c.p.stamina), 2}, rgba(0xffffff, .75f * b * a)); } group(c, a); }
    if (n.busy < .98f) { const f32 a = 1 - n.busy; const f32 x = h.slide[0] + put(d, cash.c(fade(ink::green, a * lerpf(.85f, 1, r))), h.slide[0], base, n.money); if (gain_w > 0 && n.gain_a > .02f) put(d, more.c(fade(ink::green, a * n.gain_a * sat(1 - 3 * r))), x + 15, base, n.gain);      // gone before its room closes
        Bit b[4]; bits(b); for (Bit& q : b) q.t.color = fade(q.t.color, a * lerpf(.88f, 1, r)); if (n.hot && !n.fight) b[3].t.color = fade(ink::amber, a); const f32 rw = row(d, h.slide[1], base, -1, {b[0], b[1], b[2], b[3]}); if (dw > 0) dark_sign(&d, h.slide[1] + rw + 18 * k, base, plain, n, a); group(c, a); group(c, a); }
    if (n.gun > .02f) { const f32 a = n.gun * lerpf(1, .8f, std::max(r, n.busy)), sw = text_w(spare, wide_spare), mw = rounds_w(mag, n, wide_mag); put(d, spare.c(fade(spare.color, a)), x1, base, Str("%d", n.reserve)); put_rounds(d, mag.c(fade(mag.color, a * (n.reload >= 0 ? .6f : 1.f))), x1 - sw - 13 * k, base, n); if (n.reload >= 0) { const f32 rw = sw + 13 * k + mw; ui_rect(d, {x1 - rw, base + 10, rw, 4}, rgba(0xffffff, .3f * a)); ui_rect(d, {x1 - rw, base + 10, rw * n.reload, 4}, fade(ink::amber, a)); } group(c, a); }
    // the line itself: thin gray = all is well. Above it who needs help; red is the time that is left, white is help
    const f32 calm = .3f * (1 - some), e = W * .15f; if (calm > .01f) { grad_h(d, {x0, line - 1.5f, e, 3}, rgba(0xffffff, 0), rgba(0xffffff, calm)); ui_rect(d, {x0 + e, line - 1.5f, W - 2 * e, 3}, rgba(0xffffff, calm)); grad_h(d, {x1 - e, line - 1.5f, e, 3}, rgba(0xffffff, calm), rgba(0xffffff, 0)); }
    line_rows(c, n, x0, x1, line);
}
static void line_rows(Ctx& c, const Now& n, f32 x0, f32 x1, f32 line) {      // above the line: who needs help. Red is the time that is left, white is help
    UiDrawList& d = c.d; const f32 W = x1 - x0; f32 up = 0; auto level = [&](f32 share, f32 thick, Color q, f32 a) { const f32 y = line - up, x = std::round(W * sat(share)); ui_rect(d, {x0 + x, y - 1.5f, W - x, 3}, rgba(0xffffff, .55f * a)); ui_rect(d, {x0, y - thick * .5f, x, thick}, fade(q, a)); }; const TextStyle B = bold(L), P = reg(L); const f32 blank = L * .33f;
    if (n.busy > .02f) { const f32 a = n.busy, y = line - 25.5f; level(n.help_t, 15, ink::white, a); const Str left("%.1f", (f64)(1 - n.help_t) * REVIVE_S); const f32 tail = row(d, x1, y, 1, {{P.c(fade(ink::white, a)), "up in"}, {num(B).c(fade(ink::white, a)), left, blank}, {P.c(fade(ink::white, a)), "s", blank}}), x = x0 + put(d, P.c(fade(ink::white, a)), x0, y, "Reviving") + blank; text_fit(d, B.c(fade(ink::white, a)), {x, y - L * CAP * .5f}, x1 - tail - 40 - x, n.help); up += ROW * a; group(c, a); }
    for (int i = 0; i < n.downs; i++) {
        const Fallen& f = n.down[i]; const bool helped = f.help > .01f; const f32 a = f.a, y = line - 25.5f - up; const Color q = helped ? ink::white : ink::red, white = fade(ink::white, a); level(helped ? f.help : f.v, helped ? 11 : 7, q, a); const Str far_s("%.0f", (f64)f.far); const std::string left = clock_text(f.left); const std::string_view what = helped ? "gets help" : n.downs > 1 ? "" : "is down"; const Rect own = c.p.stance == Stance::Downed ? c.h.down_box : Rect{}; const f32 from = own.w > 0 && y > own.y && y - L * CAP < own.y + own.h ? own.x + own.w + 24 : x0;      /* at large sizes your own sign stands in the upper row: then its words begin beside it */
        const f32 whw = text_w(P, what), aw = 36 * rise_k(f.rise), tail = 44 + 58 + text_w(B, far_s) + blank + text_w(P, "m") + aw + 44 + text_w(num(B), left), nw = x1 - from - tail - whw - blank; f32 x = from; x += text_fit(d, (text_w(B, f.name) > nw ? bold(S) : B).c(white), {x, y - L * CAP * .5f}, nw + 1, f.name) + blank; x += put(d, P.c(white), x, y, what) + 44; way_arrow(d, {x + 20, y - 17.5f}, f.turn, fade(q, a)); x += 58; x += put(d, B.c(white), x, y, far_s) + blank; x += put(d, P.c(white), x, y, "m"); if (aw > 0) floor_arrow(d, {x + 24, y - 17.5f}, 29, f.rise, white); x += aw + 44; put(d, num(B).c(white), x, y, left); up += ROW * a; group(c, a); }
}
static void line_world(Ctx& c, const Now& n) {              // a shot is the same line, bent around the crosshair on the side it came from
    static constexpr vec2 FADE[] = {{0, 0}, {.24f, .26f}, {.6f, .84f}, {.84f, 1}, {1, 1}}; for (int i = 0; i < n.shots; i++) { const Shot& s = n.shot[i]; const f32 w = 7 + 8 * s.hard; shot_mark(c.d, {c.W * .5f, c.H * .5f}, s.dir, 284 - w * .5f, (20 + 12 * s.hard) * DEG, w, w, 1, FADE, 40 + 50 * s.hard, s.a); }
}
static Layout line_layout(const Ctx& c) { f32 a, b; line_ends(c, a, b); Layout l; const f32 y = ROW * c.h.rows, dark = 34 * c.h.vis[HudState::Lamps], sale = 38 * c.h.vis[HudState::Sale]; l.lamps = {M + 94, 46}; l.place = {M, M + dark}; l.calls = {c.W - M, c.H - 104}; l.extras = {a, c.H - 156 - y}; l.sale = {c.W * .5f, c.H - 154 - y}; l.sale_to = 0; l.slots = 190 + y + sale; l.say = 266 + y + sale; l.mine = l.say + 48; l.clock = false; return l; }

// ---- One corner: a round map inside the health ring, next to it ammo, money and the wave. Thick lines are what is there, thin lines what is missing ----
static constexpr f32 DIAL = 118, DX = 179, DY = 198, COL = 352, OPEN = 42 * DEG;             // radius of the ring, its middle, first column, half of the gap at the bottom
static Color tone(Color c, f32 k) { return mix(rgba(0x26292B), c, k); }                      // darker instead of see-through, so that numbers keep their contrast on any floor
static void corner_panel(Ctx& c, const Now& n) {
    HudState& h = c.h; UiDrawList& d = c.d; const f32 base = c.H - 56, r = n.rest, b = n.busy; const vec2 m{DX, c.H - DY}; const f32 kr = lerpf(1, .44f, r), kh = lerpf(1, .56f, r), km = lerpf(1, .5f, r) * lerpf(1, .77f, b), ks = lerpf(1, .57f, r) * lerpf(1, .85f, b), kl = lerpf(1, .8f, b);
    corner_shade(d, {0, c.H}, 440, 420, .5f); soft_oval(d, {500, c.H - 108}, 600, 300, rgba(0x06080A, .72f)); minimap_round(c, m, 104, 1, true, 0); group(c, 1);
    if (n.up > .02f) {
        const f32 a0 = PI + OPEN, all = TAU - 2 * OPEN, a = n.up, now = a0 + all * n.life, was = a0 + all * std::max(n.life, n.lost), end = a0 + all; if (end - was > .02f) ui_arc(d, m, DIAL, 3, was, end, rgba(0xffffff, .4f * kr * a)); if (was - now > .02f) ui_arc(d, m, DIAL, 9, now, was, fade(ink::red, a)); if (n.life > .002f) ui_arc(d, m, DIAL, 9, a0, now, fade(tone(n.hp_ink, kr), a));
        const TextStyle ht = med(48, fade(tone(n.hp_ink, kh), a), 0); put(d, ht, DX, base, Str("%d", n.hp)); const f32 w = text_w(num(ht), std::string(std::to_string(n.hp).size(), '0')); if (n.plates > .02f) plate_icons(d, DX + std::max(40.f, w * .5f + 14) - 4, base - 34, 34, 31, n.plate, tone(ink::white, kh), a * n.plates); if (n.guard > .02f) guard_icon(d, h, DX + std::max(40.f, w * .5f + 14) + 65 * n.plates, base - 37, 38, tone(ink::white, lerpf(kh, 1, h.guard_up)), a * n.guard);
        if (f32 q = show(c, HudState::Breath, c.p.stamina < .5f && c.p.drink_t <= 0); q > .02f) ui_arc(d, m, DIAL + 9, 2, a0, a0 + all * std::max(.01f, sat(c.p.stamina)), rgba(0xffffff, .75f * q * a)); }
    const TextStyle big_t = med(120, fade(tone(n.mag_ink, km * (n.reload >= 0 ? .7f : 1.f)), n.gun)), cash = num(med(40, tone(ink::green, kl))); const f32 mw = rounds_w(big_t, n, std::string(std::to_string(std::max(n.size, 10)).size(), '0')), want = std::max({512.f, COL + (mw + 28) * n.gun, COL + text_w(cash, n.money) + 36}); h.slide[0] = h.slide[0] < 0 ? want : damp(h.slide[0], want, 14, c.dt); const f32 x2 = h.slide[0];
    if (n.gun > .02f) { put_rounds(d, big_t, COL, base, n); put(d, reg(48, fade(n.reserve ? tone(ink::white, ks) : ink::red, n.gun)), x2, base, Str("%d", n.reserve)); if (n.reload >= 0) { ui_rect(d, {COL, base + 13, mw, 4}, rgba(0xffffff, .3f * n.gun)); ui_rect(d, {COL, base + 13, mw * n.reload, 4}, fade(ink::amber, n.gun)); } group(c, n.gun); }
    const f32 row_y = c.H - 172; put(d, cash, COL, row_y, n.money); if (n.gain_a > .02f) put(d, num(med(S, fade(ink::green, n.gain_a))), COL, c.H - 215, n.gain); f32 x = x2 + put(d, med(40, tone(ink::amber, kl)), x2, row_y, n.wave); if (n.fight) { ui_round(d, around({x + 13, row_y - 14}, 5, 5), 2.5f, tone(ink::white, kl)); x += 26; } else x += 14; x += put(d, num(med(40, tone(n.hot && !n.fight ? ink::amber : ink::white, kl))), x, row_y, n.info); dark_sign(&d, x + 22, row_y, med(40), n, kl); group(c, 1);
}
static void corner_world(Ctx& c, const Now& n) {
    static constexpr vec2 FADE[] = {{0, 0}, {.2f, .18f}, {.6f, 1}, {1, 1}}; const vec2 m{c.W * .5f, c.H * .5f}; for (int i = 0; i < n.shots; i++) { const Shot& s = n.shot[i]; const f32 t = 8 + 12 * s.hard; shot_mark(c.d, m, s.dir, 236, (18 + 9 * s.hard) * DEG, .16f * t, t, 1.25f, FADE, 14, s.a); }
    keep_free(c.h, around(m, 170, 150)); for (int i = 0; i < n.downs; i++) friend_sign(c, n.down[i], SignLook::Dial);
    if (n.busy > .02f) { const vec2 p = body_spot(c, n.help_at, {c.W * .3f, c.H * .42f, c.W * .4f, c.H * .28f}); shade(c.d, {p.x - 120, p.y - 142, 240, 30}, .9f * n.busy, 50); help_ring(c, n, p, 86, 58); put(c.d, med(40, rgba(0xffffff, n.busy), 0), p.x, p.y - 111, "Reviving " + n.help); }
}
static Layout corner_layout(const Ctx& c) { Layout l; const bool room = c.W * .5f - 254 > 620; l.lamps = {DX, c.H - DY - DIAL - 28}; l.place = {M, M}; l.calls = {c.W - M, c.H - 104}; l.extras = {COL, c.H - 288}; l.sale = room ? vec2{c.h.slide[0] + 24, c.H - 230} : vec2{COL + 24, c.H - 330}; l.sale_to = -1; l.slots = room ? 84 : 270; l.say = room ? 240 : 340; l.mine = room ? 190 : 390; return l; }


// ==== All information: the same three styles with everything there is, all the time. Nothing changes place between a fight and a break; what somebody does not have is faint ====
static void health_bar(UiDrawList& d, Rect r, f32 v, f32 lost, Color k, f32 a, bool right = false) { ui_rect(d, inset(r, -1), rgba(0, .34f * a)); ui_rect(d, r, rgba(0xffffff, .28f * a)); if (lost > v + .004f) ui_rect(d, {r.x, r.y, r.w * lost, r.h}, fade(ink::red, a)); const f32 w = r.w * sat(v); if (w > .3f) ui_rect(d, {right ? r.x + r.w - w : r.x, r.y, w, r.h}, fade(k, a)); }
static void breath_line(UiDrawList& d, const Ctx& c, Rect r, f32 a) { if (a < .02f) return; ui_rect(d, r, rgba(0xffffff, .16f * a)); ui_rect(d, {r.x, r.y, r.w * sat(c.p.stamina), r.h}, rgba(0xffffff, .75f * a)); }
static void rounds_bar(Ctx& c, const Now& n, Rect r, f32 a) { const bool load = n.reload >= 0; health_bar(c.d, r, load ? n.reload : n.ammo, 0, load ? ink::amber : n.mag_ink, a, !load); }

// ---- Four corners: quiet lines under each other, no boxes. Upper left where you are and who is with you, upper right the store, lower left you, lower right your guns ----
static constexpr f32 TEXT = 26, TINY = 22, SIDE = 214, KEYS = 23;            // the two small sizes, width of the left column, height of the key caps
static void corners_info(Ctx& c, const Now& n, const Info& q) {
    HudState& h = c.h; UiDrawList& d = c.d; const f32 W = c.W, H = c.H, base = H - 62, a = q.self;
    constexpr f32 under = 2 * MAP_R + M; corner_shade(d, {0, 0}, 490, 450, .46f); shade(d, {-60, under + 12, 60 + M + SIDE - 10, 60 + 49 * (f32)q.mates}, 1.35f, 74); minimap_round(c, {M + MAP_R, M + MAP_R}, MAP_R, 1, false, 3); fact(c, Fact::Map, {M, M, 2 * MAP_R, 2 * MAP_R}); place_name(c, q, {M, under + 24}, med(TEXT), SIDE); lamp_row(c, {M, under + 65}, 18, SIDE, 40); mate_lines(c, q, {M, under + 96}, SIDE, 36, {0, 49}, TINY);
    corner_shade(d, {W, 0}, 780, 400, .62f); const f32 mw = put(d, num(bold(L, ink::green, 1)), W - M, M + L * CAP, n.money), low = M + L * CAP + 12 + S * CAP, ww = wave_words_w(q, S, 18); fact(c, Fact::Money, {W - M - mw, M, mw, L * CAP}); wave_words(c, n, q, W - M, low, 1, S, 18); if (const f32 b = dark_sign(nullptr, 0, 0, med(S), n, 1); b > 0) dark_sign(&d, W - M - ww - 26 - b, low, med(S), n, 1);
    incomes(c, {W - M, 139}, 1, 28, 2, TEXT); feed(c, {W - M, 203 + 32 * h.vis[HudState::Sale]}, 1, 32, 5, TINY, false, 340);
    if (a > .02f) {
        corner_shade(d, {0, H}, 820, 330, .52f * a); put(d, bold(XL, fade(n.hp_ink, a)), M, base, Str("%d", n.hp)); fact(c, Fact::Health, {M, base - XL * CAP, 150, XL * CAP}); health_bar(d, {M, H - M - 6, 240, 6}, n.life, n.lost, n.hp_ink, a); breath_line(d, c, {M, H - M + 5, 240, 2}, q.breath * a); const f32 y = base - 17; plate_icons(d, M + 168, base - 34, 34, 37, n.plate, ink::white, a); fact(c, Fact::Plates, {M + 168, base - 34, 71, 34});
        f32 x = M + 262; x += shield_sign(c, q, {x, y}, 39, 28, ink::white, a) + 22; medkit_sign(c, q, {x, y}, 34, KEYS, ink::white, a); x += medkit_w(c, 34, KEYS) + 16; if (q.wind > .02f) { icon(d, "revive", around({x + 16, y}, 32, 32), fade(ink::white, q.wind * a), .7f); fact(c, Fact::Wind, {x, y - 16, 32, 32}); } x += 46; if (q.light > .02f) { icon(d, "flashlight", around({x + 15, y}, 30, 30), fade(c.p.flashlight ? ink::white : rgba(0xffffff, .45f), q.light * a), .7f); fact(c, Fact::Light, {x, y - 15, 30, 30}); }
        drink_sign(c, q, {M, H - 146}, 30, a); }
    run_signs(c, q, {M + 16 + (q.drink_k > .02f ? drink_w(30) + 26 : 0), H - 146}, 1, 98, 30);
    if (a > .02f) {
        corner_shade(d, {W, H}, 900, 380, .5f * a); const f32 g = a * n.gun, r = W - M, rw = text_w(num(med(S)), n.reserve > 999 ? "0000" : "000"); put(d, med(S, fade(n.reserve ? rgba(0xffffff, .8f) : ink::red, std::max(g, n.gun)), 1), r, base, Str("%d", n.reserve)); put_rounds(d, bold(XL, fade(n.mag_ink, n.gun * (n.reload >= 0 ? .6f : 1.f)), 1), r - rw - 16, base, n); if (n.gun > .02f) rounds_bar(c, n, {r - 240, H - M - 6, 240, 6}, n.gun); fact(c, Fact::Rounds, {r - 240, base - XL * CAP, 240, XL * CAP + 22});
        put(d, med(TEXT, rgba(0xffffff, .92f * std::max(a, n.gun)), 1), r, base - XL * CAP - 17, q.gun); const f32 nw = text_w(med(TEXT), q.gun); fact(c, Fact::Gun, {r - nw, base - XL * CAP - 17 - TEXT * CAP, nw, TEXT * CAP}); other_gun(c, q, {r - 240 - 28 - 206, base - 36, 206, 38}, TEXT, KEYS, ink::white, a);
        for (int i = 0; i < 6; i++) { const vec2 at{r - 20 - (f32)(5 - i) * 58, H - 212}; if (i < 4) things(c, q, BAG[i], at, 34, KEYS, ink::white, a, 34); else call_sign(c, q, i - 4, at, 36, KEYS, ink::white, a, 34); } }
    (void)h;
}
static Layout corners_info_layout(const Ctx& c) { Layout l = corners_layout(c); l.all = true; l.clock = false; l.wide = std::max(560.f, c.W - 2 * (M + 300)); l.sale = {c.W - M, 192}; return l; }

// ---- One line: under it you in two rows, above it the people. On a screen that is too narrow for all of it the place and the friends stand on the line, at its ends ----
static constexpr f32 TOP = 120, GAP = 26, W_MAP = 176, W_PLACE = 212, W_HP = 204, W_GUN = 178, W_OTHER = 116, W_BAG = 300, W_WAVE = 272, W_MATES = 200, ROW0 = 50;
struct Strip { f32 x0 = 0, x1 = 0, gap = GAP; bool wide = false; };
static Strip strip_of(const Ctx& c) {
    int mates = 0; for (int i = 0; i < SIM_PLAYERS; i++) mates += i != c.me && c.s.players[i].active; Strip s; const f32 least = W_MAP + W_HP + W_GUN + W_OTHER + W_BAG + W_WAVE, all = least + W_PLACE + (mates ? W_MATES : 0), room = c.W - 2 * M; const int gaps = mates ? 7 : 6; s.wide = room >= all + (f32)gaps * 20; const f32 sum = s.wide ? all : least; const int k = s.wide ? gaps : 5; s.gap = clampf((room - sum) / (f32)k, 8, s.wide ? 34.f : 30.f); const f32 w = std::min(room, sum + (f32)k * s.gap); s.x0 = c.W * .5f - w * .5f; s.x1 = s.x0 + w; return s;
}
static f32 above_line(const Ctx& c, const Strip& s) { return (s.wide ? 0.f : ROW0) + ROW * c.h.rows; }
static void line_info(Ctx& c, const Now& n, const Info& q) {
    UiDrawList& d = c.d; const f32 H = c.H, line = H - TOP, ya = H - 83, yb = H - 34, a = q.self; const Strip s = strip_of(c); floor_shade(d, s.x0, s.x1, 180, H, s.wide ? 250 : 300, .78f); f32 x = s.x0; auto next = [&](f32 w) { x += w + s.gap; };
    minimap_box(c, {x, H - 108, W_MAP, 94}, false); frame(d, {x, H - 108, W_MAP, 94}, 0, 1.3f, rgba(0xffffff, .3f)); fact(c, Fact::Map, {x, H - 108, W_MAP, 94}); next(W_MAP);
    if (s.wide) { place_name(c, q, {x, ya}, med(TEXT), W_PLACE); lamp_row(c, {x, yb}, 18, W_PLACE); next(W_PLACE); } else { place_name(c, q, {x = s.x0, line - 25}, med(TEXT), 176); lamp_words(c, {s.x0 + 196, line - 19}, 18, 13, 1); x = s.x0 + W_MAP + s.gap; }
    if (a > .02f) {                                         // health and what protects it
        cross_icon(d, x, ya, 32, fade(ink::white, a)); put(d, bold(48, fade(n.hp_ink, a)), x + 42, ya + 48 * CAP * .5f, Str("%d", n.hp)); fact(c, Fact::Health, {x, ya - 17, 122, 34}); plate_icons(d, x + 131, ya - 17, 34, 37, n.plate, ink::white, a); fact(c, Fact::Plates, {x + 131, ya - 17, 71, 34}); health_bar(d, {x, H - 60, W_HP, 5}, n.life, n.lost, n.hp_ink, a); breath_line(d, c, {x, H - 53, W_HP, 2}, q.breath * a);
        const f32 sw = shield_sign(c, q, {x, yb}, 30, TINY, ink::white, a); medkit_sign(c, q, {x + sw + 20, yb}, 26, KEYS - 1, ink::white, a); const f32 e = x + sw + 20 + medkit_w(c, 26, KEYS - 1) + 10; if (q.wind > .02f) { icon(d, "revive", around({e + 11, yb}, 24, 24), fade(ink::white, q.wind * a), .7f); fact(c, Fact::Wind, {e, yb - 12, 22, 24}); } }
    next(W_HP); if (a > .02f) {                             // the gun in his hands, and the other one
        const TextStyle big = bold(48, fade(n.mag_ink, n.gun * (n.reload >= 0 ? .6f : 1.f))), rest = med(30, fade(n.reserve ? rgba(0xffffff, .82f) : ink::red, n.gun)); const f32 mw = rounds_w(big, n, std::string(std::to_string(std::max(n.size, 10)).size(), '0')); put_rounds(d, big, x, ya + 48 * CAP * .5f, n); put(d, rest, x + mw + 12, ya + 48 * CAP * .5f, Str("%d", n.reserve)); if (n.gun > .02f) rounds_bar(c, n, {x, H - 60, W_GUN, 5}, n.gun); fact(c, Fact::Rounds, {x, ya - 17, W_GUN, 45}); text_fit(d, med(TINY, rgba(0xffffff, .92f * std::max(a, n.gun))), {x, yb}, W_GUN, q.gun); fact(c, Fact::Gun, {x, yb - 9, W_GUN, 18}); next(W_GUN);
        const WeaponSlot& g = *q.other; const bool none = g.id == WeaponId::None; const f32 v = a * (none ? NONE : .92f), kw = cap_w(c, q.other_at ? "weapon2" : "weapon1", KEYS - 1); cap(c, {x + kw * .5f, yb}, q.other_at ? "weapon2" : "weapon1", KEYS - 1, v); fact(c, Fact::Other, {x, ya - 20, W_OTHER, yb + 11 - ya + 20}); if (none) ui_rect(d, around({x + W_OTHER * .5f, ya}, 26, 3), rgba(0xffffff, v)); else { const bool dry = wdef(g.id).mag > 0 && !g.mag && !g.reserve; weapon_icon(d, g.id, {x, ya - 20, W_OTHER, 40}, fade(dry ? ink::red : ink::white, v), .6f); if (wdef(g.id).mag > 0) { const TextStyle t = num(med(TINY, fade(dry ? ink::red : ink::white, v))); const f32 w = text_mid(d, t, {x + kw + 10, yb}, q.rounds); text_mid(d, t.c(fade(t.color, .75f)), {x + kw + 10 + w + 8, yb}, q.spare); } }
        next(W_OTHER); for (int i = 0; i < 6; i++) { const vec2 at{x + 20 + (f32)i * (W_BAG - 40) / 5, ya}; if (i < 4) things(c, q, BAG[i], at, 34, KEYS - 1, ink::white, a, yb - ya); else call_sign(c, q, i - 4, at, 36, KEYS - 1, ink::white, a, yb - ya); } }
    else next(W_GUN), next(W_OTHER);
    next(W_BAG); if (s.wide && q.mates) mate_lines(c, q, {x, H - 109}, W_MATES, 27, {0, 34}, 20); const f32 r = s.x1, mw = put(d, num(bold(42, ink::green, 1)), r, ya + 42 * CAP * .5f, n.money); fact(c, Fact::Money, {r - mw, ya - 15, mw, 30}); if (const f32 b = dark_sign(nullptr, 0, 0, med(TINY), n, 1); b > 0) dark_sign(&d, r - mw - 18 - b, ya + 8, med(TINY), n, 1); { const f32 most = s.wide ? W_WAVE : std::clamp(r - x + 8, 180.f, W_WAVE), size = 24 * std::min(1.f, most / wave_words_w(q, 24, 14));      /* on the narrowest screen with the biggest size the keys beside it reach over here */ wave_words(c, n, q, r, yb + TEXT * CAP * .5f, 1, size, 14 * size / 24); }
    if (!s.wide && q.mates) mate_lines(c, q, {s.x1 - (f32)q.mates * 190 + 14, line - 42}, 176, 32, {190, 0}, 20);
    // the line: thin gray = all is well
    const f32 W = s.x1 - s.x0, calm = .34f * (1 - sat(c.h.rows)), e = W * .12f, up = line - above_line(c, s), base = s.wide ? line : line - ROW0; if (calm > .01f) { grad_h(d, {s.x0, line - 1.5f, e, 3}, rgba(0xffffff, 0), rgba(0xffffff, calm)); ui_rect(d, {s.x0 + e, line - 1.5f, W - 2 * e, 3}, rgba(0xffffff, calm)); grad_h(d, {s.x1 - e, line - 1.5f, e, 3}, rgba(0xffffff, calm), rgba(0xffffff, 0)); } line_rows(c, n, s.x0, s.x1, base);
    drink_sign(c, q, {s.x0, up - 30}, 28, a); run_signs(c, q, {s.x0 + 16 + (q.drink_k > .02f ? drink_w(28) + 26 : 0), up - 30}, 1, 98, 28); incomes(c, {s.x1, up - 26}, 1, -28, 2, TEXT); feed(c, {s.x1, up - 88}, 1, -32, 4, TINY, false, 340); if (q.light > .02f) { icon(d, "flashlight", around({s.x0 + W_MAP + s.gap + 15, up - 30}, 28, 28), fade(c.p.flashlight ? ink::white : rgba(0xffffff, .45f), q.light), .7f); }
}
static Layout line_info_layout(const Ctx& c) { const Strip s = strip_of(c); const f32 y = above_line(c, s), sale = 38 * c.h.vis[HudState::Sale]; Layout l = line_layout(c); l.all = true; l.sale = {c.W * .5f, c.H - TOP - 40 - y}; l.slots = TOP + 78 + y; l.say = TOP + 62 + y + sale; l.mine = l.say + 48; return l; }

// ---- One corner: one block around the dial. Beside it the guns and what is in the pockets, over them money and the wave; above it the place and the people ----
static constexpr f32 BX = 336, BX2 = 604;                   // the two columns beside the dial
static void corner_info(Ctx& c, const Now& n, const Info& q) {
    UiDrawList& d = c.d; const f32 H = c.H, base = H - 58, a = q.self; const vec2 m{DX, H - DY}; corner_shade(d, {0, H}, 560, 560, .5f); shade(d, {-60, H - 412 - 49 * (f32)q.mates, 60 + M + SIDE + 10, 70 + 49 * (f32)q.mates}, 1.45f, 74); soft_oval(d, {520, H - 124}, 640, 330, rgba(0x06080A, .66f)); minimap_round(c, m, 104, 1, true, 0); fact(c, Fact::Map, around(m, 208, 208));
    if (a > .02f) {
        const f32 a0 = PI + OPEN, all = TAU - 2 * OPEN, now = a0 + all * n.life, was = a0 + all * std::max(n.life, n.lost), end = a0 + all; if (end - was > .02f) ui_arc(d, m, DIAL, 3, was, end, rgba(0xffffff, .4f * a)); if (was - now > .02f) ui_arc(d, m, DIAL, 9, now, was, fade(ink::red, a)); if (n.life > .002f) ui_arc(d, m, DIAL, 9, a0, now, fade(n.hp_ink, a)); if (q.breath > .02f) ui_arc(d, m, DIAL + 9, 2, a0, a0 + all * std::max(.01f, sat(c.p.stamina)), rgba(0xffffff, .75f * q.breath * a));
        put(d, med(48, fade(n.hp_ink, a), 0), DX, base, Str("%d", n.hp)); fact(c, Fact::Health, {DX - 38, base - 34, 76, 34}); plate_icons(d, DX - 48 - 66, base - 33, 32, 33, n.plate, ink::white, a); fact(c, Fact::Plates, {DX - 114, base - 33, 65, 32}); shield_sign(c, q, {DX + 50, base - 17}, 34, TINY, ink::white, a);
        // the guns: rounds large, the name over them, the other one beside
        const TextStyle big_t = med(92, fade(n.mag_ink, n.gun * (n.reload >= 0 ? .65f : 1.f))); const f32 mw = rounds_w(big_t, n, std::string(std::to_string(std::max(n.size, 10)).size(), '0')); put_rounds(d, big_t, BX, base, n); put(d, med(40, fade(n.reserve ? rgba(0xffffff, .85f) : ink::red, n.gun)), BX + mw + 14, base, Str("%d", n.reserve)); if (n.gun > .02f) rounds_bar(c, n, {BX, base + 14, 206, 5}, n.gun); fact(c, Fact::Rounds, {BX, base - 65, 206, 84});
        text_fit(d, med(TEXT, rgba(0xffffff, .92f * std::max(a, n.gun))), {BX, H - 145}, BX2 - BX - 24, q.gun); fact(c, Fact::Gun, {BX, H - 154, BX2 - BX - 24, 18}); other_gun(c, q, {BX2, base - 21, 304, 36}, TEXT, KEYS, ink::white, a);
        for (int i = 0; i < 7; i++) { const vec2 at{BX2 + 18 + (f32)i * 49, H - 145}; if (i < 5) things(c, q, BAG[i], at, 32, KEYS - 1, ink::white, a, 32); else call_sign(c, q, i - 5, at, 34, KEYS - 1, ink::white, a, 32); }
    }
    f32 x = BX; const f32 yt = H - 282; if (q.wind * a > .02f) { icon(d, "revive", around({x + 14, yt}, 28, 28), fade(ink::white, q.wind * a), .7f); fact(c, Fact::Wind, {x, yt - 14, 28, 28}); x += 44; } if (q.drink_k * a > .02f) { drink_sign(c, q, {x, yt}, 28, a); x += drink_w(28) + 22; } run_signs(c, q, {x + 16, yt}, 1, 92, 28); x += 92 * (f32)q.runs; if (q.light * a > .02f) { icon(d, "flashlight", around({x + 14, yt}, 28, 28), fade(c.p.flashlight ? ink::white : rgba(0xffffff, .45f), q.light * a), .7f); fact(c, Fact::Light, {x, yt - 14, 28, 28}); }
    const f32 mw = put(d, num(bold(40, ink::green)), BX, H - 180, n.money); fact(c, Fact::Money, {BX, H - 208, mw, 28}); incomes(c, {BX + std::max(mw, 130.f) + 20, H - 194}, -1, 28, 1, TEXT); wave_words(c, n, q, BX, H - 226, -1, 32, 18); if (n.dark_a > .02f) dark_sign(&d, BX + wave_words_w(q, 32, 18) + 24, H - 226, med(TEXT), n, 1);
    // above the dial
    {   Group g(d); lamp_row(c, {M, H - 351}, 18, SIDE + 24, 40); g.end({}, 1, {}, under_prompt(c, {M, H - 374, SIDE + 24, 34})); } {   Group g(d); place_name(c, q, {M, H - 393}, med(TEXT), 260); g.end({}, 1, {}, under_prompt(c, {M, H - 408, 260, 30})); } const f32 top = H - 420 - 49 * (f32)q.mates; mate_lines(c, q, {M, top}, SIDE + 24, 36, {0, 49}, TINY); feed(c, {M, top - 26}, -1, -32, 4, TINY, false, 330);
}
static Layout corner_info_layout(const Ctx& c) { Layout l = corner_layout(c); l.all = true; l.clock = false; l.sale = {BX + 24, c.H - 282 - 38 * std::max({c.h.vis[HudState::Drink], c.h.medkit_k, c.s.scan_t > 0 ? 1.f : 0.f})}; const bool room = c.W * .5f - 254 > 916; l.slots = room ? 84.f : 320.f; l.say = room ? 206.f : 316.f; l.mine = l.say + 46; return l; }

const HudStyle HUD_STYLE[HUD_CALM] = {
    {"Four corners", "Map, money, health and ammo each get a corner.", corners_layout, corners_world, corners_panel, corners_info_layout, corners_info},
    {"One line", "One line at the bottom. The rest of the screen stays free.", line_layout, line_world, line_panel, line_info_layout, line_info},
    {"Nothing but the gun", "Ammo is on the gun. The rest keeps out of the way.", bare_layout, bare_world, bare_panel, bare_info_layout, bare_info},
    {"Around the crosshair", "Health and ammo sit right where you aim.", scope_layout, scope_world, scope_panel, scope_info_layout, scope_info},
    {"Price tags", "Looks like store labels: barcode health, price-tag ammo.", tags_layout, tags_world, tags_panel, tags_info_layout, tags_info},
    {"One corner", "Everything in the bottom left corner, next to the map.", corner_layout, corner_world, corner_panel, corner_info_layout, corner_info}};
f32 hud_size_most(int i, f32 width) { return std::clamp(std::floor(width / (i == 5 || i == 3 ? 1440 : 1329) * 20 + .01f) * .05f, .75f, i == 5 ? 1.15f : 1.3f); }      // at 130 % a 16:10 screen is 1329 points wide, less is too narrow for all of them. "Around the crosshair" and "One corner" need more, and over the numbers of the latter a prompt still wants its place
const char* hud_style_name(int i) { return i >= 0 && i < HUD_CALM ? HUD_STYLE[i].name : "Everything"; }
const char* hud_style_text(int i) { return i >= 0 && i < HUD_CALM ? HUD_STYLE[i].text : "Big panels with everything on them, the map as large as it gets."; }
} // namespace bf
