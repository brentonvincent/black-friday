// Black Friday - which properties of the world travel, how precisely, and how they are coded. Internal to replication*.cpp and its tests.
// To send something new: add a column to the enum, describe it in KINDS (replication_rows.cpp), fill it in world_pack() and read it in the *_from() function.
#pragma once
#include "game/replication.h"
#include "game/rules.h"
namespace bf::rep {
// ---- ways to code a column ----
// BIT   yes or no.                       RAW   n bits, for things without an order (kinds, numbers of things); `max` = largest legal value
// NUM   signed number: a small step costs 1 + a bits, a bigger one 2 + b, the full value 2 + n             RING  the same, but counted in a circle of 2^n (angles, counters)
// CLOCK a moment on the host's clock (0 = never), so a running timer costs nothing while it runs: 1 + a bits for a small shift, 2 + b when it lies within 2^(b-1) ticks of now, else 34
// slack: differences up to this many ticks are rounding and not worth sending.   group: columns that usually change together; an unchanged group costs one bit
enum ColType : u8 { BIT, RAW, NUM, RING, CLOCK };
struct Col { u8 type = BIT, group = 0, a = 0, b = 0, n = 0, slack = 0; u32 max = 0; };       // n = 0: nobody described this column (caught at compile time)
struct Kind { const Col* cols; int n, groups, count, exists, id, at = 0, first = 0; };       // exists: column that is not 0 while the thing is there, -1 = always there. id: when this column changes it is another thing in the same place. at: first value, first: first row in WorldState
constexpr int bits_for(u32 last) { int n = 0; while (n < 32 && (last >> n)) n++; return n; }

enum WorldCol { W_PHASE, W_NUMBER, W_TIMER, W_BEGAN, W_SPAWN, W_ALIVE, W_KILLED, W_TOTAL, W_DARK, W_DARK_AT, W_SALE, W_SALE_NEXT, W_STAY, W_LEAVE, W_OVER, W_IN_STORE, W_SCAN, W_RAIN, W_SKY0, W_SKY1, W_PANE0, W_PANE1, W_PANE2, W_PANE3, W_PAUSED, W_BACK_IN, W_GUESTS_PAUSE, W_DOWN, W_TWO, W_CAPS, W_COLS };            // W_PANE*: windows that have burst, one bit each in the order of the glass boxes in the map
enum PlayerCol {
    P_ACTIVE, P_CONNECTED, P_SKIN, P_NAME, P_NAME_END = P_NAME + 5, P_HEALTH, P_PLATE, P_SHIELD, P_BLEED, P_REDEEM, P_FALLS, P_REVIVE, P_HURT, P_PROTECT, P_DRINK,                        // P_NAME: six columns of four letters
    P_MONEY, P_EARNED, P_KILLS, P_HEADS, P_DOWNS, P_REVIVES, P_MEDKITS, P_WIND, P_FRAGS, P_CLAYS, P_SENTRIES, P_SMOKES, P_CALL0, P_CALL1, P_CART, P_READY,
    P_GUN0, P_TIER0, P_PARTS0, P_MAG0, P_SPARE0, P_GUN1, P_TIER1, P_PARTS1, P_MAG1, P_SPARE1,
    P_LOADOUT, P_SPAWN, P_BASE, P_PUT_X, P_PUT_Y, P_PUT_Z, P_PUT_YAW,                        // only in a player's own row: what the host changed, see OwnNote
    P_X, P_Z, P_YAW, P_PITCH, P_Y, P_STEP, P_SHOTS, P_ADS, P_SPIN, P_EYE, P_STANCE, P_GROUNDED, P_GROUND, P_LEAN, P_ACT, P_ACT_AT, P_ACT_LEN, P_CUR, P_CHAMBER, P_LIGHT, P_COOK, P_REVIVING, P_USE, P_USE_T, P_MARK, P_MARK_X, P_MARK_Y, P_MARK_Z, P_COLS      // from P_X on: how the others see him, not in his own row
};
constexpr int MAP_STATE = (int)std::extent_v<decltype(Sim::map_state)>; enum MapCol { V_FIRST, V_COLS = V_FIRST + MAP_STATE };        // Sim::map_state as it is: what these bits mean is up to the map (blocks, speeds, stages). Costs one bit while nothing changes
enum CircuitCol { Q_STATE, Q_SINCE, Q_CUT, Q_COLS };  enum DoorCol { D_OPEN, D_RING, D_COLS };  enum CallinCol { L_ID, L_OWNER, L_X, L_Y, L_Z, L_YAW, L_SINCE, L_STEP, L_COLS };  enum SmokeCol { G_RADIUS, G_X, G_Y, G_Z, G_SINCE, G_LIFE, G_GAS, G_COLS };
enum EnemyCol { E_X, E_Z, E_YAW, E_AIM, E_Y, E_PITCH, E_STATE, E_SINCE, E_FLAGS, E_SHOTS, E_HP, E_ARMOR, E_HIT, E_PART, E_DIR, E_ID, E_TYPE, E_TEAM, E_LOOK, E_GUN, E_HP_MAX, E_OWNER, E_GOAL, E_ROPE, E_ROUNDS, E_COLS };
enum ShotCol { S_X, S_Y, S_Z, S_VX, S_VY, S_VZ, S_KIND, S_ID, S_OWNER, S_FUSE, S_STUCK, S_TO, S_REST, S_COLS };
enum CartCol { C_X, C_Z, C_YAW, C_Y, C_ON, C_BY, C_CARGO, C_CLAYS, C_HP, C_COLS };  enum PlacedCol { M_ON, M_ID, M_OWNER, M_X, M_Y, M_Z, M_YAW, M_CART, M_ARM, M_COLS };
enum PickupCol { K_KIND, K_ID, K_AMOUNT, K_X, K_Y, K_Z, K_END, K_GUN, K_TIER, K_PARTS, K_MAG, K_SPARE, K_COLS };  enum InteractCol { I_ON, I_END, I_COLS };
constexpr int MAX_COLS = 96, MAX_ROWS = 128, MAX_INTERACTS = 128, MAX_PANES = 128; static_assert(P_COLS <= MAX_COLS && E_COLS <= MAX_COLS && MAX_ENEMIES <= MAX_ROWS && MAX_PROJECTILES <= MAX_ROWS && MAX_PICKUPS <= MAX_ROWS);
extern const std::array<Kind, RK_COUNT> KINDS;
constexpr int ROWS = 2 + SIM_PLAYERS + CIRCUITS + MAX_DOORS + 4 + 12 + MAX_ENEMIES + MAX_PROJECTILES + MAX_CARTS + MAX_PLACED + MAX_PICKUPS + MAX_INTERACTS;
constexpr int VALUES = W_COLS + V_COLS + SIM_PLAYERS * P_COLS + CIRCUITS * Q_COLS + MAX_DOORS * D_COLS + 4 * L_COLS + 12 * G_COLS + MAX_ENEMIES * E_COLS + MAX_PROJECTILES * S_COLS + MAX_CARTS * C_COLS + MAX_PLACED * M_COLS + MAX_PICKUPS * K_COLS + MAX_INTERACTS * I_COLS;

// ---- numbers ----
constexpr f32 POS = 128.f, PITCH = 512.f, ROPE = 64.f, HP = 2.f, SPEED = 8.f; constexpr int POS_BITS = 17;      // positions in 1/128 m up to 512 m from the middle, a player's health in half points, speeds of flying things in 1/8 m/s
inline i32 whole(f32 v, f32 scale, int bits) { if (!(v == v)) return 0; const f32 lim = (f32)((1 << (bits - 1)) - 1); return (i32)std::lround(clampf(v * scale, -lim, lim)); }
inline i32 round_up(f32 v, f32 scale, i32 most) { return !(v > 0) ? 0 : (i32)std::min(std::max(std::ceil(v * scale - .01f), 1.f), (f32)most); }          // a little life left never becomes none
inline i32 turn(f32 a, int bits) { return std::isfinite(a) ? (i32)(std::llround((f64)a / (f64)TAU * (f64)(1 << bits)) & ((1 << bits) - 1)) : 0; }
inline f32 unturn(i32 v, int bits) { return wrap_pi((f32)v * (TAU / (f32)(1 << bits))); }
inline i32 dir_code(vec3 d, int bits) {                                                     // the sphere folded onto a square, `bits` for each side
    const f32 s = std::fabs(d.x) + std::fabs(d.y) + std::fabs(d.z); if (!(s > 1e-9f) || !std::isfinite(s)) return 0; f32 u = d.x / s, v = d.y / s;
    if (d.z < 0) { const f32 a = (1.f - std::fabs(v)) * (u < 0 ? -1.f : 1.f), b = (1.f - std::fabs(u)) * (v < 0 ? -1.f : 1.f); u = a; v = b; }
    const f32 top = (f32)((1 << bits) - 2); return (i32)std::lround((u * .5f + .5f) * top) | (i32)std::lround((v * .5f + .5f) * top) << bits;
}
inline vec3 dir_from(i32 code, int bits) {
    const f32 top = (f32)((1 << bits) - 2); f32 u = std::min((f32)(code & ((1 << bits) - 1)) / top, 1.f) * 2.f - 1.f, v = std::min((f32)(code >> bits & ((1 << bits) - 1)) / top, 1.f) * 2.f - 1.f; const f32 z = 1.f - std::fabs(u) - std::fabs(v);
    if (z < 0) { const f32 a = (1.f - std::fabs(v)) * (u < 0 ? -1.f : 1.f), b = (1.f - std::fabs(u)) * (v < 0 ? -1.f : 1.f); u = a; v = b; }
    return normalize(vec3{u, v, z});
}
inline i32 since(u32 tick, f32 t) { const i32 v = (i32)(tick - (u32)(i32)std::lround(clampf(t, -1000.f, 100000.f) * 60.f)); return v ? v : -1; }          // when a clock that shows t seconds was started
inline i32 until(u32 tick, f32 t) { if (!(t > 0)) return 0; const i32 v = (i32)(tick + (u32)std::max(1l, std::lround(std::min(t, 100000.f) * 60.f))); return v ? v : 1; }      // when a countdown that shows t seconds is over, 0 = it is not running
inline f32 age(i32 v, f64 t) { return (f32)((t - v) / 60.); }  inline f32 remains(i32 v, f64 t) { return v ? std::max(0.f, (f32)((v - t) / 60.)) : 0.f; }
inline f32 height_of(Stance s) { return s == Stance::Crouch || s == Stance::Mantle ? H_CROUCH : s == Stance::Slide ? H_SLIDE : s == Stance::Downed || s == Stance::Dead ? H_DOWNED : H_STAND; }

// ---- how many values an enum has, straight from the compiler: a new event or state needs no change here ----
template <class E, E V> constexpr bool is_named() { constexpr std::string_view s = __PRETTY_FUNCTION__; const size_t k = s.rfind("V = "); return k != std::string_view::npos && s[k + 4] != '(' && !(s[k + 4] >= '0' && s[k + 4] <= '9'); }
template <class E, int... I> constexpr int last_named(std::integer_sequence<int, I...>) { int n = -1; bool on = true; ((on = on && is_named<E, (E)I>(), n += on), ...); return n; }
template <class E> constexpr int last_of() { return last_named<E>(std::make_integer_sequence<int, 120>{}); }
constexpr int LAST_EVENT = last_of<Ev>(), LAST_REQUEST = last_of<Request::Kind>(); static_assert(LAST_EVENT >= (int)Ev::CarAlarm && LAST_EVENT < 119 && LAST_REQUEST >= (int)Request::HitCar && last_of<EState>() == (int)EState::Fallen);

// ---- numbers back into the game's structures. t = the moment to show, in ticks of the host's clock ----
void world_from(const i32* r, f64 t, Sim& m); void map_from(const i32* r, Sim& m); void panes_from(const i32* r, u32 (&seen)[4], Sim& m);       // seen: the windows of the state shown before this one
void circuit_from(const i32* r, f64 t, Circuit& c); void door_from(const i32* r, f64 t, DoorState& d); void callin_from(const i32* r, f64 t, ActiveCallin& c); void smoke_from(const i32* r, f64 t, SmokeCloud& c);
void enemy_from(const i32* r, f64 t, Enemy& e); void shot_from(const i32* r, f64 t, Projectile& q); void cart_from(const i32* r, int index, Cart& c); void placed_from(const i32* r, f64 t, const Sim& m, Placed& q); void pickup_from(const i32* r, f64 t, Pickup& q); void interact_from(const i32* r, f64 t, Interact& i);
void player_from(const i32* r, f64 t, Player& p);           // somebody else
void own_from(const i32* a, const i32* n, f64 t, Player& p);     // myself: a = the state shown now (health, wounds), n = the newest one (money, equipment)
void guns_from(const i32* r, WeaponSlot (&g)[2]); void place_from(const i32* r, Player& p);
template <class Row> void world_show(Sim& m, Row&& row, f64 t) {                             // everything except enemies and players
    world_from(row(RK_WORLD, 0), t, m); map_from(row(RK_MAP, 0), m); for (int i = 0; i < CIRCUITS; i++) circuit_from(row(RK_CIRCUIT, i), t, m.circuits[i]);
    for (int i = 0; i < m.door_count; i++) door_from(row(RK_DOOR, i), t, m.doors[i]);
    for (int i = 0; i < 4; i++) callin_from(row(RK_CALLIN, i), t, m.callins[i]);
    for (int i = 0; i < 12; i++) smoke_from(row(RK_SMOKE, i), t, m.smokes[i]);
    for (int i = 0; i < MAX_PROJECTILES; i++) shot_from(row(RK_SHOT, i), t, m.projectiles[i]);
    for (int i = 0; i < MAX_CARTS; i++) cart_from(row(RK_CART, i), i, m.carts[i]);
    for (int i = 0; i < MAX_PLACED; i++) placed_from(row(RK_PLACED, i), t, m, m.placed[i]);
    for (int i = 0; i < MAX_PICKUPS; i++) pickup_from(row(RK_PICKUP, i), t, m.pickups[i]);
    for (int i = 0; i < std::min(MAX_INTERACTS, (int)m.interacts.size()); i++) interact_from(row(RK_INTERACT, i), t, m.interacts[(size_t)i]);
}
// ---- events, bit by bit (replication.cpp) ----
void event_put(BitOut& o, const SimEvent& e); bool event_get(BitIn& in, SimEvent& e);
} // namespace bf::rep
