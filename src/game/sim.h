// Black Friday - shared game state and rules. No renderer, audio or UI includes here.
// Authority: each player's own machine moves that player and decides what their bullets hit (instant feel, no lag).
// The host owns everything else: enemies, waves, money, shops, lights, pickups, carts, explosions.
// A client keeps the same Sim struct as a mirror that snapshots write into, so UI and rendering read one structure everywhere.
#pragma once
#include "game/defs.h"
#include "game/map.h"
namespace bf {
constexpr int MAX_ENEMIES = 64, MAX_PROJECTILES = 64, MAX_PICKUPS = 64, MAX_CARTS = 24, MAX_PLACED = 24, MAX_DOORS = 32, SIM_PLAYERS = 4; constexpr f32 TICK = 1.f / 60.f;
constexpr u8 TEAM_LIQUIDATORS = 0, TEAM_PLAYERS = 1;

enum Buttons : u32 { BTN_FIRE = 1, BTN_ADS = 2, BTN_JUMP = 4, BTN_CROUCH = 8, BTN_SPRINT = 16, BTN_RELOAD = 32, BTN_USE = 64, BTN_MELEE = 128, BTN_FRAG = 256, BTN_CLAYMORE = 512, BTN_LIGHT = 1024, BTN_CALLIN_Q = 2048, BTN_CALLIN_E = 4096, BTN_WEAPON_1 = 8192, BTN_WEAPON_2 = 16384, BTN_WEAPON_NEXT = 32768, BTN_READY = 65536, BTN_PING = 131072, BTN_INSPECT = 262144, BTN_MEDKIT = 524288, BTN_SENTRY = 1048576, BTN_SMOKE = 2097152 };
struct PlayerCmd { f32 move_x = 0, move_y = 0, yaw = 0, pitch = 0; u32 down = 0, pressed = 0; f32 lean = 0; };      // move_y = forward; pressed = went down this tick; lean: -1 to the left, 1 to the right, only counts while he aims

enum class Stance : u8 { Stand, Crouch, Slide, Mantle, Downed, Dead, Climb };      // Climb: on a ladder, both hands on the rungs
enum class Act : u8 { None, Fire, Reload, ReloadEmpty, ShellIn, Cycle, Draw, Holster, Melee, Throw, Place, UseCallin, Medkit, Revive, Inspect, Use, PlaceSentry, ThrowSmoke };      // Place: act_t stands still at the start for as long as the key is held (see sim_place_spot), then it goes down
constexpr f32 LEAN_M = .46f, LEAN_DROP = .08f;              // round a corner: how far his eyes go to the side, and how much lower they are then
struct Player {
    bool active = false, connected = false; char name[24] = {}; u8 skin = 0; CharBody body; f32 yaw = 0, pitch = 0; Stance stance = Stance::Stand; f32 eye = 1.66f, lean = 0;      // lean: -1..1, head and shoulders out to the left or to the right, the feet stay
    f32 health = PLAYER_HP, plate_hp = 0, stamina = 1, bleed = 0, since_hurt = 99; u8 plates = 0; bool second_wind = false; u8 medkits = 0;
    WeaponSlot weapons[2]; u8 cur = 0; f32 ads = 0, spin = 0; Act act = Act::None; f32 act_t = 0, act_len = 0; f32 next_shot = 0, bloom = 0, recoil_p = 0, recoil_y = 0; u16 shot_seq = 0; bool chambered = true;
    u8 frags = 2, claymores = 0; f32 cook = 0; CallinId callins[2] = {CallinId::None, CallinId::None}; bool marking = false; vec3 mark_pos;
    i32 money = START_MONEY, earned = 0; u16 kills = 0, headshots = 0, downs = 0, revives = 0; bool flashlight = false; f32 drink_t = 0; i8 cart = -1; i8 reviving = -1; f32 revive_t = 0, use_t = 0; i16 use_target = -1; bool ready = false;
    f32 step_phase = 0; vec3 mantle_from, mantle_to; f32 spawn_protect = 0;
    u8 loadout_seq = 0, spawn_seq = 0;                      // raised by the host when it changes the weapons / puts the player somewhere; the owner's machine then takes over the host's weapons / position
    f32 redeem = 0; u8 falls = 0;                           // down: 0..1, how much of the kills is done that bring him back up; how often he has gone down in this wave, see stand_kills(). The host counts it
    f32 shield = 0;                                         // a riot shield taken from the floor: what it can still take (up to SHIELD_HP), 0 = he has none. The host owns it
    u8 sentries = 0;                                        // sentry guns he carries, folded
    u8 smokes = 1;                                          // smoke bombs: everybody starts with one
    WeaponSlot backup{WeaponId::StockingStuffer, 0, 0, 15, 45};   // last-stand pistol, in hand while downed when the current slot holds no one-handed gun
    bool last_stand() const { const WeaponSlot& w = weapons[cur]; return stance == Stance::Downed && (w.id == WeaponId::None || wdef(w.id).two_handed || w.mag + w.reserve == 0); }
    WeaponSlot& held() { return last_stand() ? backup : weapons[cur]; } const WeaponSlot& held() const { return last_stand() ? backup : weapons[cur]; }   // the gun in the player's hands
    vec3 eye_pos() const { return body.pos + vec3{std::cos(yaw) * lean * LEAN_M, eye - LEAN_DROP * lean * lean, -std::sin(yaw) * lean * LEAN_M}; } vec3 look() const { return dir_from_yaw_pitch(yaw, pitch); } bool alive() const { return active && stance != Stance::Dead; } bool can_fight() const { return alive() && stance != Stance::Downed; }
};
// Units: yaw/pitch = where the gun points, recoil already included (recoil_p, recoil_y = that part, radians; a camera that uses fresher mouse angles adds them itself). ads, stamina, battery, use_t, revive_t = 0..1.
// bloom in degrees. act_t, act_len, next_shot, bleed, drink_t, cook, spawn_protect in seconds (cook > 0 while a live frag is in the hand). plate_hp = all plates together, 0..100; plates = how many segments are not empty.
// use_target = what F is held on (codes of sim_use_target), use_t its progress. revive_t: for the helper (reviving >= 0) and for the downed player. step_phase 0..2, feet land at 0 and 1. cart = index of the cart being pushed.
// The shield stands on the floor in front of him while he crouches and stops what comes from there; both hands stay on the gun. Otherwise it hangs on his back and covers that.
inline bool shield_up(const Player& p) { return p.shield > 0 && p.stance == Stance::Crouch; }
enum class EState : u8 { None, Rappel, Idle, Move, Cover, Aim, Fire, Reload, Throw, Melee, Leap, Stagger, Vault, Knocked, Booting, Dying, Dead, Fallen };   // Knocked: robot dog waiting to be rebooted. Fallen: a leg gave way: down within .45 s, and at LAME_AT_S he is somebody who fights on from the floor (EF_LAME). He does not shoot in that time
constexpr f32 FALL_DOWN_S = .45f, LAME_AT_S = 1.15f;
struct Enemy {
    u16 id = 0; EnemyType type = EnemyType::Looter; u8 team = TEAM_LIQUIDATORS, look = 0; EState state = EState::None; f32 state_t = 0; vec3 pos, vel; f32 yaw = 0, aim_yaw = 0, aim_pitch = 0; f32 hp = 0, hp_max = 0, armor = 0; u8 flags = 0; WeaponId gun = WeaponId::None; i8 owner = -1; u16 shot_seq = 0; u8 hit_seq = 0, hit_part = 0; vec3 hit_dir; f32 rope_y = 0;
    i8 goal = -1;                                           // saboteur: the circuit whose panel it is heading for
    i8 door = -1;                                           // the entrance (index into Sim::doors) it was sent to when it arrived outside, -1 once it is through or has no need for one. Chosen by the rules, so that a crowd spreads over all openings; the way there: sim_door_flow()
    u16 rounds = 0;                                         // sentry gun: rounds it has left. Attack helicopter: men who still sit in it
    bool active() const { return state != EState::None; } bool alive() const { return state != EState::None && state != EState::Dying && state != EState::Dead; }
    bool hostile() const { return alive() && team == TEAM_LIQUIDATORS && state != EState::Knocked && state != EState::Booting; }   // counts for the wave
};
// rope_y = height above the landing spot while in Rappel; id is never reused within a match, the array index is
enum EnemyFlags : u8 { EF_LIGHT_ON = 1, EF_CROUCH = 2, EF_SHIELD_UP = 4, EF_LASER = 8, EF_SEEN = 16, EF_SABOTEUR = 32, EF_MENDED = 64, EF_BOMB = 128, EF_NOBODY = EF_CROUCH, EF_LAME = EF_MENDED };   // EF_SEEN: shown on the map; EF_SABOTEUR: heading for a breaker panel with a toolbox; EF_NOBODY: a helicopter that has not found anybody for a while; EF_MENDED: a robot dog that has been started again once. The next time it stays broken. EF_BOMB: see below
// A bomb. From wave 6 on some of every class wear one, only the looters never do. They look and fight like the others; once such a one is dead it beeps for BOMB_BEEP_S and blows up. A drone that carries one is a kamikaze: it dives at you.
inline bool wears_bomb(const Enemy& e) { return (e.flags & EF_BOMB) && e.type != EnemyType::Drone; }
inline bool dives(const Enemy& e) { return (e.flags & EF_BOMB) && e.type == EnemyType::Drone; }
// A looter that carries one is a Maniac: no gun. He knows where you are, runs faster than anybody else, and pulls the cord next to you.
inline bool rushes(const Enemy& e) { return (e.flags & EF_BOMB) && e.type == EnemyType::Looter; }
inline f32 maniac_rate(EState st, f32 near) { return st == EState::Throw ? 14.f : 2.2f + 5.5f * clampf(1.f - near / 16.f, 0.f, 1.f); }      // beeps and blinks per second while he runs
inline f32 bomb_age(const Enemy& e) { return e.rounds ? BOMB_BEEP_S - (f32)e.rounds / 60.f : 0.f; }      // so many seconds has the charge of a body been counting. `rounds` are the ticks that are left
inline bool bomb_lit(const Enemy& e) { const f32 k = bomb_beeps(bomb_age(e)); return wears_bomb(e) && e.state == EState::Dying && k - (f32)(int)k < .45f; }      // the lamp on it is lit while it beeps
constexpr f32 LOCK_S = .9f;                                 // a kamikaze that has found somebody hangs still for so long, whines up, and then it dives (state Aim, then Leap)
inline f32 dive_rate(EState st, f32 far) { const f32 k = 1.f - far / 16.f; return st == EState::Leap ? 7.f + 9.f * (k < 0 ? 0.f : k > 1 ? 1.f : k) : st == EState::Aim ? 5.f : 1.3f; }      // how often in a second it beeps and blinks: `far` is the way to the nearest player
enum HitPart : u8 { HIT_BODY, HIT_HEAD, HIT_LIMB, HIT_SHIELD, HIT_WEAK, HIT_LEG };      // LIMB: arms. WEAK: battery, ammo drum, engine: takes more
struct HitShape { vec3 a, b; f32 r; HitPart part; };        // capsules in world space
int enemy_hit_shapes(const Enemy& e, HitShape out[8]);
enum class ProjKind : u8 { None, Frag, Bolt, Dart, MortarShell, Bomb, SmokeCan, Rocket, SmallRocket, TankShell };
struct Projectile { ProjKind kind = ProjKind::None; i8 owner = -1; ThrowBody body; f32 fuse = 0; u16 id = 0; f32 damage = 0; bool stuck = false; i16 stuck_to = -1; };
enum class PickupKind : u8 { None, Ammo, Cash, Drink, Battery, Plate, Medicine, Bolt, Gun, Shield };
struct Pickup { PickupKind kind = PickupKind::None; vec3 pos; u16 amount = 0; f32 ttl = 0; u16 id = 0; WeaponSlot gun; };                               // gun: what lies there when kind is Gun. Shield: amount = what it can still take
// A gun on the floor. Dropped by a dead enemy (ATT_FOUND and nothing screwed on): whoever carries the same one walks over it and has the rounds in it, everybody else can pick it up with F.
// Put down by a player: only with F, so that nobody turns a friend's tuned rifle into ammo by running past.
inline bool sim_gun_is_ammo(const WeaponSlot& w) { return w.id != WeaponId::None && w.tier == 0 && w.attach == ATT_FOUND && (int)w.reserve <= wdef(w.id).mag; }
// He has the same kind: he may trade it only for one with more work in it, that is a higher Tune-Up, or more parts at the same one. From any other one he takes the rounds by holding F, and the gun stays there.
inline int sim_gun_parts(const WeaponSlot& w) { int n = 0; for (u32 a = w.attach & ~(u32)ATT_FOUND; a; a &= a - 1) n++; return n; }
inline bool sim_gun_is_worth(const WeaponSlot& w, const WeaponSlot& mine) { return !sim_gun_is_ammo(w) && (w.tier > mine.tier || (w.tier == mine.tier && sim_gun_parts(w) > sim_gun_parts(mine))); }
inline int sim_gun_rounds(const WeaponSlot& w, const WeaponSlot& mine) { return sim_gun_is_ammo(w) || sim_gun_is_worth(w, mine) ? 0 : std::max(0, std::min((int)w.mag + (int)w.reserve, weapon_reserve_max(mine) - (int)mine.reserve)); }
inline f32 sim_gun_lies_for(const WeaponSlot& w) { return sim_gun_is_ammo(w) ? 30.f : 90.f; }
struct Cart { bool active = false; CartBody body; i8 pushed_by = -1; u8 cargo = 0; u8 claymores = 0; f32 hp = 100; };    // cargo: which junk is inside (cosmetic)
struct Placed { bool active = false; u16 id = 0; i8 owner = -1; vec3 pos; f32 yaw = 0; i8 cart = -1; f32 arm = 0; };        // claymore on the floor or riding in a cart
struct Interact { enum Kind : u8 { GunLaptop, TechLaptop, ArmorCounter, TuneUpBench, Atm, Claw, Breaker, Medicine, Vending, DoorCrate, ServiceDesk } kind; vec3 pos; f32 yaw = 0; u8 zone = 0; u8 circuit = NO_CIRCUIT; bool available = true; f32 cooldown = 0; };   // Breaker: circuit = the one it resets; terminals: available goes false while their circuit is off. cooldown = seconds until a vending machine or medicine shelf has something again. ServiceDesk = Customer Service in the center (marker buy_station), ArmorCounter = pharmacy counter
// Doors in the outer walls and inside, from the `door` markers of the map (same order, the first MAX_DOORS). kind 0: sliding glass door, opens by itself for anybody near and never blocks. kind 1: steel swing door with a push bar, closed at
// the start: then it is a solid box for bodies, bullets and eyes. An enemy who reaches it or a player who walks into it (or presses F) opens it; it stays open for the fight and closes in the break when nobody is within 3 m. kind 2: roll-up door, fixed, `height` = free height below it.
enum DoorKind : u8 { DOOR_GLASS, DOOR_STEEL, DOOR_ROLLUP };
struct DoorState { vec3 pos; f32 yaw = 0, width = 1, height = 2.2f; u8 kind = 0; bool want_open = false; f32 open = 0, ring = 0; bool inward = false; };     // pos = middle of the opening on the floor, yaw looks out of the store. open: 0 closed .. 1 open, follows want_open on every machine. ring: seconds the alarm bell still rings. inward: the steel leaves swing into the store because somebody came from outside; every machine finds out by itself, nothing to replicate
struct ZoneLight { f32 level = 1, target = 1; u8 mode = 0; f32 mode_t = 0; };                                                // mode: 0 steady, 1 flicker, 2 dying, 3 off
// Power: four breaker panels in fixed places, each feeding about a quarter of the store. A dead circuit also shuts the terminals in its zones.
constexpr int CIRCUITS = 4; enum class CircuitState : u8 { On, Failing, Off };
struct Circuit { CircuitState state = CircuitState::On; f32 t = 0, cut = 0; };                                              // Failing: lights flicker for 8 s before they die; cut: a saboteur's progress 0..1
constexpr u8 ZONE_CIRCUIT[(int)Zone::COUNT] = {0, 0, 3, 1, 1, 1, 3, 2, 2, 3, 0, NO_CIRCUIT};                                 // 0 Dock panel: Electronics, Home, Dock | 1 Auto panel: Toys, Auto, Center | 2 Grocery panel: Grocery, Checkout + Entrance | 3 Garden panel: Garden, Apparel, Pharmacy
struct ActiveCallin { CallinId id = CallinId::None; i8 owner = -1; vec3 pos; f32 yaw = 0, t = 0; u8 step = 0; };
struct SmokeCloud { vec3 pos; f32 t = 0, life = 0, radius = 0; bool gas = false; };
enum class Phase : u8 { Lobby, Prep, Fight, Victory, Defeat };
struct WaveState { Phase phase = Phase::Lobby; int number = 0; f32 timer = 0, elapsed = 0, in_store = 0; int to_spawn = 0, alive = 0, killed = 0, total = 0; bool blackout = false; f32 blackout_t = 0; bool flash_sale = false, flash_sale_next = false; u8 votes_stay = 0, votes_leave = 0; bool over = false; };   // blackout_t < 0: the street power is cut, no breaker works for that many seconds more. From 0 on: seconds since it began
// number: the wave being fought; in Prep the wave that comes NEXT (so wave_def(number, players) is always the right title). timer: seconds left in Prep and Victory. elapsed: seconds since the phase began. in_store: seconds since the match began, stands still when it is over; guests get whole seconds. Enemies left = to_spawn + alive.
// Victory is the long break after the last wave of a shift: shops stay open, players vote (Request Ready: arg 1 = stay, 2 = leave with the win). over = the match has ended (defeat, or everyone chose to leave): show the final screen.

// Things that happened this tick, for effects, sound, HUD and other players. Sent to every machine.
enum class Ev : u8 { None, PlayerShot, EnemyShot, Impact, BloodHit, ArmorHit, ShieldHit, Explosion, Kill, PlayerHurt, PlayerDown, PlayerRevived, PlayerDead, Reload, Melee, Throw, Bounce, PickupTaken, Money, Purchase, Denied, Sold, Tuned, WaveStart, WaveClear, Blackout, CircuitFailing, CircuitOff, CircuitOn, SaboteurSpotted, FlashSale, LightPop, SkylightBreak, RopeDrop, Heli, CallinStart, MortarFall, ClaymoreArm, ClaymoreBoom, CartGrab, CartHit, DogBark, DogBite, RoboKnocked, RoboBoot, DroneDown, Footstep, Land, Slide, Drink, Medkit, Ping, ClawResult, VendorUse, EnemyVoice, PlateBreak, SmokePop, Lightning, GlassBreak, Announce, DryFire, PlayerSpawn, Vote, DoorOpen, CarAlarm, PowerReady, ShieldBlock, ShieldBreak, VehicleDown, TankShot, SentryEmpty, Tracked };
struct SimEvent { Ev type = Ev::None; i16 a = -1, b = -1; u32 c = 0; vec3 pos, dir; f32 f = 0; };
// What the fields mean. Not listed = not used. pos = where it happened (Announce, Vote, WaveStart, WaveClear, Blackout and FlashSale have no place).
//   Shooting: PlayerShot a=player b=WeaponId c=attach|tier<<16 pos=muzzle dir=direction f=distance to the first hit (one per trigger pull; every pellet adds its own Impact or hit event) | EnemyShot a=enemy id, -1 = gunship b=WeaponId dir f=distance
//     Impact a=player or -1 c=Surface dir=surface normal | GlassBreak a=player, -1 = enemy or blast c=collision box dir=normal: a pane bursts, once | DryFire a=player b=WeaponId | Reload a=player b=0 mag out, 1 mag in, 2 bolt or pump, 3 one shell, 4 stopped early c=WeaponId
//     Melee a=player b=0 swing, 1 hit someone, 2 hit a wall | Throw a=player, -1 = an enemy's smoke can b=ProjKind dir | Bounce a=projectile id b=ProjKind c=Surface dir=normal f=speed | Explosion a=player or -1 c=Boom f=radius dir=the way a claymore blows, else nothing
//   Hits on enemies: BloodHit/ArmorHit/ShieldHit a=enemy id b=HitPart c=player who hit (NOBODY = none) dir f=damage: draw the hit marker when c is you | Kill a=player or -1 b=enemy id c=type|part<<8|WeaponId<<16 dir f=damage of the last hit
//   Players: PlayerHurt a=player b=enemy id or -1 pos=where it came from dir=from the player's eyes toward that place f=damage | PlateBreak a | ShieldBlock a=player b=enemy id or -1 (a blast) c=percent of the shield that is left pos=where it came from dir f=damage it took | ShieldBreak a: that was its last | PlayerDown a | PlayerRevived a b=helper or -1 | PlayerDead a | PlayerSpawn a f=yaw
//     Footstep a=player b=foot c=Surface f=loudness 0..1 | Land a=player c=Surface f=speed | Slide a dir | Drink a | Medkit a=player b=0 medkit, 1 medicine | Ping a=player b=enemy id or -1
//   Money and shops: Money a=player b=Pay c=amount, signed (cast to i32) | PickupTaken a=player b=PickupKind c=amount, or WeaponId for a gun he took into his hands (rounds out of a gun come as Ammo; f=WeaponId the rounds belong to, it may be the gun on his back) | Purchase a=player b=ItemKind c=arg f=price | Denied a=player b=Deny | Sold a=player b=WeaponId c=money | Tuned a=player b=WeaponId c=new tier
//     ClawResult a=player b=WeaponId c=attach|tier<<16: known at once, handed over 3 s later | VendorUse a=player b=interact index
//   Waves: WaveStart a=wave c=enemies | WaveClear a=wave b=1 when the shift is won c=bonus | Vote a=player b=1 stay, 2 leave | Announce c=Line | FlashSale a=player who reset the last breaker | EnemyVoice a=enemy id b=Voice | DogBark a=enemy id | DogBite a=enemy id b=player
//   Power and weather: CircuitFailing/Off a=circuit | CircuitOn a=circuit b=player who fixed it | Blackout | SaboteurSpotted a=enemy id b=circuit | LightPop a=zone | Lightning f=strength
//   Doors and cars: DoorOpen a=door (index into Sim::doors) b=1 an enemy, 0 a player c=1 the bell starts ringing f=1 it swings open now, 0 it stood open and somebody came through (kind 2: rattle) | CarAlarm a=player or -1 pos=the car that was hit, it howls for 8 s
//   Through the roof: Heli f=seconds until the ropes | SkylightBreak a=skylight number | RopeDrop a=number of the rope_spawn marker b=skylight number pos=top of the rope f=height
//   Call-ins: CallinStart a=player b=CallinId dir | MortarFall a=player b=ProjKind (MortarShell, Bomb) pos=target f=seconds to impact | RoboKnocked a=enemy id | RoboBoot a=player b=enemy id c=0 rebooted, 1 swapped guns | DroneDown a=enemy id | SmokePop f=radius
//   Machines: VehicleDown a=enemy id b=EnemyType: it is lost, from here on it falls or burns | TankShot a=enemy id pos=muzzle dir f=distance | SentryEmpty a=enemy id: blows up 1.5 s later | Tracked a=enemy id b=player: a specialist has just found him with his scanner
//   Carts and claymores: CartGrab a=player b=cart c=0 taken, 1 shoved (dir, f=speed) | CartHit a=who pushed it last or -1 b=cart c=1 hit someone, 0 crashed dir f=speed | ClaymoreArm/ClaymoreBoom a=owner b=cart it rides in or -1
constexpr u32 NOBODY = 255;
enum class Boom : u8 { Frag, Claymore, Mortar, Airstrike, Dart, Drone, Rocket, SmallRocket, TankShell, Sentry, Wreck, Bomber, Dive };       // Explosion c, sim_explode kind
enum class Hurt : u8 { Bullet, Melee, Bolt, Blast, Cart, Fall };                                                             // HitClaim::kind and sim_hurt_enemy kind
enum class Pay : u8 { Other, Kill, Headshot, Knife, Assist, Breaker, WaveBonus, ShiftBonus, Pickup, Sale, Gift, Spent };     // Money b
enum class Voice : u8 { Alert, Attack, Reload, Pain, Death };                                                               // EnemyVoice b
enum class Deny : u8 { None, Money, TooFar, NoPower, Full, Owned, NotNow, NoTarget, SlotsFull, LastGun, WrongGun, Empty, Locked, NoRoom, NoSky, COUNT };
const char* deny_text(Deny d);                              // "Not enough money"
enum class Line : u8 { None, PrepStart, WaveStart, WaveClear, FewLeft, Failing0, Failing1, Failing2, Failing3, Dark0, Dark1, Dark2, Dark3, Blackout, PowerBack, FlashSale, Saboteur0, Saboteur1, Saboteur2, Saboteur3, SaboteurDown, Helicopter, Juggernaut, TeammateDown, Victory, Defeat, Airstrike, Gunship, LongBlackout, PowerReady, HeliAttack, HeliDrops, HeliDown, TankHere, TankDown, SentryEmpty, DogLost, DroneLost, COUNT };
const char* line_text(Line l);                              // subtitle for Announce, plain words

struct HitClaim { u8 player = 0; u16 enemy = 0; HitPart part = HIT_BODY; WeaponId weapon = WeaponId::None; f32 damage = 0; vec3 pos, dir; u8 kind = 0; };   // kind: 0 bullet, 1 melee, 2 bolt (enum Hurt)
struct AiWorld; struct AiWorldDeleter { void operator()(AiWorld*) const; };
// A ladder. foot: on the floor below, in the plane of the rungs; yaw: the way somebody looks who climbs it; height: from there to the floor above, which begins right behind the rungs.
struct Ladder { vec3 foot; f32 yaw = 0, height = 3, width = .5f; };
constexpr f32 RUNG = .30f, CLIMB_GAP = .10f;               // rungs lie at foot.y + RUNG, 2 x RUNG ... The middle of a climber's body is body.radius + CLIMB_GAP in front of them
struct HelperRule { u8 minutes = 0, tough = 1, power = 1, aim = 1; };   // minutes of fighting it stays, 0 = until somebody brings it down. tough, power, aim: 0 weak, 1 normal, 2 strong, 3 the most, see HELPER_TOUGH, HELPER_POWER and helper_hits() in rules.h
inline constexpr HelperRule HELPER_USUAL[3] = {{0, 2, 0, 3}, {0, 2, 0, 2}, {0, 1, 1, 1}};      // what a new player finds in the settings: drones and dogs take a lot and aim well, but hit softly. The way our first player has set them after 43 waves
struct Sim {
    bool host = true; u32 tick = 0; f64 time = 0; Rng rng; const MapData* map = nullptr; std::shared_ptr<NavGrid> nav;
    Player players[SIM_PLAYERS]; Enemy enemies[MAX_ENEMIES]; Projectile projectiles[MAX_PROJECTILES]; Pickup pickups[MAX_PICKUPS]; Cart carts[MAX_CARTS]; Placed placed[MAX_PLACED];
    DoorState doors[MAX_DOORS]; int door_count = 0; std::vector<Interact> interacts; std::vector<Ladder> ladders; ZoneLight zones[(int)Zone::COUNT]; Circuit circuits[CIRCUITS]; ActiveCallin callins[4]; SmokeCloud smokes[12]; WaveState wave; std::vector<u8> skylights_broken; f32 scan_t = 0, rain = .4f; u16 next_id = 1;
    u8 paused = 0; f32 back_in = 0; bool guests_pause = true;       // one bit for each player who has the menu open: then the world stands still for everybody, while the network goes on. back_in: seconds until it moves again, so that nobody is surprised
    Caps caps;                                              // chosen by the host, too: how many of everything each player may have
    HelperRule helper[3];                                   // chosen by the host for the players' own helpers: 0 the drones, 1 the robot dogs, 2 the sentry guns (they have no clock, only rounds)
    int first_wave = 1;                                     // chosen by the host before sim_start(): the match begins with this one, see start_open()
    u8 down_pick = 0; bool two_kills = true;                // chosen by the host: seconds a player has after falling down (0 = more with every wave, down_time()), and whether two kills bring him back up
    bool still() const { return paused || back_in > 0; }
    std::vector<SimEvent> events;                           // filled during a tick; the caller drains it
    std::vector<HitClaim> claims;                           // produced by player_tick; the host applies them, a client sends them
    CollisionWorld world;                                   // map statics + this tick's dynamics
    u32 map_state[16] = {};                                 // what a map has of its own and everybody must know: 0 to 7 blocks (game/blocks.h), the rest see game/map_rules.h. Travels only when it changes
    f32 power[CIRCUITS] = {1, 1, 1, 1};                     // see power_level(). Every machine moves it by itself
    std::unique_ptr<AiWorld, AiWorldDeleter> ai;            // host only
    std::shared_ptr<struct SimPriv> priv;                   // bookkeeping of the rules (outbox, spawn schedule, hold timers), made by sim_init; nobody else looks inside
    void emit(const SimEvent& e) { events.push_back(e); }
};
// ---- lifecycle (game/sim.cpp) ----
void sim_init(Sim& s, const MapData& map, u64 seed, bool host);
int  sim_add_player(Sim& s, const char* name, int slot = -1);   // host; returns slot or -1
void sim_remove_player(Sim& s, int pid);
void sim_start(Sim& s);                                     // leave the lobby, begin the first prep phase
int  player_count(const Sim& s);
f32  down_s(const Sim& s);                                  // seconds a player has who falls down now
// ---- per tick (60 Hz) ----
void player_tick(Sim& s, int pid, const PlayerCmd& cmd, f32 dt);   // run by the owner of that player only (game/player.cpp, game/weapons.cpp)
void sim_tick(Sim& s, f32 dt);                              // host only: waves, AI, projectiles, pickups, carts, lights, call-ins
void sim_apply_claims(Sim& s, std::span<const HitClaim> claims);   // host only: damage, money, kills
// ---- requests from players, executed by the host ----
struct Request { enum Kind : u8 { None, Buy, StartUse, StopUse, CallIn, Ready, ThrowFrag, PlaceClaymore, FireBolt, GrabCart, DropCart, ReviveTick, SwapGunToDog, Ping, SkipPrep, ShoveCart, SecondWind, UseMedkit, BreakSkylight, OpenDoor, HitCar, PlaceSentry, Pause, ThrowSmoke } kind = None; u8 shop = 0, item_kind = 0, slot = 2; u16 arg = 0; i16 target = -1; vec3 pos, dir; f32 f = 0; };
bool sim_request(Sim& s, int pid, const Request& r);        // returns false (and emits Denied) when not allowed
// Buy: slot=which of his guns it is for (0, 1; 2 = the one in his hands): ammo, parts, tune-ups, sales, and which one a new gun replaces when both places are taken. shop=ShopKind, item_kind=ItemKind, arg=ShopItem::arg, target=index of the terminal in interacts (-1 = nearest). SendCash: target=the teammate's player number (-1 = nearest), arg=dollars. The host works out the price itself.
// Pause: arg 1 = he has the menu open, 0 = he is back. Works in every phase but the lobby; in a public room only for the host (Sim::guests_pause).
// Ready: arg 1/0 = the ready key (Enter) is held or released in Prep; in Victory arg 1 = stay, 2 = leave with the win. CallIn: arg=slot 0/1, pos=marked spot. Everything else comes from player_tick, UI code never needs to build it.
// player_tick() pushes what it needs here; the host executes them right away, a client sends them
struct OutRequest { u8 pid; Request r; }; std::vector<OutRequest>& sim_outbox(Sim& s);
int  sim_use_target(const Sim& s, int pid, std::string* prompt = nullptr);   // index into interacts, or >=1000 cart, >=2000 player to revive, >=3000 robot dog, >=4000 pickup, >=5000 door; -1 none. prompt = "Hold F to restore power" (always the word F; show the bound key instead). Your own number + 2000 while downed = use Second Wind
bool interact_shop(const Interact& i, ShopKind& out);       // true when F opens a shop screen here (the app opens it when BTN_USE goes down and i.available)
f32  use_hold_time(const Sim& s, int use_target);           // seconds F must be held, 0 = opens at once
f32  player_spread(const Player& p);                        // radius of the shot cone in degrees right now, for the crosshair
f32  weapon_zoom(const WeaponSlot& w);                      // magnification when fully aimed, sights included (1 = none)
f32  player_zoom(const Player& p);                          // 1 at the hip .. weapon_zoom when p.ads reaches 1
// ---- helpers used by AI and call-ins ----
void sim_hurt_player(Sim& s, int pid, f32 damage, vec3 from, int enemy_id); void sim_hurt_enemy(Sim& s, Enemy& e, f32 damage, HitPart part, vec3 pos, vec3 dir, int pid, WeaponId weapon, u8 kind);
void sim_explode(Sim& s, vec3 pos, f32 radius, f32 damage, int pid, u8 kind, vec3 way = {}); void sim_noise(Sim& s, vec3 pos, f32 radius, int pid); void sim_money(Sim& s, int pid, int amount, int reason);
int  sim_drop_pickup(Sim& s, PickupKind k, vec3 pos, int amount); int sim_drop_gun(Sim& s, const WeaponSlot& w, vec3 pos); int sim_throw(Sim& s, ProjKind k, vec3 pos, vec3 vel, int owner, f32 fuse, f32 damage);
f32  sim_stray_bullet(Sim& s, vec3 from, vec3 dir, f32 far);   // what a bullet that no player fired does to the store on its way: marks, panes that burst, a car that howls. Goes through thin things. Returns how far it got: less than `far` = something solid stopped it. Hits on people are the caller's business
void sim_pane_gone(Sim& s, i32 box);                         // for a client that is told about a GlassBreak: this pane has burst, its own bullets must not burst it again
std::span<const i32> sim_panes_gone(const Sim& s);          // every pane that has burst in this match (index in world.statics), to draw the hole. Right on every machine, also for somebody who joined late; empty again in a new match
bool sim_sight(const Sim& s, vec3 a, vec3 b);               // walls, smoke, and low cover when the line passes through it (so crouching behind a counter hides you)
// Black spots: in a dead part of the store two patches per circuit are pitch black. They creep through the aisles, fade, and come back somewhere else in the same departments. Nothing is stored or sent:
// everybody works them out from the clock, the circuits and the map, so all players and the enemies agree. black: 0..1, full in the inner half, gone at `radius`; 0 = this one is not there now.
constexpr int BLACK_SPOTS = CIRCUITS * 2; struct BlackSpot { vec3 pos; f32 radius = 0, black = 0, lo = -1e9f, hi = 1e9f; };      // lo, hi: only between these heights, so that it does not reach through a floor into the deck above
void sim_black_spots(const Sim& s, BlackSpot (&out)[BLACK_SPOTS]);
f32  sim_blackness(const Sim& s, vec3 pos);                 // how deep inside a black spot this place is, 0..1. zone_light_level and sim_exposure already include it
// What has to be done before the wave can end, as long as it lasts: shown at the top of the screen, and marked on the map. text = nullptr: nothing special.
struct Objective { const char *text = nullptr, *why = nullptr; int left = 0; struct Machine { u16 id = 0; EnemyType type = EnemyType::AttackHeli; vec3 pos; f32 health = 0; } at[4]; int count = 0; bool go = false; };      // why: a second line that says what happens until then, nullptr = none. go: that line is something to do, so it stays. left: how many machines are still to destroy. health 0..1
Objective sim_objective(const Sim& s);
// Where the claymore or the sentry gun in his hands would go right now. False: no room here. cart: it goes into this shopping cart (claymores only), else -1.
int sim_ladder_of(const Sim& s, const Player& p);            // index of the ladder he is on, -1: he does not climb. Works for every player on every computer
struct LadderNear { int index = -1; bool above = false; f32 dist = 9; };
LadderNear sim_ladder_near(const Sim& s, const Player& p);  // the ladder he could get on with his next steps: he looks at it from below, or stands above at its open edge. For the hint on the screen
bool sim_nobody_to_shoot(const Sim& s, int pid);          // he is down, and all that is left of the wave is a helicopter or a tank that he cannot see from there: no way to get his two kills. After a while he gets up by himself, as in a break
bool sim_place_spot(const Sim& s, int pid, vec3& pos, f32& yaw, int& cart); constexpr f32 PLACE_HOLD_S = .20f;      // while the key is held Player::act_t stands still here
bool sim_lost(const Sim& s);                                                                    // nobody is left, not even on the floor: the match ends in 2.5 s
inline bool sim_power_cut(const Sim& s) { return s.wave.blackout && s.wave.blackout_t < 0; }      // a long blackout: the panels are dead (red lamps) until this turns false (green lamps, Ev::PowerReady)
f32  power_level(const Sim& s, int circuit);                // how much of a circuit's power arrives, 1 to 0 and back. The same on every machine. Without a marker `power_time` it follows the switch at once; with one it fades, and everything that hangs on it winds down in its own way. A number that is no circuit: 1
f32  sim_hour(const Sim& s);                                 // the hour of the sky for card_hour(): follows the wave number, blended in the first 20 s of a wave. The same on every machine
f32  zone_light_level(const Sim& s, vec3 pos);              // 0 dark .. 1 lit, for AI vision
f32  sim_exposure(const Sim& s, int pid);                   // how far this player can be seen: 1 in a lit place or with the flashlight on, down to .4 in the dark without it and .24 in a black spot. Multiply EnemyDef::sight_m by it
int  sim_beam_on(const Sim& s, const Enemy& e);             // the player whose flashlight shines on this enemy, or on something right next to it, in a dark place; -1 = nobody. It should come and look
const NavGrid::Flow* sim_door_flow(Sim& s, int door);       // the way to an entrance from everywhere (made at first use, then kept), for NavGrid::flow_dir; nullptr = no such door
void sim_lights_tick(Sim& s, f32 dt);                       // moves Sim::zones toward what the circuits say (flicker included). sim_tick does this on the host; a client calls it once per frame for its mirror and gets the same flicker
// ---- AI (game/ai*.cpp), host only ----
void make_maniac(Sim& s, Enemy& e); void ai_init(Sim& s); void ai_tick(Sim& s, f32 dt); Enemy* ai_spawn(Sim& s, EnemyType t, vec3 pos, f32 yaw, int wave, bool rope = false); void ai_noise(Sim& s, vec3 pos, f32 radius, int pid); void ai_press(Sim& s, int pid, int rounds); void ai_on_hurt(Sim& s, Enemy& e, int pid, f32 damage);
Enemy* ai_spawn_ally(Sim& s, EnemyType t, vec3 pos, int owner, WeaponId gun);              // robot dog, patrol drone
WeaponSlot sim_ally_gun(const Sim& s, const Enemy& e);      // the gun a robot dog or drone of ours carries, with the tier and attachments it had when a player gave it away
// ai_spawn: pos = feet on the floor; with rope = true pos is the rope's top under the roof and the landing spot is straight below. The AI moves living enemies (all states but Knocked) and sets their state;
// dying, corpses, knocked-out robot dogs, drops, money and EF_SEEN are handled by the rules. It must take Enemy::vel as its own starting speed each tick, because carts and blasts push by changing it.
// ---- replication (game/replication.cpp) ----
void snap_write(const Sim& s, int for_player, ByteWriter& w); bool snap_read(Sim& mirror, int me, ByteReader& r);   // full world state, compact
void player_state_write(const Player& p, ByteWriter& w); bool player_state_read(Player& p, ByteReader& r);           // owner -> everyone
void events_write(std::span<const SimEvent> e, ByteWriter& w); bool events_read(std::vector<SimEvent>& e, ByteReader& r);
void claims_write(std::span<const HitClaim> c, ByteWriter& w); bool claims_read(std::vector<HitClaim>& c, ByteReader& r); void request_write(const Request& q, ByteWriter& w); bool request_read(Request& q, ByteReader& r);
} // namespace bf
