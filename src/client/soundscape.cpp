// Black Friday - what you hear. Turns game events into sounds, keeps everything running that hums, rains, rolls or flies, and picks the music.
// Never changes the game. How loud a sound is on its own is decided in audio_src/ and stored in its file; here it is only which, where, when, and how far it carries.
#include "client/heat_sight.h"
#include "client/fx_blow.h"
#include "client/fx_grate.h"
#include "client/fx_sway.h"
#include "client/client.h"
#include "asset/formats.h"
#include "ui/ui.h"
#include "ui/words.h"
#include "game/falls.h"
#include "game/map_rules.h"
namespace bf {
namespace {
// ---------------------------------------------------------------- names
#define BF_SOUNDS(X) \
    X(imp_concrete) X(imp_metal) X(imp_wood) X(imp_glass) X(imp_flesh) X(imp_head) X(imp_leg) X(imp_slam) X(helmet_fall) X(imp_cardboard) X(imp_plastic) X(imp_armor) X(imp_shield) X(whizz) X(ricochet) X(knife_swing) X(knife_hit) X(knife_thrust) X(knife_wall) \
    X(explosion) X(explosion_far) X(explosion_dart) X(explosion_rocket) X(explosion_small) X(rocket_loop) X(shield_hit) X(shield_crack) X(shield_break) X(shield_up) X(shield_down) X(shield_take) X(frag_pin) X(frag_bounce) X(claymore_arm) X(smoke_hiss) X(glass_break) X(skylight_break) X(spark) X(gunship_fire) \
    X(step_concrete) X(step_metal) X(step_wet) X(step_carpet) X(step_glass) X(step_heavy) X(step_dog) X(gear) X(land) X(jump) X(slide) X(cloth) X(gun_draw) X(light_switch) X(breath) X(heartbeat) X(hurt) X(body_fall) \
    X(pickup_ammo) X(pickup_item) X(drink_open) X(drink_gulp) X(medkit) X(plate_on) X(plate_break) X(cart_crash) X(cart_grab) X(cart_roll_loop) X(cart_squeak) X(rope_drop) X(rope_slide) X(case_brass) X(case_big) X(case_shell) X(vending) X(claw_run) X(tune) \
    X(dog_bark) X(dog_growl) X(dog_bite) X(dog_whine) X(robo_servo) X(robo_step) X(robo_boot) X(robo_down) X(robo_bark) X(drone_loop) X(drone_down) X(voice_alert) X(voice_attack) X(voice_reload) X(voice_pain) X(voice_death) X(radio_ack) X(pa_voice) \
    X(heli_loop) X(heli_far_loop) X(shell_fall) X(jet_pass) X(light_buzz) X(buzz_loop) X(light_pop) X(breaker_clunk) X(power_down) X(power_up) X(sabotage_loop) X(dart_fuse) X(door_bang) X(door_close) X(door_slide) X(door_bell_loop) X(bay_rattle) X(car_alarm_loop) \
    X(rain_inside_loop) X(rain_loop) X(rain_asphalt_loop) X(rain_car_loop) X(leak_loop) X(drip) X(hum_loop) X(vent_loop) X(fridge_loop) X(wind_loop) X(thunder) X(thunder_far) X(creak) \
    X(sky_wind_loop) X(sky_edge_loop) X(sky_fall_loop) X(sky_gust) X(sky_cable) X(sky_hull) X(sky_burner_loop) X(sky_burner_sink) X(sky_burner_rise) X(fall_yell) X(fall_robot) X(fall_dog) X(dog_crouch) X(dog_end) \
    X(ui_move) X(ui_ok) X(ui_back) X(ui_buy) X(ui_denied) X(ui_cash) X(ui_ping) X(ui_tick) X(ui_scan) X(ui_hit) X(ui_leg) X(ui_head) X(ui_headkill) X(ui_kill) X(pa_chime) X(flash_sale) X(wave_start) X(wave_clear) \
    X(gunheli_loop) X(gunheli_far_loop) X(gunheli_spin) X(gunheli_roar_loop) X(gunheli_stop) X(gunheli_dying_loop) X(gunheli_crash) X(hit_hull) X(hit_engine) X(imp_heavy) X(fire_loop) X(scanner_ping) \
    X(tank_engine_loop) X(tank_far_loop) X(tank_tracks_loop) X(tank_stop) X(tank_turret_loop) X(tank_lock) X(tank_cannon) X(tank_cannon_far) X(tank_shell_loop) X(explosion_tank) X(store_shake) X(hit_tank) X(tank_burn) X(tank_wreck) \
    X(sentry_deploy) X(sentry_servo_loop) X(sentry_lock) X(sentry_fire) X(sentry_fire_far) X(sentry_empty) X(robo_lost) X(ray_beep) X(heat_on) X(heat_empty) X(heat_ready) \
    X(up_grate_light) X(up_grate_gear) X(up_grate_heavy) X(up_grate_jug) X(up_grate_dog) X(up_grate_robo) X(up_plate_light) X(up_plate_gear) X(up_plate_heavy) X(up_plate_jug) X(up_plate_dog) X(up_plate_robo) X(up_stair_light) X(up_stair_gear) X(up_stair_heavy) X(up_stair_jug) X(up_stair_dog) X(up_stair_robo) \
    X(up_rug_light) X(up_rug_gear) X(up_rug_heavy) X(up_rug_jug) X(up_rug_dog) X(up_rug_robo) X(up_ply_light) X(up_ply_gear) X(up_ply_heavy) X(up_ply_jug) X(up_ply_dog) X(up_ply_robo) X(up_tile_light) X(up_tile_gear) X(up_tile_heavy) X(up_tile_jug) X(up_tile_dog) X(up_tile_robo) X(over_grate) X(over_floor) X(over_big) X(grate_groan) X(grit) X(blood_drip) \
    X(rung) X(ladder_on) X(ladder_top) X(ladder_slide_loop) X(ladder_land) X(imp_grate) X(grate_ring) X(case_grate) X(case_big_grate) X(case_shell_grate) X(gun_grate) X(frag_grate) X(claymore_grate) X(body_grate) X(land_grate) \
    X(minigun_motor_loop) X(minigun_roar_loop) X(minigun_start) X(minigun_stop) X(minigun_slap) \
    X(stinger_blackout) X(stinger_boss) X(stinger_down) X(stinger_up) X(stinger_victory) X(stinger_defeat) X(music_menu) X(music_calm) X(music_fight) X(music_fight_perc) X(music_fight_drive) X(music_fight_peak) X(music_boss) X(music_boss_peak) X(bomb_beep) X(frag_stick) X(voice_maniac)
enum Snd : u16 {
    s_none,
#define X(n) s_##n,
    BF_SOUNDS(X)
#undef X
    SOUNDS
};
const char* const NAME[SOUNDS] = {"",
#define X(n) #n,
    BF_SOUNDS(X)
#undef X
};
enum GunPart { g_fire, g_quiet, g_tail, g_far, g_dry, g_mag_out, g_mag_in, g_bolt, GUN_PARTS };
const char* const PART[GUN_PARTS] = {"_fire", "_fire_sup", "_tail", "_far", "_dry", "_mag_out", "_mag_in", "_bolt"};
SoundId ids[SOUNDS], guns[(int)WeaponId::COUNT][GUN_PARTS]; bool have_ids = false; u32 ids_turn = 0;      // ids_turn: for which map's theme the table was filled
// What this version does not show yet is not in its package either (tools/bfpack.py --shown), so nobody asks for its sounds. With BF_ALL_GUNS set (tests) everything there is can be heard.
// A map may give a thing another sound (data/map/<id>_theme.json, "sounds"). Three exist only that way, the store has nothing to say there: dog_crouch, dog_end and fall_dog.
SoundId sound_of(std::string_view n) {
    const bool only_there = n == "dog_crouch" || n == "dog_end" || n == "fall_dog"; const std::string_view other = theme().sound(n); if (other != n) if (const SoundId id = audio_find(other)) return id; return only_there ? 0 : audio_find(n);
}
void find_sounds() {
    have_ids = true; ids_turn = theme_turn(); const bool all = std::getenv("BF_ALL_GUNS") != nullptr, tank = all || machine_ready(EnemyType::Tank), post = all || machine_ready(EnemyType::Sentry);
    for (int i = 1; i < SOUNDS; i++) { const std::string_view n = NAME[i]; ids[i] = (n.starts_with("tank_") && !tank) || (n.starts_with("sentry_") && !post) ? 0 : sound_of(n); }
    for (int w = 0; w < (int)WeaponId::COUNT; w++) { const WeaponDef& d = WEAPONS[w]; const bool there = d.cls != WeaponClass::Melee && d.sound && *d.sound && (all || weapon_ready((WeaponId)w)); for (int p = 0; p < GUN_PARTS; p++) guns[w][p] = !there || (p == g_quiet && !(d.allowed_attach & ATT_SUPPRESSOR)) ? 0 : audio_find(std::string(d.sound) + PART[p]); }
}

// ---------------------------------------------------------------- everything that has to be remembered
constexpr f32 SPEED = 343.f, NEVER = 1e9f, MENU_WORLD = .62f;            // MENU_WORLD: rain, thunder and helicopter behind the title screen, where the music leads
struct Loop { VoiceId v = 0; f32 g = 0; };                  // something that keeps sounding; g = level right now
struct Near2 { f32 d; vec3 p; };
struct Place { vec3 pos; Loop loop; f32 cover = 0, cover_to = 0; int key = 0; vec3 from, from_to; };             // a loop with a fixed place, its muffling, and where it seems to come from
struct Foe { u16 id = 0; EState state = EState::None; vec3 last; f32 walked = 0, speed = 0, tone = 1, talk = 2, servo = 0, cover = 0, cover_to = 0, rack = 0; int foot = 0; VoiceId shot[2] = {}, slide = 0; Loop hum; bool boots = false, counts = false, cried = false; f32 sink = 0; int beeps = 0; };      // sink: m/s down, cried: he has gone over an edge. servo, counts: a sentry gun, where it looked last and whether it beeps already. rack: seconds until he works pump, lever or bolt
struct Barrels { Loop motor, roar; f32 turn = 0, since = 9; bool fires = false, mine = false; };      // a gun whose barrels turn. turn: 0..1 how fast, since: seconds since its last round
struct Guy { bool known = false, light = false, grounded = true, helping = false, shield = false; Barrels spin; int worn = 100; Act act = Act::None; Stance stance = Stance::Stand; f32 act_t = 0, ads = 0, use_t = 0, dark_t = 0, lit_t = 0; VoiceId tail[2] = {}; f32 y = 0, fall = 0, off = 9; Loop rail; bool cried = false; };      // fall: how fast he goes down a ladder, off: seconds since he let go of one
struct Rotor { bool on = false; int slot = -1; vec3 over, pos; f32 yaw = 0, t = 0, lead = 3, leave = -1, cover = .42f, blend = 1; Loop close, far; bool hangs = false, moved = false, ropes = false; f32 idle = 0; vec3 from; };      // slot: which call-in owns it, -1 = brings paratroopers. moved: flies on from `from` to another skylight. blend: 0..1 takes over from the far rumble
struct Later { f32 wait; SoundId id; PlayParams p; bool cover; };
struct Glass { vec3 pos; f32 r = 0; };
struct Gate { bool known = false, want = false; f32 open = 0; Place bell; };
struct Alarm { f32 left = 0, tone = 1; Place horn; };
struct Cartful { Loop roll; f32 squeak = 1, speed = 0; vec3 last; bool known = false; };
struct Flight { u16 id = 0; vec3 pos; f32 cover = 0; bool big = false; Loop burn; };      // a rocket in the air. worn (above): percent that the shield could still take when we last heard of it
struct Gunship { u16 id = 0; EState state = EState::None; vec3 pos; f32 cover = .4f, cover_to = .4f, here_t = 0, near_t = 0, speed = 0, sink = 0, turn = 0; Loop close, far, roar, dying, fire; VoiceId whine = 0; };      // an attack helicopter
struct Armor { u16 id = 0; EState state = EState::None; vec3 pos; f32 cover = .4f, cover_to = .4f, here_t = 0, still_t = 0, speed = 0, run = 0, load = 0, yaw = 0, rel = 0, turn = 0, breath = 1; bool rolled = false, swung = false, locked = false; Loop engine, far, tracks, turret, fire; };      // the tank. rel, turn: its turret, seen from the hull, and how fast it turns. breath: the engine drops while the gun is brought to bear
struct Barge { bool here = false, docked = false; f32 ramp = 0, cover = .3f; vec3 pos; Loop roar, hum, chain; };       // the big lighter that brings the tank to a deck in the air
struct Shot { vec3 at, dir; f32 left = 0, cover = 0; Loop howl; };                                  // what its gun has fired: no projectile of the rules, it flies here as it does in the picture
enum Tune { t_menu, t_calm, t_fight, t_perc, t_drive, t_peak, t_boss, t_rage, TUNES };
struct State {
    bool menu = false; const MapData* map = nullptr; u64 map_hash = 0; Rng rng{0x5E11}; f64 now = 0; vec3 ear, ear_vel; quat rot; bool ear_known = false; int me = 0; bool third = false;
    f32 bucket[SOUNDS] = {}; f64 bucket_at[SOUNDS] = {};    // see crowd()
    std::vector<Later> later; Blows blows; Met met; Foe foe[MAX_ENEMIES]; Guy guy[SIM_PLAYERS]; Rotor rotor[4]; Cartful cart[MAX_CARTS]; Gate gate[MAX_DOORS]; Alarm alarm[3]; Flight flight[MAX_PROJECTILES]; Gunship gunship[4]; Armor armor[2]; Barge barge; Shot shell[3]; Glass glass[24]; int glass_n = 0; std::vector<i32> open_panes; std::vector<Obb> walkways; const MapData* walkways_of = nullptr; u16 lying[MAX_PICKUPS] = {}; bool lying_known = false;
    // places, read from the map once
    std::vector<vec3> lamp[(int)Zone::COUNT]; std::vector<vec3> cooler, leaks, car;
    bool store = true; struct Hole { vec3 pos; f32 hx, hz, yaw; int glass; }; std::vector<Hole> holes; std::vector<vec3> bell; std::vector<Place> burner; bool burns = true, burns_known = false, deep = false; f32 air = 0, rush = 0, gust = 4; int slabs = 0;      // store: the store and the test arena, where everything is as it always was. bell: what glows without a lamp (light group 15), burns: it has its gas. deep: one can fall out of this map. holes: openings between two floors, from the map. air: how much wind reaches the ear, rush: how fast he falls past it
    std::vector<Place> hum, cold, water, panel, snack, roof; int turn = 0;
    // weather and building
    Loop brink, drop_wind, rain_in, rain_lot, rain_hole, wind, vent, saw[CIRCUITS]; f32 outside = 0, power = 1, under_hole = 0; f32 zone_was[(int)Zone::COUNT] = {}; f32 creak = 15, drip = 1, buzz = 0, spark[CIRCUITS] = {1, 1, 1, 1}; int room = -1, room_next = -1; f32 room_t = 0;
    // the player
    // quiet: 0 while the game is paused; world: steps back behind the menu and when the match is lost
    f32 beat = 0, puff = 0, dull = 0, boom = 0, boom_t = 0, quiet = 1, still = 0, world = 1; u32 tick = 0; f64 ow = -9, sting = -99, my_hit = -9; int count = 99, my_foe = -1;
    // people talking over the loudspeakers
    f64 pa_free = 0;
    // the wave
    Phase phase = Phase::Lobby; int wave = 0; std::vector<f32> drops, plan; size_t drop = 0; f32 ahead = 0; Loop murmur; f32 murmur_away = 430, murmur_g = 0; vec3 murmur_from; bool murmuring = false; f32 dark = 0, hush = 0, hush_hold = 0, calm_wait = 0, boss_wait = 0, fight_wait = 0;
    f32 heat = 0, tension = 0; u32 beeps = 0; bool boss = false; f32 rage = 0; struct { VoiceId v = 0; f32 g = 0, want = 0; } tune[TUNES];
    u32 clicks = 0, moves = 0, backs = 0; bool counters = false;
};
State S;
f32 rnd(f32 a, f32 b) { return S.rng.range(a, b); }
bool own(int player) { return player == S.me && !S.third; }

// ---------------------------------------------------------------- playing
struct Say { f32 gain = 1, near_m = 2, far_m = 45, pitch = 1, delay = 0, reverb = 1; Bus bus = Bus::Sfx; u8 prio = 0; f32 start = 0, doppler = 0, cover = -1; };      // near_m: full level up to here. cover: 0 open .. 1 behind walls, -1 = look

// Gliding glass doors have no collision box, but while they are shut they keep sound out like a window.
f32 shut_glass(const Sim& s, vec3 a, vec3 b) {
    for (int i = 0; i < std::min(s.door_count, MAX_DOORS); i++) {
        const DoorState& d = s.doors[i]; if (d.kind != 0 || d.open > .6f) continue;
        const vec3 n = dir_from_yaw_pitch(d.yaw, 0); const f32 da = dot(a - d.pos, n), db = dot(b - d.pos, n); if (da * db >= 0) continue;
        const vec3 p = a + (b - a) * (da / (da - db)) - d.pos; if (p.y < d.height && p.y > -.2f && std::fabs(p.x * n.z - p.z * n.x) < d.width * .5f) return .36f * (1.f - d.open);
    }
    return 0;
}
// ---- floors over each other (every map but the store)
f32 level_at(const Sim& s, f32 y) { if (S.store || !s.map || s.map->card.floors.empty()) return 0; f32 at = s.map->card.floors.front(); for (f32 f : s.map->card.floors) if (f <= y + .6f) at = std::max(at, f); return at; }      // the floor this height belongs to
bool dry(const Sim& s) { return !S.store && s.map && s.map->card.weather != MapWeather::Storm; }                         // no rain here, whatever the rules say about the wave
// How many closed floors lie between two points. Gratings and holes are none: what lets light through lets sound through.
int slabs_between(const Sim& s, vec3 a, vec3 b) {
    if (S.store || !s.map || std::fabs(a.y - b.y) < 1.2f) return 0;
    const vec3 lo = a.y < b.y ? a : b, hi = a.y < b.y ? b : a; int n = 0;
    for (f32 f : s.map->card.floors) if (f > lo.y + .1f && f < hi.y + .1f) { const vec3 p = lerp(lo, hi, sat((f - lo.y) / (hi.y - lo.y))); n += s.world.blocked({p.x, f + .25f, p.z}, {p.x, f - 1.f, p.z}, COL_BLOCKS_SIGHT); }
    return n;
}
constexpr f32 SLAB_COVER = .84f;                            // one closed floor: 8 dB less and dull. Every further one puts the sound 2.5 times as far away
// Rays start at the source: a box that contains their start is not hit, so a panel, a cooler or the bell above a door is not hidden by the thing it sits in.
// How much stands between the ear and a place. Sound bends over things that do not reach the roof, so a way through the air above the shelves counts as half open. Glass lets the low half through.
f32 cover_of(const Sim& s, vec3 from) {
    const CollisionWorld& w = s.world; const vec3 ear = S.ear; const vec3 d = from - ear; const f32 l = length(d); if (l < .8f || w.statics.empty()) return 0;
    if (!S.store) S.slabs = 0;
    if (!w.blocked(from, ear, COL_BLOCKS_SIGHT)) { const RayHit h = w.ray(from, d / -l, l, COL_THIN); return !h.hit || std::find(S.open_panes.begin(), S.open_panes.end(), h.index) != S.open_panes.end() ? shut_glass(s, ear, from) : h.surface == Surface::Glass ? .36f : .16f; }
    if (!S.store) if (S.slabs = slabs_between(s, from, ear); S.slabs) return SLAB_COVER;
    const f32 lift = std::max({level_at(s, std::min(ear.y, from.y)) + 4.4f, ear.y, from.y}), flat = std::sqrt(d.x * d.x + d.z * d.z); if (flat < .5f) return .6f;
    const vec3 side = vec3{d.x, 0, d.z} * (std::min(2.f, flat * .3f) / flat); const vec3 a{ear.x + side.x, lift, ear.z + side.z}, b{from.x - side.x, lift, from.z - side.z};
    const int shut = (int)w.blocked(ear, a, COL_BLOCKS_SIGHT) + (int)w.blocked(a, b, COL_BLOCKS_SIGHT) * 2 + (int)w.blocked(from, b, COL_BLOCKS_SIGHT); return shut == 0 ? .34f : shut == 1 ? .55f : .88f;
}
// Between the parking lot and the store sound takes the way through an open door: then it comes from that door, over the longer distance.
struct Heard { vec3 pos; f32 cover; };
bool indoors(const Sim& s, vec3 p) { return s.map && !s.map->under_sky(p); }
f32 gap(const DoorState& d) { return d.kind == 2 ? sat(d.height / 2.2f) : sat(d.open * 1.2f); }                        // 0 shut .. 1 a person walks through
// From one floor to another it takes the way through an opening, a well or a flight of stairs when that is louder than the way through the floor: then it comes from there.
Heard through_holes(const Sim& s, vec3 from, Heard best) {
    const int closed = S.slabs; if (!closed) return best;
    const f32 straight = std::max(1.f, dist(S.ear, from)); f32 loss = 10.f * best.cover + 8.f * (f32)(closed - 1); best.pos = S.ear + (from - S.ear) * std::pow(2.5f, (f32)(closed - 1));
    const f32 lo = std::min(S.ear.y, from.y), hi = std::max(S.ear.y, from.y);
    for (const State::Hole& h : S.holes) {
        if (h.pos.y < lo + .1f || h.pos.y > hi + .1f || (h.glass >= 0 && std::find(s.skylights_broken.begin(), s.skylights_broken.end(), (u8)h.glass) == s.skylights_broken.end())) continue;
        const f32 k = sat((h.pos.y - S.ear.y) / (from.y - S.ear.y)); const vec3 cross = lerp(S.ear, from, k); const quat q = quat_yaw(h.yaw); vec3 in_hole = rotate(conj(q), cross - h.pos); in_hole.x = clampf(in_hole.x, -h.hx, h.hx); in_hole.z = clampf(in_hole.z, -h.hz, h.hz);       // the place in the hole that is closest to the straight line
        const vec3 p = h.pos + rotate(q, {in_hole.x, 0, in_hole.z}), in = p - S.ear, out = from - p; const f32 a = length(in), b = length(out), bend = a > .3f && b > .3f ? .5f - .5f * dot(in, out) / (a * b) : 0.f;
        const f32 cover = clampf(.10f + .55f * bend + (s.world.blocked(S.ear, p, COL_BLOCKS_SIGHT) ? .20f : 0.f) + (s.world.blocked(from, p, COL_BLOCKS_SIGHT) ? .16f : 0.f), 0.f, .9f);
        const f32 cost = 10.f * cover + 20.f * std::log10((a + b + 1.f) / straight); if (cost < loss) { loss = cost; best = {a > .3f ? S.ear + in * ((a + b) / a) : p, cover}; }
    }
    return best;
}
Heard heard(const Sim& s, vec3 from) {
    Heard best{from, cover_of(s, from)}; if (!S.store && S.slabs) return through_holes(s, from, best);
    if (best.cover < .5f || !s.door_count || indoors(s, S.ear) == indoors(s, from)) return best;
    const f32 straight = std::max(1.f, dist(S.ear, from)); f32 loss = 10.f * best.cover;                                  // roughly decibels, the shut-out highs included
    struct Way { f32 len; int door; } near[3] = {{NEVER, -1}, {NEVER, -1}, {NEVER, -1}};
    for (int i = 0; i < std::min(s.door_count, MAX_DOORS); i++) { const DoorState& d = s.doors[i]; if (gap(d) < .25f) continue; const f32 len = dist(S.ear, d.pos) + dist(d.pos, from); for (int k = 0; k < 3; k++) if (len < near[k].len) { for (int j = 2; j > k; j--) near[j] = near[j - 1]; near[k] = {len, i}; break; } }
    for (const Way& q : near) {
        if (q.door < 0) continue;
        const DoorState& d = s.doors[q.door]; const vec3 p = d.pos + vec3{0, std::min(1.6f, d.height * .6f), 0}; const vec3 in = p - S.ear, out = from - p; const f32 a = length(in), b = length(out), bend = a > .3f && b > .3f ? .5f - .5f * dot(in, out) / (a * b) : 0.f;
        const f32 cover = clampf(.12f + .55f * bend + .16f * (1.f - gap(d)) + (s.world.blocked(S.ear, p, COL_BLOCKS_SIGHT) ? .20f : 0.f) + (s.world.blocked(from, p, COL_BLOCKS_SIGHT) ? .16f : 0.f), 0.f, .9f);
        const f32 cost = 10.f * cover + 20.f * std::log10((a + b + 1.f) / straight); if (cost < loss) { loss = cost; best = {a > .3f ? S.ear + in * ((a + b) / a) : p, cover}; }
    }
    return best;
}
// Many of the same at once (pellets, a wall of guns) only turn into noise: at most `most` starts within `window` seconds.
bool crowd(Snd n, int most, f32 window) {
    f32& b = S.bucket[n]; b = std::max(0.f, b - (f32)(S.now - S.bucket_at[n]) * most / window); S.bucket_at[n] = S.now; if (b + 1.f > most + .01f) return true;
    b += 1.f; return false;
}
VoiceId start(const Sim& s, SoundId id, PlayParams p, f32 cover, f32 delay) {
    if (!id) return 0;
    if (p.bus != Bus::Music && p.bus != Bus::Ui && delay <= .008f) p.gain *= S.world;
    if (delay > .008f) { if (S.later.size() < 96) S.later.push_back({delay, id, p, cover < 0}); if (cover >= 0) S.later.back().p.occlusion = cover; return 0; }
    if (p.spatial) { if (dist(p.pos, S.ear) > p.far_m) return 0; if (cover < 0) { const Heard h = heard(s, p.pos); p.pos = h.pos; p.occlusion = h.cover; } else p.occlusion = cover; } else p.occlusion = std::max(0.f, cover);
    return audio_play(id, p);
}
PlayParams params(const Say& o) { PlayParams p; p.gain = o.gain; p.near_m = o.near_m; p.far_m = o.far_m; p.pitch = o.pitch; p.reverb = o.reverb; p.bus = o.bus; p.priority = o.prio; p.start = o.start; p.doppler = o.doppler; return p; }
VoiceId at(const Sim& s, SoundId id, vec3 pos, const Say& o = {}) { PlayParams p = params(o); p.pos = pos; return start(s, id, p, o.cover, o.delay); }
VoiceId at(const Sim& s, Snd n, vec3 pos, const Say& o = {}) { return at(s, ids[n], pos, o); }
VoiceId here(const Sim& s, SoundId id, const Say& o = {}) { PlayParams p = params(o); p.spatial = false; return start(s, id, p, o.cover, o.delay); }                   // no direction: my own hands, gun and head
VoiceId here(const Sim& s, Snd n, const Say& o = {}) { return here(s, ids[n], o); }
VoiceId hand(const Sim& s, bool mine, SoundId id, vec3 pos, f32 gain, f32 delay = 0, f32 pitch = 1) { return mine ? here(s, id, {.gain = gain, .pitch = pitch, .delay = delay, .reverb = .5f}) : at(s, id, pos, {.gain = gain * 1.25f, .near_m = 1.6f, .far_m = 20, .pitch = pitch, .delay = delay}); }
VoiceId hand(const Sim& s, bool mine, Snd n, vec3 pos, f32 gain, f32 delay = 0, f32 pitch = 1) { return hand(s, mine, ids[n], pos, gain, delay, pitch); }
VoiceId panel_sound(Snd n, f32 gain = 1, f32 delay = 0, f32 pitch = 1) { if (!ids[n]) return 0; PlayParams p; p.spatial = false; p.gain = gain; p.pitch = pitch; p.reverb = 0; p.bus = Bus::Ui; if (delay > 0) { S.later.push_back({delay, ids[n], p, false}); return 0; } return audio_play(ids[n], p); }

// Keeps a loop at a level; it starts and ends by itself. `tau`: seconds the level needs to follow.
void run(Loop& l, SoundId id, f32 want, f32 dt, f32 tau, vec3 pos, f32 pitch, f32 cover, PlayParams p, VoiceId sync = 0) {
    l.g += (want - l.g) * (tau > 0 ? 1.f - std::exp(-dt / tau) : 1.f); if (want <= 0 && l.g < .002f) l.g = 0;
    const bool alive = l.v && audio_playing(l.v); if (l.g <= 0) { if (alive) audio_stop(l.v, .08f); l.v = 0; return; }
    if (!alive) { if (!id) return; p.loop = true; p.pos = pos; p.gain = l.g; p.pitch = pitch; p.occlusion = cover; p.sync = sync; if (p.fade_in <= 0) p.fade_in = .12f; if (p.start < 0) p.start = 0; else if (!sync) p.start = S.rng.f01() * std::max(0.f, audio_length(id) - .1f); l.v = audio_play(id, p); }
    else audio_update(l.v, pos, l.g, pitch, cover);
}
void bed(Loop& l, Snd n, f32 want, f32 dt, f32 tau, f32 cover = 0, Bus bus = Bus::Ambience, f32 pitch = 1) { PlayParams p; p.spatial = false; p.bus = bus; p.reverb = 0; run(l, ids[n], want * S.world, dt, tau, {}, pitch, cover, p); }
void spot(Loop& l, Snd n, vec3 pos, f32 want, f32 dt, f32 tau, f32 near_m, f32 far_m, f32 pitch, f32 cover, Bus bus = Bus::Ambience, f32 reverb = .6f, f32 doppler = 0, VoiceId sync = 0) {
    if (dist(pos, S.ear) > far_m) want = 0;
    PlayParams p; p.near_m = near_m; p.far_m = far_m; p.bus = bus; p.reverb = reverb; p.doppler = doppler; run(l, ids[n], want * S.world, dt, tau, pos, pitch, cover, p, sync);
}
void look(const Sim& s, Place& p, f32 dt, bool now) { if (now) p.cover_to = cover_of(s, p.pos); p.cover = damp(p.cover, p.cover_to, 5.f, dt); }
void look_far(const Sim& s, Place& p, f32 dt, bool now) {                                                             // the same for loud things that are heard through doors
    if (now || p.key != 2) { const Heard h = heard(s, p.pos); p.cover_to = h.cover; p.from_to = h.pos; if (p.key != 2) { p.key = 2; p.cover = h.cover; p.from = h.pos; } } p.cover = damp(p.cover, p.cover_to, 5.f, dt); p.from = damp(p.from, p.from_to, 5.f, dt);
}
void loud(Place& p, Snd n, f32 want, f32 dt, f32 tau, f32 near_m, f32 far_m, f32 pitch, Bus bus) { PlayParams q; q.near_m = near_m; q.far_m = far_m; q.bus = bus; q.reverb = .9f; q.priority = 175; q.start = -1; if (dist(p.from, S.ear) > far_m) want = 0; run(p.loop, ids[n], want * S.world, dt, tau, p.from, pitch, p.cover, q); }

// Of many places only the nearest few sound. Gives each its own slot and lets the ones that fell behind fade out.
template <int N, class T, class F> void keep(std::vector<Place>& slots, size_t count, const T (&best)[N], F&& play) {
    if (slots.size() < count) slots.resize(count);
    std::vector<bool> used(count, false);
    for (const T& b : best) {
        if (b.d >= NEVER) continue;
        int slot = -1; for (size_t i = 0; i < count; i++) if (slots[i].key == 1 && !used[i] && dist(slots[i].pos, b.p) < .1f) slot = (int)i;
        for (size_t i = 0; i < count && slot < 0; i++) if (!used[i] && slots[i].loop.g <= 0) { slot = (int)i; slots[i] = Place{}; slots[i].pos = b.p; slots[i].key = 1; }
        if (slot >= 0) { used[slot] = true; play(slots[slot], true); }
    }
    for (size_t i = 0; i < count; i++) if (!used[i] && slots[i].key) play(slots[i], false);
}

// ---------------------------------------------------------------- where things are
void read_map(const Sim& s) {                               // lamps, coolers, doors, holes in the roof. Runs once per map
    S.map = s.map; S.map_hash = s.map ? s.map->hash : 0; S.store = !s.map || s.map->card.number == 0; S.holes.clear(); S.bell.clear(); S.burner.clear(); S.burns_known = false; S.deep = s.map && falls_on(s); S.slabs = 0; S.rush = 0; for (auto& l : S.lamp) l.clear(); S.cooler.clear(); S.car.clear(); S.leaks.clear(); if (!s.map) return;
    const MapData& m = *s.map; int zone_of[LIGHT_GROUPS]; std::fill(zone_of, zone_of + LIGHT_GROUPS, -1);
    for (const Marker& k : m.markers) {
        Zone z; if (k.kind == "zone" && zone_from_name(k.name, z)) { const int g = (int)std::lround(k.c); if (g >= 0 && g < LIGHT_GROUPS && zone_of[g] < 0) zone_of[g] = (int)z; }
        if (k.kind == "opening" && !S.store) S.holes.push_back({k.pos, std::max(.3f, k.a - .3f), std::max(.3f, k.b - .3f), k.yaw, k.c > .5f && k.name.starts_with("skylight_") ? std::atoi(k.name.c_str() + 9) : -1});
        if (k.kind == "leak") S.leaks.push_back({k.pos.x, .1f, k.pos.z});
    }
    for (const MapLight& l : m.lights) if (l.group < (u32)LIGHT_GROUPS && zone_of[l.group] >= 0 && zone_of[l.group] != (int)Zone::Outside && l.pos[1] - level_at(s, l.pos[1]) > 2.6f && l.intensity > 12.f) S.lamp[zone_of[l.group]].push_back({l.pos[0], l.pos[1], l.pos[2]});      // tubes and hall lamps hum, the small spots over a counter do not
    if (!S.store) for (const MapLight& l : m.lights) if (l.group == LIGHT_OUT) { const vec3 p{l.pos[0], l.pos[1], l.pos[2]}; size_t k = 0; while (k < S.bell.size() && dist(S.bell[k], p) > 7.f) k++; if (k == S.bell.size()) S.bell.push_back(p); }      // several lamps in one bell are one flame
    for (const ZoneBox& z : m.zones) if (z.zone != Zone::Outside && S.lamp[(int)z.zone].empty()) S.lamp[(int)z.zone].push_back(z.center + vec3{0, S.store ? 5.f : 4.f, 0});
    // coolers, chest freezers and parked cars: their names and places are in the picture part of the map file, which the rules skip
    std::vector<u8> f; if (!vfs_read("map/" + m.name + ".bfmap", f) || f.size() < sizeof(MapHeader)) return;
    MapHeader h; std::memcpy(&h, f.data(), sizeof h); const u64 names = sizeof h, inst = names + (u64)h.mesh_name_count * sizeof(MapMeshName); if (h.magic != BFMAP_MAGIC || h.mesh_name_count > 20000 || h.instance_count > 500000 || inst + (u64)h.instance_count * sizeof(MapInstance) > f.size()) return;
    std::vector<u8> what(h.mesh_name_count, 0); for (u32 i = 0; i < h.mesh_name_count; i++) { MapMeshName n; std::memcpy(&n, f.data() + names + i * sizeof n, sizeof n); n.name[sizeof n.name - 1] = 0; const std::string_view v = n.name; what[i] = v.find("fridge") != v.npos || v.find("freezer") != v.npos || v.find("cooler") != v.npos ? 1 : (S.store && v.starts_with("car_") && v != "car_lift") || v == "van" || v.find("truck") != v.npos ? 2 : 0; }
    std::vector<int> size; for (u32 i = 0; i < h.instance_count; i++) {
        MapInstance q; std::memcpy(&q, f.data() + inst + i * sizeof q, sizeof q); if (q.mesh >= h.mesh_name_count || !what[q.mesh]) continue;
        const vec3 p{q.xform[3], q.xform[7] + 1.f, q.xform[11]}; if (!std::isfinite(p.x + p.y + p.z)) continue;
        if (what[q.mesh] == 2) { if (m.zone_at(p) == Zone::Outside) S.car.push_back(p + vec3{0, .4f, 0}); continue; }
        size_t k = 0; while (k < S.cooler.size() && dist(S.cooler[k], p) > 5.f) k++;
        if (k == S.cooler.size()) { S.cooler.push_back(p); size.push_back(1); } else { size[k]++; S.cooler[k] += (p - S.cooler[k]) / (f32)size[k]; }        // one voice per row
    }
}
vec3 hole(const Sim& s, int n) { vec3 c{}; int k = 0; if (s.map) for (const Marker& m : s.map->markers) if (m.kind == "rope_spawn" && (int)std::lround(m.b) == n) { c += m.pos; k++; } return k ? c / (f32)k : vec3{0, 0, 0}; }
vec3 panel_of(const Sim& s, int circuit) { for (const Interact& i : s.interacts) if (i.kind == Interact::Breaker && i.circuit == circuit) return i.pos + vec3{0, 1.4f, 0}; return {0, 1.4f, 0}; }
bool in_circuit(const Sim& s, int c) { return s.map && s.map->circuit_of(s.map->zone_at(S.ear), S.ear.y) == c; }
const Enemy* foe_by_id(const Sim& s, int id) { for (const Enemy& e : s.enemies) if (e.active() && (int)e.id == id) return &e; return nullptr; }
void glass_floor(vec3 p, f32 r) { S.glass[S.glass_n++ % 24] = {p, r}; }

// ---------------------------------------------------------------- feet
Snd ground(const Sim& s, vec3 p, Surface k) {
    for (const Glass& g : S.glass) if (g.r > 0 && dist_xz(g.pos, p) < g.r && std::fabs(g.pos.y - p.y) < 1.5f) return s_step_glass;
    if (k == Surface::Water || (s.rain > .1f && !dry(s) && k != Surface::Metal && k != Surface::Grate && world_under_sky(s, p))) return s_step_wet;
    switch (k) { case Surface::Metal: case Surface::Grate: return s_step_metal; case Surface::Cloth: case Surface::Cardboard: case Surface::Flesh: return s_step_carpet; case Surface::Glass: return s_step_glass; default: return s_step_concrete; }
}
Surface floor_at(const Sim& s, vec3 p) { const RayHit h = s.world.ray(p + vec3{0, .4f, 0}, {0, -1, 0}, 1.4f, COL_BLOCKS_MOVE); return h.hit ? h.surface : Surface::Concrete; }
// ---- the second level: its floors have a step of their own for every kind of walker
enum Deck { d_none = -1, d_grate, d_plate, d_stair, d_rug, d_ply, d_tile }; enum Feet { f_light, f_gear, f_heavy, f_jug, f_dog, f_robo, FEET };                     // in the order of the names up_<floor>_<feet>
constexpr Snd deck_sound(Deck on, Feet who) { return (Snd)((int)s_up_grate_light + (int)on * (int)FEET + (int)who); } static_assert(deck_sound(d_tile, f_robo) == s_up_tile_robo && deck_sound(d_ply, f_robo) == s_up_ply_robo && deck_sound(d_stair, f_light) == s_up_stair_light && deck_sound(d_rug, f_jug) == s_up_rug_jug);
Deck deck_at(const Sim& s, vec3 p) {
    const RayHit h = s.world.ray(p + vec3{0, .4f, 0}, {0, -1, 0}, 1.1f, COL_BLOCKS_MOVE); if (!h.hit) return d_none;
    if (h.surface == Surface::Grate) return d_grate;
    if (h.surface == Surface::Metal && !(h.flags & COL_BLOCKS_BULLETS)) return d_stair;                                                                   // treads let bullets through like the gratings
    if (h.pos.y < 2.4f) return d_none;
    if (h.surface == Surface::Cloth && h.index >= 0) if (const vec3 half = s.world.box(h.index).half; half.x * half.z > 6.f) return d_tile;                // the security office: its box says cloth, but what lies there are vinyl tiles
    return h.surface == Surface::Metal ? d_plate : h.surface == Surface::Cloth ? d_rug : h.surface == Surface::Wood ? d_ply : h.surface == Surface::Concrete ? d_tile : d_none;
}
f32 above_me(vec3 feet) { return smooth01((feet.y - S.ear.y - .2f) / 1.1f); }                                                                             // 0: on my own level .. 1: over my head
// Whoever walks above me is heard through his floor as well: a knock with the shine that sounds from above have (over_...). Nothing on my own level ever makes it, that is how one can tell.
void deck_step(const Sim& s, Deck on, Feet who, vec3 p, f32 gain, f32 pitch, f32 cover, bool mine, u8 prio) {
    static constexpr f32 NEAR[FEET] = {2.7f, 3.2f, 4.6f, 8, 2.6f, 3.4f}, FAR[FEET] = {44, 56, 74, 108, 38, 50}, KNOCK[FEET] = {.78f, .95f, .72f, 1.20f, .66f, .95f}, TONE[FEET] = {1.05f, 1, 1.08f, .92f, 1.22f, 1.12f};
    const f32 reach = on == d_grate ? 1.f : on == d_stair ? .85f : on == d_rug ? .55f : .74f, up = mine ? 0.f : above_me(p); const bool closed = on != d_grate && on != d_stair, big = who == f_heavy || who == f_jug; if (cover < 0) cover = cover_of(s, p + vec3{0, .5f, 0});
    at(s, deck_sound(on, who), p, {.gain = gain * (closed ? 1.f - (on != d_tile ? .55f : who == f_dog ? .92f : .74f) * up : 1.f), .near_m = NEAR[who], .far_m = FAR[who] * reach, .pitch = pitch, .prio = prio, .cover = cover});
    if (big && on != d_rug && on != d_tile && S.rng.chance(who == f_jug ? .30f : .16f)) at(s, s_grate_groan, p, {.gain = who == f_jug ? 1.2f : .85f, .near_m = 5, .far_m = 62, .pitch = who == f_jug ? rnd(.80f, .92f) : rnd(.94f, 1.08f), .delay = .05f, .prio = 60, .cover = cover});
    if (up < .06f) return;
    const Snd n = big ? s_over_big : closed ? s_over_floor : s_over_grate; const f32 soft = (on == d_rug ? .58f : closed ? .80f : 1.f) * (closed && who == f_robo ? on == d_rug ? 2.f : 1.5f : 1.f); if (!crowd(n, 6, .5f)) at(s, n, p, {.gain = gain * up * KNOCK[who] * soft, .near_m = big ? 7.f : 4.6f, .far_m = (who == f_jug ? 105.f : who == f_heavy ? 76.f : 60.f) * (closed ? .85f : 1.f), .pitch = TONE[who] * rnd(.96f, 1.04f), .prio = prio, .cover = std::min(cover, closed ? .22f : .10f)});      // the floor itself is what one hears: nothing stands between it and me
    if (on == d_grate && !closed && dist_xz(p, S.ear) < 7.f && S.rng.chance(big ? .7f : .3f) && !crowd(s_grit, 2, .5f)) at(s, s_grit, {p.x, S.ear.y - .4f, p.z}, {.near_m = 1.6f, .far_m = 9, .delay = rnd(.34f, .55f), .prio = 20, .cover = 0});      // and what comes down with it
}
// Somebody or something heavy falls on the floor there. k: 1 = a man
void deck_thud(const Sim& s, Deck on, vec3 p, f32 k, f32 delay, f32 cover) { if (const f32 up = above_me(p); on != d_none && up > .06f && !crowd(s_over_big, 6, .5f)) at(s, s_over_big, p, {.gain = up * k, .near_m = 6, .far_m = 70, .delay = delay, .prio = 90, .cover = cover < 0 ? .1f : std::min(cover, .2f)}); }
void body_falls(const Sim& s, vec3 feet, f32 gain, f32 near_m, f32 far_m, f32 pitch, f32 delay) {
    const Deck on = deck_at(s, feet); at(s, s_body_fall, feet, {.gain = gain * (on == d_grate ? .7f : 1.f), .near_m = near_m, .far_m = far_m, .pitch = pitch, .delay = delay});
    if (on == d_grate) at(s, s_body_grate, feet, {.gain = std::min(1.5f, gain), .near_m = near_m + 1.f, .far_m = far_m * 1.5f, .pitch = lerpf(1.f, pitch, .6f), .delay = delay, .prio = 60});
    deck_thud(s, on, feet, .9f * std::min(1.5f, gain), delay, -1);
}
void enemy_step(const Sim& s, const Enemy& e, Foe& f, f32 d) {
    f.foot ^= 1; const f32 run = sat((f.speed - 1.4f) / 3.2f); const f32 cover = d < 16 ? f.cover_to : f.cover; const vec3 p = e.pos + vec3{0, .1f, 0};
    if (const Deck on = deck_at(s, e.pos); on != d_none && ground(s, e.pos, Surface::Concrete) != s_step_glass) {
        const Feet who = e.type == EnemyType::Dog ? f_dog : e.type == EnemyType::RoboDog ? f_robo : e.type == EnemyType::Juggernaut ? f_jug : e.type == EnemyType::Heavy ? f_heavy : e.type == EnemyType::Looter ? f_light : f_gear;
        const f32 gain = who == f_dog ? .8f + .5f * run : who == f_robo ? .85f + .4f * run : who == f_jug ? 1.f : who == f_heavy ? .85f + .3f * run : lerpf(.62f, 1.2f, run); deck_step(s, on, who, p, gain, who == f_jug ? 1.f : .95f + .05f * f.tone, cover, false, (u8)(who == f_jug ? 190 : who == f_heavy ? 110 : 60));
        if (who == f_robo && (f.servo -= 1.f) <= 0) { f.servo = rnd(1, 4); at(s, s_robo_servo, p, {.gain = .8f, .near_m = 3, .far_m = 28, .pitch = rnd(.9f, 1.15f), .cover = cover}); }
        return;
    }
    switch (e.type) {
        case EnemyType::Dog: at(s, s_step_dog, p, {.gain = .8f + .5f * run, .near_m = 3, .far_m = 26, .pitch = f.tone, .cover = cover}); break;
        case EnemyType::RoboDog: at(s, s_robo_step, p, {.gain = .85f + .4f * run, .near_m = 3.5f, .far_m = 36, .cover = cover}); if ((f.servo -= 1.f) <= 0) { f.servo = rnd(1, 4); at(s, s_robo_servo, p, {.gain = .8f, .near_m = 3, .far_m = 28, .pitch = rnd(.9f, 1.15f), .cover = cover}); } break;
        case EnemyType::Juggernaut: at(s, s_step_heavy, p, {.gain = 1, .near_m = 8, .far_m = 85, .prio = 190, .cover = cover * .7f}); at(s, s_gear, p + vec3{0, 1, 0}, {.gain = 1.3f, .near_m = 4, .far_m = 30, .pitch = .72f, .cover = cover}); break;
        case EnemyType::Heavy: at(s, ground(s, e.pos, floor_at(s, e.pos)), p, {.gain = 1.5f, .near_m = 4, .far_m = 38, .pitch = .80f, .cover = cover}); at(s, s_gear, p + vec3{0, 1, 0}, {.gain = 1.2f, .near_m = 3, .far_m = 24, .pitch = .85f, .cover = cover}); break;
        default: at(s, ground(s, e.pos, floor_at(s, e.pos)), p, {.gain = lerpf(.6f, 1.25f, run), .near_m = 3, .far_m = 32, .pitch = .94f + .06f * f.tone, .cover = cover}); if (run > .5f && S.rng.chance(.35f)) at(s, s_gear, p + vec3{0, 1, 0}, {.gain = .8f, .near_m = 2.2f, .far_m = 20, .cover = cover});
    }
}

// ---------------------------------------------------------------- shooting
Snd bullet_mark(Surface k) {
    switch (k) { case Surface::Grate: return s_imp_grate; case Surface::Metal: return s_imp_metal; case Surface::Wood: return s_imp_wood; case Surface::Glass: return s_imp_glass; case Surface::Cloth: case Surface::Cardboard: return s_imp_cardboard; case Surface::Flesh: return s_imp_flesh; case Surface::Plastic: return s_imp_plastic; default: return s_imp_concrete; }
}
void casing(const Sim& s, WeaponId w, vec3 from, vec3 dir, bool mine) {
    const WeaponDef& d = wdef(w); Snd n = s_case_brass; const f32 wait = d.mode == FireMode::Bolt ? 1.05f : d.mode == FireMode::Pump ? .72f : .50f; switch (d.cls) { case WeaponClass::Rifle: case WeaponClass::Lmg: case WeaponClass::Sniper: n = s_case_big; break; case WeaponClass::Shotgun: n = s_case_shell; break; case WeaponClass::Crossbow: case WeaponClass::Wonder: case WeaponClass::Launcher: case WeaponClass::Melee: return; default: break; }
    if (w == WeaponId::PriceCheck || w == WeaponId::TwoForOne) return;                      // these keep them until they are opened
    if (crowd(n, 5, .5f)) return;
    const vec3 right = normalize(cross(dir, vec3{0, 1, 0})), p = from + right * rnd(.5f, 1.3f) + vec3{0, -1.45f, 0}; const f32 falls = wait + rnd(0, .18f), loud = mine ? 1.f : .8f;
    if (deck_at(s, p + vec3{0, .3f, 0}) != d_grate) { at(s, n, p, {.gain = loud, .near_m = 1.8f, .far_m = 14, .delay = falls, .prio = 40, .cover = 0}); return; }
    at(s, n == s_case_big ? s_case_big_grate : n == s_case_shell ? s_case_shell_grate : s_case_grate, p, {.gain = loud, .near_m = 2.4f, .far_m = 26, .delay = falls, .prio = 45, .cover = 0});
    if (n != s_case_shell && S.rng.chance(.35f)) { const Under u = under_grate(s, p + vec3{0, .3f, 0}); at(s, n, {p.x, u.floor, p.z}, {.gain = .8f * loud, .near_m = 1.8f, .far_m = 14, .delay = falls + .18f + std::sqrt(std::max(0.f, p.y - u.floor) / 5.f), .prio = 35, .cover = 0}); }      // a narrow one slips through and lands one floor below
}
// The bullet of this shot met a bar of a grating on its way: the ping belongs to the spark that fx.cpp shows there
void bar_ping(const Sim& s, const SimEvent& e) {
    Barred b; if (!grate_struck(s, e, b) || crowd(s_imp_grate, 4, .32f)) return;
    const f32 d = dist(b.pos, S.ear); at(s, s_imp_grate, b.pos, {.gain = 1.15f, .near_m = 3.2f, .far_m = 62, .delay = .010f + d / SPEED, .prio = (u8)(84 + 60 * sat(1.f - d / 14.f)), .cover = d < 40 ? -1.f : .2f});
}
// A blast makes the walkway next to it ring
void walkway_rings(const Sim& s, vec3 at_, f32 r, f32 late) {
    if (S.walkways_of != s.map) { S.walkways_of = s.map; S.walkways.clear(); for (const Obb& b : s.world.statics) if (b.surface == Surface::Grate && b.half.y < .2f) S.walkways.push_back(b); }
    f32 best = r * 1.4f + 1.5f; const f32 most = best; vec3 q; for (const Obb& b : S.walkways) { const vec3 k{std::clamp(at_.x, b.center.x - b.half.x, b.center.x + b.half.x), b.center.y, std::clamp(at_.z, b.center.z - b.half.z, b.center.z + b.half.z)}; if (const f32 d = dist(k, at_); d < best) { best = d; q = k; } }
    if (best < most && !crowd(s_grate_ring, 2, .5f)) at(s, s_grate_ring, q, {.gain = lerpf(1.25f, .30f, best / most), .near_m = 9, .far_m = 130, .pitch = rnd(.94f, 1.05f), .delay = late + .012f + best / SPEED, .prio = 206});
}
void far_shot(const Sim& s, SoundId close, SoundId away, vec3 pos, bool quiet, Foe* f, f32 gain = 1) {         // somebody else's gun: near by the shot itself, far away what the hall makes of it
    const Heard h = heard(s, pos); pos = h.pos; const f32 d = dist(pos, S.ear), late = d > 12.f ? d / SPEED : 0.f, x = quiet ? 0.f : smooth01((d - 16.f) / 38.f), cover = h.cover; const u8 prio = (u8)(130 + 75 * sat(1.f - d / 55.f)); VoiceId v = 0;
    if (x < 1.f) v = at(s, close, pos, {.gain = gain * std::cos(x * PI * .5f), .near_m = quiet ? 3.5f : 11.f, .far_m = quiet ? 42.f : 150.f, .pitch = f ? .97f + .03f * f->tone : 1.f, .delay = late, .bus = Bus::Weapons, .prio = prio, .cover = cover});
    if (x > 0.f) at(s, away, pos, {.gain = gain * std::sin(x * PI * .5f), .near_m = 42, .far_m = 260, .delay = late, .reverb = .5f, .bus = Bus::Weapons, .prio = (u8)(prio - 10), .cover = cover * .7f});
    if (f && v) { if (f->shot[1]) audio_stop(f->shot[1], .09f); f->shot[1] = f->shot[0]; f->shot[0] = v; }                                                    // a burst must not eat all voices
}
void gun_shot(const Sim& s, WeaponId w, vec3 pos, vec3 dir, bool quiet, bool mine, int player, Foe* f) {
    const SoundId* g = guns[(int)w]; const vec3 muzzle = pos; if (!g[g_fire]) return;
    if (mine) {
        here(s, g[quiet ? g_quiet : g_fire], {.reverb = quiet ? .25f : .55f, .bus = Bus::Weapons, .prio = 235});
        Guy& q = S.guy[player]; if (q.tail[1]) audio_stop(q.tail[1], .20f);                   // the hall answers; with automatic fire only the last two answers matter
        q.tail[1] = q.tail[0]; const f32 hall = lerpf(1.f, .35f, S.outside); q.tail[0] = here(s, g[g_tail], {.gain = (quiet ? .12f : 1.f) * hall, .reverb = .2f, .bus = Bus::Weapons, .prio = 170});
    } else far_shot(s, g[quiet ? g_quiet : g_fire], g[g_far], pos, quiet, f);
    if (wdef(w).cls == WeaponClass::Launcher) { const f32 near = mine ? 1.f : sat(1.f - (dist(muzzle, S.ear) - 1.5f) / 6.f); if (near > .2f) audio_duck((w == WeaponId::Clearance ? .42f : .16f) * near, w == WeaponId::Clearance ? .9f : .35f); }
    casing(s, w, muzzle, dir, mine);
}
// Spin Cycle: forty rounds a second cannot be forty sounds. The motor follows the barrels, the roar lasts as long as rounds leave, then the hall gives the noise back and the last brass comes down.
template <class P> f32 turning(const P& p, f32 had, f32 since, f32 up_s, f32 dt) { if constexpr (requires { p.spin; }) return clampf(p.spin, 0.f, 1.f); else return clampf(had + (since < .10f ? dt / (up_s * .25f) : -dt / (up_s * 1.6f)), 0.f, 1.f); }      // Player::spin where the rules have it, otherwise by the shots
void quiet_barrels(Barrels& b, f32 fade) { for (Loop* l : {&b.motor, &b.roar}) if (l->v) audio_stop(l->v, fade); b = Barrels{}; }
void barrels(const Sim& s, int i, f32 dt) {
    const Player& p = s.players[i]; Barrels& b = S.guy[i].spin; const WeaponDef& d = wdef(p.held().id); const bool has = d.spin_s > 0 && p.stance != Stance::Dead, me = own(i); b.since += dt;
    if (!has && b.turn <= 0 && !b.motor.v && !b.roar.v) return;
    if (me != b.mine) { quiet_barrels(b, .05f); b.mine = me; }
    const f32 was = b.turn; b.turn = has ? turning(p, b.turn, b.since, d.spin_s, dt) : std::max(0.f, b.turn - dt * 3.f); const bool fires = has && b.since < .075f; const vec3 gun = p.body.pos + vec3{0, 1.05f, 0};
    if (was <= 0 && b.turn > 0) hand(s, me, s_minigun_start, gun, 1);
    const Heard h = me ? Heard{gun, 0} : heard(s, gun); const f32 loud = S.quiet * S.world; PlayParams q; q.spatial = !me; q.bus = Bus::Weapons; q.near_m = 2.6f; q.far_m = 45; q.reverb = me ? .30f : .8f; q.priority = me ? 224 : 176; q.fade_in = .03f;
    run(b.motor, ids[s_minigun_motor_loop], loud * smooth01(b.turn * 2.2f) * lerpf(.45f, 1.f, b.turn), dt, .035f, h.pos, .22f + .78f * b.turn, h.cover, q);
    q.near_m = 12; q.far_m = 190; q.reverb = me ? .45f : .9f; q.priority = me ? 236 : 208; q.fade_in = .006f; run(b.roar, ids[s_minigun_roar_loop], fires ? loud * (me ? 1.f : .72f) : 0.f, dt, fires ? .006f : .014f, h.pos, 1, h.cover, q);
    if (b.fires && !fires) { if (me) here(s, s_minigun_stop, {.gain = lerpf(1.f, .5f, S.outside), .reverb = .3f, .bus = Bus::Weapons, .prio = 214}); else at(s, s_minigun_stop, gun, {.near_m = 9, .far_m = 120, .bus = Bus::Weapons, .prio = 170, .cover = h.cover}); }
    b.fires = fires;
}
// Reloads that touch metal at other moments than the rules say something: where, as a fraction of the move, is in data/viewmodel/wpn_double.json and wpn_minigun.json (times of "kicks")
struct Cue { WeaponId gun; f32 at; GunPart part; Snd other; bool rest; };                                // other: instead of a part. rest: only when rounds were left
constexpr Cue CUES[] = {{WeaponId::TwoForOne, .029f, g_mag_out, s_none, false}, {WeaponId::TwoForOne, .836f, g_bolt, s_none, false}, {WeaponId::SpinCycle, .108f, g_mag_out, s_none, false}, {WeaponId::SpinCycle, .578f, g_mag_in, s_none, false}, {WeaponId::SpinCycle, .717f, g_dry, s_minigun_slap, false}, {WeaponId::SpinCycle, .771f, g_dry, s_minigun_slap, true}};
bool cued(WeaponId w, i32 part) { return w == WeaponId::TwoForOne ? part == 0 || part == 2 : w == WeaponId::SpinCycle ? part == 0 || part == 1 : false; }      // what the event itself must not play any more
void reload_cues(const Sim& s, const Player& p, bool me, f32 before, vec3 pos) {
    if ((p.act != Act::Reload && p.act != Act::ReloadEmpty) || p.act_len <= 0) return;
    for (const Cue& c : CUES) if (c.gun == p.held().id && before < c.at * p.act_len && p.act_t >= c.at * p.act_len && !(c.rest && p.act == Act::ReloadEmpty)) hand(s, me, c.other ? ids[c.other] : guns[(int)c.gun][c.part], pos, 1);
}
// A bullet that passes close to the head: the crack arrives with it, the shot itself later.
void near_miss(const Sim& s, vec3 from, vec3 dir, f32 reach, bool heavy = false) {
    const vec3 to = S.ear - from; const f32 along = dot(to, dir), wide = heavy ? 3.6f : 2.4f; if (along < 2.5f || along > reach + 1.5f) return;
    const vec3 p = from + dir * along; const f32 miss = dist(p, S.ear); if (miss > wide || crowd(s_whizz, heavy ? 5 : 4, .25f)) return;
    at(s, s_whizz, S.ear + (miss > .05f ? (p - S.ear) * (std::max(.7f, miss) / miss) : vec3{0, .7f, 0}), {.gain = lerpf(1.25f, .5f, miss / wide) * (heavy ? 1.2f : 1.f), .near_m = 1, .far_m = 12, .pitch = heavy ? rnd(.74f, .86f) : 1.f, .prio = 185, .cover = 0}); S.heat += .10f; if (miss < .6f) audio_duck(.16f, .35f);
}
void blast(const Sim& s, const SimEvent& e) {
    const Boom k = (Boom)e.c; const bool wreck = k == Boom::Wreck, small = k == Boom::Dart || k == Boom::Drone, big = k == Boom::Airstrike || k == Boom::Mortar || k == Boom::Bomber || k == Boom::Rocket || k == Boom::TankShell || k == Boom::Wreck, rocket = k == Boom::Rocket || k == Boom::SmallRocket || k == Boom::TankShell; const Heard h = heard(s, e.pos + vec3{0, .5f, 0}); const vec3 q = h.pos; const f32 d = dist(q, S.ear), r = std::max(2.f, e.f), late = d > 8.f ? d / SPEED : 0.f, cover = h.cover, x = smooth01((d - (wreck ? 60.f : 24.f)) / 42.f);
    if (small) at(s, s_explosion_dart, q, {.near_m = 7, .far_m = 140, .delay = late, .bus = Bus::Weapons, .prio = 225, .cover = cover * .8f});
    else {
        if (x < 1.f) at(s, k == Boom::TankShell ? s_explosion_tank : k == Boom::Rocket ? s_explosion_rocket : k == Boom::SmallRocket || k == Boom::Sentry ? s_explosion_small : s_explosion, q, {.gain = std::cos(x * PI * .5f) * (k == Boom::TankShell ? 1.3f : big && !rocket ? 1.15f : 1.f), .near_m = wreck ? 26.f : big ? 13.f : 9.f, .far_m = wreck ? 330.f : 210.f, .pitch = wreck ? .80f : big && !rocket ? .86f : 1.f, .delay = late, .bus = Bus::Weapons, .prio = 245, .cover = cover * .7f});
        if (x > 0.f) at(s, s_explosion_far, q, {.gain = std::sin(x * PI * .5f) * (big ? 1.2f : 1.f), .near_m = 30, .far_m = 330, .pitch = big ? .9f : k == Boom::SmallRocket ? 1.18f : 1.f, .delay = late, .reverb = .5f, .bus = Bus::Weapons, .prio = 230, .cover = cover * .6f});
    }
    if (!small) walkway_rings(s, e.pos, r, late);
    const f32 hit = sat(1.f - (dist(e.pos, S.ear) - .4f * r) / (1.5f * r)) * (1.f - .55f * cover) * (small || k == Boom::Sentry ? .5f : 1.f); if (hit > .12f) { if (wreck && d > r * .8f) { S.boom = std::min(1.f, .22f + .80f * hit); S.boom_t = late + .16f; } else audio_duck(std::min(1.f, .22f + .80f * hit), .5f + 2.4f * hit); }      // a whole machine that goes up is heard first; close by the ears are shut at once
    S.heat += .25f * sat(1.f - d / 40.f);
    // Then the building answers, wherever you stand in it: the roof moans, the lamps dance on their chains (fx_sway.cpp shows them)
    if (const f32 shakes = sways(k) * lerpf(1.f, .40f, sat((d - 8.f) / 60.f)); sways(k) > .45f && indoors(s, e.pos) && indoors(s, S.ear) && !crowd(s_store_shake, 1, 1.6f)) here(s, s_store_shake, {.gain = 1.5f * shakes, .delay = .10f + d / SPEED, .reverb = .4f, .prio = 170});
    if (k == Boom::Sentry) at(s, s_cart_crash, q, {.gain = .8f, .near_m = 5, .far_m = 60, .pitch = 1.22f, .delay = late + .38f, .prio = 120, .cover = cover});                       // what is left of it comes down
}
// A shield of clear plastic stops something. Where it sits: half a meter in front of the eyes, or on the back.
void shield_block(const Sim& s, const SimEvent& e, const Player& p, bool mine) {
    Guy& g = S.guy[e.a]; const vec3 q = p.eye_pos() + normalize(vec3{e.dir.x, 0, e.dir.z}) * .45f + vec3{0, -.35f, 0}; const bool blast = e.b < 0; const f32 hard = clampf(.72f + e.f / 90.f, .72f, 1.25f); const int left = (int)e.c;
    if (!crowd(s_shield_hit, 5, .16f)) hand(s, mine, s_shield_hit, q, blast ? 1.3f : hard, 0, blast ? .74f : rnd(.97f, 1.04f));
    for (int line : {60, 25}) if (g.worn > line && left <= line && left > 0) { if (mine) here(s, s_shield_crack, {.pitch = line == 60 ? 1.06f : .92f, .delay = .012f, .reverb = .4f, .prio = 225}); else at(s, s_shield_crack, q, {.near_m = 4, .far_m = 45, .pitch = line == 60 ? 1.06f : .92f, .prio = 165}); break; }
    g.worn = left; if (mine) S.heat += .05f;
}

// ---------------------------------------------------------------- the loudspeakers under the ceiling
void hush(f32 amount, f32 seconds) { S.hush = std::max(S.hush, amount); S.hush_hold = std::max(S.hush_hold, seconds); }                                       // music steps back
void announcer(const Sim& s, bool chime, f32 delay, f32 gain, bool important) {
    if (S.power <= .02f && !important) return;               // no power, no voice
    f64 when = S.now + delay; if (when < S.pa_free) { if (!important && S.pa_free - when > 3.0) return; when = S.pa_free; }
    const f32 wait = (f32)(when - S.now); const f32 inside = lerpf(1.f, .4f, S.outside);
    if (chime) here(s, s_pa_chime, {.gain = gain * inside, .delay = wait, .reverb = .2f, .bus = Bus::Voice, .prio = 200, .cover = .5f * S.outside});
    here(s, s_pa_voice, {.gain = gain * inside, .delay = wait + (chime ? 1.45f : 0.f), .reverb = .3f, .bus = Bus::Voice, .prio = 200, .cover = .5f * S.outside}); S.pa_free = when + (chime ? 5.6 : 4.2); hush(.55f, wait + (chime ? 5.f : 3.6f));
}
void sting(const Sim& s, Snd n, f32 gain = 1, f32 delay = 0) { here(s, n, {.gain = gain * 1.45f, .delay = delay, .reverb = 0, .bus = Bus::Music, .prio = 240}); }                 // 1.45: the music slider starts at .6
void line(const Sim& s, Line l) {
    switch (l) {
        case Line::PrepStart: announcer(s, true, 5.0f, .8f, false); break;
        case Line::Failing0: case Line::Failing1: case Line::Failing2: case Line::Failing3: case Line::Saboteur0: case Line::Saboteur1: case Line::Saboteur2: case Line::Saboteur3: case Line::Helicopter: case Line::HeliAttack: case Line::HeliDrops: case Line::TankHere: announcer(s, true, .15f, 1, true); break;
        case Line::Dark0: case Line::Dark1: case Line::Dark2: case Line::Dark3: announcer(s, false, 1.6f, .9f, false); break;
        case Line::PowerBack: announcer(s, true, 2.2f, .9f, true); break;
        case Line::PowerReady: announcer(s, true, .4f, 1, true); break;
        case Line::FlashSale: here(s, s_flash_sale, {.delay = 2.0f, .reverb = .2f, .bus = Bus::Voice, .prio = 205}); S.pa_free = S.now + 5.0; announcer(s, false, 5.0f, 1, true); hush(.8f, 5.f); break;
        case Line::SaboteurDown: case Line::HeliDown: case Line::TankDown: announcer(s, false, 1.2f, .8f, false); break;
        case Line::Juggernaut: sting(s, s_stinger_boss); S.boss = true; S.boss_wait = 5.2f; hush(1, 5.0f); break;
        case Line::TeammateDown: if (s.players[S.me].can_fight()) sting(s, s_stinger_down, .5f); break;
        case Line::DogLost: here(s, s_robo_lost, {.gain = .9f, .delay = .9f, .reverb = .3f, .bus = Bus::Voice, .prio = 190}); break;         // the notes it said when it woke up, the other way round
        case Line::Airstrike: case Line::Gunship: here(s, s_radio_ack, {.delay = .5f, .reverb = 0, .bus = Bus::Voice, .prio = 200}); break;
        default: break;                                      // wave start and end, blackout, victory and defeat have their own music
    }
}

// ---------------------------------------------------------------- helicopters. The path is the one world_air.cpp draws
void rotor_run(const Sim& s, Rotor& r, f32 dt, f32 level) {
    const vec3 fwd = dir_from_yaw_pitch(r.yaw, 0); r.t += dt; vec3 want = r.over;
    if (r.leave >= 0) { r.leave += dt; const f32 k = r.leave; want = r.over + fwd * (4.f * k * k) + vec3{0, 1.1f * k * k, 0}; level *= 1.f - smooth01((k - 7.f) / 4.f); }
    else if (r.t < r.lead && r.moved) want = lerp(r.from, r.over, smooth01(r.t / r.lead));
    else if (r.t < r.lead) { f32 k = 1.f - r.t / r.lead; k = k * k * (1.6f - .6f * k); want = r.over - fwd * (150.f * k) + vec3{0, 26.f * k, 0}; }
    r.pos = r.t <= dt * 1.5f ? want : damp(r.pos, want, 12.f, dt); const f32 d = dist(r.pos, S.ear), x = smooth01((d - 60.f) / 120.f);
    f32 open = S.outside; for (u8 n : s.skylights_broken) { const vec3 h = hole(s, n); open = std::max(open, sat(1.25f - dist_xz(h, S.ear) / 14.f) * sat(1.3f - dist_xz(h, r.pos) / 30.f)); } r.cover = damp(r.cover, lerpf(.42f, 0.f, open), 3.f, dt);
    if (r.blend < 1) { r.blend = std::min(1.f, r.blend + dt / 2.5f); level *= std::sin(r.blend * PI * .5f); }
    // Measured so that it only ever gets louder on its way in: under the roof -37 dB at 430 m, -27 at 150 m, -24 at 75 m, -20 overhead.
    const f32 mine = level * S.quiet; spot(r.close, s_heli_loop, r.pos, mine * 1.05f * std::cos(x * PI * .5f), dt, .12f, 50, 520, 1, r.cover, Bus::Sfx, .55f, .7f, r.far.v); spot(r.far, s_heli_far_loop, r.pos, mine * .85f * std::sin(x * PI * .5f), dt, .12f, 110, 2400, 1, r.cover * .5f, Bus::Sfx, .3f, .7f, r.close.v);
    if (level <= 0 && r.close.g <= 0 && r.far.g <= 0) r = Rotor{};
}
Rotor* new_rotor() { for (Rotor& r : S.rotor) if (!r.on) { r = Rotor{}; r.on = true; return &r; } return nullptr; }
void helicopters(const Sim& s, f32 dt) {
    for (int i = 0; i < 4; i++) {                           // the gunship you called
        const ActiveCallin& c = s.callins[i]; Rotor* mine = nullptr; for (Rotor& r : S.rotor) if (r.on && r.slot == i) mine = &r;
        if (c.id == CallinId::Gunship) { const vec3 p{c.pos.x, 22.f, c.pos.z}; if (!mine) { if ((mine = new_rotor())) { mine->slot = i; mine->over = p; mine->lead = 2.5f; const vec3 mid = s.map && s.map->bounds.valid() ? s.map->bounds.center() : vec3{}; mine->yaw = yaw_from_dir(vec3{mid.x - p.x, 0, mid.z - p.z} + vec3{.01f, 0, 0}); } } if (mine) mine->over = damp(mine->over, p, 2.f, dt); }
        else if (mine) { mine->slot = -1; mine->leave = 0; }
    }
    for (Rotor& r : S.rotor) {
        if (!r.on) continue;
        if (r.slot < 0 && r.leave < 0 && !r.hangs && r.t > r.lead) { bool busy = false; for (const Enemy& e : s.enemies) busy |= e.state == EState::Rappel && dist_xz(e.pos, r.over) < 7.f; r.idle = busy ? 0.f : r.idle + dt; if (r.t > r.lead + 5.f && r.idle > 4.f) r.leave = 0; }      // as in the picture: the ropes hang for four seconds after the last one slid down
        rotor_run(s, r, dt, r.slot >= 0 ? .85f : r.hangs ? .5f : 1.f);        // behind the menu it is scenery
    }
    // Before a wave's paratroopers show up you hear them coming from far away. The wave table says when, but an empty floor brings the next group at once and moves everything
    // after it forward (fight_tick() in game/waves.cpp). `ahead` follows that from what every machine knows: how many have come in, and whether anybody is left.
    const WaveState& w = s.wave; f32 left = NEVER; if (w.phase == Phase::Fight && S.drop < S.drops.size()) {
        const size_t came = (size_t)std::max(0, w.total - w.to_spawn); if (w.total > 0 && w.alive == 0 && w.elapsed > 4.f && came < S.plan.size()) S.ahead = std::max(S.ahead, S.plan[came] - w.elapsed - 2.f);
        left = S.drops[S.drop] - w.elapsed - S.ahead; if (left > 7.f && w.alive <= 2 && w.elapsed > 4.f && came < S.plan.size() && S.plan[came] > S.drops[S.drop] - .01f) left = 7;       // they are next, and it takes only two more kills: circle far away
        if (left < -25.f) S.drop++;
    }
    const Rotor* arrives = nullptr; for (const Rotor& r : S.rotor) if (r.on && r.blend < 1) arrives = &r;
    const bool due = left < 12.f && !arrives; const f32 goal = lerpf(430.f, 140.f, std::pow(sat((12.f - left) / 12.f), .8f));
    if (due && !S.murmuring) { S.murmuring = true; S.murmur_away = goal; const f32 a = rnd(0, TAU); S.murmur_from = {std::cos(a), 0, std::sin(a)}; } if (!due) S.murmuring = false; else S.murmur_away = std::max(goal, S.murmur_away - 70.f * dt);
    // It is the same machine as the one that arrives then: it turns toward that place while that one takes over.
    vec3 far = S.murmur_from * S.murmur_away + vec3{0, 60, 0}; f32 level = due ? .85f : 0.f, tau = due ? 1.5f : 1.4f; if (arrives) { far = lerp(far, arrives->pos, smooth01(arrives->blend)); level = S.murmur_g * std::cos(arrives->blend * PI * .5f); tau = .05f; } else S.murmur_g = S.murmur.g;
    spot(S.murmur, s_heli_far_loop, far, level * S.quiet, dt, tau, 110, 2400, 1, .21f * (1.f - S.outside), Bus::Sfx, .3f, 0, 0);
}

// ---------------------------------------------------------------- the attack helicopter. All of it follows from the state the rules keep for it, so that a guest hears the same as the host
vec3 belly(const Enemy& e) { return e.pos + vec3{0, .6f, 0} + dir_from_yaw_pitch(e.yaw, 0) * 1.6f; }           // between its two guns
void gunship_quiet(Gunship& g, f32 fade) { for (Loop* l : {&g.close, &g.far, &g.roar, &g.dying, &g.fire}) if (l->v) audio_stop(l->v, fade); if (g.whine) audio_stop(g.whine, fade); g = Gunship{}; }
void gunships(const Sim& s, f32 dt) {
    for (Gunship& g : S.gunship) if (g.id) { const Enemy* e = foe_by_id(s, g.id); if (!e || e->type != EnemyType::AttackHeli || S.menu) gunship_quiet(g, .5f); }
    if (S.menu) return;
    for (const Enemy& e : s.enemies) {
        if (!e.active() || e.type != EnemyType::AttackHeli) continue;
        Gunship* q = nullptr; for (Gunship& g : S.gunship) if (g.id == e.id) q = &g;
        const vec3 mast = e.pos + vec3{0, 2.8f, 0}; const bool first = !q; if (first) { for (Gunship& g : S.gunship) if (!g.id && !q) q = &g; if (!q) continue; *q = Gunship{}; q->id = e.id; q->pos = mast; }
        Gunship& g = *q; const bool falls = e.state == EState::Dying, dead = e.state == EState::Dead, fires = e.state == EState::Fire; const vec3 was = g.pos; g.pos = dist(g.pos, mast) > 25.f ? mast : damp(g.pos, mast, 12.f, dt); g.here_t += dt; g.turn += dt * (falls ? 5.4f : 0.f);
        if (dt > 0) g.speed = damp(g.speed, std::min(60.f, dist(g.pos, was) / dt), 2.f, dt);
        // The roof muffles it, but not where the glass is gone, and not where it can be seen: through a skylight, a window, over the lot
        if (first || (S.turn + (int)g.id) % 9 == 0) { f32 open = S.outside; for (u8 n : s.skylights_broken) { const vec3 h = hole(s, n); open = std::max(open, sat(1.25f - dist_xz(h, S.ear) / 14.f) * sat(1.3f - dist_xz(h, g.pos) / 30.f)); } g.cover_to = std::min(lerpf(.40f, 0.f, open), cover_of(s, g.pos)); if (first) g.cover = g.cover_to; }
        g.cover = damp(g.cover, g.cover_to, 4.f, dt); const f32 d = dist(g.pos, S.ear), hurt = sat((.5f - e.hp / std::max(1.f, e.hp_max)) * 2.4f), x = smooth01((d - 45.f) / 90.f);
        // It comes with all its weight. Once it hangs there for a while the ear gets used to it and it steps back, or nobody would hear a boot next to him; as soon as it moves on it is back.
        g.near_t = falls || g.speed > 7.f || d > 55.f ? std::max(0.f, g.near_t - dt * 1.6f) : std::min(9.f, g.near_t + dt); const f32 used = lerpf(1.f, .48f, smooth01((g.near_t - 2.f) / 6.f)), come = smooth01(g.here_t / 2.2f); g.sink = falls ? std::min(1.f, g.sink + dt / 3.2f) : 0.f;
        const f32 level = dead ? 0.f : S.quiet * come * used, tau = dead ? .05f : .10f, ill = hurt * .018f * std::sin((f32)std::fmod(S.now * 7.3, TAU)) + hurt * .010f * std::sin((f32)std::fmod(S.now * 17.1, TAU)), pitch = clampf(1.f - .03f * hurt - .30f * smooth01(g.sink) + ill + (falls ? .055f * std::sin(g.turn) : 0.f), .5f, 1.2f);
        spot(g.close, s_gunheli_loop, g.pos, level * std::cos(x * PI * .5f) * (falls ? 1.f + .22f * std::sin(g.turn) : 1.f), dt, tau, 24, 420, pitch, g.cover, Bus::Sfx, .55f, .7f, g.far.v); spot(g.far, s_gunheli_far_loop, g.pos, level * std::sin(x * PI * .5f), dt, tau, 62, 1600, pitch, g.cover * .5f, Bus::Sfx, .3f, .7f, g.close.v);
        spot(g.dying, s_gunheli_dying_loop, g.pos, dead ? 0.f : S.quiet * (falls ? lerpf(1.1f, 1.5f, sat(g.cover * 2.5f)) : .42f * hurt), dt, falls ? .12f : .6f, 18, 300, falls ? 1.06f - .34f * smooth01(g.sink) + .05f * std::sin(g.turn) : .96f, g.cover, Bus::Sfx, .7f, .7f);
        spot(g.fire, s_fire_loop, e.pos + vec3{0, .8f, 0}, dead ? S.quiet : 0.f, dt, .9f, 6, 75, 1, g.cover, Bus::Ambience, .7f);
        // Its guns: the whine that says run, then the roar, then the barrels run down
        const vec3 gun = belly(e); PlayParams p; p.near_m = 17; p.far_m = 280; p.bus = Bus::Weapons; p.reverb = .8f; p.priority = 238; p.doppler = .4f; p.fade_in = .012f; const f32 roof = g.cover * .55f;
        if (e.state != g.state) {
            const EState before = g.state; g.state = e.state;
            if (e.state == EState::Aim) { if (g.whine) audio_stop(g.whine, .05f); g.whine = at(s, s_gunheli_spin, gun, {.gain = 1.5f, .near_m = 24, .far_m = 240, .reverb = .7f, .bus = Bus::Weapons, .prio = 240, .start = before == EState::Fire ? .45f : std::min(e.state_t, .7f), .doppler = .4f, .cover = roof}); }
            else if (before == EState::Fire || before == EState::Aim) { if (!fires) at(s, s_gunheli_stop, gun, {.gain = before == EState::Fire ? 1.f : .55f, .near_m = 17, .far_m = 260, .reverb = .8f, .bus = Bus::Weapons, .prio = 225, .start = before == EState::Fire ? 0.f : .35f, .cover = roof}); }
            if (!fires && e.state != EState::Aim && g.whine) { audio_stop(g.whine, .18f); g.whine = 0; }
            if (falls && !first) { at(s, s_explosion_small, g.pos, {.gain = 1.15f, .near_m = 15, .far_m = 280, .pitch = .88f, .bus = Bus::Weapons, .prio = 240, .cover = g.cover * .7f}); at(s, s_hit_engine, g.pos, {.gain = 1.7f, .near_m = 15, .far_m = 240, .pitch = .78f, .prio = 230, .cover = g.cover * .7f}); }           // it is lost
            if (dead && !first) { at(s, s_gunheli_crash, e.pos + vec3{0, .8f, 0}, {.gain = 1.25f, .near_m = 32, .far_m = 520, .reverb = .9f, .bus = Bus::Weapons, .prio = 252, .cover = g.cover * .45f}); S.heat += .3f; }
        }
        if (g.whine) { if (audio_playing(g.whine)) audio_update(g.whine, gun, 1.5f, 1, roof); else g.whine = 0; }
        run(g.roar, ids[s_gunheli_roar_loop], fires && d < 280.f ? S.quiet * S.world : 0.f, dt, fires ? .012f : .02f, gun, 1, roof, p); if (fires) S.heat += dt * .30f * sat(1.4f - d / 60.f);
    }
}
// ---------------------------------------------------------------- the tank. The same way: a guest works it all out from what he sees it do
void armor_quiet(Armor& a, f32 fade) { for (Loop* l : {&a.engine, &a.far, &a.tracks, &a.turret, &a.fire}) if (l->v) audio_stop(l->v, fade); a = Armor{}; }
void tanks(const Sim& s, f32 dt) {
    for (Armor& a : S.armor) if (a.id) { const Enemy* e = foe_by_id(s, a.id); if (!e || e->type != EnemyType::Tank || S.menu) armor_quiet(a, .5f); }
    if (S.menu) return;
    for (const Enemy& e : s.enemies) {
        if (!e.active() || e.type != EnemyType::Tank) continue;
        Armor* q = nullptr; for (Armor& a : S.armor) if (a.id == e.id) q = &a;
        const vec3 mid = e.pos + vec3{0, 1.4f, 0}, ahead = dir_from_yaw_pitch(e.yaw, 0); const bool first = !q; if (first) { for (Armor& a : S.armor) if (!a.id && !q) q = &a; if (!q) continue; *q = Armor{}; q->id = e.id; q->pos = mid; q->yaw = e.yaw; q->rel = wrap_pi(e.aim_yaw - e.yaw); }
        Armor& a = *q; const bool lost = e.state == EState::Dying, dead = e.state == EState::Dead, aims = e.state == EState::Aim; const f32 d = dist(mid, S.ear); a.here_t += dt;
        if (first || (S.turn + (int)a.id) % 9 == 0) { a.cover_to = heard(s, mid).cover; if (first) a.cover = a.cover_to; } a.cover = damp(a.cover, a.cover_to, 4.f, dt);
        // How fast the tracks run (they also do when it turns on the spot) and how fast the turret turns on the hull
        const f32 go = dt > 0 ? std::min(12.f, dist(mid, a.pos) / dt) : 0.f, spin = dt > 0 ? std::min(3.f, std::fabs(wrap_pi(e.yaw - a.yaw)) / dt) : 0.f, rel = wrap_pi(e.aim_yaw - e.yaw), rate = dt > 0 ? std::min(3.f, std::fabs(wrap_pi(rel - a.rel)) / dt) : 0.f;
        a.pos = mid; a.yaw = e.yaw; a.rel = rel; a.speed = damp(a.speed, go, 6.f, dt); a.run = damp(a.run, std::max(go, spin * 1.27f), 6.f, dt); a.turn = damp(a.turn, rate, 9.f, dt); a.load = damp(a.load, lost || dead ? 0.f : sat(.30f * a.run), 1.6f, dt); a.still_t = a.run > .4f ? std::max(0.f, a.still_t - dt * 3.f) : std::min(12.f, a.still_t + dt); a.breath = damp(a.breath, aims ? .72f : 1.f, 5.f, dt);
        const f32 x = smooth01(std::max((d - 34.f) / 46.f, (a.cover - .30f) / .60f)), come = smooth01(a.here_t / 1.6f), near = lerpf(lerpf(.55f, 1.f, sat((d - 8.f) / 26.f)), 1.f, sat(a.cover * 2.f)), used = lerpf(1.f, .55f, smooth01((a.still_t - 2.5f) / 6.f)) * a.breath, level = lost || dead ? 0.f : S.quiet * come * near, tau = lost || dead ? .22f : .10f;          // behind the wall it is the floor that hums, not the exhaust that barks
        const f32 rev = .74f + .42f * a.load + .02f * std::sin((f32)std::fmod(S.now * 2.1, TAU)); const vec3 pipes = mid - ahead * 3.f + vec3{0, .4f, 0};
        spot(a.engine, s_tank_engine_loop, pipes, level * used * (.72f + .38f * a.load) * std::cos(x * PI * .5f), dt, tau, 11, 230, rev, a.cover, Bus::Sfx, .6f, .5f); spot(a.far, s_tank_far_loop, mid, level * used * (.70f + .40f * a.load) * std::sin(x * PI * .5f), dt, tau, 30, 520, .86f + .20f * a.load, a.cover * .35f, Bus::Sfx, .4f, .3f);
        spot(a.tracks, s_tank_tracks_loop, e.pos + vec3{0, .4f, 0}, level * std::pow(sat(a.run / 2.2f), .6f), dt, .07f, 9, 180, clampf(.55f + .15f * a.run, .55f, 1.7f), a.cover, Bus::Sfx, .7f, .4f);
        spot(a.fire, s_fire_loop, e.pos + vec3{0, 1.6f, 0}, dead ? 1.15f * S.quiet : 0.f, dt, 1.2f, 7, 95, .88f, a.cover, Bus::Ambience, .7f);
        // The turret drive is the warning: it howls while the gun comes round to you, holds its breath on a low note, then the bolt falls into place
        const vec3 ring = e.pos + vec3{0, 2.1f, 0}; const f32 swing = sat(a.turn / .22f); if (swing > .6f) a.swung = true;
        spot(a.turret, s_tank_turret_loop, ring, lost || dead ? 0.f : S.quiet * lerpf(.70f, 1.f, near) * std::max(swing, aims ? .34f : 0.f) * (aims ? .62f : .46f), dt, .06f, 20, 320, .78f + .34f * sat(a.turn / .9f), a.cover * .5f, Bus::Weapons, .75f, .3f);
        if (aims && !a.locked && a.turn < .05f && (a.swung ? e.state_t > .35f : e.state_t > .9f)) { a.locked = true; at(s, s_tank_lock, ring, {.gain = 1.15f, .near_m = 20, .far_m = 260, .reverb = .8f, .bus = Bus::Weapons, .prio = 232, .cover = a.cover * .5f}); }
        a.rolled |= a.speed > 1.2f; if (a.rolled && go < .25f && a.speed < .8f && !lost && !dead) { a.rolled = false; at(s, s_tank_stop, mid, {.near_m = 9, .far_m = 130, .prio = 170, .cover = a.cover}); }
        if (e.state != a.state) {
            a.state = e.state; if (!aims) a.locked = a.swung = false;
            if (lost && !first) { at(s, s_tank_burn, e.pos + vec3{0, 2.6f, 0}, {.gain = .85f * lerpf(.35f, 1.f, near), .near_m = 20, .far_m = 300, .bus = Bus::Weapons, .prio = 244, .start = std::min(e.state_t, 1.f), .cover = a.cover * .6f}); at(s, s_hit_engine, mid, {.gain = 1.6f * lerpf(.5f, 1.f, near), .near_m = 18, .far_m = 220, .pitch = .62f, .prio = 225, .cover = a.cover * .6f}); }
            if (dead && !first) { at(s, s_tank_wreck, e.pos + vec3{0, 1.f, 0}, {.gain = 1.6f, .near_m = 26, .far_m = 420, .reverb = .9f, .bus = Bus::Weapons, .prio = 248, .cover = a.cover * .45f}); S.heat += .3f; }
        }
    }
}
// The big lighter that brings the tank to a deck in the air: burners much deeper than those of the base, a blow when it lies against the edge, and its ramp
void barge(const Sim& s, f32 dt) {
    const TankShip t = S.menu ? TankShip{} : tank_ship(s); Barge& b = S.barge; if (!t.here && !b.here && !b.roar.v && !b.hum.v && !b.chain.v) return;
    if (t.here) { b.pos = t.pos - dir_from_yaw_pitch(t.yaw, 0) * 10.f + vec3{0, 1.5f, 0}; if (S.turn % 9 == 0 || !b.here) { const f32 c = heard(s, b.pos).cover; b.cover = b.here ? lerpf(b.cover, c, .5f) : c; } }
    const vec3 edge = t.here ? t.pos - dir_from_yaw_pitch(t.yaw, 0) * 3.f : b.pos; const bool moves = t.here && t.ramp > .01f && t.ramp < .99f; const f32 level = t.here ? S.quiet * (t.docked ? .62f : 1.f) : 0.f;
    spot(b.roar, s_sky_burner_loop, b.pos, level * 1.7f, dt, .5f, 17, 420, t.docked ? .56f : .66f, b.cover, Bus::Sfx, .5f, .6f); spot(b.hum, s_tank_far_loop, b.pos, level * .8f, dt, .5f, 22, 420, .52f, b.cover * .5f, Bus::Sfx, .4f, .5f);
    spot(b.chain, s_bay_rattle, edge, moves ? .9f * S.quiet : 0.f, dt, .10f, 9, 140, .62f, b.cover, Bus::Sfx, .6f);
    if (t.here && b.here) {
        if (t.docked && !b.docked) at(s, s_sky_hull, edge, {.gain = 1.7f, .near_m = 24, .far_m = 340, .pitch = .7f, .reverb = .8f, .prio = 210, .cover = b.cover * .5f});
        if (t.ramp >= .99f && b.ramp < .99f) at(s, s_door_bang, edge, {.gain = 1.5f, .near_m = 16, .far_m = 240, .pitch = .5f, .reverb = .8f, .prio = 205, .cover = b.cover * .5f}); if (t.ramp <= .01f && b.ramp > .01f) at(s, s_door_bang, edge, {.gain = 1.1f, .near_m = 12, .far_m = 200, .pitch = .62f, .prio = 190, .cover = b.cover * .5f});
    }
    b.here = t.here; b.docked = t.docked; b.ramp = t.ramp;
}
// Its gun: out on the lot a wall of air, in the store a blow against the wall and panes that hum after it. The shell is on its way at the same moment.
void tank_shot(const Sim& s, const SimEvent& e) {
    if (length2(e.dir) < .25f) return;
    const vec3 way = normalize(e.dir); const Heard h = heard(s, e.pos); const f32 d = dist(e.pos, S.ear), late = d > 8.f ? d / SPEED : 0.f, x = smooth01(std::max((d - 26.f) / 44.f, (h.cover - .22f) / .50f));
    if (x < 1.f) at(s, s_tank_cannon, e.pos, {.gain = 1.1f * std::cos(x * PI * .5f), .near_m = 24, .far_m = 420, .delay = late, .reverb = .7f, .bus = Bus::Weapons, .prio = 249, .cover = h.cover * .6f});
    if (x > 0.f) at(s, s_tank_cannon_far, e.pos, {.gain = 1.25f * std::sin(x * PI * .5f), .near_m = 45, .far_m = 700, .delay = late, .reverb = .4f, .bus = Bus::Weapons, .prio = 240, .cover = h.cover * .3f});
    if (const f32 near = sat(1.2f - d / 24.f) * (1.f - .6f * h.cover); near > .1f && dist(e.pos + way * e.f, S.ear) > 12.f) { S.boom = .7f * near; S.boom_t = late + .16f; }      // the shot itself is heard whole, then the ears close; a shell that bursts beside us closes them anyway
    S.heat += .22f * sat(1.4f - d / 80.f);
    for (Shot& q : S.shell) if (q.left <= 0) { q.at = e.pos; q.dir = way; q.left = clampf(e.f, 1.f, 160.f); q.cover = h.cover; q.howl.g = .8f; break; }
}
void tank_shells(const Sim& s, f32 dt) {
    for (Shot& q : S.shell) {
        if (q.left <= 0) { if (q.howl.v) { audio_stop(q.howl.v, .03f); q.howl = Loop{}; } continue; }
        const f32 step = std::min(q.left, 90.f * dt * (S.quiet > .5f ? 1.f : 0.f)); q.at += q.dir * step; q.left -= step; if (S.turn % 3 == 0) q.cover = cover_of(s, q.at); spot(q.howl, s_tank_shell_loop, q.at, S.quiet * 1.2f, dt, .02f, 8, 170, 1, q.cover * .7f, Bus::Weapons, .8f, .9f);
    }
}
// One of its rounds: it cracks past, and where it lands the floor jumps. The roar itself runs on its own, see above.
void heavy_round(const Sim& s, const SimEvent& e) {
    if (length2(e.dir) < .5f) return;
    const vec3 dir = normalize(e.dir), end = e.pos + dir * e.f; near_miss(s, e.pos, dir, e.f, true); const f32 d = dist(end, S.ear); if (d < 70.f && !crowd(s_imp_heavy, 6, .20f)) at(s, s_imp_heavy, end - dir * .1f, {.gain = 1, .near_m = 5, .far_m = 75, .pitch = rnd(.92f, 1.08f), .prio = (u8)(120 + 70 * sat(1.f - d / 16.f))});
}
// The mark of a hit has to be heard over the gun it comes from: after a revolver or a shotgun it is stronger than after a pistol
f32 over_my_gun(const Sim& s) {
    const Player& p = s.players[S.me]; const WeaponSlot& w = p.held(); const WeaponDef& d = wdef(w.id); if (p.act == Act::Melee || (w.attach & ATT_SUPPRESSOR)) return 1;
    return 1.f + .55f * sat((d.damage * (f32)std::max(1, (int)d.pellets) - 30.f) / 70.f);
}
// My sentry gun, robot dog and drone hit in my name, up to ten times a second. The tick of a hit and the bell of a kill belong to my own trigger, like the mark at the crosshair (ui/hud.cpp asks the same). Whom I have hit myself a moment ago is my kill, whoever fired last.
bool by_my_hand(const Sim& s, const SimEvent& e, int me) {
    if (e.type == Ev::Kill) return e.a == me && ((S.my_foe == e.b && S.now - S.my_hit < .4) || !fired_by(e, s, me));
    if (e.c != (u32)me || fired_by(e, s, me)) return false;
    S.my_foe = e.a; S.my_hit = S.now; return true;
}
// Metal that rings, or an engine that takes it badly
void hull_hit(const Sim& s, const SimEvent& e, EnemyType t, bool mine) {
    const bool weak = e.b == HIT_WEAK, tank = t == EnemyType::Tank, post = t == EnemyType::Sentry; const Snd skin = tank ? s_hit_tank : s_hit_hull;                       // a hand's breadth of steel, thin sheet metal over ribs, or a small box on three legs
    if (weak ? !crowd(s_hit_engine, 4, .24f) : !crowd(skin, 5, .20f)) at(s, weak ? s_hit_engine : skin, e.pos, {.gain = clampf(.9f + e.f / 160.f, .9f, 1.5f) * (mine ? 1.2f : 1.f) * (post ? .7f : 1.f), .near_m = post ? 6.f : weak ? 20.f : 15.f, .far_m = post ? 60.f : 170.f, .pitch = post ? 1.5f : 1.f, .prio = (u8)(mine ? 200 : 140)});
    if (mine && !crowd(s_ui_hit, 1, .045f)) panel_sound(s_ui_hit, weak ? 1.1f : tank ? .5f : .7f, 0, weak ? 1.18f : tank ? .70f : .82f);
}

// ---------------------------------------------------------------- rooms, weather, lamps, machines
void rooms(const Sim& s, f32 dt) {
    static const struct { f32 size, wet, damp; } R[4] = {{92, .52f, .60f}, {44, .56f, .36f}, {25, .52f, .30f}, {135, .17f, .88f}};     // hall, dock, workshop, parking lot
    int want = 0; if (s.map) { const Zone z = s.map->zone_at(S.ear); want = S.store ? z == Zone::Outside ? 3 : z == Zone::Dock ? 1 : z == Zone::Auto ? 2 : 0 : std::min<int>(s.map->area(z, S.ear.y).room, 3); }      // RoomSound in the map's card has the same order
    if (want != S.room_next) { S.room_next = want; S.room_t = 0; } S.room_t += dt; if (want != S.room && (S.room < 0 || S.room_t > .30f)) { S.room = want; audio_room(R[want].size, R[want].wet, R[want].damp); }
    S.outside = S.now < .1 ? (want == 3 ? 1.f : 0.f) : damp(S.outside, want == 3 ? 1.f : 0.f, 3.5f, dt);
}
// Up in the air there is no rain, but wind: hardly any in a closed room, more under the open sky, and most of it at an edge, so that one hears where the floor ends before one sees it. Whoever falls hears nothing else.
void high_wind(const Sim& s, f32 dt) {
    const f32 gone = fall_gone(s, S.me), speed = S.me < SIM_PLAYERS && !S.third ? std::max(0.f, -s.players[S.me].body.vel.y) : 0.f; S.rush = damp(S.rush, gone > 0 ? 1.f : sat((speed - 6.f) / 9.f), gone > 0 ? 9.f : 5.f, dt);
    const vec3 feet = S.ear - vec3{0, 1.5f, 0}; const f32 edge = s.nav && !S.menu ? sat(1.f - s.nav->edge(feet) / NavGrid::EDGE_FAR) : 0.f; f32 hole_ = 0; for (const State::Hole& h : S.holes) if (h.glass < 0 || std::find(s.skylights_broken.begin(), s.skylights_broken.end(), (u8)h.glass) != s.skylights_broken.end()) hole_ = std::max(hole_, sat(1.f - (dist_xz(h.pos, S.ear) - std::min(h.hx, h.hz)) / 7.f) * sat(1.4f - std::fabs(h.pos.y - S.ear.y) / 9.f));
    const bool sky = s.map && s.map->under_sky(S.ear); const f32 want = std::max({.05f, 1.3f * S.outside * (sky ? 1.f : .72f), .5f * hole_, .35f * edge}); S.air = damp(S.air, S.menu ? .7f : want, 1.6f, dt);
    const f32 swell = 1.f + .28f * (f32)std::sin(S.now * .37) + .18f * (f32)std::sin(S.now * .83 + 1.7), out = 1.f - S.rush * .6f; const bool own_wind = ids[s_sky_wind_loop] != 0;
    bed(S.wind, own_wind ? s_sky_wind_loop : s_wind_loop, S.air * swell * out * S.quiet, dt, .6f, .55f * (1.f - sat(S.air * 1.7f)));
    bed(S.brink, s_sky_edge_loop, S.menu ? 0.f : edge * edge * (.9f + 1.4f * S.outside) * (.92f + .22f * (f32)std::sin(S.now * .61)) * out * S.quiet, dt, .25f);
    bed(S.drop_wind, own_wind ? s_sky_fall_loop : s_wind_loop, S.rush * 1.25f * S.quiet, dt, gone > 0 ? .10f : .22f, 0, Bus::Sfx, .85f + .30f * S.rush);
    for (Loop* l : {&S.rain_in, &S.rain_lot, &S.rain_hole}) if (l->v) { audio_stop(l->v, .3f); *l = Loop{}; } S.under_hole = 0;
    if ((S.gust -= dt) < 0) { S.gust = rnd(9, 24); if (S.air > .16f && !S.menu) { const f32 a = rnd(0, TAU); at(s, s_sky_gust, S.ear + vec3{std::cos(a) * 14, 2, std::sin(a) * 14}, {.gain = .55f + .7f * S.air, .near_m = 14, .far_m = 90, .pitch = rnd(.86f, 1.1f), .reverb = .3f, .bus = Bus::Ambience, .prio = 90, .cover = .4f * (1.f - S.outside)}); } }
    const bool restful = !S.menu && (s.wave.phase == Phase::Prep || (s.wave.phase == Phase::Fight && S.tension < .25f)); if (restful && (S.creak -= dt) < 0) { S.creak = rnd(11, 30); const f32 a = rnd(0, TAU), d = rnd(14, 34); const bool rope = S.rng.chance(.4f); at(s, rope ? s_sky_cable : s_sky_hull, {S.ear.x + std::cos(a) * d, level_at(s, S.ear.y) - (rope ? 6.f : 1.f), S.ear.z + std::sin(a) * d}, {.gain = 1.2f, .near_m = 11, .far_m = 90, .pitch = rnd(.92f, 1.06f), .bus = Bus::Ambience, .cover = rnd(.1f, .45f)}); }
}
void weather(const Sim& s, f32 dt) {
    if (dry(s)) { high_wind(s, dt); return; }
    const f32 r = sat(s.rain), wet = r > .01f ? .25f + .95f * std::pow(r, .8f) : 0.f; f32 door = 0; for (int i = 0; i < std::min(s.door_count, MAX_DOORS); i++) door = std::max(door, gap(s.doors[i]) * sat(1.f - dist(s.doors[i].pos + vec3{0, 1.2f, 0}, S.ear) / 13.f));
    f32 near_hole = 0; for (vec3 p : S.leaks) near_hole = std::max(near_hole, .45f * sat(1.2f - dist_xz(p, S.ear) / 8.f)); f32 storm = 0;
    // water comes in through the leaks, and in earnest wherever the glass is gone
    size_t n = 0; auto pour = [&](vec3 p, f32 g) { if (n >= S.water.size()) S.water.push_back({}); Place& w = S.water[n]; if (w.key != 1 || dist(w.pos, p) > .1f) { if (w.loop.v) audio_stop(w.loop.v, .3f); w = Place{}; w.pos = p; w.key = 1; } look(s, w, dt, S.turn % 12 == (int)(n % 12)); spot(w.loop, s_leak_loop, p, g * wet * S.quiet, dt, .5f, 2.6f, 30, .92f + .05f * (f32)(n % 4), w.cover); n++; };
    if (r > .01f || !S.water.empty()) { for (vec3 p : S.leaks) pour(p, .8f); for (u8 k : s.skylights_broken) { const vec3 h = hole(s, k); pour(h + vec3{0, .1f, 0}, k == 0 ? 2.1f : 1.6f); const f32 d = dist_xz(h, S.ear), big = k == 0 ? 11.f : 8.f; near_hole = std::max(near_hole, sat(1.3f - d / big)); storm = std::max(storm, sat(1.4f - d / 20.f)); } }
    S.under_hole = damp(S.under_hole, near_hole, 3.f, dt); const f32 in = 1.f - S.outside;
    bed(S.rain_in, s_rain_inside_loop, wet * in * S.quiet, dt, .6f); bed(S.rain_hole, s_rain_loop, wet * std::max(.35f * S.outside, .55f * S.under_hole) * S.quiet, dt, .5f, .3f * in * (1.f - .8f * S.under_hole));
    bed(S.rain_lot, s_rain_asphalt_loop, wet * std::max(S.outside, .34f * door * in) * S.quiet, dt, .5f, .40f * in);
    // rain drums on the nearest cars
    struct Near { f32 d; vec3 p; } car[3] = {{NEVER, {}}, {NEVER, {}}, {NEVER, {}}}; if (S.outside > .05f || door > .2f) for (vec3 p : S.car) { const f32 d = dist(p, S.ear); if (d < 19) for (int k = 0; k < 3; k++) if (d < car[k].d) { for (int j = 2; j > k; j--) car[j] = car[j - 1]; car[k] = {d, p}; break; } }
    keep(S.roof, 5, car, [&](Place& q, bool on) { spot(q.loop, s_rain_car_loop, q.pos, on ? wet * S.quiet : 0.f, dt, .30f, 2.0f, 20, .90f + .05f * (f32)((int)std::fabs(q.pos.x * 3.f + q.pos.z) % 5), .30f * in, Bus::Ambience, .25f); });
    bed(S.wind, s_wind_loop, (.25f + .75f * r) * (S.outside * .9f + in * (.12f + .5f * storm + .25f * door)) * S.quiet, dt, 1.2f, .2f * in);
    if ((S.drip -= dt) < 0) { S.drip = rnd(.5f, 2.8f); if (!S.leaks.empty() && r > .05f) { const vec3 p = S.leaks[S.rng.next() % S.leaks.size()]; at(s, s_drip, p + vec3{rnd(-4, 4), 0, rnd(-3, 3)}, {.near_m = 1.6f, .far_m = 20, .bus = Bus::Ambience, .prio = 30}); } }
    const bool restful = !S.menu && (s.wave.phase == Phase::Prep || (s.wave.phase == Phase::Fight && S.tension < .25f)); if (restful && (S.creak -= dt) < 0) { S.creak = rnd(9, 26); const f32 a = rnd(0, TAU), d = rnd(12, 30); at(s, s_creak, {S.ear.x + std::cos(a) * d, rnd(.5f, 6), S.ear.z + std::sin(a) * d}, {.gain = 1.3f, .near_m = 8, .far_m = 60, .bus = Bus::Ambience, .cover = rnd(0, .4f)}); }
}
void building(const Sim& s, f32 dt) {
    // lamps: the nearest ones hum as bright as they burn, click and sizzle when they flicker, and fall silent in a blackout
    f32 lit = 0; int zones = 0; struct Near { f32 d; vec3 p; } best[4]; for (Near& b : best) b.d = NEVER;
    for (int z = 0; z < (int)Zone::COUNT; z++) {
        const f32 level = sat(s.zones[z].level); if (!S.lamp[z].empty()) { lit += s.zones[z].target > .05f ? 1.f : 0.f; zones++; }
        const bool jump = std::fabs(level - S.zone_was[z]) > .28f; if (jump) S.zone_was[z] = level;
        for (vec3 p : S.lamp[z]) {
            const f32 d = dist(p, S.ear); if (d > 34) continue;
            if (jump && S.buzz <= 0 && d < 26 && S.rng.chance(.5f)) { S.buzz = rnd(.10f, .45f); at(s, s_light_buzz, p, {.gain = 1.1f, .near_m = 4, .far_m = 34, .bus = Bus::Ambience, .cover = 0}); }
            for (int k = 0; k < 4; k++) if (d < best[k].d) { for (int j = 3; j > k; j--) best[j] = best[j - 1]; best[k] = {d, p}; break; }
        }
    }
    S.buzz -= dt; const f32 on = S.menu || !zones ? 0.f : lit / (f32)zones; S.power = on;
    keep(S.hum, 6, best, [&](Place& q, bool on_) { f32 level = 0; if (on_ && s.map) level = sat(s.zones[(int)s.map->zone_at(q.pos)].level); spot(q.loop, s_hum_loop, q.pos, level * (S.store ? 1.f : .4f) * S.quiet, dt, on_ ? .05f : .35f, 5, 36, .988f + .004f * (f32)((int)std::fabs(q.pos.x + q.pos.z) % 6), 0, Bus::Ambience, .3f); });
    bed(S.vent, s_vent_loop, on * (1.f - S.outside) * (S.store ? 1.f : .35f) * S.quiet, dt, on > .02f ? 2.5f : 1.1f);
    // the flames of the bells: they breathe, sink when the gas goes and come back with a blow
    if (!S.bell.empty()) {
        const Theme::Glow& w = theme().glow[1]; const f32 gas = w.circuit < 0 ? 1.f : sat(power_level(s, w.circuit)); Near2 near_[3]; for (Near2& b : near_) b.d = NEVER;
        for (vec3 p : S.bell) { const f32 d = dist(p, S.ear); if (d < 85) for (int k = 0; k < 3; k++) if (d < near_[k].d) { for (int j = 2; j > k; j--) near_[j] = near_[j - 1]; near_[k] = {d, p}; break; } }
        keep(S.burner, 5, near_, [&](Place& q, bool here_) { if (here_) look(s, q, dt, S.turn % 15 == (int)(std::fabs(q.pos.x)) % 15); const f32 own_ = (f32)((int)std::fabs(q.pos.x * 3.f + q.pos.z) % 5); spot(q.loop, s_sky_burner_loop, q.pos, here_ ? (.16f + 1.34f * gas) * S.quiet : 0.f, dt, .45f, 5, 62, (.93f + .03f * own_) * (.84f + .16f * gas), q.cover, Bus::Ambience, .5f); });
        const bool burns = gas > .45f; if (S.burns_known && burns != S.burns) for (int k = 0; k < 2; k++) if (near_[k].d < NEVER) at(s, burns ? s_sky_burner_rise : s_sky_burner_sink, near_[k].p, {.gain = k ? .8f : 1.f, .near_m = 11, .far_m = 150, .delay = k ? .35f : 0.f, .bus = Bus::Ambience, .prio = 190, .cover = .3f});
        S.burns = burns; S.burns_known = true;
    }
    // coolers and vending machines hang on their own line and keep running in the dark
    if (S.cold.size() != S.cooler.size()) { S.cold.assign(S.cooler.size(), {}); for (size_t i = 0; i < S.cooler.size(); i++) S.cold[i].pos = S.cooler[i]; }
    for (size_t i = 0; i < S.cold.size(); i++) { Place& p = S.cold[i]; if (dist(p.pos, S.ear) < 30) look(s, p, dt, S.turn % 16 == (int)(i % 16)); spot(p.loop, s_fridge_loop, p.pos, S.menu ? 0.f : S.quiet, dt, .6f, 2.8f, 28, .96f + .03f * (f32)(i % 3), p.cover); }
    size_t v = 0; for (const Interact& k : s.interacts) if (k.kind == Interact::Vending) { if (v >= S.snack.size()) S.snack.push_back({}); Place& p = S.snack[v]; p.pos = k.pos + vec3{0, 1, 0}; if (dist(p.pos, S.ear) < 15) look(s, p, dt, S.turn % 16 == (int)(8 + v % 8)); spot(p.loop, s_fridge_loop, p.pos, .6f * S.quiet, dt, .6f, 1.4f, 13, 1.22f + .05f * (f32)v, p.cover); v++; }
    // breaker panels: a dead one buzzes and spits sparks, one that is being cut screams
    if (S.panel.size() < (size_t)CIRCUITS) S.panel.resize(CIRCUITS);
    for (int c = 0; c < CIRCUITS; c++) {
        const Circuit& q = s.circuits[c]; Place& p = S.panel[c]; if (q.state == CircuitState::On && q.cut <= 0 && p.loop.g <= 0 && S.saw[c].g <= 0) continue;
        p.pos = panel_of(s, c); look(s, p, dt, S.turn % 10 == c * 2); const bool dead = q.state == CircuitState::Off; spot(p.loop, s_buzz_loop, p.pos, dead ? 1.6f * S.quiet : q.state == CircuitState::Failing ? .8f * S.quiet : 0.f, dt, .15f, 2.4f, 36, 1, p.cover);
        spot(S.saw[c], s_sabotage_loop, p.pos, q.cut > .001f && q.state != CircuitState::Off ? S.quiet : 0.f, dt, .12f, 3.5f, 55, 1, p.cover, Bus::Sfx, 1); if (dead && (S.spark[c] -= dt) < 0) { S.spark[c] = rnd(1.4f, 6.f); at(s, s_spark, p.pos, {.gain = rnd(.5f, 1), .near_m = 2, .far_m = 28, .cover = p.cover}); }
    }
}

// Doors that glide, slam and ring, and cars that howl.
void doors(const Sim& s, f32 dt) {
    for (int i = 0; i < MAX_DOORS; i++) {
        Gate& g = S.gate[i]; const DoorState& d = s.doors[i]; if (S.menu || i >= s.door_count) { if (g.bell.loop.v) audio_stop(g.bell.loop.v, .1f); g = Gate{}; continue; }
        const vec3 mid = d.pos + vec3{0, 1.2f, 0}; if (!g.known) { g.known = true; g.want = d.want_open; g.open = d.open; }
        if (d.kind == 0 && d.want_open != g.want) at(s, s_door_slide, mid, {.gain = d.want_open ? 1.f : .8f, .near_m = 3, .far_m = 30, .pitch = d.want_open ? 1.f : .94f});
        if (d.kind == 1 && g.open > .06f && d.open <= .06f) at(s, s_door_close, mid, {.near_m = 4, .far_m = 60});
        g.want = d.want_open; g.open = d.open; if (d.ring <= 0 && g.bell.loop.g <= 0) continue;
        g.bell.pos = d.pos + vec3{0, d.height + .35f, 0}; look_far(s, g.bell, dt, S.turn % 9 == i % 9); loud(g.bell, s_door_bell_loop, d.ring > 0 ? S.quiet : 0.f, dt, d.ring > 0 ? .01f : .22f, 7, 150, .95f + .02f * (f32)(i % 6), Bus::Sfx);      // the gong rings out for a moment
    }
    for (Alarm& a : S.alarm) {
        if (a.left <= 0 && a.horn.loop.g <= 0) continue;
        if (S.quiet > .5f) a.left -= dt;
        look_far(s, a.horn, dt, S.turn % 11 == 0); loud(a.horn, s_car_alarm_loop, a.left > 0 ? S.quiet : 0.f, dt, .015f, 9, 190, a.tone, Bus::Sfx);
    }
}

// ---------------------------------------------------------------- who and what moves
// Over an edge with nothing under it that would stop him: one long cry that gets smaller. It is the same for enemies and friends, machines race their motors instead.
bool nothing_below(const Sim& s, vec3 p) { const RayHit h = s.world.ray(p + vec3{0, .3f, 0}, {0, -1, 0}, 60.f, COL_BLOCKS_MOVE); return !h.hit || h.pos.y < lost_height(s); }
void goes_over(const Sim& s, EnemyType t, vec3 p, f32 tone) {
    const Snd n = t == EnemyType::RoboDog ? s_fall_robot : t == EnemyType::Dog ? s_fall_dog : s_fall_yell; if (crowd(n, 3, 1.2f)) return;
    at(s, n, p, {.gain = 1.1f, .near_m = 7, .far_m = 95, .pitch = (t == EnemyType::Juggernaut ? .78f : t == EnemyType::Heavy ? .87f : 1.f) * (.96f + .08f * tone), .bus = Bus::Voice, .prio = 185});
}
void foes(const Sim& s, f32 dt) {
    bool jugg = false; f32 worst = 0, press = 0;
    for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& e = s.enemies[i]; Foe& f = S.foe[i];
        if (!e.active() || S.menu) { if (f.id) { if (f.hum.v) audio_stop(f.hum.v, .12f); f = Foe{}; } continue; }
        if (f.id != e.id) { if (f.hum.v) audio_stop(f.hum.v, .12f); f = Foe{}; f.id = e.id; f.last = e.pos; f.tone = .5f + .5f * (f32)((e.id * 2654435761u >> 16) & 255) / 255.f; f.talk = rnd(.5f, 3); f.state = EState::None; }
        const vec3 p = e.pos + vec3{0, e.rope_y + edef(e.type).height * .6f, 0}; const f32 d = dist(p, S.ear); f32 moved = dist_xz(e.pos, f.last); const f32 down = dt > 0 ? (f.last.y - e.pos.y) / dt : 0.f; f.last = e.pos; if (moved > 3.f) moved = 0;
        if (S.deep) { f.sink = damp(f.sink, down > 45.f ? 0.f : down, 16.f, dt); if (f.sink < 1.f) f.cried = false; else if (f.sink > 3.4f && !f.cried && e.alive() && e.rope_y <= 0 && e.state != EState::Rappel && e.type != EnemyType::Drone && !is_vehicle(e.type) && nothing_below(s, e.pos)) { f.cried = true; goes_over(s, e.type, p, f.tone); } }
        if (dt > 0) f.speed = damp(f.speed, moved / dt, 9.f, dt);
        if (d < (e.pos.y > 1.2f ? 80.f : 50.f) && (S.turn + i) % 14 == 0) f.cover_to = cover_of(s, p);
        f.cover = damp(f.cover, f.cover_to, 7.f, dt);
        if (e.hostile()) { const f32 weight = e.type == EnemyType::Juggernaut || is_vehicle(e.type) ? 3.f : e.type == EnemyType::Heavy ? 1.8f : 1.f; press += weight * sat(1.15f - d / 26.f); if (e.type == EnemyType::Juggernaut) { jugg = true; worst = std::max(worst, std::max(sat(1.2f - d / 20.f), sat(1.35f - e.hp / std::max(1.f, e.hp_max) * 1.6f))); } }
        if (e.type == EnemyType::Drone) { const bool ours = e.team == TEAM_PLAYERS; const f32 whine = !dives(e) ? 1.f : e.state == EState::Leap ? 1.85f + .25f * sat(e.state_t) : e.state == EState::Aim ? 1.25f + .60f * sat(e.state_t / LOCK_S) : 1.25f;
            spot(f.hum, s_drone_loop, p, e.alive() ? (ours ? .45f : dives(e) && e.state == EState::Leap ? 1.5f : 1.f) * S.quiet : 0.f, dt, .06f, dives(e) ? 4 : 3, 52, (.92f + .08f * f.tone + .018f * std::min(f.speed, 9.f)) * whine, f.cover, Bus::Sfx, .7f, .8f);
            if (dives(e) && e.alive()) { f32 near = 99; for (const Player& q : s.players) if (q.alive()) near = std::min(near, dist_xz(q.body.pos, e.pos)); const bool now = e.state == EState::Aim || e.state == EState::Leap; f.talk += dt * dive_rate(e.state, near); if (f.talk >= 1.f) { f.talk = std::fmod(f.talk, 1.f); at(s, s_bomb_beep, p, {.gain = now ? .9f : .45f, .near_m = 4, .far_m = now ? 55.f : 30.f, .pitch = now ? 1.45f + .25f * sat(1.f - near / 14.f) : 1.35f, .prio = (u8)(now ? 230 : 120), .cover = f.cover * .6f}); } }      // it beeps faster the closer it comes
        }
        if (e.type == EnemyType::Sentry) {                  // ours, on its three legs: it unfolds, turns its head, says when it has seen somebody, and counts down when it is empty
            const f32 rate = dt > 0 && f.state != EState::None ? std::min(6.f, std::fabs(wrap_pi(e.aim_yaw - f.servo)) / dt) : 0.f; f.servo = e.aim_yaw; f.speed = damp(f.speed, rate, 12.f, dt); const bool lost = e.state == EState::Dying || e.state == EState::Dead;
            spot(f.hum, s_sentry_servo_loop, p, lost || e.state == EState::Booting ? 0.f : S.quiet * .62f * sat(f.speed / .8f), dt, .04f, 2.6f, 30, .80f + .16f * std::min(f.speed, 4.f), f.cover, Bus::Sfx, .7f);
            if (e.state != f.state) {
                const EState was = f.state; f.state = e.state; if (e.state == EState::Booting) at(s, s_sentry_deploy, p, {.gain = .95f, .near_m = 3.6f, .far_m = 46, .prio = 170, .start = std::min(e.state_t, 1.2f), .cover = f.cover});
                if ((e.state == EState::Aim || e.state == EState::Fire) && was != EState::Aim && was != EState::Fire && was != EState::None && e.rounds > 0 && !crowd(s_sentry_lock, 1, 1.1f)) at(s, s_sentry_lock, p, {.gain = 1.2f, .near_m = 3.5f, .far_m = 40, .cover = f.cover});
                if (e.state == EState::Dying && !f.counts) { f.counts = true; at(s, s_sentry_empty, p, {.gain = .95f, .near_m = 6, .far_m = 60, .prio = 228, .start = std::min(e.state_t, 1.3f), .cover = f.cover * .6f}); }
            }
            continue;
        }
        if (rushes(e) && e.alive() && e.state != EState::Rappel) {      // the Maniac: what he carries beeps all the way, faster the nearer he is, and in his hand it is one long tone
            f32 near = 99; for (const Player& q : s.players) if (q.alive()) near = std::min(near, dist(q.body.pos, e.pos)); const bool now = e.state == EState::Throw; f.talk += dt * maniac_rate(e.state, near); if (f.talk >= 1.f) { f.talk = std::fmod(f.talk, 1.f); at(s, s_bomb_beep, p, {.gain = now ? 1.f : .7f, .near_m = 4.5f, .far_m = 52, .pitch = now ? 1.7f : 1.12f + .30f * sat(1.f - near / 16.f), .prio = (u8)(now ? 231 : 200), .cover = f.cover * .5f}); }
        }
        if (wears_bomb(e) && e.state == EState::Dying) {      // what he wore counts down, faster and faster: that has to be heard through a fight
            const f32 t = bomb_age(e); if (const int k = 1 + (int)bomb_beeps(t); k > f.beeps) { f.beeps = k; at(s, s_bomb_beep, e.pos + vec3{0, .35f + e.rope_y, 0}, {.gain = 1.f, .near_m = 5, .far_m = 60, .pitch = 1.f + .22f * t / BOMB_BEEP_S, .prio = 232, .cover = f.cover * .5f}); }
        }
        if (e.state != f.state) {
            const EState was = f.state; f.state = e.state; const SoundId* g = guns[(int)e.gun];
            if (e.state == EState::Reload && g[g_mag_out] && !is_vehicle(e.type)) { at(s, g[g_mag_out], p, {.gain = 1.4f, .near_m = 2.8f, .far_m = 28, .cover = f.cover}); at(s, g[g_mag_in], p, {.gain = 1.4f, .near_m = 2.8f, .far_m = 28, .delay = .95f, .cover = f.cover}); at(s, g[g_bolt], p, {.gain = 1.4f, .near_m = 2.8f, .far_m = 28, .delay = 1.45f, .cover = f.cover}); }
            if (e.state == EState::Rappel) { f.slide = at(s, s_rope_slide, p, {.gain = 1.1f, .near_m = 4, .far_m = 42, .prio = 120}); at(s, s_gear, p, {.gain = 1.2f, .near_m = 3, .far_m = 24}); }
            else if (was == EState::Rappel && e.alive()) { at(s, s_land, e.pos, {.gain = 1.2f, .near_m = 3.5f, .far_m = 38}); at(s, s_gear, p, {.gain = 1.2f, .near_m = 2.5f, .far_m = 24}); }
            if (e.state == EState::Throw) at(s, s_frag_pin, p, {.gain = 1.2f, .near_m = 2, .far_m = 18});
            if (e.state == EState::Aim && e.type == EnemyType::Dog) at(s, s_dog_crouch, p, {.gain = 1.15f, .near_m = 5, .far_m = 45, .bus = Bus::Voice, .prio = 200, .cover = f.cover * .6f});      // only where the theme has a sound for it
            if (e.state == EState::Leap && e.type != EnemyType::Drone) at(s, e.type == EnemyType::RoboDog ? s_robo_servo : s_dog_growl, p, {.near_m = 3, .far_m = 30, .pitch = 1.12f});
        }
        if (f.slide) { if (e.state == EState::Rappel && audio_playing(f.slide)) audio_update(f.slide, p, 1.1f, 1, f.cover); else { audio_stop(f.slide, .1f); f.slide = 0; } }
        if (!e.alive() || e.state == EState::Rappel || e.state == EState::Knocked || e.state == EState::Booting) { f.walked = f.rack = 0; continue; }
        if (f.rack > 0) { if (e.state == EState::Stagger || e.state == EState::Reload) f.rack = 0; else if ((f.rack -= dt) <= 0) at(s, guns[(int)e.gun][g_bolt], p, {.gain = 1.6f, .near_m = 4.2f, .far_m = 34, .prio = 120, .cover = f.cover}); }        // now he cannot shoot: that is worth hearing
        if (e.type != EnemyType::Drone && e.type != EnemyType::Sentry && !is_vehicle(e.type) && e.state != EState::Leap && f.sink < 3.f) {
            const f32 v = f.speed, stride = e.type == EnemyType::Dog ? .40f + .085f * v : e.type == EnemyType::RoboDog ? .34f + .07f * v : e.type == EnemyType::Juggernaut ? .98f : e.type == EnemyType::Heavy ? .84f + .05f * v : .66f + .135f * v;
            f.walked += moved; if (f.walked > stride) { f.walked = v > .35f ? std::fmod(f.walked, stride) : 0.f; if (v > .35f && d < (e.type == EnemyType::Juggernaut ? 85.f : 38.f) * (e.pos.y > 1.2f ? 2.f : 1.f)) enemy_step(s, e, f, d); }
        }
        if (e.team == TEAM_LIQUIDATORS && (f.talk -= dt) < 0) {
            f.talk = 1;
            if (e.type == EnemyType::Dog) { f.talk = rnd(1.8f, 4.5f); if (d < 16) at(s, s_dog_growl, p, {.near_m = 2.6f, .far_m = 26, .pitch = .92f + .16f * f.tone, .bus = Bus::Voice, .cover = f.cover}); }
            else if (e.type == EnemyType::Juggernaut) { f.talk = rnd(2.4f, 3.4f); at(s, s_breath, p, {.gain = 2.4f, .near_m = 4, .far_m = 34, .pitch = .58f, .bus = Bus::Voice, .prio = 150, .cover = f.cover}); }
            else if (e.type == EnemyType::RoboDog) { f.talk = rnd(1.2f, 4.f); at(s, s_robo_servo, p, {.gain = .8f, .near_m = 2.6f, .far_m = 26, .pitch = rnd(.85f, 1.2f), .cover = f.cover}); }
        }
    }
    S.boss = jugg || S.boss_wait > 0; S.rage = damp(S.rage, jugg ? worst : 0.f, .8f, dt);
    // how tense it is: who is close, what has just happened, how badly it goes for me
    const Player& me = s.players[S.me]; const f32 weak = me.alive() ? sat((55.f - me.health) / 55.f) : 0.f; S.heat = std::max(0.f, S.heat * std::exp(-dt / 6.5f)); const f32 want = s.wave.phase == Phase::Fight ? sat(.10f + .46f * sat(S.heat) + .42f * sat(press / 4.2f) + .22f * weak + (s.wave.blackout ? .08f : 0.f)) : 0.f; S.tension += (want - S.tension) * (1.f - std::exp(-dt / (want > S.tension ? 1.3f : 7.f)));
}
void carts(const Sim& s, f32 dt) {
    for (int i = 0; i < MAX_CARTS; i++) {
        const Cart& c = s.carts[i]; Cartful& k = S.cart[i]; if (!c.active || S.menu) { if (k.roll.v) audio_stop(k.roll.v, .1f); k = Cartful{}; continue; }
        const f32 moved = k.known ? dist_xz(c.body.pos, k.last) : 0.f; k.last = c.body.pos; k.known = true; if (dt > 0) k.speed = damp(k.speed, moved > 2.f ? 0.f : moved / dt, 10.f, dt);
        const f32 g = k.speed > .15f ? std::pow(sat(k.speed / 2.4f), .7f) * 1.25f : 0.f; const vec3 p = c.body.pos + vec3{0, .3f, 0}; if (g <= 0 && k.roll.g <= 0) continue;
        spot(k.roll, s_cart_roll_loop, p, g * S.quiet, dt, .05f, 2.2f, 34, clampf(.72f + .15f * k.speed, .7f, 1.6f), 0, Bus::Sfx, .8f); if (g > .3f && (k.squeak -= dt * (.5f + k.speed * .3f)) < 0) { k.squeak = rnd(.6f, 2.4f); at(s, s_cart_squeak, p, {.gain = rnd(.6f, 1), .near_m = 2, .far_m = 24, .pitch = .9f + .1f * (f32)(i % 4), .cover = 0}); }
    }
}
void rail(const Sim& s, bool mine, Snd n, vec3 p, f32 gain, f32 pitch = 1) { if (mine) here(s, n, {.gain = gain, .pitch = pitch, .reverb = .5f}); else at(s, n, p, {.gain = gain * 1.1f, .near_m = 2.6f, .far_m = 38, .pitch = pitch, .prio = 78}); }      // a ladder rings farther than cloth and buckles
// A gun falls out of somebody's hands onto a grating. The rules lay it on the floor at once, the ear waits until it can be there.
void guns_fall(const Sim& s) {
    for (int i = 0; i < MAX_PICKUPS; i++) {
        const Pickup& q = s.pickups[i]; const u16 id = q.kind == PickupKind::Gun ? q.id : (u16)0; const bool fresh = id && id != S.lying[i] && S.lying_known; S.lying[i] = id;
        if (fresh && dist(q.pos, S.ear) < 60.f && deck_at(s, q.pos + vec3{0, .3f, 0}) == d_grate && !crowd(s_gun_grate, 3, .4f)) at(s, s_gun_grate, q.pos, {.near_m = 3.2f, .far_m = 52, .delay = rnd(.36f, .48f), .prio = 70});
    }
    S.lying_known = true;
}
void people(const Sim& s, f32 dt) {
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Player& p = s.players[i]; Guy& g = S.guy[i]; if (!p.active) { quiet_barrels(g.spin, .1f); if (g.rail.v) audio_stop(g.rail.v, .1f); g = Guy{}; continue; }
        const bool mine = own(i); const vec3 chest = p.body.pos + vec3{0, 1.2f, 0}; if (!g.known) { g.known = true; g.y = p.body.pos.y; g.light = p.flashlight; g.stance = p.stance; g.act = p.act; g.shield = shield_up(p); g.worn = p.shield > 0 ? (int)std::lround(100.f * sat(p.shield / SHIELD_HP)) : 100; }
        if (p.act != g.act || p.act_t < g.act_t - .08f) switch (p.act) {
            case Act::Draw: hand(s, mine, s_gun_draw, chest, .95f); break;
            case Act::Throw: case Act::ThrowSmoke: hand(s, mine, s_frag_pin, chest, 1, .08f); break;
            case Act::Melee: hand(s, mine, s_knife_thrust, chest, 1); break;                                // the arm goes out now, the blade arrives at MELEE_HIT with its own event
            case Act::Place: hand(s, mine, s_gear, chest, .8f); hand(s, mine, s_cloth, chest, .8f, .2f); break;
            case Act::PlaceSentry: hand(s, mine, s_gun_draw, chest, 1.65f, 0, .72f); hand(s, mine, s_cloth, chest, 1.6f, .04f, .85f); hand(s, mine, s_gear, chest, 2.f, .16f, .80f); break;      // a heavy thing comes off his back
            case Act::Medkit: hand(s, mine, s_medkit, chest, 1); break;
            case Act::UseCallin: hand(s, mine, s_light_switch, chest, 1.1f, .18f, 1.25f); hand(s, mine, s_cloth, chest, .5f); break;
            case Act::Inspect: hand(s, mine, s_gear, chest, .5f); break;
            default: break;
        }
        reload_cues(s, p, mine, p.act != g.act || p.act_t < g.act_t - .08f ? -1.f : g.act_t, chest); barrels(s, i, dt);
        g.act = p.act; g.act_t = p.act_t;
        const f32 lit = zone_light_level(s, p.body.pos), step = S.still > .05f ? 0.f : dt; g.dark_t = lit < .30f ? g.dark_t + step : 0.f; g.lit_t = lit > .45f ? g.lit_t + step : 0.f;
        if (p.flashlight != g.light) {                      // the key clicks, the automatic (0.4 s after it got dark, 1.5 s after it got light, see controls_auto_light) only softly
            g.light = p.flashlight; const bool alone = p.flashlight ? g.dark_t > .2f && g.dark_t < .8f : g.lit_t > 1.3f && g.lit_t < 2.1f; hand(s, mine, s_light_switch, chest, alone ? .38f : .9f, 0, (p.flashlight ? 1.f : .92f) * (alone ? .85f : 1.f));
        }
        if (g.grounded && !p.body.grounded && p.body.vel.y > 3.f) hand(s, mine, s_jump, chest, .9f);
        g.grounded = p.body.grounded;
        const bool up = shield_up(p); if (up != g.shield && p.shield > 0) hand(s, mine, up ? s_shield_up : s_shield_down, chest, 1); g.shield = up; if (p.shield <= 0) g.worn = 100;
        if (p.stance != g.stance) {
            if ((p.stance == Stance::Crouch) != (g.stance == Stance::Crouch) && p.stance != Stance::Slide) hand(s, mine, s_cloth, chest, .55f);
            if (p.stance == Stance::Mantle && g.stance == Stance::Climb) { rail(s, mine, s_ladder_top, chest, 1); hand(s, mine, s_cloth, chest, .8f, .06f); } else if (p.stance == Stance::Mantle) { hand(s, mine, s_cloth, chest, 1); hand(s, mine, s_gear, chest, .9f, .1f); }
            if (p.stance == Stance::Climb) rail(s, mine, s_ladder_on, chest, 1);
            g.stance = p.stance;
        }
        // Down a ladder with the hands and feet outside of the rungs: the rails hiss, higher the faster he goes
        const bool climbs = p.stance == Stance::Climb; if (dt > 0) g.fall = damp(g.fall, clampf((g.y - p.body.pos.y) / dt, -3.f, 9.f), 20.f, dt); g.y = p.body.pos.y; g.off = climbs ? 0.f : g.off + dt;
        if (S.deep) { if (g.fall < 1.f) g.cried = false; else if (g.fall > 4.2f && !g.cried && !climbs && p.alive() && nothing_below(s, p.body.pos)) { g.cried = true; if (!mine) at(s, s_fall_yell, chest, {.gain = 1.35f, .near_m = 11, .far_m = 160, .pitch = 1.04f + .05f * (f32)i, .bus = Bus::Voice, .prio = 225, .cover = .25f}); } }      // a friend goes over the edge: everybody hears it, wherever he is
        if (climbs || g.rail.v) { PlayParams q; q.spatial = !mine; q.near_m = 2.6f; q.far_m = 40; q.reverb = mine ? .4f : .7f; q.priority = 150; q.fade_in = .03f; run(g.rail, ids[s_ladder_slide_loop], climbs ? S.quiet * S.world * smooth01((g.fall - 3.1f) / 1.8f) : 0.f, dt, climbs ? .03f : .05f, chest, lerpf(.82f, 1.05f, sat((g.fall - 3.f) / 3.8f)), mine ? 0.f : cover_of(s, chest), q); }
        if (p.ads > .08f && g.ads <= .08f) hand(s, mine, s_cloth, chest, .4f, 0, 1.1f);
        g.ads = p.ads;
        const bool help = p.reviving >= 0; if (help && !g.helping) hand(s, mine, s_medkit, chest, .9f, .3f); g.helping = help;
        if (p.use_t > .01f && g.use_t <= .01f && p.use_target >= 0 && p.use_target < (int)s.interacts.size() && s.interacts[p.use_target].kind == Interact::Breaker) { hand(s, mine, s_gear, chest, .8f); at(s, s_spark, s.interacts[p.use_target].pos + vec3{0, 1.4f, 0}, {.gain = .7f, .near_m = 2, .far_m = 25, .delay = .5f}); }
        g.use_t = p.use_t;
    }
    // my own body
    const Player& p = s.players[S.me]; const bool here_i_am = p.active && p.stance != Stance::Dead && !S.third && !S.menu && S.quiet > .9f && s.wave.phase != Phase::Defeat; const bool down = p.stance == Stance::Downed; const f32 weak = here_i_am ? (down ? 1.f : sat((38.f - p.health) / 34.f)) : 0.f;
    S.beat -= dt; if (weak > 0.f && S.beat <= 0) { S.beat = lerpf(1.02f, .60f, weak); panel_sound(s_heartbeat, .35f + .85f * weak); }
    if (S.boom > 0 && (S.boom_t -= dt) <= 0) { audio_duck(S.boom, .5f + 1.3f * S.boom); S.boom = 0; }
    S.dull -= dt; if (S.dull <= 0 && here_i_am && (down || p.health < 26.f)) { S.dull = .25f; audio_duck(down ? .40f : .22f * sat(1.2f - p.health / 26.f), 1.1f); }
    S.puff -= dt; const f32 tired = here_i_am && !down ? sat((.45f - p.stamina) / .4f) : 0.f; if ((tired > .05f || (weak > .3f && !down)) && S.puff <= 0) { S.puff = lerpf(1.7f, 1.15f, tired); here(s, s_breath, {.gain = .35f + .75f * std::max(tired, .4f * weak), .pitch = rnd(.96f, 1.05f), .reverb = .15f}); }
}

