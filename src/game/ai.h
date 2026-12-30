// Black Friday - what the files of the enemy AI share. The rest of the game sees game/sim.h only.
//   ai.cpp         birth, the tick, who may shoot when, flow fields
//   ai_sense.cpp   eyes and ears, last known places, what they tell each other, beams of light, rumors
//   ai_move.cpp    feet: walking, ways, making room, getting free again, places to hide
//   ai_guns.cpp    aiming, bursts, hits and misses, reloading
//   ai_lot.cpp     from the vans to a door: car to car, beside a closed door, in one after the other
//   ai_people.cpp  what the types on two legs do with all that
//   ai_beasts.cpp  dogs, robot dogs, drones, and those of them that fight for the players
//   ai_shapes.cpp  where bullets hit
// Host only. All chance comes from Sim::rng, nothing depends on a clock or an address: the same match plays the same way twice.
#pragma once
#include "game/rules.h"
namespace bf {
namespace ai {
using E = EnemyType;

// What somebody is busy with. EState is what everybody sees, the job is why he does it.
enum class Job : u8 {
    Come,       // outside: over the lot to his door
    Stack,      // beside a closed steel door, waits for the others
    Kick,       // opens it
    Hunt,       // goes where he thinks the player is, and looks around there; when he has no idea he searches the store
    Post,       // on the way to a place he can fight from, or fighting there
    Push,       // straight at the player
    Flee,       // away, out of sight, then back,
    Round,                                                  // walks round comrades who stand in his line of fire, to the other side of the player
};
enum class Step : u8 { Run, Hide, Lean };                                                   // at a post: on the way, behind it, leaning out of it

struct Habit {
    f32 near_m, best_m, far_m;                              // steps back when closer than near, likes best, comes closer when farther than far
    f32 aim_m;                                              // his aim is good up to about here
    f32 raise_s, swing;                                     // gun up this long before the first round; how fast it follows, rad/s
    bool cover, radio;                                      // fights from behind things; hears what others see, wherever they are
};
const Habit& habit(const Enemy& e);

struct Spot {                                               // a place to hide behind something
    vec3 pos; f32 yaw = 0;                                  // the wall is toward yaw
    bool low = false, out = false, rim = false;             // low: stand up to shoot over it. out: on the lot or in a yard. rim: nothing to hide behind, but an open edge at his back, on a map with a depth: a bold place
    i8 side = 0;                                            // tall ones: which way to step for a look, -1 left, 1 right
    u16 by = 0; u8 slot = 0;                                // who uses it (id and place in Sim::enemies)
    f64 bad = -1;                                           // nobody could make use of it: not before this time
};

struct Mind {
    u16 id = 0; CharBody body;
    f32 nerve = .5f, side = 1, lane = 0;                    // timid 0 .. bold 1; which way he steps aside; where in an aisle he likes to walk, -1 .. 1
    // eyes and ears
    int who = -1, foe = -1;                                 // the player he is after; a robot dog of theirs that is in the way
    bool sees = false, open = false, alert = false, head = false; f32 think_t = 0, notice = 0, peer_t = 0, see_t = 0, blind_t = 99, tell_t = 0, startle = 0;    // peer_t: for so long he has stood there because of something he could not make out; below 0: he has given that up for so long. startle: he has just seen them for the first time and stands there for so long. open: nothing stands between his gun and that player, seen or not. head: a marksman who sees only the head
    vec3 known; f64 known_at = -99;                         // where he last knew that player to be
    int square = -1; f64 lone = -1; f32 look_t = 0, scan_t = 7;             // searching: the square of the store he is on the way to, see search(); lone: since when he has been looking without a trace; scan_t: a specialist's scanner and a handler's dogs find the players when it runs out
    vec3 odd; f32 odd_t = 0, fooled = 0; bool lure = false;  // something strange over there (a howling car, a sound, a beam): worth a look for so long. lure: it is a car, he goes there. fooled: how long he has stood on the lot staring at one
    f32 hurt_t = 99, hurt_sum = 0; int hurt_by = -1;
    // feet
    std::vector<vec3> path; size_t leg = 0; vec3 goal, dir, mark, long_at, free_dir; f32 path_t = 0, mark_t = 0, long_t = 0, free_t = 0, round_t = 0, hold_t = 0, jam_t = 0, aisle_t = 0, high = 3; int stuck = 0; i8 round = 0; bool walked = false;      // hold_t: one of his own stands in the way, he waits for so long. jam_t: and for so long he looks for ways that do not lead past them. aisle_t: a drone flies round the shelves for so long, although the way over them looks free; high: so high it hovers. walked: his feet have been moved in this tick. mark, long_at: where he was a moment ago, to see whether he gets anywhere. round: on this side he walks round a cart or a comrade (1 right, -1 left)
    // the job
    Job job = Job::Hunt; Step step = Step::Run; f32 job_t = 0, step_t = 0, wait = 0; int spot = -1, turns = 0, stay = 2, salvo = 0, plan = 1;      // turns: how often he has leaned out here, stay: after how many he moves on. plan: bursts per turn, salvo: how many of them are done
    i8 door = -1, place = -1; f32 ring = 99, corner_t = 0, corner = 0; bool was_out = false, careful = false, fled = false, flanks = false, vainly = false;       // ring: the side of the player he comes from. vainly: a marksman whose last place showed him nobody
    vec3 center, look_at; f32 goal_t = 0; int stage = 0;
    // hands
    int mag = 0, burst = 0, bursts = 0, lost = 0; f32 luck = 0, due = 1, vain = 0, stop = 0, raise = 0, rest = .3f, shot_t = 0, slot_t = 0; i8 slot = -1;                          // slot: the player at whom he may shoot right now, see Turn::firing. lost: rounds in a row that something stopped. luck: grows by the chance of every round he fires; when it reaches `due`, one hits. vain: for so long he has seen him and not hit him. stop: how close a push goes
    f32 leg_sum = 0, bleed = 0;                             // what his legs have taken so far; for so long he has been lying there with one that is gone
    f32 voice_t = 0, stagger_t = 0, fall_t = 0, stagger_len = .38f, smoke_t = 4, throw_t = -1, glance = 0, glance_t = 0, glance_to = 0, armor0 = -1, stage_t = 0; int plates = 3;
    vec3 leap; bool bit = false; f32 lost_t = 0, shut_t = 0, press = 0; f64 wait_rush = 0;      /* press: how hard machine gun fire keeps his head down, 0 .. 1.8 */ vec3 entry; f32 entry_t = 0;      /* entry: a drone beside everything flies there, see to_a_floor() */      /* shut_t: for so long one of his own has stood in his line of fire */        // wait_rush: not before this time he thinks again about running at somebody who reloads
};

struct Field { NavGrid::Flow flow; vec3 at; f32 age = 99, used = 99; bool ok = false; };     // the way to a player from everywhere
struct Rumor { vec3 pos; f64 at = -99, seen = -99; };        // where everybody believes a player to be; seen: when one of them really saw him
} // namespace ai

struct AiWorld {
    ai::Mind minds[MAX_ENEMIES]; ai::Field field[SIM_PLAYERS][2]; int turn = 0, making = -1; vec3 making_for; NavGrid::FlowWork work;
    ai::Rumor rumor[SIM_PLAYERS]; vec3 beam[SIM_PLAYERS]; bool beam_on[SIM_PLAYERS] = {};
    bool ready = false; std::vector<ai::Spot> spots; size_t rims = 0; std::vector<int> cell_at, cell_items, lot, nests, posts; int gw = 0, gh = 0; vec3 glo;       // spots sorted into squares of 4 m; lot: those outside; nests: long views; posts: the places the map names for marksmen
    f32 out_side[MAX_DOORS] = {};                           // 1: the door looks out of the store as it should, -1: into it
    std::vector<vec3> stand; std::vector<u8> air; std::vector<f64> looked;      // the same squares for those who search: a place in each where one can stand (y < -50: none), whether it lies outside, and when one of them last looked at it
    struct Heat { int cell; u8 extra; f64 until; }; std::vector<Heat> heat; size_t heat_at = 0;      // cells that somebody walks through now: the next one finds them a little longer and takes another aisle
    f32 hurt[SIM_PLAYERS] = {}, pain[SIM_PLAYERS] = {}; int hurt_wave = 0;      // what the bullets of this wave have cost a player so far, and what those of the last seconds did; see mercy()
    f32 sic_t = 0, few_t = 0; int handlers = 0, first = 0;             // few_t: how long only the last three of a wave are left. sic_t: the handler has just sent the dogs
    u16 dressed[(int)ai::E::COUNT] = {};                    // what the last one of each kind has on (Enemy::look), 0: nobody has come yet
};

// How far away a sound seems: the distance, and a closed floor between the two makes it as quiet as so many meters more (MapCard::hush, 0 in the store). It goes through gratings and through every hole in a floor.
f32 to_hear(const Sim& s, vec3 from, vec3 ear);
namespace ai {
// How far somebody who walks has it from one place on the floor to another: as the crow flies, and a floor between them counts like the stairs it takes. Up to 1.3 m of height (a counter, a jump) is no floor.
inline bool level(vec3 a, vec3 b) { return std::fabs(a.y - b.y) < 1.3f; }
inline vec3 feet(const Enemy& e) { return e.type == EnemyType::Drone ? e.pos - vec3{0, .95f, 0} : e.pos; }      // where to look for the floor he belongs to. A drone hangs over it: what is not clearly below it cannot be that floor
inline f32 stands_on(const Sim& s, const Enemy& e) { return e.type == EnemyType::Drone && s.nav ? s.nav->floor_y(feet(e)) : e.pos.y; }      // and the height of that floor: a drone right below a gallery is as high as those who stand on it, but not with them
inline f32 apart(vec3 a, vec3 b) { return dist_xz(a, b) + (level(a, b) ? 0.f : std::fabs(a.y - b.y) * 3.f); }
struct Turn {                                               // one tick
    Sim& s; AiWorld& w; f32 dt; f64 now; f32 skill; int most;                               // skill: .55 in wave 1, 1 from wave 10 on. most: how many may shoot at one player at once
    int paths = 1;                                          // how many ways may still be worked out in this tick
    int firing[SIM_PLAYERS] = {}, after[SIM_PLAYERS] = {}; f32 seen_from[SIM_PLAYERS] = {}, floor[SIM_PLAYERS] = {}; bool out[SIM_PLAYERS] = {}; int hostile = 0, stay_out = 0; bool dark = false;       // after: how many are after this player. seen_from: sim_exposure. floor: height of the floor he stands on, also when he jumps or stands on a shelf. stay_out: how many fight from the lot
};
enum class Hands : u8 { Low, Up, Burst };                   // gun low, raised, shooting

// ---- small things ----
inline bool human(E t) { return t != E::Dog && !is_machine(t); }
// Somebody whose leg is gone (EF_LAME): so fast he drags himself along, so far he shoots, so hard a round of his pistol hits, and so long until he has bled to death (the last ones of a wave sooner). LAME_SHARE: so much of his health has to hit his legs before one gives way.
constexpr f32 LAME_SPEED = .48f, LAME_SHOOTS_M = 24.f, LAME_BITE = 13.f, LAME_AIM = .40f, LAME_REST_S = 1.1f, LAME_S = 26.f, LAME_SHARE = .20f; constexpr int LAME_BURST = 3;
inline f32 eye_height(const Enemy& e) { const EnemyDef& d = edef(e.type); return e.type == E::Drone ? .1f : lame(e) ? .56f : human(e.type) ? d.height * (e.flags & EF_CROUCH ? .62f : .91f) : d.height * .85f; }
inline bool solid(const Enemy& e) { return e.alive() && e.rope_y < .6f && e.type != E::Drone && e.type != E::AttackHeli && e.state != EState::Knocked; }      // stands in the way of others. Over a robot dog that lies there everybody steps
inline vec3 eye_of(const Enemy& e) { return e.pos + vec3{0, e.rope_y + eye_height(e), 0}; }
// Where his bullets start: at the shoulder, a hand below the eyes. The two with the machine gun carry it at the hip, they have to come round a stack of boxes that they can look over.
inline bool from_hip(E t) { return t == E::Heavy || t == E::Juggernaut; }
inline vec3 gun_of(const Enemy& e) { return e.pos + vec3{0, e.rope_y + (from_hip(e.type) ? edef(e.type).height * .58f : eye_height(e) - (human(e.type) ? .12f : 0.f)), 0}; }
inline vec3 chest_of(const Player& p) { return p.body.pos + vec3{0, p.eye * .74f, 0}; }
inline void set(Enemy& e, EState st) { if (e.state != st) { e.state = st; e.state_t = 0; } }
inline void moves(Enemy& e, const Mind& m) { set(e, m.hold_t > 0 ? EState::Idle : EState::Move); }      // on his way: walks, or waits until a comrade makes room
inline void flag(Enemy& e, u8 f, bool on) { if (on) e.flags |= f; else e.flags &= (u8)~f; }
inline void turn_to(Enemy& e, f32 yaw, f32 speed, f32 dt) { e.yaw = wrap_pi(e.yaw + clampf(wrap_pi(yaw - e.yaw), -speed * dt, speed * dt)); }
// For somebody who stays where he is: feet and shoulders turn to `body`, the head looks `side` past them. It sits on a neck, so it always goes past the front, never round over his back.
inline void settle(Enemy& e, f32 body, f32 speed, f32 side, f32 rate, f32 dt) { const f32 neck = wrap_pi(e.aim_yaw - e.yaw); turn_to(e, body, speed, dt); e.aim_yaw = wrap_pi(e.yaw + damp(neck, side, rate, dt)); }
// The last ones of a wave come to the players, so that nobody has to search the whole store for them.
inline bool last_ones(const Turn& t) { return t.hostile + t.s.wave.to_spawn <= 3; }
// Dogs know where the players are, and so do the machines, the man with the dogs and the Juggernaut. Everybody else has to see them, hear them or be told; until then he searches.
inline bool tracker(E t) { return t == E::Dog || t == E::RoboDog || t == E::Drone || t == E::Handler || t == E::Juggernaut; }
constexpr f32 MEMORY_S = 13.f;                               // for so long he looks for them where he last knew them to be
inline bool tracks(const Enemy& e) { return tracker(e.type) || rushes(e); }
inline bool knows(const Turn& t, const Enemy& e, const Mind& m) { return m.who >= 0 && (m.sees || tracks(e) || last_ones(t) || t.now - m.known_at < MEMORY_S); }
inline int most_shooters(int wave) { return wave <= 1 ? 2 : wave <= 3 ? 3 : wave < 10 ? 4 : wave < 20 ? 5 : 6; }      // so many may shoot at one player at once
inline f32 body_radius(E t) { return std::min(edef(t).radius, .5f); }
// How hard it may get. climbs: the first wave is easy, the fourth is not any more, and it goes on to the twentieth.
inline f32 climbs(int wave, f32 one, f32 four, f32 ten, f32 twenty) { return wave <= 4 ? lerpf(one, four, sat((f32)(wave - 1) / 3.f)) : wave <= 10 ? lerpf(four, ten, (f32)(wave - 4) / 6.f) : lerpf(ten, twenty, sat((f32)(wave - 10) / 10.f)); }
void say(Turn& t, const Enemy& e, Mind& m, Voice v, f32 quiet);
Mind& mind_of(Turn& t, const Enemy& e);

// ---- ai_sense.cpp ----
void sense(Turn& t, Enemy& e, Mind& m, f32 dt);              // every .15 s: whom is he after, does he see him
void beams(Turn& t); void rumors(Turn& t); void tell(Turn& t, const Enemy& e, const Mind& m, f32 reach, f32 blur);      // what he knows he passes on to everybody within `reach`, and they know it less exactly
vec3 believed(Turn& t, const Enemy& e, const Mind& m);       // where he goes looking
vec3 target_point(const Turn& t, const Mind& m);             // what he aims at: the chest of the player, or of the robot dog in the way; the last known place when he sees neither
void glance(Turn& t, Enemy& e, Mind& m, f32 wide);           // looks left and right while he walks

// ---- ai_move.cpp ----
void prepare(Sim& s); void cool(Sim& s);
void walk(Turn& t, Enemy& e, Mind& m, vec3 dir, f32 speed);
void face(Turn& t, Enemy& e, vec3 dir, f32 speed = 6.f);
bool go(Turn& t, Enemy& e, Mind& m, vec3 goal, f32 near, vec3& dir);                         // the direction to walk in; true when he is there
vec3 along(Turn& t, const Enemy& e, const Mind& m, const NavGrid::Flow& f);
vec3 toward(Turn& t, Enemy& e, Mind& m, int pid);            // the way to a player
f32 way_left(const Sim& s, const NavGrid::Flow& f, vec3 p);  // meters to walk, 1e9 = no way
f32 way_to_player(Turn& t, int pid, vec3 p);                 // the same toward a player, straight line when the field is not there yet
struct Best { f32 k; int i; };                             // a candidate and what it costs him
template <int N> struct Top {                               // the N cheapest ones, cheapest first
    Best a[N]; int n = 0;
    void offer(f32 k, int i) { int j = n < N ? n++ : N - 1; if (j == N - 1 && n == N && a[j].i >= 0 && a[j].k <= k) return; while (j > 0 && a[j - 1].k > k) { a[j] = a[j - 1]; j--; } a[j] = {k, i}; }
    Top() { for (Best& b : a) b = {1e9f, -1}; }
};
struct Want { vec3 target; f32 reach = 12, near_m = 5, best_m = 12, far_m = 24, ring = 99; bool shoot = true, out = false; };     // reach: how far he runs for it. ring: the side of the target he should come from. shoot: he wants to see the target from there; if not, he wants not to be seen
int pick_spot(Turn& t, const Enemy& e, const Mind& m, const Want& q);
void take_spot(Turn& t, Enemy& e, Mind& m, int spot); void leave_spot(Turn& t, Mind& m);
vec3 lean_place(const Spot& c);
void search(Turn& t, Enemy& e, Mind& m, f32 slow, f32 fast, f32 turn);                       // he has no idea where they are: from one part of the store to the next
bool perch_point(Turn& t, const Enemy& e, Mind& m, vec3 center, vec3& out);     // a place on an upper floor from which he looks down on `center`
bool likes_edges(const Sim& s, const Enemy& e);              // on a map with a depth: many of them stand at the open edges while they fight, with nothing but air behind them. Whoever hits them there throws them over
bool rim_point(Turn& t, const Enemy& e, Mind& m, vec3 center, vec3& out);       // such a place around `center`, from which he sees it
bool likes_heights(const Enemy& e);                         // every fourth soldier takes the stairs and fights from a walkway
bool approach_point(Turn& t, const Enemy& e, Mind& m, vec3 center, f32 radius, vec3& out);   // a place around `center`, on a side where few others are
vec3 sidestep(Turn& t, const Enemy& e, Mind& m, vec3 to, f32 away);

// ---- ai_guns.cpp ----
void aim_at(Turn& t, Enemy& e, vec3 at, f32 swing);
bool turn_free(const Turn& t, const Mind& m, int pid);       // may he start shooting at this player now?
Hands use_gun(Turn& t, Enemy& e, Mind& m, vec3 at, bool may, bool blind = false);           // aims; when he may: waits for his turn, shoots a burst, rests
bool reloading(Turn& t, Enemy& e, Mind& m); void start_reload(Turn& t, Enemy& e, Mind& m); f32 reload_time(const Enemy& e);
void drop_aim(Enemy& e, Mind& m);
bool in_line(const Sim& s, const Enemy& e, vec3 at);         // one of his own stands in the line of fire

// ---- ai_lot.cpp ----
void team_up(Turn& t, Enemy& e, Mind& m);                    // in his first moment: joins somebody who is on the way to a side door
bool arrive(Turn& t, Enemy& e, Mind& m);                     // true while he is still on the way in
int next_car(Turn& t, const Enemy& e, const Mind& m, const NavGrid::Flow& f, f32 left);

// ---- ai_people.cpp, ai_beasts.cpp ----
void person(Turn& t, Enemy& e, Mind& m); bool post(Turn& t, Enemy& e, Mind& m); void hunt(Turn& t, Enemy& e, Mind& m);
void dog(Turn& t, Enemy& e, Mind& m); void robodog(Turn& t, Enemy& e, Mind& m); void drone(Turn& t, Enemy& e, Mind& m); void ally(Turn& t, Enemy& e, Mind& m);
} // namespace ai
} // namespace bf
