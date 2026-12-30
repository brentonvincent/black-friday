// Black Friday - what the rule files share with each other (sim, player, weapons, waves, power, shop, objects, callins).
// Other modules use game/sim.h only.
#pragma once
#include "game/sim.h"
namespace bf {

// ---- movement numbers (docs/DESIGN.md, "Player") ----
constexpr f32 SPEED_WALK = 4.2f, SPEED_SPRINT = 6.6f, SPEED_CROUCH = 2.1f, SPEED_ADS = 2.6f, SPEED_CRAWL = .85f, SPEED_SLIDE = 8.4f;
constexpr f32 ACCEL_GROUND = 60.f, DECEL_GROUND = 46.f, ACCEL_AIR = 12.f, GRAVITY = 18.f, JUMP_V = 6.1482f /* apex 1.05 m */, JUMP_V_DRINK = 8.9f /* apex 2.2 m: onto the shelves */, SLIDE_S = .75f, MANTLE_MAX = 1.3f;
constexpr f32 LEAN_HEAD = .17f, BACK_IN_S = 3.f, DOG_HP = 700.f, DOG_ARMOR = 150.f, DOG_HITS = 1.2f /* share of its gun's damage at normal strength */, DRONE_HP = 180.f, DRONE_EYE_M = 30.f, DRONE_HURT = .75f /* share of an enemy's bullet that counts: small, always moving */ /* the ball round his eyes that has to fit beside the wall */, EYE_STAND = 1.66f, EYE_CROUCH = 1.05f, EYE_SLIDE = .82f, EYE_DOWNED = .55f, H_STAND = 1.8f, H_CROUCH = 1.15f, H_SLIDE = 1.0f, H_DOWNED = .8f;   // crouched fits where find_mantle() says there is room; in front of something lower he ducks to H_SLIDE
constexpr f32 REGEN_WAIT_S = 5.f, REGEN_PER_S = 14.f, SELF_UP_S = 5.f, ALONE_UP_S = 8.f, LAST_BREATH_S = .25f, LAST_BREATH_FAR_S = .6f, DRINK_SPEED = 1.25f, DRINK_HANDS = 1.3f;
// Reaches. The host allows a little more than the player's own machine asks for, because a client's position arrives late.
constexpr f32 TAKE_GUN_S = .4f;                              // F is held this long to pick up a gun, so that nobody swaps his by accident
constexpr f32 REACH_USE = 2.3f, REACH_CART = 1.9f, REACH_REVIVE = 2.1f, REACH_ITEM = 2.2f, REACH_SLACK = 1.2f, MELEE_REACH = 2.5f;
// The throw: pin and wind-up (held here while cooking), then the arm swings and the frag leaves the hand.
constexpr f32 THROW_READY = .30f, THROW_LEAVE = .42f, THROW_LEN = .80f, MELEE_HIT = .13f, MELEE_LEN = .52f, PLACE_READY = PLACE_HOLD_S /* held here while the key is down, and its lines show where it points */, PLACE_HIT = .55f, PLACE_LEN = .90f, CALLIN_HIT = .55f, CALLIN_LEN = .95f;
constexpr f32 MAG_OUT_AT = .22f, MAG_IN_AT = .66f, BOLT_AT = .86f, RELOAD_FREE_AT = .88f, SHELL_IN_AT = .60f;        // fractions of a reload
constexpr f32 BOLT_GRAVITY = 5.f, DART_GRAVITY = 3.f, DART_FUSE_S = .9f, CLAYMORE_ARM_S = 1.2f, CLAW_S = 3.f;
constexpr f32 FRAG_SPEED = 21.f, SHOVE_SPEED = 5.2f, CART_REACH = .98f;                    // CART_REACH: a pushed cart's center rides this far ahead of the player

// The Maniac. MANIAC_RUN is a little less than a player who sprints (6.6): whoever runs away in time gets away. FIRM: how much a hit throws him off balance, 1 = like a looter. CORD: so near he pulls it, so long it takes, and so slow he is meanwhile (whoever steps back at once lives).
// LATE: so long after he was shot his charges go off where he fell. PAY: for a hit in the body and for one in the head
constexpr f32 MANIAC_HP = 190, MANIAC_RUN = 6.1f, MANIAC_FIRM = .35f, CORD_M = 1.9f, CORD_S = .5f, CORD_V = 2.f, MANIAC_LATE_S = 1.1f; constexpr int MANIAC_PAY = 220, MANIAC_PAY_HEAD = 320;

// use codes, see sim_use_target()
constexpr int USE_CART = 1000, USE_PLAYER = 2000, USE_ENEMY = 3000, USE_PICKUP = 4000, USE_DOOR = 5000;

// Things only the owner's machine needs to remember about its player: input buffers, springs, bolts in flight.
struct Flight { bool on = false; vec3 pos, vel; f32 t = 0, dist = 0; WeaponSlot gun; };
struct PlayerLocal {
    bool fresh = true; f32 cmd_yaw = 0, cmd_pitch = 0;                                      // last tick's mouse angles
    f32 eye = EYE_STAND, jump_buf = 0, coyote = 9, land_slow = 0, air_t = 0; bool crouch_want = false, crouch_latch = false, crouch_ignore = false, crouch_level = false, slide_on_landing = false, ducked = false;
    bool sprinting = false; f32 sprint_out = 0;
    f32 slide_t = 0, slide_wait = 0, slide_v = 0; vec3 slide_dir; f32 mantle_t = 0, mantle_len = 1; bool cart_let_go = false; bool wait_lock = false, wait_near = false; u16 use_id = 0;
    f32 fire_buf = 0, melee_buf = 0, reload_buf = 0, since_shot = 9, kick_p = 0, kick_y = 0, rest_p = 0, rest_y = 0; f32 spin = 0; int spray = 0, burst_left = 0;   // kick = where the recoil wants the view, rest = where it settles afterwards
    i8 want_slot = -1; bool slot_chambered[2] = {true, true}; WeaponSlot known[2]; u8 known_spawn = 0; bool was_down = false, was_last = false;
    u8 act_marks = 0;                                                                       // which moments of the current action already happened
    i8 callin_slot = -1; f32 use_send = 0, door_wait = 0, car_wait = 0; bool ready_sent = false;
    Flight bolts[4]; vec3 good_pos; f32 floor_y = 0, lost_t = 0;                             // floor_y: height of the last floor he stood on; lost_t: so long he has been out of the map (falls.h)
    int ladder = -1; f32 ladder_wait = 0, climb_in = 0, climb_len = 1, climb_y = 0, rung = 0; bool climb_turned = false; vec3 climb_from;      // on a ladder: which one, how far he is with getting on, and whether W leads down because he looks down
};
// Things the host remembers about a player.
struct PlayerHost {
    int use_target = -1; u16 use_id = 0; f32 use_t = 0;                                               // the hold action in progress; use_id: which thing lies in that slot
    int revive_by = -1; f32 revive_seen = 9; f32 claw_t = 0; WeaponSlot claw; int claw_slot = -1;      // claw: the prize is on its way down the chute, into that hand
    u16 shots_heard = 0; f32 step_noise = 0, damage_room = 0, last_throw = 9, last_place = 9, last_bolt = 9, dead_t = 0, down_t = 0, alone_t = 0, mend_t = 0, over_t = 0; f64 last_ping = -9;              // alone_t: so long there has been nobody he could shoot (sim_nobody_to_shoot). mend_t: so long he has been using his own medicine without a break. over_t: so long his clock has stood at nothing
};
struct EnemyHost {
    f32 hurt_by[SIM_PLAYERS] = {}; vec3 last_pos; f32 still_t = 0, seen_t = 0, corpse_t = 0, knocked_t = 0; f32 age = 0 /* of a helper: seconds of fighting since it came */; WeaponSlot gun; int spawn = -1; i8 shot_by = -1 /* he wore a bomb: who is paid for what his charge takes along */; f32 fall_v = 0; f64 cart_hit = -9, braced = -9;                   // braced: until then a blow against his shield does not move him
   
};
struct SpawnEntry { f32 t = 0; EnemyType type = EnemyType::Looter; u8 group = 0; f32 hp = 1; bool bomb = false; };
struct TimedEvent { f32 t = 0; bool done = false; };                                        // brownouts and saboteurs: when is fixed per wave, where is random
struct RopeTeam { bool active = false; int left = 0, group = -1; f32 t = 0, lead = 7, gap = 1.f, next = 0; std::vector<int> ropes; size_t turn = 0; bool glass = false, ropes_down = false; int moves = 0, out = 0 /* so many have come down */; };
struct DoorWay { i8 door; f32 dist; };                                                        // a door and how far it is to walk there
struct SpawnPoint { vec3 pos; f32 yaw = 0; int first_wave = 0; u8 kind = 0; f32 used = -99, height = 0; int skylight = -1; u8 side = 0, group = 0, entry = 0; bool big = true, straight = false; std::vector<DoorWay> ways; };   // straight: he comes from behind a door or a corner of the map itself and hunts at once, there is no lot to cross. kind: 0 on foot, 1 dog, 2 drone, 3 rope. side: 0 front, 1 east, 2 back, 3 west. group: spots with the same marker name. entry: the first zone of the store on the way in. big: a Juggernaut can get in from here
struct Opening { vec3 at; f32 hx = 0, hz = 0, yaw = 0; bool glass = false, sky = false; int number = -1; };      // a hole in a roof or in a floor, marker `opening`: its middle, half its width and depth, a pane closes it, nothing but sky over it, the number of the ropes that hang in it (-1: none)
struct Spot { PickupKind kind = PickupKind::None; vec3 pos; f32 t = 0; u16 item = 0; };     // a place where a drink turns up
struct AirSpot { vec3 pos; int skylight = -1; f32 view = 1; bool men = true, marked = false; };                                             // where a helicopter can hang in the air. skylight: over which one, -1 = over the ground outside. view: how much of the store one sees from there, 1 = the best place. men: there is a floor under its ropes
struct MachineHost {                                                                        // what an attack helicopter has in mind
    int spot = -1, who = -1, shots = 0, men = 0, look = 0, best = -1; f32 spot_t = 0, best_k = 1e9f, blind = 9, rest = 1.f, next = 0, drop_t = 0, see_t = 0, turn = 0, spin = 1; vec3 known, stream, vel, crash; bool sees = false, arrived = false, told = false, old = false; i8 killer = -1; f32 unseen = 0;      // old, unseen: a wreck of an earlier wave, and for how long nobody has looked at it
    // the tank: its way through the lot and how far along it is, the floor it stands on, where the next shell goes, the shell in the air, and the gun on its roof
    std::vector<vec3> way; std::vector<int> floor; int step = 0, shells = 0; f32 speed = 0, face = 0, reload = 0, shell_t = 0, roof_t = 0; vec3 mark, shell_at; bool flying = false; i8 whom = -1; f32 wait = 0; bool aboard = false; std::vector<f64> been;      // wait: how long its own men have been standing in its way. aboard: it still stands in the shut lighter that brings it (map_rules.h)
};
struct AirWay { std::string name; std::vector<vec3> at; };                                 // marker `air_way`: points through the air, in the order in which they are flown
struct TankPost { vec3 pos, look; std::vector<vec3> sees; };                                 // from here it sees into the store: this floor, and its middle
struct TankLot { int w = 0, h = 0; vec3 lo; std::vector<f32> room; std::vector<TankPost> posts; std::vector<vec3> gates; f32 y = 0; bool marked = false; };      // the lot in squares of 1 m: how far away the next obstacle is (0: none of its business). gates: where it comes in. y: height of its floor. marked: the map says where it drives and stops (markers `tank_way`, `tank_stop`)
struct Scar { int cell; u8 cost; };                          // the floor under and beside a wreck, and what it costs on top
struct SimPriv {
    std::vector<OutRequest> outbox; PlayerLocal local[SIM_PLAYERS]; PlayerHost ph[SIM_PLAYERS]; EnemyHost eh[MAX_ENEMIES]; u64 seed = 0;
    // waves
    std::vector<SpawnPoint> spawns; std::vector<Opening> openings; std::vector<SpawnEntry> queue; std::vector<RopeTeam> ropes; std::vector<TimedEvent> brownouts, saboteurs; WaveDef def; size_t next = 0; f32 side_heat[4] = {}; f32 clock = 0, blackout_at = -1, hold_t = 0, clear_t = 0, end_t = 0, spawn_wait = 0, dry = 0, ahead = 0, straggle_t = 0; bool few_told = false; int saboteurs_in = 0; i8 vote[SIM_PLAYERS] = {};
    int came[(int)EnemyType::COUNT] = {};                    // how many of each type have come in this wave, see enemy_gun()
    int spawns_made = 0, rescued = 0; f32 closest_spawn = 1e9f;          // checked by the tests. dry (above): seconds for which no entrance was out of sight and far enough
    // things that go out of the way (game/blocks.h): where their boxes begin in world.statics, and what the world shows of each at the moment
    i32 block_first = -1; std::vector<u8> block_now;
    // doors and cars
    // machines
    std::vector<AirSpot> air; std::vector<AirWay> air_ways; std::vector<f32> air_top; std::vector<vec3> crash; std::vector<Scar> scars; vec3 home; MachineHost mh[MAX_ENEMIES]; TankLot tank; int dropped = 0; bool helper = false;       // helper: this hit comes from a robot dog or a drone of ours. air_top: the highest thing in every square of 2 m. crash: free places in the lot where hardly anybody walks. scars: squares of the floor under a wreck, WRECK_COST dearer to walk over than they were. dropped: how many came down from attack helicopters
    bool door_rung[MAX_DOORS] = {}; int door_first[MAX_DOORS] = {}; NavGrid::Flow door_flow[MAX_DOORS]; std::vector<u8> outside, doorway; std::vector<i32> cars; f32 alarm_t = 0, alarm_wait = 0; vec3 alarm_pos;     // alarm_wait: below 0 = seconds since a player could set off the next car. door_first: the wave from which enemies use this door. outside: nav cells that can be reached from the lot and the yards without going through a door. doorway: number + 1 of the door a nav cell lies in. cars: collision boxes
    // power
    f32 next_lightning = 12, flash = 0; u32 light_seed = 1; f32 power_s[CIRCUITS][2] = {};      // power_s: seconds a circuit's power takes to go and to come back
    // objects
    std::vector<Spot> spots; struct CartHost { vec3 home; f32 home_yaw = 0, squeak = 0, gone_t = 0, hit_t = 0, apart = 0; i16 by = -1; } ch[MAX_CARTS]; vec3 stuck_off[MAX_PROJECTILES]; std::vector<i32> glass_shot;     // glass_shot: panes (collision boxes) that already burst on this machine
    std::shared_ptr<struct FallHost> falls;                  // falls.cpp, only on maps one can fall out of
    // call-ins
    struct CallinHost { f32 next = 0; int enemy = -1; } cih[4];                              // enemy: whom the gunship is firing at, or the id of the drone
};
inline SimPriv& pv(Sim& s) { return *s.priv; } inline const SimPriv& pv(const Sim& s) { return *s.priv; }
inline void ask(Sim& s, int pid, const Request& r) { pv(s).outbox.push_back({(u8)pid, r}); }

inline vec3 flat(vec3 v) { return {v.x, 0, v.z}; }
inline vec3 forward_of(f32 yaw) { return {-std::sin(yaw), 0, -std::cos(yaw)}; } inline vec3 right_of(f32 yaw) { return {std::cos(yaw), 0, -std::sin(yaw)}; }
inline vec3 approach(vec3 a, vec3 b, f32 step) { vec3 d = b - a; f32 l = length(d); return l <= step || l < 1e-6f ? b : a + d * (step / l); }
inline bool finite(vec3 v) { return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z); }
inline u32 mix_hash(u32 a, u32 b) { u32 h = a * 0x9E3779B1u ^ (b + 0x7F4A7C15u) * 0x85EBCA6Bu; h ^= h >> 15; h *= 0xC2B2AE35u; return h ^ (h >> 13); }
inline f32 hash01(u32 h) { h ^= h >> 16; h *= 0x7feb352du; h ^= h >> 15; h *= 0x846ca68bu; h ^= h >> 16; return (h >> 8) * (1.f / 16777216.f); }
inline int enemy_index(const Sim& s, const Enemy& e) { return (int)(&e - s.enemies); }
Enemy* enemy_by_id(Sim& s, u16 id); const Enemy* enemy_by_id(const Sim& s, u16 id);
inline bool lame(const Enemy& e) { return (e.flags & EF_LAME) && !is_machine(e.type); }      // a leg is gone: he lies on the floor for good and shoots from there
inline vec3 enemy_center(const Enemy& e) { return e.pos + vec3{0, e.rope_y + edef(e.type).height * (lame(e) ? .18f : .55f), 0}; }