// ---------------------------------------------------------------- rockets on their way
void rockets(const Sim& s, f32 dt) {
    for (int i = 0; i < MAX_PROJECTILES; i++) {
        const Projectile& q = s.projectiles[i]; Flight& f = S.flight[i]; const bool fly = !S.menu && (q.kind == ProjKind::Rocket || q.kind == ProjKind::SmallRocket);
        if (f.burn.v && (!fly || q.id != f.id)) { audio_stop(f.burn.v, .035f); f.burn = Loop{}; }                                      // it ends in its blast, and the place in the list may belong to the next one already
        if (!fly) { f.id = 0; continue; }
        if (q.id != f.id) { f = Flight{}; f.id = q.id; f.big = q.kind == ProjKind::Rocket; f.cover = cover_of(s, q.body.pos); f.burn.g = .55f; }
        if ((S.turn + i) % 6 == 0) f.cover = cover_of(s, q.body.pos);
        spot(f.burn, s_rocket_loop, q.body.pos, S.quiet * (f.big ? 1.f : .62f), dt, .05f, f.big ? 6.5f : 4.5f, f.big ? 130.f : 90.f, f.big ? .88f : 1.24f, f.cover, Bus::Weapons, .8f, .85f);
    }
}

// ---------------------------------------------------------------- music
void music(const Sim& s, f32 dt) {
    static const struct { Snd n; f32 up, down; int leader; } T[TUNES] = {{s_music_menu, 2.5f, 1.6f, t_menu}, {s_music_calm, 7.f, 2.2f, t_calm}, {s_music_fight, 1.2f, 3.2f, t_fight}, {s_music_fight_perc, 2.5f, 4.f, t_fight}, {s_music_fight_drive, 1.8f, 4.5f, t_fight}, {s_music_fight_peak, 1.8f, 4.f, t_fight}, {s_music_boss, 1.2f, 4.f, t_boss}, {s_music_boss_peak, 2.f, 4.f, t_boss}};
    for (f32* w : {&S.calm_wait, &S.boss_wait, &S.fight_wait}) *w = std::max(0.f, *w - dt);
    S.dark = std::max(0.f, S.dark - dt); if ((S.hush_hold -= dt) < 0) { S.hush_hold = 0; S.hush = std::max(0.f, S.hush - dt / 2.2f); }
    const Phase ph = s.wave.phase; const bool fight = !S.menu && ph == Phase::Fight && S.fight_wait <= 0, boss = fight && S.boss && S.boss_wait <= 0, calm = !S.menu && (ph == Phase::Prep || ph == Phase::Victory || ph == Phase::Defeat) && S.calm_wait <= 0; const f32 q = S.tension;
    auto want = [&](Tune t, f32 v) { S.tune[t].want = v; }; want(t_menu, S.menu ? 1.f : 0.f); want(t_calm, calm ? 1.f : 0.f); const f32 f = fight && !S.boss ? 1.f : 0.f;
    want(t_fight, f); want(t_perc, f * smooth01((q - .16f) / .16f)); want(t_drive, f * smooth01((q - .36f) / .18f)); want(t_peak, f * smooth01((q - .66f) / .18f)); want(t_boss, boss ? 1.f : 0.f); want(t_rage, boss ? smooth01((S.rage - .25f) / .4f) : 0.f);
    const f32 dip = lerpf(1.f, .22f, S.hush) * (S.dark > 0 ? lerpf(1.f, .06f, sat(S.dark / 5.f)) : 1.f) * lerpf(.45f, 1.f, S.quiet);
    for (int i = 0; i < TUNES; i++) {
        auto& t = S.tune[i]; t.g = approach(t.g, t.want, dt / (t.want > t.g ? T[i].up : T[i].down)); const bool alive = t.v && audio_playing(t.v); if (t.g <= 0) { if (alive) audio_stop(t.v, .1f); t.v = 0; continue; }
        const f32 g = std::sin(t.g * PI * .5f) * dip; if (alive) { audio_update(t.v, {}, g, 1); continue; }
        PlayParams p; p.spatial = false; p.loop = true; p.bus = Bus::Music; p.reverb = 0; p.gain = g; p.fade_in = .05f; for (int j = 0; j < TUNES; j++) if (j != i && T[j].leader == T[i].leader && S.tune[j].v && audio_playing(S.tune[j].v)) p.sync = S.tune[j].v;
        t.v = audio_play(ids[T[i].n], p);
    }
}
// When who comes: the times of the wave table in order (saboteurs are not in it, they enter after 15 s and 50 s), and the moments of `Ev::Heli`: 3.4 s before the table's time, 7 s before the ropes.
// The -1.4: an empty floor brings everybody else 2 s from then, but calls a helicopter at once. Keep in step with fight_tick() and queue_wave() in game/waves.cpp.
void wave_plan(const Sim& s) {
    S.drops.clear(); S.plan.clear(); S.drop = 0; S.ahead = 0; const WaveDef d = wave_def(std::max(1, s.wave.number), std::max(1, player_count(s)));
    for (const WaveSpawn& w : d.spawns) { const bool flies = w.type == EnemyType::Paratrooper; if (flies) S.drops.push_back(w.start_s - 3.4f); for (int i = 0; i < w.count; i++) S.plan.push_back(w.start_s + w.gap_s * (f32)i - (flies ? 1.4f : 0.f)); }
    for (int i = 0; i < d.saboteurs; i++) S.plan.push_back(15.f + 35.f * (f32)i);
    std::sort(S.drops.begin(), S.drops.end()); std::sort(S.plan.begin(), S.plan.end());
}
void phase_changed(const Sim& s, Phase from, Phase to) {
    if (to == Phase::Fight) { S.fight_wait = .40f; S.heat = .3f; S.tension = .2f; S.boss = false; wave_plan(s); if (s.wave.elapsed < 1.f) sting(s, s_wave_start); }
    if (to == Phase::Prep || to == Phase::Victory) { S.calm_wait = from == Phase::Fight ? 4.2f : 1.0f; S.drops.clear(); S.count = 99; S.boss_wait = 0; }
    if (to == Phase::Victory && from == Phase::Fight) { sting(s, s_stinger_victory); S.calm_wait = 8.5f; } else if (to == Phase::Prep && from == Phase::Fight) sting(s, s_wave_clear);
    if (to == Phase::Defeat) { sting(s, s_stinger_defeat); S.calm_wait = 8.5f; }
}
} // namespace

