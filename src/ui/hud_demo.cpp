// Black Friday - moments of a match, so that the settings can show what a HUD style looks like without starting a game. Both ways are drawn by the real HUD code:
// hud_demo_draw(): made-up numbers over a picture of the store, for the small box beside the settings and whenever no 3D scene is to be had;
// hud_demo_play(): a real little match that plays by itself, the real rules with a scripted player. The app draws it as its 3D scene, see UiEnv::stage.
#include "ui/hud_style.h"
#include "ui/menu.h"
namespace bf {
struct HudDemo {
    Sim s; View v; HudState* h = hud_create(); int scene = -1; f32 t = 0, again = 0; UiDrawList d; ~HudDemo() { hud_destroy(h); }
    bool live = false; View wide; std::vector<SimEvent> fresh; u32 cut = 0, round = 0; f32 rest = 0, burst = 0, fov = 1; vec3 home, eye[2]; f32 home_yaw = 0, yaw[2] = {}, pitch[2] = {}, aim_yaw = 0, aim_pitch = 0; u16 target = 0; bool trigger = false;      // the match that plays by itself: [0] a tick ago, [1] now
};
void HudDemoDeleter::operator()(HudDemo* m) const { delete m; }
HudDemoPtr hud_demo_create() { return HudDemoPtr(new HudDemo); }
static constexpr f32 DEMO_FOV = .8815f, DOWN = -24 * DEG, ASIDE = 11 * DEG, TICK_S = 1 / 60.f;   // the camera of the pictures (art/ui/preview.txt): 80 degrees wide; the one with the friend on the floor looks down and a little past him, or the gun would cover him
static constexpr vec3 HERO{-36.6f, 0, -23.6f}; static constexpr f32 HERO_YAW = 167 * DEG;      // where it stands: the camera "hero" of the store

// ---- made-up numbers over a picture ----
static void stage(HudDemo& m, int scene) {                  // who stands where and who has what
    Sim& s = m.s; hud_destroy(m.h); m.h = hud_create(); s = Sim{}; m.scene = scene; m.live = false; m.t = 0; m.again = .25f; s.tick = 3600; m.h->start_t = 60; m.h->zone = m.h->zone_new = -1;
    Player& p = s.players[0]; p.active = p.connected = true; std::snprintf(p.name, sizeof p.name, "Marcus"); p.body.pos = HERO; p.yaw = scene == DEMO_REVIVE ? HERO_YAW - ASIDE : HERO_YAW; p.body.grounded = true; p.pitch = scene == DEMO_REVIVE ? DOWN : 0.f; p.stamina = 1;
    WeaponSlot a{WeaponId::AssemblyRequired}, b{WeaponId::StockingStuffer}; a.mag = (u16)weapon_mag_size(a); a.reserve = 180; b.mag = (u16)weapon_mag_size(b); b.reserve = 60; p.weapons[0] = a; p.weapons[1] = b;
    m.v = View{}; m.v.eye = p.eye_pos(); m.v.rot = quat_yaw_pitch_roll(p.yaw, p.pitch, 0); m.v.fov_y = DEMO_FOV; Player& q = s.players[1]; q.active = q.connected = true; std::snprintf(q.name, sizeof q.name, "Dana");
    auto ahead = [&](f32 far, f32 right) { return p.body.pos + vec3{-std::sin(p.yaw), 0, -std::cos(p.yaw)} * far + vec3{std::cos(p.yaw), 0, -std::sin(p.yaw)} * right; };
    auto foe = [&](int i, f32 far, f32 right) { Enemy& e = s.enemies[i]; e.id = (u16)(100 + i); e.type = EnemyType::Assault; e.state = EState::Move; e.hp = e.hp_max = edef(e.type).hp; e.pos = ahead(far, right); e.flags = EF_SEEN; };
    if (scene == DEMO_BREAK) { s.wave.phase = Phase::Prep; s.wave.number = 7; s.wave.timer = 24; p.money = 4120; m.h->prep_t = 60; q.body.pos = ahead(8, -3); q.yaw = p.yaw + .6f; return; }
    s.wave.phase = Phase::Fight; s.wave.number = 6; s.wave.alive = 5; s.wave.to_spawn = 9; p.money = 2850; p.health = 64; p.plates = 1; p.plate_hp = 50; p.weapons[0].mag = 17; p.weapons[0].reserve = 142; q.stance = Stance::Downed; q.health = 0;
    if (scene == DEMO_FIGHT) { foe(0, 13, -1.5f); foe(1, 13, -.15f); foe(2, 12.7f, .7f); foe(3, -3.8f, -10.5f); foe(4, 7.8f, 5.4f); const f32 asp = 16.f / 9, k = std::tan(DEMO_FOV * .5f); vec3 to = rotate(m.v.rot, normalize(vec3{(520.f / 960 - 1) * k * asp, (1 - 490.f / 540) * k, -1})); q.body.pos = m.v.eye + to * 38 - vec3{0, .45f, 0}; }
    else { foe(0, 1.5f, 8.2f); q.body.pos = ahead(1.75f * std::cos(ASIDE), -1.75f * std::sin(ASIDE)); p.reviving = 1; p.act = Act::Revive; p.act_len = REVIVE_S; }
}
// The HUD of a whole screen, shrunk into the box.
static void hud_into(HudDemo& m, int style, const Settings& cfg, Rect box, f32 dt, UiDrawList& d) {
    const f32 k = box.h / 1080, px = d.px, cover = std::exchange(ui_cover, 0.f); Settings my = cfg; my.hud_style = (u8)style; my.show_hints = my.show_fps = false; m.d.clear(); m.d.width = box.w / std::max(.01f, k); m.d.height = 1080; m.d.px = px * k;
    UiEnv& env = ui_env(); const f32 gun = env.gun_fov; const bool drawn = m.live && gun > 0; env.gun_fov = drawn ? 2 * std::atan(std::tan(gun * .5f) / env.stage.wide) : -1.f;      // the gun the app has just drawn for this match. Over a picture the HUD knows by itself where it lies
    { Unclipped all; hud_draw(m.h, m.s, 0, &m.v, my, dt, m.d); }
    env.gun_fov = drawn ? 0.f : gun; ui_cover = cover; set_scale(d); append(d, m.d, {box.x, box.y}, k, box);
}
void hud_demo_draw(HudDemo& m, int scene, int style, const Settings& cfg, Rect box, f32 dt, UiDrawList& d) {
    if (scene != m.scene || m.live) stage(m, scene);
    Player &p = m.s.players[0], &q = m.s.players[1]; HudState& h = *m.h; m.t += dt; m.s.tick = 3600 + (u32)(m.t * 60); m.s.time = m.t; for (auto& k : m.s.players) k.since_hurt += dt; p.act_t += dt;
    auto hit = [&](f32 deg, f32 amount) { const f32 a = p.yaw - deg * DEG; h.hurt.push_back({p.body.pos + vec3{-std::sin(a), 0, -std::cos(a)} * 12, amount, 0}); };
    if (scene == DEMO_FIGHT) { q.bleed = down_s(m.s) * (.87f - .5f * std::fmod(m.t, 20.f) / 20); if (m.t > m.again) { m.again += 2.4f; hit(-110, 30); hit(35, 12); h.hp_lag = std::max(h.hp_lag, 88.f); h.money = 2720; h.gain = 130; h.gain_t = 0; h.left_t = 0; } }
    else if (scene == DEMO_REVIVE) { const f32 k = std::fmod(m.t * .8f + 1.6f, REVIVE_S + .4f) / REVIVE_S; p.revive_t = q.revive_t = sat(k); q.bleed = down_s(m.s) * .6f; if (m.t > m.again) { m.again += 2.4f; hit(80, 20); } }
    else m.s.wave.timer = 24 - std::fmod(m.t, 20.f);
    static constexpr const char* PIC[DEMO_SCENES] = {"ui/preview_fight", "ui/preview_revive", "ui/preview_break"}; const f32 aspect = box.w / std::max(1.f, box.h);
    if (TexId t = ui_tex(PIC[scene])) { const f32 share = aspect / (16.f / 9); ui_image(d, t, box, {}, share <= 1 ? Rect{(1 - share) * .5f, 0, share, 1} : Rect{0, (1 - 1 / share) * .5f, 1, 1 / share}); } else grad_v(d, box, rgba(0x1B2022), rgba(0x2A3033));
    hud_into(m, style, cfg, box, dt, d);
}

// ---- a match that plays by itself ----
static vec3 spot(const HudDemo& m, f32 far, f32 right) {    // a free place on the floor, seen from where the player stands
    const f32 y = m.home_yaw; vec3 q = m.home + dir_from_yaw_pitch(y, 0) * far + vec3{std::cos(y), 0, -std::sin(y)} * right; if (m.s.nav) { q = m.s.nav->nearest(q, .4f); q.y = m.s.nav->floor_y(q); } return q;
}
static void put(Player& p, vec3 at, f32 yaw) { p.body.pos = at; p.body.vel = {}; p.body.grounded = false; p.body.smooth_y = 0; p.yaw = yaw; p.pitch = 0; p.spawn_seq++; }
static PlayerCmd play(HudDemo& m, bool warm) {              // what the player does in this tick: he stays where he is, looks for somebody to shoot at, or helps his friend
    Sim& s = m.s; Player& p = s.players[0]; PlayerCmd c; const vec3 eye = p.eye_pos(); f32 yaw = m.home_yaw + .05f * std::sin(m.t * .55f), pitch = 0, best = 1e9f, off = 9; const Enemy* e = nullptr;
    if (m.scene == DEMO_FIGHT) for (const Enemy& q : s.enemies) if (q.hostile()) {
        const vec3 to = q.pos + vec3{0, edef(q.type).height * .68f, 0} - eye; const f32 far = length(to) - (q.id == m.target ? 6.f : 0.f); if (far > best || std::fabs(wrap_pi(yaw_from_dir(to) - m.home_yaw)) > .75f || !sim_sight(s, eye, eye + to)) continue;
        best = far; e = &q; yaw = yaw_from_dir(to); pitch = pitch_from_dir(to); }
    m.target = e ? e->id : 0; if (m.scene == DEMO_REVIVE) { const vec3 to = s.players[1].body.pos + vec3{0, s.players[1].stance == Stance::Downed ? .35f : 1.25f, 0} - eye; yaw = yaw_from_dir(to); pitch = clampf(pitch_from_dir(to), -.62f, .3f); }
    const f32 dy = wrap_pi(yaw - m.aim_yaw), dp = pitch - m.aim_pitch, most = 2.6f * TICK_S, take = 7 * TICK_S; m.aim_yaw += clampf(dy * take, -most, most); m.aim_pitch += clampf(dp * take, -most, most); if (e) off = std::hypot(dy, dp) * std::max(1.f, length(e->pos - eye)); c.yaw = m.aim_yaw; c.pitch = m.aim_pitch;
    m.burst -= TICK_S; if (m.burst < -.45f) m.burst = .42f; const bool fire = e && off < .45f && m.burst > 0 && !warm; if (fire) c.down |= BTN_FIRE; if (fire && !m.trigger) c.pressed |= BTN_FIRE; m.trigger = fire; if (!p.held().mag && p.act == Act::None) c.pressed |= BTN_RELOAD;
    if (m.scene == DEMO_REVIVE && m.t > 1.6f && s.players[1].stance == Stance::Downed) { c.down |= BTN_USE; if (m.t < 1.6f + 2 * TICK_S) c.pressed |= BTN_USE; }
    return c;
}
static void one_tick(HudDemo& m, bool warm) {
    Sim& s = m.s; Player &p = s.players[0], &q = s.players[1]; m.eye[0] = m.eye[1]; m.yaw[0] = m.yaw[1]; m.pitch[0] = m.pitch[1];
    PlayerCmd friendly; friendly.yaw = q.yaw; if (m.scene == DEMO_BREAK) { friendly.yaw = wrap_pi(m.home_yaw + 1.3f + .5f * m.t); friendly.move_y = .38f; } else if (q.can_fight()) friendly.yaw = yaw_from_dir(p.body.pos - q.body.pos);
    player_tick(s, 0, play(m, warm), TICK_S); player_tick(s, 1, friendly, TICK_S); std::vector<HitClaim> hits; hits.swap(s.claims); sim_apply_claims(s, hits); sim_tick(s, TICK_S); m.t += TICK_S;
    if (m.scene != DEMO_BREAK) { if (p.alive() && p.stance != Stance::Downed) p.health = std::max(p.health, 41.f); if (q.stance == Stance::Downed) q.bleed = std::max(q.bleed, 5.f); }      // hurt, but never on the floor himself
    if (m.scene == DEMO_FIGHT && m.t > m.again) {           // new ones come from where he cannot see them
        int n = 0; for (const Enemy& e : s.enemies) n += e.hostile(); m.again = m.t + .5f;
        for (int i = 0; i < 6 && n < 4; i++) { const f32 a = std::fmod(.37f + (m.t * 7.3f + (f32)i) * .618034f, 1.f), b = std::fmod(.11f + (m.t * 5.1f + (f32)i) * .754878f, 1.f); const vec3 at = spot(m, 10 + 16 * a, 26 * b - 13); if (dist_xz(at, p.body.pos) > 8 && !sim_sight(s, p.eye_pos(), at + vec3{0, 1.2f, 0})) { ai_spawn(s, a < .7f ? EnemyType::Assault : EnemyType::Looter, at, yaw_from_dir(p.body.pos - at), 6); break; } } }
    m.eye[1] = p.eye_pos(); m.yaw[1] = p.yaw; m.pitch[1] = p.pitch;
}
static void begin(HudDemo& m, const MapData& map, int scene) {
    Sim& s = m.s; hud_destroy(m.h); m.h = hud_create(); s = Sim{}; sim_init(s, map, 71 + m.round++, true); sim_add_player(s, "Marcus"); sim_add_player(s, "Dana"); sim_start(s); m.scene = scene; m.live = true; m.t = 0; m.again = 1; m.rest = 0; m.burst = 0; m.target = 0; m.trigger = false; m.cut++;
    vec3 at = HERO; f32 yaw = HERO_YAW; for (const Marker& k : map.markers) if (k.kind == "camera" && k.name == "hero") { at = {k.pos.x, 0, k.pos.z}; yaw = k.yaw; }        // the main aisle
    m.home_yaw = m.aim_yaw = yaw; m.aim_pitch = 0; if (s.nav) { at = s.nav->nearest(at, .36f); at.y = s.nav->floor_y(at); } m.home = at; Player &p = s.players[0], &q = s.players[1]; put(p, at, yaw); put(q, spot(m, scene == DEMO_FIGHT ? 17.f : scene == DEMO_REVIVE ? 1.5f : 7.f, scene == DEMO_FIGHT ? -4.6f : scene == DEMO_REVIVE ? -.35f : -3.f), yaw + PI);
    WeaponSlot gun{WeaponId::AssemblyRequired}, side{WeaponId::StockingStuffer}; gun.mag = (u16)weapon_mag_size(gun); gun.reserve = 142; side.mag = (u16)weapon_mag_size(side); side.reserve = 60; p.weapons[0] = gun; p.weapons[1] = side; p.cur = 0; p.loadout_seq++; for (Player* k : {&p, &q}) k->spawn_protect = 0;
    WaveState& w = s.wave; w.number = scene == DEMO_BREAK ? 7 : 6; w.timer = scene == DEMO_BREAK ? 26.f : .01f; p.money = scene == DEMO_BREAK ? 4120 : 2850; for (int i = 0; i < 3; i++) one_tick(m, true);
    p.cur = 0; p.act = Act::None; p.act_t = p.act_len = 0; p.chambered = true;      // the rules draw the gun that came last
    if (scene != DEMO_BREAK) {
        p.health = 64; p.plates = 1; p.plate_hp = 50; sim_hurt_player(s, 1, 1e5f, q.body.pos + vec3{0, 1, 1}, -1); q.bleed = scene == DEMO_FIGHT ? 52.f : 36.f; auto foe = [&](f32 far, f32 right) { const vec3 k = spot(m, far, right); ai_spawn(s, EnemyType::Assault, k, yaw_from_dir(at - k), 6); };
        if (scene == DEMO_FIGHT) { foe(15, -3); foe(18, .6f); foe(16, 4); } else foe(8, 10); for (int i = 0; i < 40; i++) one_tick(m, true); }
    m.t = 0; m.h->start_t = 60; m.h->zone = m.h->zone_new = (int)map.zone_at(at); s.events.clear(); m.eye[0] = m.eye[1]; m.yaw[0] = m.yaw[1]; m.pitch[0] = m.pitch[1];
}
// Draws the HUD of the state the app has just put on the screen, then lets the match go on for the next picture. The app's camera sees more than the box shows, so that the middle of its picture is exactly what a player would see: zoom = height of the box / height of the screen.
// Returns how dark the box should be: 1 while there is nothing to see yet, and shortly before and after the scene starts over.
f32 hud_demo_play(HudDemo& m, const MapData& map, int scene, int style, const Settings& cfg, Rect box, f32 zoom, f32 dt, UiDrawList& d) {
    static constexpr f32 LONG[DEMO_SCENES] = {22, 9, 21}; const bool first = !m.live || scene != m.scene || m.t > LONG[scene]; if (first) begin(m, map, scene); else hud_into(m, style, cfg, box, dt, d);
    const f32 show = m.t, wide = 2 * std::atan(std::tan(clampf(cfg.gfx.fov_deg, 40.f, 130.f) * DEG * .5f) * 9 / 16.f); m.rest = std::min(m.rest + dt, 4 * TICK_S); while (m.rest >= TICK_S) { m.rest -= TICK_S; one_tick(m, false); }
    m.fresh = std::exchange(m.s.events, {}); for (const SimEvent& e : m.fresh) hud_event(m.h, e, m.s, 0);
    const f32 k = m.rest / TICK_S; m.v = View{}; m.v.alpha = k; m.v.eye = lerp(m.eye[0], m.eye[1], k); m.v.rot = quat_yaw_pitch_roll(m.yaw[0] + wrap_pi(m.yaw[1] - m.yaw[0]) * k, lerpf(m.pitch[0], m.pitch[1], k), 0); m.v.fov_y = wide; m.wide = m.v; auto see = [&](f32 fov) { return 2 * std::atan(std::tan(fov * .5f) / zoom); }; m.wide.fov_y = see(wide);
    UiStage& st = ui_env().stage; st.sim = &m.s; st.view = &m.wide; st.events = m.fresh; st.wide = 1 / zoom; st.cut = m.cut; return first ? 1.f : std::max(1 - smooth01((show - .06f) / .3f), smooth01((show - LONG[scene] + .3f) / .25f));
}
} // namespace bf