// player.cpp
void player_sync_life(Player& p);                                                           // stance follows health and bleed, which the host owns
inline int held_cart(const Sim& s, int pid) { return pv(s).local[pid].cart_let_go ? -1 : s.players[pid].cart; }
inline u32 cart_tag(int i) { return 1000u + (u32)i; } inline u32 door_tag(int i) { return 2000u + (u32)i; }     // CollisionWorld user tags
void use_player_tick(Sim& s, int pid, const PlayerCmd& c, f32 dt);
void players_host_tick(Sim& s, f32 dt); void place_player(Sim& s, int pid, vec3 pos, f32 yaw); bool player_spawn_point(const Sim& s, int pid, vec3& pos, f32& yaw);
void player_down(Sim& s, int pid); void player_get_up(Sim& s, int pid, int helper);
// weapons.cpp
void aim_tick(Sim& s, int pid, const PlayerCmd& c, f32 dt); void weapons_tick(Sim& s, int pid, const PlayerCmd& c, f32 dt); void act_start(Player& p, PlayerLocal& l, Act a, f32 len); bool act_can_break(const Player& p, const PlayerLocal& l);
bool frag_step(const Sim& s, Projectile& q, vec3& off, u32& on, f32 dt);                     // one step of our own grenade, on the host and on the screen of whoever threw it. True in the moment in which it sticks. off: where on whom, on: what kind of thing (Surface)
f32 part_factor(HitPart part, const WeaponDef& d); int ray_enemies(const Sim& s, vec3 o, vec3 d, f32 tmax, f32& t, HitPart& part, u64 skip = 0, f32 grow = 0, bool ours = false);   // index of the first hostile hit, -1 none; skip = bit per index; ours: our own robot dogs, too
constexpr f32 HELPER_TOUGH[] = {.5f, 1.f, 2.f, 0.f /* nothing brings it down */}, HELPER_POWER[] = {.5f, 1.f, 1.75f, 3.f};
constexpr f32 HELPER_WIDE[] = {2.2f, 1.f, .45f, 0.f /* every round hits */};      // how wide the rounds of a sentry gun scatter
inline f32 helper_hits(u8 aim, f32 usual) { return aim == 0 ? usual * .5f : aim == 1 ? usual : aim == 2 ? 1.f - (1.f - usual) * .4f : 1.f; }      // how often a drone or a robot dog hits: half as often, as usual, it seldom misses, never
inline const HelperRule& helper_rule(const Sim& s, const Enemy& e) { return s.helper[e.type == EnemyType::RoboDog ? 1 : e.type == EnemyType::Sentry ? 2 : 0]; }
void helper_spent(Sim& s, Enemy& e);                       // its time is over
inline bool own_dog(const Enemy& e) { return e.alive() && e.team == TEAM_PLAYERS && e.type == EnemyType::RoboDog; }      // the only friends a bullet or a blast of ours can hurt
bool bolt_step(const Sim& s, vec3& pos, vec3& vel, f32 gravity, f32 dt, int& enemy, HitPart& part, RayHit& wall);                                                 // true when it hit something this step
// sim.cpp
void hurt_enemy(Sim& s, Enemy& e, f32 damage, HitPart part, vec3 pos, vec3 dir, int pid, WeaponId weapon, Hurt kind, bool quiet); void deny(Sim& s, int pid, Deny why); void announce(Sim& s, Line l); int team_alive(const Sim& s);
f32 nearest_player(const Sim& s, vec3 p, int* pid = nullptr); void loadout_changed(Player& p);
// use.cpp
bool use_in_reach(const Sim& s, int pid, int target, f32 slack); Deny use_check(const Sim& s, int pid, int target); void use_host_start(Sim& s, int pid, int target); void use_host_tick(Sim& s, int pid, f32 dt);
// waves.cpp
f32 spawn_gap(vec3 a, vec3 b);                              // how far a way in is from somebody: level distance as long as less than 5 m of height lie between them, then the real one and more
f32 from_players(const Sim& s, vec3 p);                     // the same to the nearest player. On a map without whole floors over each other it is nearest_player()
const Opening* opening_near(const Sim& s, vec3 p, f32 reach, bool sky);      // the nearest hole over this place, at most so far aside; sky: only one that the open sky looks into. A map without markers `opening`: nullptr
bool from_above(const Sim& s, vec3 p);                      // can something from the sky come down here: nothing over it, or an opening within 12 m? In the store always, its roof counts as thin
void waves_init(Sim& s); void waves_tick(Sim& s, f32 dt); void waves_begin_prep(Sim& s, int number, f32 seconds); bool waves_vote(Sim& s, int pid, int arg); bool pick_spawn(Sim& s, EnemyType t, vec3& pos, f32& yaw, int* point = nullptr); void break_skylight(Sim& s, int number); int skylight_near(const Sim& s, vec3 p);
// power.cpp
void power_init(Sim& s); void power_tick(Sim& s, f32 dt); void power_fail(Sim& s, int circuit); void power_off(Sim& s, int circuit, bool tell); void power_on(Sim& s, int circuit, int pid); void power_blackout(Sim& s, f32 cut_s = 0); int power_random_live(Sim& s); vec3 panel_pos(const Sim& s, int circuit); void interacts_power(Sim& s); void power_follow(Sim& s, f32 dt);
// shop.cpp
bool shop_buy(Sim& s, int pid, const Request& r); void shop_tick(Sim& s, f32 dt); void give_weapon(Sim& s, int pid, const WeaponSlot& w, int slot = -1); int ammo_deficit(const WeaponSlot& w);
// doors.cpp
void ladders_init(Sim& s); void doors_init(Sim& s); void outside_init(Sim& s); void doors_to_world(Sim& s); void doors_swing(Sim& s, f32 dt); void doors_tick(Sim& s, f32 dt); void doors_wave(Sim& s); bool outdoors(const Sim& s, vec3 p); int choose_door(Sim& s, const SpawnPoint& q, EnemyType t);
bool door_reach(const Sim& s, int pid, int door, f32 slack); bool door_request(Sim& s, int pid, int door); int door_pushed(const Sim& s, const Player& p, vec3 wish, bool cart); bool is_car(const Sim& s, i32 box); bool car_alarm(Sim& s, vec3 at, f32 reach, int pid); void break_pane(Sim& s, int pid, i32 box, vec3 pos, vec3 normal);
// objects.cpp
void objects_init(Sim& s); void objects_prep(Sim& s); void carts_to_world(Sim& s); void objects_tick(Sim& s, f32 dt); void carts_tick(Sim& s, f32 dt); void pickups_tick(Sim& s, f32 dt); void drop_loot(Sim& s, const Enemy& e, int pid); void drop_carried(Sim& s, const Enemy& e); bool take_pickup(Sim& s, int pid, int index, bool by_hand);
f32 blast_damage(const Sim& s, Boom k); bool req_frag(Sim& s, int pid, const Request& r); bool req_smoke(Sim& s, int pid, const Request& r); vec3 smoke_vel(const Player& p, vec3 dir); bool req_claymore(Sim& s, int pid, const Request& r); bool req_bolt(Sim& s, int pid, const Request& r); bool req_cart(Sim& s, int pid, const Request& r); void cart_release(Sim& s, int pid);
void bolt_claimed(Sim& s, int pid, const Enemy& e, vec3 pos);                               // the shooter's machine says its bolt hit this one: make ours stick there
// tank.cpp
void ship_tick(Sim& s); void ship_to_world(Sim& s);         // the lighter that brings it, and its walls
void tank_init(Sim& s); Enemy* tank_enter(Sim& s, f32 share); void tank_tick(Sim& s, Enemy& e, MachineHost& m, f32 dt); void tank_down(Sim& s, Enemy& e, MachineHost& m, int pid); bool tank_burns(Sim& s, Enemy& e, MachineHost& m, f32 dt);
vec3 tank_out(const Enemy& e, vec3 feet, f32 r); vec3 tank_near(const Enemy& e, vec3 p); f32 tank_far(const Enemy& e, vec3 p); f32 tank_takes(WeaponId w, HitPart part, bool blast);
// vehicles.cpp: attack helicopters, and what all vehicles have in common
bool line_meets(vec3 from, vec3 dir, f32 gone, vec3 feet, f32 low, f32 tall, f32 wide);      // does a bullet that flies so far touch somebody who stands there?
void air_start(Sim& s, Enemy& e); bool air_in(Sim& s, Enemy& e, f32 dt);      // a drone on its way in along a marker `air_way`. air_in: true while it is, its own brain rests meanwhile
void vehicles_init(Sim& s); void vehicles_tick(Sim& s, f32 dt); Enemy* vehicle_enter(Sim& s, EnemyType t, f32 share); void vehicle_down(Sim& s, Enemy& e, int pid); void vehicle_hurt(Sim& s, Enemy& e, int pid); bool vehicle_upkeep(Sim& s, Enemy& e, f32 dt); void vehicles_clear(Sim& s); void vehicles_age(Sim& s); void wrecks_to_world(Sim& s); int vehicles_left(const Sim& s);
f32 shape_reach(EnemyType t);                                                                // no part of its body is farther from its middle than this
constexpr int BODY_SHAPES = 20; int enemy_body(const Enemy& e, HitShape (&out)[BODY_SHAPES]);      // where bullets hit him at this moment: up to 20 capsules (ai_shapes.cpp). enemy_hit_shapes() in sim.h: the 8 most important ones
int enemy_body(const Enemy& e, HitShape (&out)[BODY_SHAPES], vec3 o, vec3 d, f32 len, f32 grow);     // the same for one line: none when it passes him by altogether
void enemy_shown(const Enemy& e, std::span<const HitShape> body); void enemies_unshown();     // the picture tells where it has just drawn him. Until the next picture the bullets of this machine meet exactly that body
// sentry.cpp
int helpers_there(const Sim& s); bool sentry_spot(const Sim& s, const Player& p, vec3& pos); bool req_sentry(Sim& s, int pid, const Request& r); void sentry_tick(Sim& s, Enemy& e, f32 dt); Deny sentry_use(const Sim& s, int pid, const Enemy& e); void sentry_used(Sim& s, int pid, Enemy& e); void sentry_ready(Enemy& e); void helpers_mend(Sim& s); void dive_ends(Sim& s, Enemy& e); bool bomber_upkeep(Sim& s, Enemy& e, f32 dt); bool sentry_upkeep(Sim& s, Enemy& e, f32 dt);
// callins.cpp
bool callin_start(Sim& s, int pid, const Request& r); void callins_tick(Sim& s, f32 dt);
} // namespace bf