// ---------------------------------------------------------------- called by the program
void sound_reset() {                                        // a new match, or back to the menu
    if (!have_ids || !ids[s_step_concrete] || ids_turn != theme_turn()) find_sounds();
    const bool menu = S.menu; audio_stop_all(.35f); S = State{}; S.menu = menu; if (menu) S.world = MENU_WORLD;
}
void sound_menu(bool on) { S.menu = on; }
void sound_event(const SimEvent& e, const Sim& s, const View& v) {
    if (!have_ids) find_sounds();
    S.me = v.me; S.third = v.third_person; if (!S.ear_known) { S.ear = v.eye; S.rot = v.rot; S.ear_known = true; }
    const bool mine = e.a >= 0 && own(e.a); const Player* p = e.a >= 0 && e.a < SIM_PLAYERS ? &s.players[e.a] : nullptr; const WeaponId gun = e.b > 0 && e.b < (int)WeaponId::COUNT ? (WeaponId)e.b : WeaponId::None;
    auto foe = [&](int id) -> Foe* { for (int i = 0; i < MAX_ENEMIES; i++) if (s.enemies[i].active() && (int)s.enemies[i].id == id) return S.foe[i].id == s.enemies[i].id ? &S.foe[i] : nullptr; return nullptr; };
    switch (e.type) {
    // ---- shooting
    case Ev::PlayerShot:
        if (gun == WeaponId::SpinCycle && e.a >= 0 && e.a < SIM_PLAYERS) {                      // the first one alone, the rest is barrels()
            Barrels& b = S.guy[e.a].spin; if (b.since > .12f) { if (mine) here(s, guns[(int)gun][g_fire], {.reverb = .4f, .bus = Bus::Weapons, .prio = 230}); else at(s, guns[(int)gun][g_fire], e.pos, {.near_m = 11, .far_m = 150, .bus = Bus::Weapons, .prio = 180}); }
            b.since = 0; casing(s, gun, e.pos, e.dir, mine); bar_ping(s, e); if (mine) S.heat += .004f; break;
        }
        gun_shot(s, gun, e.pos, e.dir, e.c & ATT_SUPPRESSOR, mine, e.a, nullptr); bar_ping(s, e); if (mine) S.heat += .02f; break;
    case Ev::EnemyShot: {
        if (e.a < 0) { at(s, s_gunship_fire, e.pos + vec3{0, 5, 0}, {.near_m = 13, .far_m = 170, .bus = Bus::Weapons, .prio = 215}); break; }
        bar_ping(s, e); const Enemy* who = foe_by_id(s, e.a); if (gun == WeaponId::SpinCycle || (who && who->type == EnemyType::AttackHeli)) { heavy_round(s, e); break; }        // the roar of its guns is one sound
        if (who && who->type == EnemyType::Sentry) { far_shot(s, ids[s_sentry_fire], ids[s_sentry_fire_far], e.pos, false, foe(e.a), .85f); if (!crowd(s_case_brass, 5, .5f)) at(s, s_case_brass, who->pos + vec3{rnd(-.7f, .7f), .05f, rnd(-.7f, .7f)}, {.gain = .8f, .near_m = 1.8f, .far_m = 14, .delay = .34f + rnd(0, .12f), .prio = 38, .cover = 0}); break; }
        if (who && who->type == EnemyType::Tank) far_shot(s, guns[(int)gun][g_fire], guns[(int)gun][g_far], e.pos, false, foe(e.a), who->state == EState::Aim ? .40f : indoors(s, S.ear) && !indoors(s, e.pos) ? 1.f : .66f);       // it steps back while the big gun comes round: that is what has to be heard. Inside the store it is the warning that he is there
        else gun_shot(s, gun, e.pos, e.dir, false, false, 0, foe(e.a));
        if (Foe* q = foe(e.a); q && (wdef(gun).mode == FireMode::Pump || wdef(gun).mode == FireMode::Bolt)) q->rack = wdef(gun).mode == FireMode::Bolt ? .32f : .26f;     // the rules only tell of a player's (Ev::Reload, 2). In step with ask_enemy() in characters.cpp: the handle goes up .32 s after the shot, a pump goes back at .16 to .28
        if (!who || who->team != TEAM_PLAYERS) { near_miss(s, e.pos, e.dir, e.f); S.heat += .035f * sat(1.2f - dist(e.pos, S.ear) / 40.f); }
        break; }
    case Ev::DryFire: hand(s, mine, guns[(int)gun][g_dry], e.pos, 1); break;
    case Ev::Reload: {
        const SoundId* g = guns[std::min<u32>(e.c, (u32)WeaponId::COUNT - 1)]; const WeaponId w = (WeaponId)std::min<u32>(e.c, (u32)WeaponId::COUNT - 1);
        if (cued(w, e.b)) break;                            // heard already, or still to come: reload_cues()
        if (e.b == 0) { hand(s, mine, g[g_mag_out], e.pos, 1); if (w == WeaponId::PriceCheck) for (int i = 0; i < 5; i++) at(s, s_case_brass, e.pos + vec3{rnd(-.4f, .4f), -1.5f, rnd(-.4f, .4f)}, {.near_m = 1.8f, .far_m = 14, .delay = .30f + .05f * i + rnd(0, .06f), .cover = 0}); }
        else if (e.b == 1 || e.b == 3) hand(s, mine, g[g_mag_in], e.pos, 1); else if (e.b == 2) hand(s, mine, g[g_bolt], e.pos, 1);
        break; }
    case Ev::Impact: {
        const Surface k = (Surface)std::min<u32>(e.c, (u32)Surface::COUNT - 1); const Snd n = bullet_mark(k); if (crowd(n, 5, .10f)) break; const f32 d = dist(e.pos, S.ear); at(s, n, e.pos + e.dir * .06f, {.gain = 1, .near_m = 2.6f, .far_m = 48, .delay = d > 14 ? d / SPEED : 0.f, .prio = (u8)(70 + 60 * sat(1.f - d / 9.f)), .cover = d < 30 ? -1.f : .3f});
        if ((k == Surface::Metal || k == Surface::Concrete) && d < 32 && S.rng.chance(.07f) && !crowd(s_ricochet, 1, .5f)) at(s, s_ricochet, e.pos + e.dir * .8f, {.near_m = 3, .far_m = 45, .prio = 90});
        if (k == Surface::Water) at(s, s_step_wet, e.pos, {.gain = 1.2f, .near_m = 2.6f, .far_m = 30});
        break; }
    case Ev::BloodHit: case Ev::ArmorHit: case Ev::ShieldHit: {
        S.met.add(s, e, S.now); if (const Enemy* q = foe_by_id(s, e.a); q && (is_vehicle(q->type) || q->type == EnemyType::Sentry)) { hull_hit(s, e, q->type, by_my_hand(s, e, v.me)); break; }
        // the place decides what it sounds like, the damage how heavy: a pistol pats him, a revolver punches, a shotgun up close is a door that falls on him
        const bool stopped = e.type == Ev::ShieldHit, head = !stopped && e.b == HIT_HEAD, leg = e.type == Ev::BloodHit && e.b == HIT_LEG; const f32 blow = stopped ? 0.f : S.blows.add(s, e, S.now), force = sat((std::max(e.f, blow) - 14.f) / 130.f), late = std::min(.14f, .010f + dist(e.pos, S.ear) / SPEED);
        const Snd n = stopped ? s_imp_shield : head ? s_imp_head : leg ? s_imp_leg : e.type == Ev::ArmorHit ? s_imp_armor : s_imp_flesh; const Enemy* who_ = foe_by_id(s, e.a); const bool parcel = who_ && machine_here(who_->type) && !is_machine(who_->type);      // an animal that is a box with motors on this map
        if (parcel) { if (!crowd(s_imp_cardboard, 5, .10f)) at(s, s_imp_cardboard, e.pos, {.gain = lerpf(1.2f, 1.7f, force), .near_m = 3.5f, .far_m = 48, .pitch = lerpf(1.05f, .85f, force), .delay = late, .prio = 105}); if (!crowd(s_imp_plastic, 3, .10f)) at(s, s_imp_plastic, e.pos, {.gain = .9f, .near_m = 3, .far_m = 42, .delay = late}); }
        else if (!crowd(n, head ? 3 : 5, .10f)) at(s, n, e.pos, {.gain = lerpf(.85f, 1.3f, force), .near_m = head ? 5.f : 3.f, .far_m = head ? 70.f : 42.f, .pitch = head ? (e.type == Ev::ArmorHit ? 1.12f : 1.f) : lerpf(1.08f, .86f, force), .delay = late, .prio = (u8)(head ? 135 : 100)});
        if (blow >= 95.f && !parcel && !crowd(s_imp_slam, 2, .15f)) at(s, s_imp_slam, e.pos, {.gain = lerpf(.8f, 1.2f, sat((blow - 95.f) / 200.f)), .near_m = 7, .far_m = 60, .pitch = leg ? 1.12f : 1.f, .delay = late, .prio = 165});
        if (by_my_hand(s, e, v.me)) {                                                       // a moment after the shot: under its own edge nobody would hear them (`test_client_audio hits` and docs/ASSETS.md)
            const f32 over = over_my_gun(s); if (head) { if (!crowd(s_ui_head, 1, .05f)) panel_sound(s_ui_head, over, .016f); }
            else if (const Snd u = leg ? s_ui_leg : s_ui_hit; !crowd(u, 1, .045f)) panel_sound(u, (e.type == Ev::BloodHit ? 1.f : .7f) * over, .045f, stopped ? .7f : 1.f);
        }
        break; }
    case Ev::GlassBreak:
        S.open_panes.push_back((i32)e.c); at(s, s_glass_break, e.pos, {.near_m = 5, .far_m = 90, .prio = 150}); glass_floor({e.pos.x, 0, e.pos.z}, 1.5f);
        for (const vec3 q : {vec3{.6f, 0, 0}, vec3{-.6f, 0, 0}, vec3{0, 0, .6f}, vec3{0, 0, -.6f}}) if (e.pos.y > 2.6f) if (const RayHit h = s.world.ray(e.pos + q, {0, -1, 0}, 2.2f, COL_BLOCKS_MOVE); h.hit && h.pos.y > 2.4f && !open_floor(h)) { glass_floor({e.pos.x, h.pos.y, e.pos.z}, 1.5f); break; }      // and on the floor of the office
        break;
    case Ev::Explosion:
        if (e.c == (u32)Boom::TankShell) for (Shot& q : S.shell) if (q.left > 0 && dist(q.at + q.dir * q.left, e.pos) < 8.f) q.left = 0;
        blast(s, e); break;
    case Ev::TankShot: tank_shot(s, e); break;
    case Ev::SentryEmpty: at(s, s_sentry_lock, e.pos + vec3{0, .7f, 0}, {.gain = 1.2f, .near_m = 5, .far_m = 50, .pitch = .62f, .prio = 200}); break;      // two tired notes: nothing left to shoot
    case Ev::Kill: {
        if ((WeaponId)std::min<u32>(e.c >> 16 & 0xff, (u32)WeaponId::COUNT - 1) == WeaponId::RayGun) { if (by_my_hand(s, e, v.me)) here(s, s_ray_beep, {.gain = 1.f, .pitch = 1.f + .03f * (f32)(S.beeps++ % 3), .reverb = .15f, .prio = 210}); else at(s, s_ray_beep, e.pos, {.near_m = 6, .far_m = 45}); }      // the sound that every shopper knows: sold
        const EnemyType t = (EnemyType)std::min<u32>(e.c & 0xff, (u32)EnemyType::COUNT - 1); const Enemy* q = foe_by_id(s, e.b); const f32 drop = q ? q->rope_y : 0.f; const bool fell = S.deep && !(e.c >> 16) && e.dir.y < -.9f && nothing_below(s, q ? q->pos : e.pos), robot = t == EnemyType::RoboDog, drone = t == EnemyType::Drone; S.heat += .05f;
        if (by_my_hand(s, e, v.me)) { const bool head = ((e.c >> 8) & 0xff) == HIT_HEAD; if (head) std::erase_if(S.later, [](const auto& q) { return q.id == ids[s_ui_head]; }); panel_sound(head ? s_ui_headkill : s_ui_kill, over_my_gun(s), head ? .016f : .045f); }      // the kill has the bell of the hit in it
        if (is_vehicle(t) || t == EnemyType::Sentry || fell) break;                        // their end is an explosion; who fell out of the map makes no sound any more
        if (robot) at(s, s_robo_down, e.pos, {.near_m = 5, .far_m = 70}); else if (drone) at(s, s_drone_down, e.pos, {.near_m = 5, .far_m = 80, .prio = 140});
        else { const vec3 floor{e.pos.x, e.pos.y - .8f, e.pos.z}; if (t == EnemyType::Dog) at(s, ids[s_dog_end] ? s_dog_end : s_dog_whine, e.pos, {.near_m = 4, .far_m = 45, .bus = Bus::Voice}); const f32 lands = .42f + std::sqrt(std::max(0.f, drop) / 9.f) + rnd(0, .12f); body_falls(s, floor, t == EnemyType::Dog ? .6f : t == EnemyType::Juggernaut ? 2.2f : 1.1f, 3.5f, 45, t == EnemyType::Dog ? 1.25f : t == EnemyType::Juggernaut || t == EnemyType::Heavy ? .75f : 1.f, lands);
            if (drop < .5f && deck_at(s, floor) == d_grate) { const f32 low = under_grate(s, floor + vec3{0, .3f, 0}).floor, fall = std::sqrt(std::max(0.f, floor.y - low) / 4.9f); for (int i = 0; i < 6; i++) if (!crowd(s_blood_drip, 8, 6.f)) at(s, s_blood_drip, {floor.x + rnd(-.3f, .3f), low, floor.z + rnd(-.3f, .3f)}, {.gain = 1.1f - .1f * (f32)i, .near_m = 1.6f, .far_m = 12, .delay = lands + fall + .25f + (f32)i * rnd(.55f, .95f), .prio = 25, .cover = 0}); }      // what drips through is heard below
            // The shot takes his helmet off (characters_hats.cpp): it goes up a little, over his back, and is on the floor behind him after .8 s.
            if (((e.c >> 8) & 0xff) == HIT_HEAD && (t == EnemyType::Assault || t == EnemyType::Paratrooper || t == EnemyType::Riot || t == EnemyType::Heavy || t == EnemyType::Juggernaut)) at(s, s_helmet_fall, floor + normalize(vec3{e.dir.x, 0, e.dir.z} + vec3{0, 0, 1e-4f}) * 1.6f, {.gain = 1.3f, .near_m = 3.5f, .far_m = 36, .pitch = t == EnemyType::Juggernaut || t == EnemyType::Heavy ? .86f : 1.f, .delay = .80f + std::sqrt(std::max(0.f, drop) / 9.f) + rnd(0, .14f)}); }
        break; }
    // ---- blades, grenades, claymores
    case Ev::Melee: if (e.b == 1 && !S.met.skids(e, S.now)) hand(s, mine, s_knife_hit, e.pos, 1); else if (e.b == 1 || e.b == 2) hand(s, mine, s_knife_wall, e.pos, 1); break;       // the thrust itself is heard when the arm starts, see people(); what the wall is made of comes with its own Impact, a shield and a hull with their hit
    case Ev::Throw: if (e.a < 0) at(s, s_frag_pin, e.pos, {.near_m = 2.5f, .far_m = 26}); else hand(s, mine, s_knife_swing, e.pos, .6f, 0, .72f); break;
    case Ev::Bounce: if ((ProjKind)e.b == ProjKind::Frag) {                                 // it sticks: a slap, on something hard with the knock of the case under it
            const bool soft = (Surface)e.c == Surface::Flesh || (Surface)e.c == Surface::Cloth; at(s, s_frag_stick, e.pos, {.gain = 1.f, .near_m = 4, .far_m = 40, .pitch = soft ? .86f : 1.f, .prio = 160}); if (soft) break;
        }
        if (((ProjKind)e.b == ProjKind::Frag || (ProjKind)e.b == ProjKind::SmokeCan) && (Surface)e.c == Surface::Grate) { const f32 k = clampf(e.f / 6.f, .16f, 1.2f); at(s, s_frag_grate, e.pos, {.gain = k, .near_m = 3.6f, .far_m = 52, .pitch = (ProjKind)e.b == ProjKind::SmokeCan ? .84f : 1.f, .prio = 140}); deck_thud(s, d_grate, e.pos, .30f * k, 0, 0); }
        else if ((ProjKind)e.b == ProjKind::Frag || (ProjKind)e.b == ProjKind::SmokeCan) at(s, s_frag_bounce, e.pos, {.gain = (ProjKind)e.b == ProjKind::Frag ? .55f : clampf(e.f / 7.f, .12f, 1.2f), .near_m = 3, .far_m = 34, .pitch = (ProjKind)e.b == ProjKind::SmokeCan ? .82f : 1.f, .prio = 130});
        break;
    case Ev::SmokePop: at(s, s_smoke_hiss, e.pos + vec3{0, .2f, 0}, {.near_m = 3.5f, .far_m = 45}); break;
    case Ev::ClaymoreArm: at(s, s_claymore_arm, e.pos, {.near_m = 1.8f, .far_m = 20}); if (deck_at(s, e.pos + vec3{0, .1f, 0}) == d_grate) at(s, s_claymore_grate, e.pos, {.near_m = 2.2f, .far_m = 34, .prio = 60}); break;
    case Ev::Tracked: {                                     // the scanner of a specialist: somebody knows now where I am. Walls hardly muffle it, and it seems nearer than it is
        if (e.b != v.me) break;                             // nobody else hears it: a ping always means me
        const Enemy* q = foe_by_id(s, e.a); const vec3 from = q ? q->pos + vec3{0, 1.4f, 0} : e.pos; if (crowd(s_scanner_ping, 2, .5f)) break;
        const Heard h = heard(s, from); at(s, s_scanner_ping, h.pos, {.gain = 1.15f, .near_m = 22, .far_m = 110, .reverb = .5f, .prio = 226, .cover = h.cover * .45f}); S.heat += .15f;
        break; }
    // ---- doors and cars
    case Ev::DoorOpen: {
        const DoorState* d = e.a >= 0 && e.a < s.door_count ? &s.doors[e.a] : nullptr; const vec3 q = (d ? d->pos : e.pos) + vec3{0, 1.1f, 0}; const int kind = d ? d->kind : 1;
        if (kind == 2) { if (!crowd(s_bay_rattle, 2, 1.f)) at(s, s_bay_rattle, q, {.near_m = 6, .far_m = 100, .prio = 160}); }
        else if (kind == 1 && e.f > .5f) at(s, s_door_bang, q, {.gain = e.b == 1 ? 1.f : .55f, .near_m = e.b == 1 ? 9.f : 5.f, .far_m = e.b == 1 ? 170.f : 70.f, .pitch = e.b == 1 ? 1.f : 1.05f, .prio = 205});
        break; }
    case Ev::CarAlarm: { Alarm* a = &S.alarm[0]; for (Alarm& q : S.alarm) if (q.left < a->left) a = &q; if (a->horn.loop.v) audio_stop(a->horn.loop.v, .05f); *a = Alarm{}; a->left = 8.f; a->tone = .93f + .15f * std::fabs(std::fmod(e.pos.x * .37f + e.pos.z * .61f, 1.f)); a->horn.pos = e.pos + vec3{0, .8f, 0}; break; }
    // ---- players
    case Ev::Footstep: {
        if (p && p->stance == Stance::Climb) { const bool slides = e.f > .6f; rail(s, mine, s_rung, e.pos + vec3{0, e.b ? .9f : .2f, 0}, slides ? .36f : e.b ? .62f : .95f, (e.b ? 1.05f : .97f) * (slides ? 1.10f : 1.f)); break; }      // one of thirty centimeters each, hands and feet
        if (const Deck on = deck_at(s, e.pos); on != d_none && ground(s, e.pos, Surface::Concrete) != s_step_glass) {
            const f32 k = std::max(.05f, e.f); deck_step(s, on, k > .8f ? f_gear : f_light, e.pos + (p ? vec3{std::cos(p->yaw), 0, -std::sin(p->yaw)} * (e.b ? .22f : -.22f) : vec3{}), (mine ? .95f : 1.05f) * (.32f + .88f * k), .95f + .07f * k, mine ? 0.f : -1.f, mine, (u8)(mine ? 95 : 80)); break;
        }
        const Snd n = ground(s, e.pos, (Surface)std::min<u32>(e.c, (u32)Surface::COUNT - 1)); const f32 loud = std::max(.05f, e.f); const vec3 side = p ? vec3{std::cos(p->yaw), 0, -std::sin(p->yaw)} * (e.b ? .22f : -.22f) : vec3{};
        at(s, n, e.pos + side, {.gain = (mine ? .95f : 1.05f) * (.32f + .88f * loud), .near_m = mine ? 2.4f : 2.8f, .far_m = 32, .pitch = .93f + .09f * loud, .prio = (u8)(mine ? 95 : 80), .cover = mine ? 0.f : -1.f}); if (loud > .8f && S.rng.chance(.55f)) hand(s, mine, s_gear, e.pos + vec3{0, 1, 0}, .42f);
        break; }
    case Ev::Land: {
        const f32 k = sat((e.f - 1.5f) / 7.f); const Deck on = deck_at(s, e.pos);
        if (p && (S.guy[e.a].stance == Stance::Climb || S.guy[e.a].off < .25f)) { rail(s, mine, s_ladder_land, e.pos, .80f + .45f * k); if (on != d_none) deck_thud(s, on, e.pos, .8f, 0, 0); break; }      // down the rails and onto both feet
        if (on != d_none) {
            at(s, s_land, e.pos, {.gain = (.30f + .75f * k) * (on == d_grate ? .8f : 1.f), .near_m = 2.4f, .far_m = 34, .cover = mine ? 0.f : -1.f}); if (on == d_grate) at(s, s_land_grate, e.pos, {.gain = .55f + .6f * k, .near_m = 3.4f, .far_m = 62, .cover = mine ? 0.f : -1.f}); else deck_step(s, on, f_gear, e.pos, .9f + .5f * k, .90f, mine ? 0.f : -1.f, mine, 85);
            if (!mine) deck_thud(s, on, e.pos, .55f + .55f * k, 0, -1);
            break;
        }
        at(s, s_land, e.pos, {.gain = .35f + .95f * k, .near_m = 2.4f, .far_m = 34, .cover = mine ? 0.f : -1.f}); at(s, ground(s, e.pos, (Surface)std::min<u32>(e.c, (u32)Surface::COUNT - 1)), e.pos, {.gain = .6f + .5f * k, .near_m = 2.4f, .far_m = 26, .pitch = .9f, .cover = mine ? 0.f : -1.f}); break; }
    case Ev::Slide: hand(s, mine, s_slide, e.pos, 1); break;
    case Ev::PlayerHurt:
        S.heat += .16f; if (!mine) { if (p && !crowd(s_hurt, 2, .8f)) at(s, s_hurt, p->body.pos + vec3{0, 1.6f, 0}, {.near_m = 3, .far_m = 40, .pitch = .9f + .07f * (f32)e.a, .bus = Bus::Voice}); break; }
        here(s, p && p->plate_hp > 0 ? s_imp_armor : s_imp_flesh, {.gain = .6f + .5f * sat(e.f / 30.f), .reverb = .1f, .prio = 215}); if (S.now - S.ow > .45 && e.f > 2) { S.ow = S.now; here(s, s_hurt, {.gain = .55f + .5f * sat(e.f / 35.f), .reverb = .2f, .bus = Bus::Voice, .prio = 215}); }
        if (e.f > 30) audio_duck(std::min(.5f, e.f / 110.f), .7f);
        break;
    case Ev::ShieldBlock: if (p) shield_block(s, e, *p, mine); break;
    case Ev::ShieldBreak: if (p) { S.guy[e.a].worn = 100; if (mine) { here(s, s_shield_break, {.reverb = .5f, .prio = 235}); audio_duck(.30f, .8f); S.heat += .12f; } else at(s, s_shield_break, e.pos, {.near_m = 5, .far_m = 80, .prio = 200}); } break;
    case Ev::PlateBreak: hand(s, mine, s_plate_break, p ? p->body.pos + vec3{0, 1.2f, 0} : e.pos, 1); break;
    case Ev::PlayerDown: if (mine) { sting(s, s_stinger_down); here(s, s_body_fall, {.gain = 1.1f, .reverb = .3f, .prio = 215}); } else if (p) { at(s, s_hurt, p->body.pos + vec3{0, 1, 0}, {.gain = 1.4f, .near_m = 4, .far_m = 55, .pitch = .9f, .bus = Bus::Voice, .prio = 190}); body_falls(s, p->body.pos, 1, 3, 38, 1, .3f); } break;
    case Ev::PlayerRevived: if (mine) sting(s, s_stinger_up); else if (p) at(s, s_gear, p->body.pos + vec3{0, 1, 0}, {.near_m = 2.5f, .far_m = 20}); break;
    case Ev::PlayerDead: if (p) body_falls(s, p->body.pos, 1, 3, 38, 1, 0); break;
    case Ev::Drink: { const vec3 q = p ? p->eye_pos() : e.pos; hand(s, mine, s_drink_open, q, 1); hand(s, mine, s_drink_gulp, q, 1, .70f); break; }
    case Ev::Medkit: if (e.b == 1) hand(s, mine, s_pickup_item, e.pos, 1); break;
    case Ev::Ping: panel_sound(s_ui_ping, e.a == v.me ? .8f : 1.f); break;
    // ---- money and shops
    case Ev::Money: if (e.a == v.me && (i32)e.c > 0) { const Pay k = (Pay)std::max<int>(0, e.b); if (k == Pay::WaveBonus || k == Pay::ShiftBonus || k == Pay::Sale || k == Pay::Gift) panel_sound(s_ui_buy, .8f, k == Pay::WaveBonus ? 1.6f : 0.f); else if (k != Pay::Spent && !crowd(s_ui_cash, 2, .2f)) panel_sound(s_ui_cash, k == Pay::Headshot || k == Pay::Breaker ? 1.3f : .9f, .09f); } break;
    case Ev::PickupTaken: { const vec3 q = e.pos; switch ((PickupKind)e.b) { case PickupKind::Cash: hand(s, mine, s_ui_cash, q, 1.3f); break; case PickupKind::Ammo: hand(s, mine, s_pickup_ammo, q, 1); break; case PickupKind::Bolt: hand(s, mine, s_pickup_ammo, q, .6f, 0, 1.2f); break; case PickupKind::Plate: hand(s, mine, s_plate_on, q, 1); break; case PickupKind::Shield: hand(s, mine, s_shield_take, q, 1); if (p) S.guy[e.a].worn = 100; break; default: hand(s, mine, s_pickup_item, q, 1); } break; }
    case Ev::Purchase: {
        if (e.a != v.me) break;
        panel_sound(s_ui_buy);
        switch ((ItemKind)e.b) { case ItemKind::Weapon: case ItemKind::ClawPull: break; case ItemKind::Ammo: case ItemKind::AmmoAll: here(s, s_pickup_ammo, {.delay = .35f, .reverb = .3f}); break; case ItemKind::Plate: here(s, s_plate_on, {.delay = .35f, .reverb = .3f}); break; case ItemKind::Attachment: here(s, s_gear, {.pitch = 1.2f, .delay = .35f, .reverb = .3f}); here(s, s_light_switch, {.pitch = .8f, .delay = .55f}); break; case ItemKind::TuneUp: break; default: here(s, s_pickup_item, {.delay = .35f, .reverb = .3f}); }
        break; }
    case Ev::Denied: if (e.a == v.me && !crowd(s_ui_denied, 1, .25f)) panel_sound(s_ui_denied); break;
    case Ev::Sold: if (e.a == v.me) panel_sound(s_ui_buy); break;
    case Ev::Tuned: if (e.a == v.me) here(s, s_tune, {.delay = .2f, .reverb = .5f}); else at(s, s_tune, e.pos, {.near_m = 2.5f, .far_m = 26}); break;
    case Ev::ClawResult: at(s, s_claw_run, e.pos + vec3{0, 1.2f, 0}, {.near_m = 2.5f, .far_m = 32, .prio = 150}); break;
    case Ev::VendorUse: if (e.b >= 0 && e.b < (int)s.interacts.size() && s.interacts[e.b].kind == Interact::Vending) at(s, s_vending, e.pos + vec3{0, .7f, 0}, {.near_m = 2, .far_m = 28}); break;
    case Ev::Vote: panel_sound(s_ui_ok, .8f); break;
    // ---- waves
    case Ev::Announce: line(s, (Line)std::min<u32>(e.c, (u32)Line::COUNT - 1)); break;
    case Ev::Blackout: sting(s, s_stinger_blackout, 1, .25f); here(s, s_power_down, {.reverb = .3f, .prio = 235}); here(s, s_breaker_clunk, {.gain = 1.2f, .reverb = .8f, .prio = 235}); S.dark = 9; S.pa_free = S.now + 3; break;
    case Ev::PowerReady: for (int c = 0; c < CIRCUITS; c++) if (s.circuits[c].state != CircuitState::On) at(s, s_breaker_clunk, panel_of(s, c), {.gain = 1.3f, .near_m = 9, .far_m = 120, .prio = 210}); break;      // the panels hum back to life, one clunk from each corner of the store
    case Ev::EnemyVoice: {
        static const Snd V[5] = {s_voice_alert, s_voice_attack, s_voice_reload, s_voice_pain, s_voice_death}; const Enemy* q = foe_by_id(s, e.a); const EnemyType t = q ? q->type : EnemyType::Assault; if (t == EnemyType::Dog) { if (e.b < 4 || !ids[s_dog_end]) at(s, e.b >= 3 ? s_dog_whine : s_dog_bark, e.pos, {.near_m = 4, .far_m = 50, .bus = Bus::Voice}); break; } if (is_machine(t)) break;
        if (q && rushes(*q) && e.b == (int)Voice::Attack) { if (!crowd(s_voice_maniac, 2, .3f)) at(s, s_voice_maniac, e.pos, {.gain = 1.15f, .near_m = 9.5f, .far_m = 90, .pitch = .93f + .14f * (f32)((u32)e.a * 2654435761u >> 24) / 255.f, .bus = Bus::Voice, .prio = 225}); break; }      // he screams all the way
        const u32 h = (u32)e.a * 2654435761u >> 24; const bool large = t == EnemyType::Heavy || t == EnemyType::Juggernaut; const Snd n = V[std::clamp<int>(e.b, 0, 4)]; if (crowd(n, 3, .6f)) break; at(s, n, e.pos, {.gain = large ? 1.3f : 1.f, .near_m = large ? 6.f : 4.f, .far_m = large ? 75.f : 55.f, .pitch = (large ? .74f : .90f) + .18f * (f32)h / 255.f, .bus = Bus::Voice, .prio = (u8)(e.b == 4 ? 120 : 140)});
        break; }
    case Ev::DogBark: { const Enemy* q = foe_by_id(s, e.a); const bool robo = q && q->type == EnemyType::RoboDog; at(s, robo ? s_robo_bark : s_dog_bark, e.pos, {.gain = 1.15f, .near_m = 6, .far_m = 95, .bus = Bus::Voice, .prio = 170}); if (!robo) at(s, s_dog_bark, e.pos, {.near_m = 6, .far_m = 95, .delay = rnd(.32f, .6f), .bus = Bus::Voice, .prio = 160}); break; }
    case Ev::DogBite: at(s, s_dog_bite, e.pos, {.gain = e.b == v.me ? 1.2f : 1.f, .near_m = 3, .far_m = 40, .bus = Bus::Voice, .prio = 205}); break;
    case Ev::RoboKnocked: at(s, s_robo_down, e.pos, {.near_m = 5, .far_m = 70, .prio = 150}); break;
    case Ev::RoboBoot: if (e.c == 0) at(s, s_robo_boot, e.pos, {.near_m = 3.5f, .far_m = 45, .prio = 150}); else { at(s, s_robo_servo, e.pos, {.near_m = 3, .far_m = 30}); hand(s, mine, s_gun_draw, e.pos, 1); } break;
    case Ev::DroneDown: at(s, s_drone_down, e.pos, {.near_m = 5, .far_m = 80, .prio = 140}); break;
    // ---- power and weather
    case Ev::CircuitFailing: { at(s, s_spark, e.pos + vec3{0, 1.4f, 0}, {.gain = 1.2f, .near_m = 3, .far_m = 45}); at(s, s_breaker_clunk, e.pos + vec3{0, 1.4f, 0}, {.gain = .6f, .near_m = 6, .far_m = 80}); break; }
    case Ev::CircuitOff: if (!crowd(s_power_down, 1, 1.5f)) { const bool in = in_circuit(s, e.a); at(s, s_breaker_clunk, e.pos + vec3{0, 1.4f, 0}, {.gain = 1.1f, .near_m = 9, .far_m = 120, .prio = 200}); if (S.dark <= 0) here(s, s_power_down, {.gain = in ? .85f : .32f, .reverb = .4f, .prio = 215, .cover = in ? 0.f : .55f}); } break;
    case Ev::CircuitOn: { const bool in = in_circuit(s, e.a); at(s, s_breaker_clunk, e.pos + vec3{0, 1.4f, 0}, {.gain = 1.2f, .near_m = 8, .far_m = 120, .prio = 210}); here(s, s_power_up, {.gain = in ? 1.f : .4f, .delay = .30f, .reverb = .4f, .prio = 215, .cover = in ? 0.f : .5f}); S.dark = std::min(S.dark, 1.f); break; }
    case Ev::LightPop: if (e.a >= 0 && e.a < (int)Zone::COUNT) { const auto& l = S.lamp[e.a]; vec3 q = e.pos; f32 b = NEVER; for (vec3 w : l) if (const f32 d = dist(w, S.ear) + rnd(0, 9); d < b) { b = d; q = w; } if (!crowd(s_light_pop, 4, .9f)) { const f32 wait = rnd(0, .7f); at(s, s_light_pop, q, {.near_m = 7, .far_m = 70, .delay = wait, .prio = 170, .cover = .15f}); glass_floor({q.x, level_at(s, q.y), q.z}, 1.1f); } } break;
    case Ev::Lightning: {
        const f32 k = sat(e.f), d = std::max(0.f, dist_xz(e.pos, S.ear)); const bool close = k > .74f; const f32 wait = close ? .35f + .006f * d : 1.4f + 3.8f * (1.f - k) + rnd(0, .8f); const f32 roof = lerpf(.42f, 0.f, std::max(S.outside, .8f * S.under_hole)); if (crowd(close ? s_thunder : s_thunder_far, 1, 4)) break;
        here(s, close ? s_thunder : s_thunder_far, {.gain = close ? .55f + .5f * k : .7f + .5f * k, .pitch = rnd(.92f, 1.05f), .delay = wait, .reverb = .35f, .bus = Bus::Ambience, .prio = 190, .cover = roof}); break; }
    // ---- through the roof
    case Ev::Heli: {
        Rotor* r = nullptr; if (e.f < 5.f) for (Rotor& q : S.rotor) if (q.on && q.slot < 0 && !q.hangs && q.leave < 0 && (!r || (r->ropes && !q.ropes))) r = &q;       // somebody stood under its ropes: the same machine flies on to the next skylight, best the one without ropes out, like move_on() in world_air.cpp
        const vec3 over{e.pos.x, world_hang_height(s, e.pos), e.pos.z}; if (r) { r->moved = true; r->from = r->pos; r->over = over; r->t = r->idle = 0; r->ropes = false; r->lead = std::max(1.5f, e.f); break; }
        S.murmuring = false; S.drop = std::min(S.drops.size(), S.drop + 1); if (!(r = new_rotor())) break;
        r->over = over; r->lead = std::max(1.5f, e.f); r->blend = S.murmur.g > .05f ? 0.f : 1.f; const vec3 mid = s.map && s.map->bounds.valid() ? s.map->bounds.center() : vec3{}; r->yaw = yaw_from_dir(vec3{mid.x - e.pos.x, 0, mid.z - e.pos.z} + vec3{.3f, 0, -8.f}); break;
    }
    case Ev::SkylightBreak: { const vec3 h = hole(s, e.a); const f32 d = dist(e.pos, S.ear); at(s, s_skylight_break, e.pos + vec3{0, -2.5f, 0}, {.gain = e.a == 0 ? 1.15f : 1.f, .near_m = 11, .far_m = 170, .pitch = e.a == 0 ? .92f : 1.f, .prio = 235}); glass_floor(h, e.a == 0 ? 5.5f : 3.4f); if (d < 14) audio_duck(.25f, .8f); break; }
    case Ev::RopeDrop: for (Rotor& r : S.rotor) if (r.on && r.slot < 0 && r.leave < 0 && dist_xz(r.over, e.pos) < 6.f) r.ropes = true;
        at(s, s_rope_drop, {e.pos.x, S.store ? 1.f : e.pos.y - e.f + 1.f, e.pos.z}, {.near_m = 5, .far_m = 55, .prio = 140}); break;
    // ---- call-ins
    case Ev::CallinStart: {
        const CallinId k = (CallinId)std::clamp<int>(e.b, 0, (int)CallinId::COUNT - 1); if (k == CallinId::Scan) { panel_sound(s_ui_scan, e.a == v.me ? 1.f : .6f, .1f); break; } if (e.a == v.me && k == CallinId::Mortar) here(s, s_radio_ack, {.delay = .25f, .reverb = 0, .bus = Bus::Voice, .prio = 200});
        if (k == CallinId::Airstrike) here(s, s_jet_pass, {.delay = .55f, .reverb = .4f, .bus = Bus::Weapons, .prio = 230, .cover = .30f * (1.f - S.outside)});
        if (k == CallinId::RoboDog) at(s, s_robo_boot, e.pos, {.near_m = 3.5f, .far_m = 40, .prio = 150});
        if (k == CallinId::Drone) at(s, s_robo_servo, e.pos + vec3{0, 1, 0}, {.near_m = 3, .far_m = 30});
        break; }
    case Ev::MortarFall: at(s, s_shell_fall, e.pos + vec3{0, 5, 0}, {.near_m = 12, .far_m = 120, .prio = 220, .start = std::max(0.f, 1.8f - e.f), .cover = .1f}); break;
    // ---- carts
    case Ev::CartGrab: at(s, s_cart_grab, e.pos + vec3{0, .8f, 0}, {.gain = e.c ? 1.4f : 1.f, .near_m = 2.2f, .far_m = 30, .cover = mine ? 0.f : -1.f}); break;
    case Ev::CartHit: if (!crowd(s_cart_crash, 3, .4f)) { at(s, s_cart_crash, e.pos, {.gain = clampf(e.f / 6.f, .15f, 1.2f), .near_m = 5, .far_m = 80, .pitch = lerpf(1.1f, .94f, sat(e.f / 7.f)), .prio = 130}); if (e.c == 1) at(s, s_imp_flesh, e.pos, {.gain = 1.3f, .near_m = 3, .far_m = 34}); } break;
    default: break;
    }
}
void sound_update(const Sim& s, const View& v, f32 dt) {
    if (!have_ids || ids_turn != theme_turn()) find_sounds();
    dt = clampf(dt, 0.f, .1f); S.now += dt; S.turn++; S.me = std::clamp(v.me, 0, SIM_PLAYERS - 1); S.third = v.third_person; if (dt > 0 && S.ear_known) S.ear_vel = lerp(S.ear_vel, (v.eye - S.ear) / dt, .3f); S.ear = v.eye; S.rot = v.rot; S.ear_known = true;
    audio_listener(v.eye, v.rot, S.ear_vel); if (s.map && (S.map != s.map || S.map_hash != s.map->hash)) read_map(s);
    if (S.menu || s.tick != S.tick) S.still = 0; else S.still += dt; S.tick = s.tick; S.quiet = damp(S.quiet, S.still > .25f ? 0.f : 1.f, 5.f, dt); if (S.quiet < .004f) S.quiet = 0;                  // the game is paused: the world holds its breath
    { static HeatSight was; const HeatSight& h = heat_sight(); if (h.started > was.started) panel_sound(s_heat_on); if (h.ended > was.ended) panel_sound(s_heat_empty); if (h.full > was.full) panel_sound(s_heat_ready); was = h; }      // the holographic sight
    S.world = damp(S.world, S.menu ? MENU_WORLD : s.wave.phase == Phase::Defeat ? .22f : 1.f, 1.6f, dt);
    if (S.quiet > .5f) for (size_t i = 0; i < S.later.size();) { Later& l = S.later[i]; if ((l.wait -= dt) > 0) { i++; continue; } const Later go = l; S.later[i] = S.later.back(); S.later.pop_back(); start(s, go.id, go.p, go.cover ? -1.f : go.p.occlusion, 0); }
    const UiEnv& ui = ui_env(); if (S.counters) { if (ui.backs != S.backs) panel_sound(s_ui_back); else if (ui.clicks != S.clicks) panel_sound(s_ui_ok); else if (ui.moves != S.moves && !crowd(s_ui_move, 2, .12f)) panel_sound(s_ui_move); } S.clicks = ui.clicks; S.moves = ui.moves; S.backs = ui.backs; S.counters = true;
    if (!S.menu && s.wave.phase != S.phase) { const Phase was = S.phase; S.phase = s.wave.phase; phase_changed(s, was, S.phase); }
    if (!S.menu && s.wave.phase == Phase::Prep) { const int left = (int)std::ceil(s.wave.timer); if (left != S.count && left <= 5 && left > 0 && S.count != 99) panel_sound(s_ui_tick, left <= 3 ? 1.2f : .8f, 0, left == 1 ? 1.12f : 1.f); S.count = left; }
    if (S.menu && s.map && !S.rotor[0].on) if (Rotor* r = new_rotor()) { r->hangs = true; r->over = r->pos = {26, 27, -8}; for (const Marker& m : s.map->markers) if (m.kind == "fx_spot" && m.name == "title_heli") r->over = r->pos = m.pos; r->lead = 0; r->t = 99; }      // it searches the parking lot behind the menu
    if (S.menu && (S.buzz -= dt) < -14.f) { S.buzz = rnd(0, 12); here(s, s_thunder_far, {.gain = rnd(.5f, 1), .reverb = 0, .bus = Bus::Ambience}); }
    rooms(s, dt); foes(s, dt); weather(s, dt); doors(s, dt); if (!S.menu) { building(s, dt); carts(s, dt); people(s, dt); guns_fall(s); rockets(s, dt); for (const Projectile& q : s.projectiles) if (q.kind == ProjKind::Dart && q.stuck && q.fuse > .8f && !crowd(s_dart_fuse, 3, .25f)) at(s, s_dart_fuse, q.body.pos, {.near_m = 3, .far_m = 40, .prio = 150}); }
    helicopters(s, dt); gunships(s, dt); tanks(s, dt); barge(s, dt); tank_shells(s, dt); music(s, dt);
}
} // namespace bf
