// Black Friday - gameplay tables: weapons, enemies, shop, call-ins, waves. Numbers live in defs.cpp and match docs/DESIGN.md.
#pragma once
#include "core/math.h"
namespace bf {
enum class EnemyType : u8;
// ---- weapons ----
enum class WeaponId : u8 { None, BoxCutter, StockingStuffer, ImpulseBuy, PriceCheck, ExpressLane, AssemblyRequired, NightShift, Doorbuster, BulkBuy, Layaway, RainCheck, DartBlaster, Clearance, FreeDelivery, TwoForOne, ThreeForTwo, SpecialOrder, Stampede, SpinCycle, RestockingFee, CarryOut, Overstock, OldStock, FinalSale, SelfCheckout, FamilySize, TriplePoints, SeasonalItem, NextDay, Wholesale, RayGun, COUNT };      // Clearance = bazooka, FreeDelivery = rocket launcher, TwoForOne = double-barrel shotgun, ThreeForTwo = burst pistol, SpecialOrder = marksman rifle, Stampede = automatic shotgun, SpinCycle = minigun, RayGun = "Everything Must Go"
enum class WeaponClass : u8 { Melee, Pistol, MachinePistol, Smg, Rifle, Shotgun, Lmg, Sniper, Crossbow, Wonder, Launcher };
enum class FireMode : u8 { Melee, Semi, Auto, Pump, Bolt };
enum AttachBits : u16 { ATT_REDDOT = 1, ATT_HOLO = 2, ATT_SCOPE = 4, ATT_SUPPRESSOR = 8, ATT_GRIP = 16, ATT_EXTMAG = 32, ATT_LASER = 64, ATT_SIGHTS = 7, ATT_FOUND = 128 };      // ATT_FOUND is no part: this gun was picked up from a dead enemy, the ATM only pays scrap money for it
struct WeaponDef {
    const char *name, *mesh, *icon, *sound; WeaponClass cls; FireMode mode; int price; bool two_handed;
    f32 damage, headshot, rpm; int pellets, mag, reserve, burst;
    f32 reload_s, reload_empty_s, draw_s, ads_s, ads_fov;                                   // ads_fov = zoom factor with default sights
    f32 spread_hip, spread_ads, spread_move, bloom;                                         // degrees
    f32 kick_pitch, kick_yaw, kick_back, recover;                                           // recoil degrees per shot, viewmodel push (m), recovery speed
    f32 range_near, range_far, falloff;                                                     // `damage` counts at range_near. Closer it grows, up to `close` times as much within three meters, farther away it falls to `falloff` at range_far
    f32 move_speed, noise_m, penetration; f32 projectile_speed, splash_radius, splash_damage; u16 allowed_attach;
    bool beam() const { return cls == WeaponClass::Wonder && projectile_speed <= 0; }                       // the laser gun: light, not bullets
    f32 close = 1.f, pierce = .5f, push = 0, scare = 0, spin_s = 0, gap_s = 0, machines = 1.f;              // pierce: share of a hit that armor does not stop. push: 1 staggers a man, 2 throws him back. scare: rounds that whistle past make enemies duck and miss, 0..1. spin_s: so long until the first round leaves. gap_s: pause after a burst. machines: so many times the damage on helicopters, tanks, robot dogs and drones
};
extern const WeaponDef WEAPONS[(int)WeaponId::COUNT];
inline const WeaponDef& wdef(WeaponId id) { return WEAPONS[(int)id]; }
// The names on the price tags are jokes. These say what a gun is, in the same words everywhere: shop, prompts, HUD, ATM, bench, weekly ad.
enum class GunGroup : u8 { Pistols, Submachine, Rifles, MachineGuns, Shotguns, Snipers, Explosive, Special, COUNT };
const char* weapon_kind(WeaponId id);                       // "Submachine gun"
const char* weapon_fires(WeaponId id);                      // "Automatic", "One shot per click", "Pump action", ...
const char* weapon_good_for(WeaponId id);                   // six words at most: "Rooms and doorways"
const char* weapon_bad_at(WeaponId id);                     // the same for its weak side: "Nothing beyond fifteen meters"
f32 gun_scope(WeaponId id);                                // how many times bigger its own scope shows things in the round picture; 0 = it has none
bool weapon_ready(WeaponId id);                             // its model, its sounds and the hands on it exist: only then can it be bought, won or carried by an enemy. Switched on in defs.cpp
bool machine_ready(EnemyType t);                            // the same for the tank and the sentry gun
GunGroup weapon_group(WeaponId id); const char* gun_group_name(GunGroup g);                 // how the shop sorts them: "Pistols", "Submachine guns", ...
struct AttachDef { AttachBits bit; const char *name, *mesh, *desc; int price; };
extern const AttachDef ATTACHMENTS[7];
struct WeaponSlot { WeaponId id = WeaponId::None; u8 tier = 0; u16 attach = 0; u16 mag = 0, reserve = 0; };   // tier 0..3 = Tune-Up level
int  weapon_mag_size(const WeaponSlot& w); int weapon_reserve_max(const WeaponSlot& w); f32 weapon_damage(const WeaponSlot& w, f32 distance_m); f32 weapon_noise(const WeaponSlot& w);
int  weapon_sell_value(const WeaponSlot& w); int tuneup_price(u8 current_tier);
struct GunRatings { f32 damage = 0, rate = 0, range = 0, armor = 0, handling = 0; }; GunRatings weapon_ratings(const WeaponSlot& w);      // five bars for the shop, 0..1
// ---- enemies ----
enum class EnemyType : u8 { Looter, Assault, Specialist, Marksman, Riot, Heavy, Handler, Dog, RoboDog, Drone, Paratrooper, Juggernaut, AttackHeli, Tank, Sentry, COUNT };
struct EnemyDef { const char *name, *blurb; int threat; f32 hp, armor, speed_walk, speed_run, radius, height; f32 sight_m, hear_mult, reaction_s; WeaponId gun; f32 gun_damage, gun_accuracy; int burst; f32 burst_pause; int reward_body, reward_head; f32 stagger; };
extern const EnemyDef ENEMIES[(int)EnemyType::COUNT];
WeaponId enemy_gun(EnemyType t, int wave, int nth);                                          // what the nth one of his type carries in this wave (counted from 0): always the same, so players can learn it
inline const EnemyDef& edef(EnemyType t) { return ENEMIES[(int)t]; }
const char* enemy_name(EnemyType t, int n);                 // for lists: "1 Looter", "8 Looters"
inline bool is_vehicle(EnemyType t) { return t == EnemyType::AttackHeli || t == EnemyType::Tank; }                                                          // big, drawn and moved by files of their own (game/vehicles.cpp, client/world_vehicles.cpp)
inline bool is_machine(EnemyType t) { return is_vehicle(t) || t == EnemyType::Sentry || t == EnemyType::RoboDog || t == EnemyType::Drone; }              // sparks instead of blood, no voice, no legs to shoot away
// ---- call-ins (tech laptop, used with Q and E) ----
enum class CallinId : u8 { None, Scan, Mortar, Airstrike, Gunship, RoboDog, Drone, COUNT };
struct CallinDef { const char *name, *desc, *icon; int price; f32 duration; bool needs_target; };
extern const CallinDef CALLINS[(int)CallinId::COUNT];
// ---- shop ----
enum class ShopKind : u8 { Gun, Tech, Armor, TuneUp, Atm, Claw, Service };                       // Armor = pharmacy counter, Service = Customer Service (ammo, plates, medkits)
enum class ItemKind : u8 { Weapon, Ammo, Attachment, Frag, Claymore, Plate, Medkit, Battery, Callin, SelfRevive, TuneUp, SellWeapon, SendCash, ClawPull, AmmoAll, Sentry, Smoke };
struct ShopItem { ItemKind kind; u16 arg; int price; const char *name, *desc, *icon; };
std::vector<ShopItem> shop_items(ShopKind k, const WeaponSlot (&guns)[2], int slot, int wave, bool flash_sale = false);      // what this terminal shows right now, with live prices. slot: which of his two guns parts, tune-ups and sales are for; AmmoAll fills both and costs only what is missing (0 = both are full)
std::vector<ShopItem> shop_items(ShopKind k, const WeaponSlot& held, int wave, bool flash_sale = false);      // the same for somebody with one gun
// ---- waves ----
struct WaveSpawn { EnemyType type; int count; f32 start_s, gap_s, hp = 1.f; int bombs = 0; };      // hp = share of the usual health and armor. bombs: so many of them wear one (drones: they are kamikazes)
inline bool carries(const WaveSpawn& g, int i) { return g.count > 0 && g.bombs * (i + 1) / g.count > g.bombs * i / g.count; }      // is the ith of the group one of those? They are spread evenly, and always the same ones
struct WaveDef { const char *title, *hint; std::vector<WaveSpawn> spawns; int brownouts, saboteurs; bool blackout; f32 rain; int clear_bonus; int alive_cap = 0; f32 skill = 1.f, front = .5f, no_power_s = 0; bool heli_drops = false; };   // alive_cap = most enemies at once for one player, 0 = the usual cap (see wave_alive_cap). skill = enemy_skill(wave). no_power_s = the street power is cut, too: for that long after the lights went out no breaker can be reset (panel lamps red, then green). heli_drops = the attack helicopters of this wave stay over the lot and let men down until they are shot down
struct WaveLine { EnemyType t; int n; enum : u8 { All, Divers, Bombs, Rushers } what = All; }; std::vector<WaveLine> wave_lines(const WaveDef& d); const char* line_name(const WaveLine& l);      // the list of a wave as the offers and the map show it: every class, kamikaze drones on a line of their own, and last how many bombs are worn
// Fixed schedule: wave N is identical in every game (only spawn places vary). The first shift of 10 is a warm-up with its own table (docs/DESIGN.md). From wave 11 on the shifts share a rhythm:
// x3 dogs, x4 drones and smoke, x5 blackout, x6 marksmen, x7 paratroopers, x8 blackout with dogs, x9 robot dogs and heavies, x0 Juggernaut. Each shift is harder.
WaveDef wave_def(int wave, int players);                                                    // 1-based, defined for every wave
constexpr int WAVES_PER_SHIFT = 10; inline int shift_of(int wave) { return (std::max(1, wave) - 1) / WAVES_PER_SHIFT; } inline int shift_end(int wave) { return (shift_of(wave) + 1) * WAVES_PER_SHIFT; }   // HUD shows "Wave 13 / 20"
constexpr f32 SPAWN_MIN_DIST = 20.f;                                                        // never spawn closer than this to any player, nor in anyone's view
constexpr f32 FLASH_SALE_CUT = .25f, FLASH_SALE_LIMIT_S = 100.f;                            // all four breakers restored within the limit = next prep is 25% off
constexpr f32 PREP_FIRST_S = 25.f, PREP_S = 35.f, PREP_EARLY_S = 20.f; constexpr int EARLY_WAVES = 5; constexpr f32 PREP_DARK_S = 20.f;                       // the last one on top when a blackout wave ends and breakers are still off
constexpr f32 BLACKOUT_AT_S = 6.f;                                                          // seconds into a blackout wave until the lights go out
f32 enemy_hp_scale(int wave, int players);                                                  // health and armor of the ordinary ones: tiny in wave 1, where any hit is enough, 1 in wave 10, 1.3 in wave 20, and there it stays: a gun does the same in wave 50. Later waves have more of them, not harder ones. More players make them tougher only after the first shift
f32 enemy_hp_scale(EnemyType t, int wave, int players);                                      // the same, and for the big ones (Riot, Heavy, robot dog, Juggernaut, helicopter): 1.5 in wave 20, 1.8 in wave 30, and no more after that
constexpr int STAND_KILLS = 2, STAND_KILLS_MOST = 5; inline int stand_kills(int falls) { return std::clamp(STAND_KILLS + falls - 1, STAND_KILLS, STAND_KILLS_MOST); }      // falls: how often he has gone down in this wave. Every time after the first it costs one more
constexpr f32 STAND_HURT = 150.f;                              // down: so many kills bring a player back to his feet. A big one that is only hurt counts one kill for every STAND_HURT
f32 down_time(int wave);                                                                    // so long he has for it, or for a friend to come: 30 s in wave 1, more with every wave, a minute from wave 11 on
WeaponSlot stand_gun(int wave);                                                             // the pistol in his hand while he lies there: about three hits are enough for an ordinary one. Never better than what he could carry himself
constexpr int START_STEP = 5, START_FREE = 11; constexpr f32 PREP_LATE_S = 120.f;               // a match can begin at wave 1, 6, 11, 16 and so on: up to START_FREE for everybody, further up to the wave after the best one so far. Then the first break is longer, there is a lot to buy
inline bool start_open(int wave, int best) { return wave == 1 || (wave > 1 && (wave - 1) % START_STEP == 0 && (wave <= START_FREE || wave <= best + 1)); }
inline int start_last(int best) { int w = START_FREE; while (start_open(w + START_STEP, best)) w += START_STEP; return w; }      // the latest one he may begin at
int start_money(int wave);                                                                  // what everybody has in his pocket when a match begins there: about a third of what one would have earned on the way
f32 enemy_aim(int wave);                                                                    // share of EnemyDef::gun_accuracy: .60 in wave 1, .78 in wave 10, 1 in wave 20, never above 1.3. Climbs evenly, so that no wave comes as a shock
f32 enemy_skill(int wave);                                                                  // .55 in wave 1 up to 1 in wave 10: how clever they are; reaction time and pauses / skill
int wave_alive_cap(const WaveDef& d, int players);                                          // how many may be on the floor at once: alive_cap x 1.65 for two, 2.1 for three, 2.55 for four, never above ALIVE_CAP
constexpr int AMMO_LEAST = 50;                              // with less money than a full refill costs, the ammo button sells as many rounds as the money buys, from this much on
constexpr int START_MONEY = 500; constexpr f32 PLAYER_HP = 100.f, LOW_HP = 45.f, PLATE_HP = 50.f; constexpr int MAX_PLATES = 2, MAX_FRAGS = 4, MAX_CLAYMORES = 3, MAX_SENTRIES = 2, MAX_SMOKES = 3;
constexpr f32 SHIELD_HP = 400.f;                             // what a riot shield can take before it breaks
constexpr f32 CLAY_REACH_M = 8.f, CLAY_WEDGE = 55 * DEG;     // a claymore blows forward: so far, and so far to each side
constexpr int SENTRY_ROUNDS = 600, SENTRY_LOAD = 400;      /* what it costs to load and repair one while they are coming; in the break it is free */ constexpr f32 SENTRY_REACH_M = 28.f, SENTRY_BOOT_S = 1.2f, SENTRY_BEEP_S = 1.5f, SENTRY_LOAD_S = 1.5f;      // it unfolds; shot to pieces it beeps before it blows up; so long F is held to load it or to fold it up
constexpr f32 BOMB_BEEP_S = 5.5f;                           // whoever wore a bomb counts down for so long once he is dead, then it blows up
inline f32 bomb_beeps(f32 t) { t = t < 0 ? 0 : t > BOMB_BEEP_S ? BOMB_BEEP_S : t; return 1.6f * t + 9.4f * t * t * t / (3.f * BOMB_BEEP_S * BOMB_BEEP_S); }      // how many beeps he has given after t seconds: slowly at first, eleven a second in the end
// How many of something each player may have. The host chooses it for everybody (Settings, Game); the numbers here are the usual ones. Turrets: so many standing, and so many more in his bag. Drones and dogs: at the same time. The rest: in his bag.
enum class Cap : u8 { Turrets, Drones, Dogs, Frags, Smokes, Claymores, COUNT };
struct Caps { u8 n[(int)Cap::COUNT] = {MAX_SENTRIES, 1, 2, MAX_FRAGS, MAX_SMOKES, MAX_CLAYMORES}; int of(Cap c) const { return n[(int)c]; } };
constexpr u8 CAP_MOST[(int)Cap::COUNT] = {6, 4, 4, 9, 9, 9};      // more cannot be chosen
constexpr int MAX_HELPERS = 28;                             // turrets, drones and dogs of all players together: the other places in the list of the living belong to the enemies
constexpr int MAX_MEDKITS = 2, ALIVE_CAP = 24, ALIVE_CAP_CROWD = 30;                         // most enemies alive at once; the second value with 3 or 4 players
constexpr f32 SMOKE_FUSE_S = 1.5f, SMOKE_SPEED = 17.f;      // our smoke bomb opens so long after it has left the hand
constexpr f32 FRAG_STUCK_S = 1.7f;                          // a grenade that sticks to something goes off after so long at the latest
constexpr f32 FRAG_FUSE_S = 3.5f, REVIVE_S = 3.f, REVIVE_HP = 40.f, REVIVE_SAFE_S = 3.f, SECOND_WIND_S = 2.5f, BREAKER_S = 3.f, REBOOT_S = 5.f, DRINK_S = 25.f, FAILING_S = 8.f, SABOTAGE_S = 6.f, VICTORY_S = 60.f, MEDKIT_S = 2.f, VENDING_S = 120.f, MEDICINE_S = 75.f;
struct BlastDef { f32 radius, damage, self; };              // damage at the center, fading to the edge; self = share the thrower takes (teammates take none)
constexpr int BOOMS = 13; extern const BlastDef BLASTS[BOOMS];      // indexed by Boom (game/sim.h)
} // namespace bf
