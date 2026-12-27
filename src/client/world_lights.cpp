// The lamps of a map. The rules only say "this circuit is failing / off / on"; this file turns that into lamps that stutter, die with a last flash,
// go dark one department after the other, and strike again one by one when a breaker is reset. All of it is brightness per baked light group.
// Groups: 0 the sky, 1 to 11 the areas of the map's card in their order, 12 the red lamps, 13 always on. 14 and 15 are a map's own: in the store the wall of televisions and its warm signs, elsewhere the sun and whatever glows without power (the bells of the floating base).
#include "client/world_internal.h"
#include "ui/words.h"
namespace bf::world {
f32 storm = 0;
namespace {
struct Bank { vec3 color{1, 1, 1}; enum Mode : u8 { Steady, Failing, Dying, Dark, Starting } mode = Steady; f32 t = 0, wait = 0, level = 1; f32 blink = 9, next_blink = 30; vec3 center; };
struct Stroke { f32 at = 0, power = 0; };
struct Torch { vec3 dir{0, 0, -1}; f32 on = 0, reach = 34; u32 frame = 0; };
Bank bank[LIGHT_GROUPS]; CircuitState was[CIRCUITS]; bool fresh = true; f32 emergency = .4f, night = 0; std::vector<Stroke> strokes; Torch torch[SIM_PLAYERS]; Rng rng{77};
BlackSpot spot[BLACK_SPOTS]; constexpr f32 PITCH_BLACK = .97f;                     // what is left lets you guess a shape right in front of you, no more
constexpr f32 MOON_AT_NIGHT = .55f, RED_AT_NIGHT = 1.8f;    // checked with tools/brightness.py on every store camera, with and without the flashlight
constexpr vec3 DEFAULT_COLOR[LIGHT_GROUPS] = {{.52f, .68f, 1.f}, {.86f, .93f, 1.f}, {1.f, .80f, .56f}, {1.f, .86f, .66f}, {1.f, .90f, .74f}, {.92f, .96f, 1.f}, {1.f, .84f, .62f}, {1.f, .85f, .68f}, {.95f, .97f, 1.f}, {1.f, .88f, .70f}, {.88f, .96f, 1.f}, {1.f, .82f, .56f}, {1.f, .10f, .05f}, {1.f, .72f, .42f}, {.55f, .74f, 1.f}, {1.f, .74f, .44f}};

int on_circuit[LIGHT_GROUPS]; int group_circuit(int g) { return on_circuit[g]; }       // which switch a group hangs on, from the map's card
bool the_store = true; f32 dark_after[LIGHT_GROUPS] = {}, bells = 1;      // dark_after: when a group goes out in a blackout. bells: 1 they burn with full power .. 0 on their own
void enter(Bank& b, Bank::Mode m, f32 wait) { b.mode = m; b.t = 0; b.wait = wait; }

// Brightness of one bank before the lamps' own slowness is applied.
f32 target(Bank& b, int g, f64 time, f32 dt) {
    b.t += dt; f32 t = b.t - b.wait; u32 seed = (u32)g * 977u;
    switch (b.mode) {
        case Bank::Steady: {                                // a little mains ripple, and now and then a single nervous blink
            b.next_blink -= dt; b.blink += dt; if (b.next_blink <= 0) { b.next_blink = rng.range(18.f, 75.f); b.blink = 0; }
            f32 l = 1.f + .010f * noise(time * 9.0, seed); if (b.blink < .30f) l *= noise(time * 31.0, seed + 5) > .1f ? 1.f : .42f; return l; }
        case Bank::Failing: {                               // stutters come in bursts; the gaps between them get shorter until the end
            f32 k = sat(b.t / FAILING_S), sag = 1.f - .28f * k * k; bool burst = noise(b.t * (1.3 + 2.2 * k), seed) > lerpf(.42f, -.55f, k); if (!burst) return sag * (1.f + .03f * noise(time * 14.0, seed));
            f32 n = noise(time * 23.0, seed + 9); return n > .15f ? sag * 1.04f : n > -.45f ? .34f : .05f; }
        case Bank::Dying: if (t < 0) return .8f; if (t < .05f) return 1.45f; if (t > .9f) { b.mode = Bank::Dark; return 0; } return .55f * std::exp(-(t - .05f) * 8.f);          // last flash, then the glow of hot tubes
        case Bank::Dark: return t < 0 ? 1.f : 0.f;
        case Bank::Starting: {                              // each department strikes on its own: two or three misfires, then it catches and warms up
            if (t < 0) return 0;
            if (t < .85f) { f32 n = noise(b.t * 15.0, seed + (u32)(b.wait * 1000.f)); return n > .25f ? .30f + .45f * t : n > 0 ? .08f : 0.f; }
            f32 up = (t - .85f) / 2.6f; if (up >= 1.f) { b.mode = Bank::Steady; b.blink = 9; return 1; } return lerpf(.62f, 1.f, smooth01(up)) * (1.f + .05f * noise(time * 19.0, seed) * (1.f - up)); }
    }
    return 1;
}
f32 storm_now(f64 time, f32 dt) {
    f32 best = 0; for (Stroke& s : strokes) { s.at -= dt; if (s.at <= 0) best = std::max(best, s.power * std::exp(s.at * 15.f) * (1.f + .25f * noise(time * 60.0, 3))); }
    std::erase_if(strokes, [](const Stroke& s) { return s.at < -.6f; }); return std::max(0.f, best);
}
// The sky of a map with hours: every wave has its own, and in the first 20 seconds of a wave it moves over from the one before. It follows from the rules alone, so it is the same on every machine.
template <class F> void sky_of_the_hour(const Sim& s, F& f) {
    if constexpr (requires { f.sky.zenith; }) {
        auto of = [&](int wave) { auto k = f.sky; const Hour h = card_hour(s.map->card, (f32)std::max(1, wave)); k.kind = 1; k.sun_high = h.sun_high; k.sun_side = h.sun_side; k.zenith = h.zenith; k.horizon = h.horizon; k.sun = h.sun; k.stars = h.stars; k.haze = h.haze; k.clouds = h.clouds; return k; };
        const int n = s.wave.number; const f32 k = s.wave.phase == Phase::Fight ? smooth01(sat(s.wave.elapsed / 20.f)) : 0.f; f.sky = sky_blend(of(n - 1), of(n), k); sky_light(f.sky, f.group_light);
    }
}
void flashlight(const Sim& s, const View& v, int i, Scene& out, bool shadow) {
    static constexpr vec3 HIS[4] = {{1.f, .65f, .07f}, {.14f, .50f, 1.f}, {.34f, 1.f, .24f}, {1.f, .33f, .70f}};       // the four players' colors: a lamp that looks at you says whose it is
    const Player& p = s.players[i]; Torch& t = torch[i]; bool own = i == v.me && !v.third_person; t.on = damp(t.on, p.flashlight && p.alive() ? 1.f : 0.f, 45.f, out.dt); if (t.on < .02f) { t.frame = 0; return; }
    vec3 want = own ? rotate(v.rot, {0, 0, -1}) : p.look(), lens; const bool worn = !own && characters_lamp(s, v, i, lens, &want);      // a friend's lamp sits on his shoulder strap: the beam starts at its lens, and his own hands and gun throw no shadow into it (LIGHT_HELD_BY)
    bool jump = t.frame + 1 != out.frame_no || dot(t.dir, want) < .2f || (!own && out.dt <= 0); t.dir = jump ? want : normalize(damp(t.dir, want, own ? 24.f : 18.f, out.dt)); t.frame = out.frame_no;      // the hand is a touch slower than the eyes
    vec3 right = normalize(cross(want, {0, 1, 0})), eye = own ? v.eye : p.eye_pos() - vec3{0, .22f, 0}; vec3 at = eye + right * (own ? .17f : .12f) - vec3{0, own ? .15f : .02f, 0} + want * .10f; if (worn) at = lens + want * .02f;
    f32 power = 1300.f * t.on;
    RayHit h = s.world.ray(at, t.dir, 34.f); t.reach = jump ? (h.hit ? h.t : 34.f) : damp(t.reach, h.hit ? h.t : 34.f, 9.f, out.dt); power *= lerpf(.6f, 1.f, smooth01(sat((t.reach - 1.f) / 11.f)));      // like an eye that squints: no white patch on a wall right in front of you
    Light l; l.type = LightType::Spot; l.flags = (u8)(LIGHT_VOLUMETRIC | LIGHT_SOFT_NEAR | (shadow ? LIGHT_SHADOW : 0) | (own ? 0 : LIGHT_HELD_BY << i)); l.pos = at; l.dir = t.dir; l.color = {.96f, .98f, 1.f}; l.intensity = power; l.radius = 40.f; l.cos_inner = std::cos(6.5f * DEG); l.cos_outer = std::cos(32.f * DEG); l.source_radius = .025f; out.lights.push_back(l);
    if (!own) { vec3 to = normalize(v.eye - at); f32 face = std::max(0.f, dot(to, t.dir)); glow(out, at, .10f + .06f * std::pow(face, 12.f), {.95f, .98f, 1.f}, (.25f + 1.6f * std::pow(face, 6.f)) * t.on); glow(out, at, .50f, HIS[i & 3], .15f * std::pow(face, 8.f) * t.on); }
}
}
f32 lamp_level(int g) { return g >= 0 && g < LIGHT_GROUPS ? bank[g].level : 1.f; }
void lights_reset(const MapData& m) {
    fresh = true; storm = 0; strokes.clear(); emergency = .4f; night = 0; bells = 1; for (Torch& t : torch) t = Torch{};
    the_store = store_map_here(&m); for (int g = 0; g < LIGHT_GROUPS; g++) on_circuit[g] = g >= 1 && g <= (int)Zone::Dock + 1 ? (int)m.circuit_of((Zone)(g - 1)) : (int)NO_CIRCUIT;
    for (int g = 0; g < LIGHT_GROUPS; g++) { bank[g] = Bank{}; bank[g].color = DEFAULT_COLOR[g]; bank[g].next_blink = rng.range(10.f, 70.f); for (const MapLight& l : m.lights) if ((int)l.group == g) { bank[g].color = {l.color[0], l.color[1], l.color[2]}; break; } }
    for (int z = 0; z < (int)Zone::Dock + 1; z++) { f32 area = 0; vec3 c; for (const ZoneBox& b : m.zones) if ((int)b.zone == z) { f32 a = std::max(.1f, b.hx * b.hz); c += b.center * a; area += a; } if (area > 0) bank[z + 1].center = c / area; }
    // Everything goes out at once: in the store the dark runs through the hall from the dock to the front doors, on other maps away from the switch of the circuit.
    f32 far_most = 1; for (int pass = 0; pass < 2; pass++) for (int g = 1; g <= (int)Zone::Dock + 1; g++) {
        const vec3 c = bank[g].center; if (the_store) { dark_after[g] = .02f + .42f * sat((c.z + 46.f) / 74.f); continue; }
        f32 way = 0; for (const Marker& k : m.markers) if (k.kind == "breaker" && (int)std::lround(k.a) == on_circuit[g]) way = dist(k.pos, c); if (!pass) far_most = std::max(far_most, way); else dark_after[g] = .02f + .60f * way / far_most;
    }
}
void lights_event(const SimEvent& e, const Sim&) {
    if (e.type != Ev::Lightning) return;
    f32 p = clampf(e.f > 0 ? e.f : 1.f, .2f, 1.5f), at = 0; int n = rng.irange(3, 5); for (int i = 0; i < n; i++) { strokes.push_back({at, p * (i == 0 ? 1.f : rng.range(.3f, .9f))}); at += rng.range(.05f, .16f); }           // real lightning strikes the same channel several times
}
void lights_draw(const Sim& s, const View& v, Scene& out) {
    f32 dt = out.dt; bool dark = false; for (int c = 0; c < CIRCUITS; c++) dark |= s.circuits[c].state == CircuitState::Off;
    // Black spots: the rules say where they are, here they come and go softly. Lightning through the skylights shows for a moment what is hiding in them.
    { BlackSpot now[BLACK_SPOTS]; sim_black_spots(s, now); static_assert(BLACK_SPOTS <= std::tuple_size_v<decltype(out.frame.black_spots)>); for (int i = 0; i < BLACK_SPOTS; i++) { BlackSpot& b = spot[i]; const f32 k = fresh || out.frame.camera_cut ? now[i].black : damp(b.black, now[i].black, 7.f, dt); if (now[i].black > 0) b = now[i]; b.black = k; out.frame.black_spots[i] = {b.pos.x, b.pos.z, b.radius, k > .004f ? k * PITCH_BLACK * (1.f - .9f * sat(storm)) : 0.f}; } }
    const bool open_air = !the_store && s.map && !s.map->card.hours.empty(), fresh_bells = fresh;
    // Which circuits changed since the last frame? Departments follow each other with a short delay, like contactors dropping out one by one.
    for (int c = 0; c < CIRCUITS; c++) {
        CircuitState now = s.circuits[c].state; if (now == CircuitState::On && s.circuits[c].cut > .5f) now = CircuitState::Failing;     // somebody is cutting the wires
        if (!fresh && now == was[c]) continue;
        int k = 0; for (int g = 1; g < LIGHT_GROUPS; g++) if (group_circuit(g) == c) {
            Bank& b = bank[g]; f32 wait = .07f + .13f * (f32)k++; if (s.wave.blackout && now == CircuitState::Off) wait = dark_after[g];
            if (fresh) { b.mode = now == CircuitState::Off ? Bank::Dark : now == CircuitState::Failing ? Bank::Failing : Bank::Steady; b.t = 5; b.wait = 0; b.level = now == CircuitState::Off ? 0.f : 1.f; }
            else if (now == CircuitState::Off) enter(b, was[c] == CircuitState::Failing || s.wave.blackout ? Bank::Dying : Bank::Dark, wait); else if (now == CircuitState::Failing) enter(b, Bank::Failing, 0); else if (was[c] == CircuitState::Off) enter(b, Bank::Starting, .10f + .38f * (f32)(k - 1)); else enter(b, Bank::Steady, 0);
        }
        was[c] = now;
    }
    // Eyes get used to the dark: where the ceiling lamps are out, moonlight and the red lamps count for more. So a dark department still shows its outlines, a red lamp here and there and the green lamp of a breaker, but to see an enemy or read a shelf you need the flashlight.
    f32 out_share = 0; for (const Circuit& c : s.circuits) out_share += c.state == CircuitState::Off ? 1.f / CIRCUITS : 0.f; const int here = s.map ? (int)s.map->zone_at(v.eye) + 1 : 0; const bool inside = here >= 1 && here <= (int)Zone::Dock + 1 && !s.map->open((Zone)(here - 1)); f32 used_to = inside ? std::max(out_share, 1.f - bank[here].level) : 0.f;       // on the lot the lamps keep burning
    night = fresh || out.frame.camera_cut ? used_to : damp(night, used_to, 1.8f, dt); fresh = false; if (dt > 0) storm = storm_now(out.time, dt);
    for (int g = 0; g < LIGHT_GROUPS; g++) {
        Bank& b = bank[g]; vec3 c = b.color; f32 l = 1;
        if (g >= 1 && g <= (int)Zone::Dock + 1) { f32 want = dt > 0 ? target(b, g, out.time, dt) : b.level; b.level = damp(b.level, want, want > b.level ? 70.f : 32.f, dt); l = b.level; if (l < .8f && b.mode != Bank::Starting) c = c * lerp(vec3{1.f, .66f, .42f}, vec3{1, 1, 1}, sat(l / .8f)); if (b.mode == Bank::Starting) c = c * vec3{.90f, 1.f, 1.03f}; }
        else if (g == 0 && open_air) { l = 1.f + .02f * noise(out.time * .11, 21); }        // thin clouds; the color comes from the hour, below
        else if (g == 0) { l = (1.f + .04f * noise(out.time * .11, 21)) * lerpf(1.f, MOON_AT_NIGHT, night); c = lerp(c * l, vec3{.80f, .88f, 1.f} * 26.f, sat(storm * .8f)); if (storm > 1.25f) c *= storm * .8f; l = 1; }     // clouds pass over the moon; lightning whites out the skylights
        else if (g == 12) { emergency = damp(emergency, dark ? 1.f : .34f, dark ? 5.f : 1.5f, dt); l = emergency * lerpf(1.f, RED_AT_NIGHT, night); }
        else if (g == 13) l = 1.f + .012f * noise(out.time * 11.0, 31);
        else if (const Theme::Glow* q = the_store || g < 14 ? nullptr : &theme().glow[g - 14]; q && q->circuit != -2) {      // burns by itself: with power it is warm, without it sinks and breathes
            const f32 want = q->circuit < 0 ? 1.f : power_level(s, q->circuit); bells = fresh_bells ? want : damp(bells, want, want > bells ? .9f : .55f, dt); const f32 low = q->low * (1.f + .32f * std::sin((f32)out.time * TAU / std::max(1.f, q->breath)) + .10f * noise(out.time * 1.3, 61));
            l = lerpf(low, 1.f + .035f * noise(out.time * 5.0, 51) + .02f * noise(out.time * 13.0, 52), smooth01(bells)); c = c * lerp(q->tint, vec3{1, 1, 1}, smooth01(bells)); }
        else if (!the_store && g >= 14) l = g == 14 ? 0.f : 1.f;             // the sun shines when the hour says so
        else if (g == 14) { l = .92f + .22f * noise(out.time * .9, 41) + .10f * noise(out.time * 6.0, 42); c = c * vec3{1.f + .30f * noise(out.time * .55, 43), 1.f + .10f * noise(out.time * .7, 44), 1.f + .18f * noise(out.time * .6, 45)}; }        // the demo reel on the TV wall changes its picture
        else if (g == 15) l = 1.f + .015f * noise(out.time * 8.0, 51);
        out.frame.group_light[g] = c * std::max(0.f, l);
    }
    if (open_air) sky_of_the_hour(s, out.frame);
    Weather& w = out.frame.weather; w.rain = s.rain; w.lightning = storm; w.wetness = clampf(.30f + .35f * s.rain, 0, 1); f32 gust = .5f + .5f * noise(out.time * .23, 61); w.wind = vec3{.6f, 0, .2f} * (.5f + 1.1f * gust); w.fog = 1.f;
    if (!the_store && s.map) { const bool wet = s.map->card.weather == MapWeather::Storm; if (!wet) { w.rain = 0; w.wetness = .06f; } if (s.map->card.weather == MapWeather::Snow) w.rain = s.rain; w.wind = w.wind * 1.7f; }      // up there it always blows

    // Flashlights. The renderer has four shadow maps for lights like these: yours first, then teammates, then the closest enemies.
    int shadows = 4; auto shadow = [&] { return shadows-- > 0; }; if (!v.third_person && s.players[v.me].active) flashlight(s, v, v.me, out, shadow());
    for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].active && (i != v.me || v.third_person)) flashlight(s, v, i, out, s.players[i].flashlight && shadow());
    struct Near { f32 d; const Enemy* e; }; std::vector<Near> lit; for (const Enemy& e : s.enemies) if (e.alive() && e.flags & EF_LIGHT_ON && e.type != EnemyType::Dog && e.type != EnemyType::Sentry && !is_vehicle(e.type)) lit.push_back({dist(e.pos, v.eye), &e}); std::sort(lit.begin(), lit.end(), [](const Near& a, const Near& b) { return a.d < b.d; });
    for (size_t i = 0; i < lit.size() && i < 10; i++) {
        const Enemy& e = *lit[i].e; vec3 d = dir_from_yaw_pitch(e.aim_yaw, e.aim_pitch), f = dir_from_yaw_pitch(e.yaw, 0), at = e.pos + vec3{0, e.rope_y + edef(e.type).height * (e.flags & EF_CROUCH ? .55f : .76f), 0} + f * .42f; if (e.type == EnemyType::Drone) at = e.pos + d * .2f; else if (vec3 m, md; characters_muzzle(true, (int)(&e - s.enemies), m, md)) at = m - vec3{0, .04f, 0};      // it hangs under the gun
        Light l; l.type = LightType::Spot; l.pos = at; l.dir = d; l.color = {.90f, .95f, 1.f}; l.intensity = 240.f; l.radius = 30.f; l.cos_inner = std::cos(6.f * DEG); l.cos_outer = std::cos(22.f * DEG); l.source_radius = .02f; l.flags = (u8)(LIGHT_SOFT_NEAR | (i < 4 ? LIGHT_VOLUMETRIC : 0) | (shadow() ? LIGHT_SHADOW : 0)); out.lights.push_back(l);
        f32 face = std::max(0.f, dot(normalize(v.eye - at), d)); glow(out, at, .09f + .07f * std::pow(face, 14.f), {.90f, .96f, 1.f}, .2f + 1.7f * std::pow(face, 7.f)); glow(out, at, .38f, {.90f, .96f, 1.f}, .07f * std::pow(face, 10.f));
    }
}
} // namespace bf::world
