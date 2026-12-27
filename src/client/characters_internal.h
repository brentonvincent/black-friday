// Black Friday - shared by the characters*.cpp files only.
//   characters.cpp         who is there and what he is doing (read from Sim), smooth motion between ticks, bodies on the floor, drawing
//   characters_rig.cpp     the pose of one person: legs that walk on the real floor, layers for hips, chest, arms and head, both hands on the gun
//   characters_gear.cpp    outfits.json, guns with their moving parts and attachments, things in the hands
//   characters_ladder.cpp  hands and feet on a ladder
//   characters_shield.cpp  the riot shield a player took: on his back, on the floor in front of him, and on the floor to be picked up
//   characters_beasts.cpp  dog, robot dog, drone
//   characters_armor.cpp   the plates of the Juggernaut that break off
//   characters_hats.cpp    what a shot in the head takes off it
//   characters_shapes.cpp  tells the rules where bullets meet the body that was just drawn
#pragma once
#include "client/client.h"
#include "game/rules.h"
namespace bf::people {
// ---- the skeleton with its clips, looked up once ----
enum Bn : u8 { ROOT, PELVIS, SPINE1, SPINE2, CHEST, NECK, HEAD, CLAV_L, ARM_L, FORE_L, HAND_L, FINGERS_L, THUMB_L, CLAV_R, ARM_R, FORE_R, HAND_R, FINGERS_R, THUMB_R, THIGH_L, CALF_L, FOOT_L, TOE_L, THIGH_R, CALF_R, FOOT_R, TOE_R, WEAPON, PROP_L, BONES };
enum Cl : u8 { IDLE_RIFLE, IDLE_PISTOL, AIM_RIFLE, AIM_PISTOL, CROUCH_IDLE, SHIELD_IDLE, HEAVY_FIRE, RUN_PISTOL, FIRE_RIFLE, FIRE_PISTOL, JOLT_FRONT, JOLT_BACK, JOLT_HEAD, RELOAD_RIFLE, RELOAD_PISTOL, THROW, MELEE, STAGGER, VAULT, LAND, RAPPEL, POINT, SABOTAGE, USE,
    DOWNED_IDLE, DOWNED_CRAWL, REVIVE_HELPER, REVIVE_FRIEND, REVIVE_RISE, DEATH_F, DEATH_B, DEATH_SIDE, KICK, SLIDE, CLIMB, PHONE, MEDKIT, PLACE, BASH, COVER, GO_DOWN, THRUST_RIFLE, THRUST_PISTOL, THRUST_KNIFE, FALL_LEG_R, FALL_LEG_L, FALL_SHIELD_R, FALL_SHIELD_L, TUBE_AIM, TUBE_LOW, TUBE_LOAD, SPIN_AIM, SPIN_LOAD, PLACE_TALL, STAGGER_SHIELD, CLIPS };
inline bool loads_big(int clip) { return clip == RELOAD_RIFLE || clip == TUBE_LOAD || clip == SPIN_LOAD; }      // reloads for two hands, all three with the same moments: .42 the old one is out, 1.00 he has a new one, 1.52 it sits, 1.86 the bolt
enum Gt : u8 { WALK_F, WALK_B, WALK_L, WALK_R, RUN_F, RUN_B, SPRINT_F, CROUCH_F, CROUCH_B, HEAVY_F, SHIELD_F, CART_F, GAITS };
// Where a foot is: the point under the ankle when the foot stands flat (the "base"), the toe direction, how the foot is tilted, how the toes bend. In this form a foot on the floor has a fixed base from the heel's touch to the last push of the toes.
struct FootKey { vec3 base; f32 yaw = 0; quat tilt, toe; };
struct Gait { i32 clip = -1; f32 stride = 1, secs = 1, duty = .6f, heading = 0, middle[2] = {}; bool back = false; std::vector<FootKey> path[2]; quat chest; explicit operator bool() const { return clip >= 0; } };      // path: one step cycle, starting with the touchdown of that foot (0 right, 1 left). chest: its average turn
struct Rig {
    Skeleton sk; i32 b[BONES] = {}, clip[CLIPS] = {}; Gait gait[GAITS]; quat rest[BONES]; vec3 at[BONES];           // rest, at: the bind pose in the body's space
    f32 thigh = .43f, calf = .43f, sole = .1f; vec3 heel[2], ball[2], flat_heel[2], flat_ball[2]; f32 toe_out[2] = {};    // heel, ball: contact points as seen from the ankle; flat_*: the same from the base while the foot is flat and points ahead
    mat4 rifle_l, pistol_l; vec3 rifle_grip{0, .046f, -.285f}, pistol_grip{-.012f, -.012f, -.012f}, eye;  // the left hand as seen from the gun in the aiming clips, and where those guns have their `grip_l`. eye: the right one, as seen from the head bone
    struct Grasp { mat4 hand; vec3 at; quat fingers, thumb; bool own = false; } bar, iron; mat4 mag_hand;      // mag_hand: his left hand as seen from the magazine it brings in the clip. bar, iron: the same as rifle_l for a left hand that closes around something of its own: an upright grip under the gun (made with the bazooka), a handle on top of it (made with the Spin Cycle)
    BoneXf fist; mat4 on_back, in_belt; BoneXf in_hand[2];                // where a gun goes while he needs both hands: seen from the chest, and a pistol from the hips. in_hand: the gun as seen from the hand that holds it (0 long, 1 pistol). fist: the riot shield (its handle) as seen from the left hand
    f32 secs(int c) const { return clip[c] < 0 ? 0.f : sk.clips[(size_t)clip[c]].duration(); }
};
inline quat ry_free(f32 a) { return {0, std::sin(a * .5f), 0, std::cos(a * .5f)}; }      // a turn about the vertical
mat4 slung_gun(const Rig& r, const mat4& chest, vec3 muzzle, f32 floor, f32 thick = 0, int slot = 0);      // a big gun on his back. Sitting on the floor its muzzle pushes it up. thick: how much further out than a rifle it has to hang
const Rig* rig();                                           // nullptr when the person is missing: then nobody is drawn, everything else goes on

// ---- one moment of a clip, taken apart into layers. Hips, chest and head are turns away from the rest pose in the body's own space, so layers can be mixed without the shoulders inheriting the swing of the hips ----
struct Frame { quat hips, chest, head; vec3 at; BoneXf limb[BONES]; };
enum Part : u8 { LOWER = 1, UPPER = 2, WHOLE = 3 };
void frame_take(const Rig& r, int clip, f32 t, Frame& out);  // clip index of the skeleton; -1 = rest pose
void frame_mix(Frame& a, const Frame& b, f32 w, int parts = WHOLE);

// ---- what he should do right now ----
enum class Hold : u8 { Empty, Rifle, Pistol, Hip, Shield, Tube, Spin };      // Hip: the giants with their machine guns. Tube: a launcher on the right shoulder. Spin: the Spin Cycle low before the hip, the left hand on the handle on top
struct Ask {
    vec3 pos, vel; f32 lean = 0, face = 0, aim = 0, pitch = 0;        // where he stands, where the body points, where he looks and shoots
    Hold hold = Hold::Rifle; WeaponId gun = WeaponId::None; u16 attach = 0; f32 size = 1;
    bool crouch = false, air = false, aims = false, ready = false, player = false, big = false, cart = false;        // aims: gun at the shoulder and exactly on the line of fire. ready: gun up but below the eyes
    f32 ads = 1; bool low = false;                          // ads: 0 looks over the sights, 1 through them. low: a friend stands right in front of him, the gun points at the floor beside that friend
    int act = -1; f32 act_at = 0; bool whole = false;       // a clip on top (enum Cl) and its moment; whole: it moves the legs too and he stays where the clip has him
    f32 act_fade = .14f; bool left_free = false, right_free = false; f32 aim_keep = 0;      // which hands leave the gun; aim_keep: how much of the line of fire stays during the clip
    f32 open = 0, work = -1, feed = -1;                     // open: 0 the shield is in front of him, 1 at his left side. work: 0..1 pulling the pump or working the bolt. feed: 0..1 one shell from the belt into the tube
    f32 lid = 0, touch = 0;                                 // lid: 0 shut, 1 open: what a reload opens (the machine gun's cover, the revolver's cylinder; the crossbow's string: 1 = slack). touch: 1 = the left hand is on that cover
    f32 pull = 0, rack = 0; int rounds = -1;                // pull: the left hand is at the handle of the bolt (0..1), rack: how far it has pulled it. rounds: how many are in the gun (-1: as if full)
    f32 turn = 14;                                          // how fast his body may turn, in rad/s: somebody lying on the floor drags his legs around, he does not spin
    f32 step = -1;                                          // players: the step cycle of the rules (0..1), so feet land together with their sound
    vec3 cart_at; f32 cart_yaw = 0;                         // the cart in his hands
    f32 head = 0, head_low = 0;                             // how high above the floor the rules have the middle of his head, standing and crouched. 0: as high as the clip has it
    bool toolbox = false, detail = true; int far = 0;       // far: 0 near, 1 middle, 2 far or out of sight
    f32 stab = 0; bool stab_left = false;                   // the thrust with the knife. stab: how far that hand has left the gun and follows the clip (0..1). stab_left: the left hand does it
    bool climbs = false; Ladder rungs;                      // on this ladder (act is CLIMB then, but no clip is played)
    int slot = 0; f32 stow = -1; WeaponId spare = WeaponId::None; u16 spare_attach = 0;                     // slot: which of his two places for guns the one in his hands belongs to. stow: 0..1 while he changes guns: on its way to its hook (1) or from there. spare: the other gun, on his back or at his hip
    f32 shield = 0, guard = 0, back = .165f;                // a player's riot shield: how much of it is left (0..1, 0 = he has none), where he wants it (0 on his back, 1 on the floor in front of him), and how far behind his middle it hangs because of what he wears there
};
struct Leg {
    enum How : u8 { Down, Swing, Step } how = Down; vec3 at, off, from, bend, goal; f32 yaw = 0, off_yaw = 0, way = 0, left = 0, t = 0, len = .2f, floor = 0, floor_to = 0, rise = 0; quat tilt, toe, off_tilt; f32 off_pitch = 0, fix = 1, pull = 0; bool looked = false, flat = false, early = false; vec3 snap, land, up, late; f32 late_at = 1, over = 0, hump = 0, hump_at = .5f; bool steps = false, edged = false;      // on stairs. up: which way they go up and how steeply; edged: its place was fitted to the edge of a step; snap: how far aside it comes down so that it stands on a step and not across its edge; land: that place in the world, for a foot in the air; steps: it is on its way from one step to another; over: how much higher it swings to get over the edges. at: base in the world (y = height above the floor while it moves)
};
struct Grab { vec3 at, from, to; quat q, from_q; f32 t = 1, len = .15f, w = 0, shut = 1; int on = -1; bool rides = false; };      // one hand or foot on a ladder: where it is, and on its way (t 0..1) from where it was to what it holds on to next. w: how much of the limb the ladder has. shut: how far the hand is closed
// Stairs are steps for the feet and a ramp for the body (characters_ground.cpp).
constexpr f32 TREAD = .29f;                                 // how deep a step is (art/map/upper.py, RUN)
struct Ground {
    vec3 hill; f32 incline = 0, off = 0, level = -1e9f, last_y = 0, blind = 0;      // how steep the floor rises around him (meters per meter, toward x and z), how much of that he takes notice of (0..1), how far his body is above or below the step the rules have him on
    void feel(const CollisionWorld* w, vec3 pos, vec3 vel, bool ahead, bool fresh, bool lifted, f32 dt);      // ahead: look now, he is about to step up or down. lifted: in the air or on a ladder
};
bool stairs_at(const CollisionWorld& w, vec3 at, vec3& hill, f32& mid);      // which way the stairs go up here, and how steeply; mid: the floor right there
struct Person : Ground {
    bool fresh = true; f32 root = 0, phase = 0, go = 0, crouch = 0, aim = 0, ready = 0, act_w = 0, ads = 0, air = 0, sink = 0, drop = 0, act_t = 0, act_mix = 1, cart = 0, reach = 0, open = 0, fed = 0, carry = 0, burst = 0, fell = 0, bow = 0, line = 0, cut = 9, give = 0, dock = 0, clasp = 0, whole_at = 0, glance = 0, trot = 0, off_grip = 0, sling = 0, slung_yaw = 0, low = 0, aside = 0, tuck = 0, pace = 0, stab = 0; bool other_step = false, moving = false, turning = false, in_air = false, late = false; int act = -1, whole = -1; WeaponId gun_id = WeaponId::None; quat swing, slung_r; vec3 palm, slung_at; f32 w[GAITS] = {}, way[GAITS] = {};
    Leg leg[2]; vec3 at, vel, acc, shift, fit, leap; f32 travel = 0, clock = 0, old_travel = 0, duty = .6f, cycle = 1.4f, still = 0;
    Spring kick, climb, dip; Spring3 lean, flinch, jolt; f32 shot = 9, hurt = 9; int hurt_clip = JOLT_FRONT; f32 knee[2] = {}; PoseInertia flow; quat turned; Frame act_last, act_from;
    vec3 edge; f32 waits = 0; bool edged = false;           // stairs: a place on the edge of a step, whether there is one, and how much later he should put down his feet to meet the steps (parts of two steps)
    u8 treads = 0; Grab hold[4]; bool climbs = false, slides = false; f32 rise = 0, perch = 0, slid = 0, off_ladder = 9;      // hold: right hand, left hand, right foot, left foot. rise: how fast he goes up. perch: how high his hips are above his place. off_ladder: how long ago he let go
    mat4 spare, let_go; f32 let_go_t = 9, stowed = 9; bool has_spare = false; f32 room = 0; int slot = 0;                                             // spare: the other gun, in the world. room: how much further out the shield hangs because of a gun under it
    f32 guard = 0, grab = 0, stood = 0, apart = 0; Spring3 bang, tip; bool has_shield = false; mat4 shield;      // his riot shield: 0 on his back, 1 in front of him. grab: how much of his left hand is on its handle. stood: how high the floor is where it stands, apart: how far in front of him. bang, tip: a hit pushes and turns it. shield: its place in the world
    std::vector<mat4> model; mat4 x; f32 scale = 1; mat4 gun; vec3 muzzle; f32 slide = 0, turn = 0, lid = 0, touch = 0, pull = 0, rack = 0; bool has_gun = false;                                   // result: bones in the body's space, its place in the world, the gun in the world (never scaled) and how far its bolt or pump is back and turned (0..1), rack: the same for a bolt that his left hand pulls
};
void person_pose(const Rig& r, Person& p, const Ask& k, const CollisionWorld* w, f32 dt);
void ladder_frame(const Rig& r, Person& p, const Ask& k, Frame& f, f32 dt); void ladder_limbs(const Rig& r, Person& p, const Ask& k, Pose& pose, std::vector<mat4>& M, bool feet, f32 busy);      // characters_ladder.cpp
void person_shot(Person& p, WeaponId gun, bool big); void person_hit(Person& p, vec3 dir_world, int part, f32 yaw, u32 seed, bool big);
f32  cycle_length(f32 speed, bool crouch, bool back);       // meters covered by two steps
// ---- the riot shield of a player (characters_shield.cpp) ----
void shield_place(const Rig& r, Person& p, const Ask& k, const mat4& chest, const CollisionWorld* w, f32 dt);      // chest: that bone in the world. Fills shield, has_shield and grab
void shield_hit(Person& p, vec3 from, f32 damage);          // from: toward whoever hit it
void shields_clear();                                       // a new game: nothing lies on the floor yet
void shield_draw(const Sim& s, const View& v, Scene& out, const mat4& x, f32 left, u32 key, u32 flags);      // with its cracks and its lining. left: what it can still take (SHIELD_HP when it is new). Uses key to key + 2
void shield_breaks(const mat4& x, vec3 vel, u32 seed); void shield_bits_draw(const Sim& s, Scene& out); int shield_bits(bool* all_rest = nullptr);      // it falls apart into the four pieces that its owner sees as well
bool shield_from_hand(const Sim& s, vec3 at, mat4& x);      // characters.cpp: a Riot who has just died around here let go of his shield: where it is at this moment. From then on it belongs to whoever asked

// ---- outfits, guns, things ----
struct Outfit { MeshId mesh = 0; f32 girth = 1, lo = 1, hi = 1, head = 1; std::vector<vec4> tints; u64 lens = 0, led = 0, strip = 0, plate[3] = {}; i32 lamp_bone = -1; vec3 lamp_at; quat lamp_rot; explicit operator bool() const { return mesh != 0; } };
const Outfit& outfit_of(const char* look, u32 pick); const Outfit& outfit_enemy(EnemyType t, u32 pick, bool bomb = false); void red_lamp(Scene& out, vec3 at, f32 power, f32 size); const Outfit& outfit_player(int skin);
f32 outfit_scale(const Outfit& o, u32 pick); vec4 outfit_tint(const Outfit& o, u32 pick);
// ---- armor that breaks off (characters_armor.cpp) ----
int plates_left(const Enemy& e, f32& full);                 // layers of armor he still wears, 0 to 3
void plates_fall(const Outfit& o, int layer, const mat4& x, const std::vector<mat4>& model, vec4 tint, vec3 vel, vec3 push, u32 seed);
void plates_draw(const Sim& s, const View& v, Scene& out); void plates_clear(); int plates_lying(f32* lowest = nullptr, bool* all_rest = nullptr);
bool in_view(const Sim& s, const View& v, vec3 at);
// ---- one solid piece that flies, tumbles and comes to rest (characters_hats.cpp): a helmet, a part of a shield ----
struct Tumble { vec3 at, vel, spin, half; quat turn; f32 hard = 1, corner = .66f, still = 0, floor = 0; bool rests = false; };      // half: half its size along its own axes. hard: 1 steel, 0 wool and paper. corner: how far out its corners are, 1 = a box
void tumble(Tumble& h, const CollisionWorld& w, f32 dt);
// ---- what flies off a head when the shot that kills him goes there (characters_hats.cpp) ----
struct Bare { u8 how = 0; u64 gone = 0, shell = 0; };       // what it left on his shoulders. how: 0 = nothing came off. gone: parts of his mesh that are not there any more. shell: a part of which only the piece on his head is missing
Bare hat_off(const Outfit& o, const mat4& x, const std::vector<mat4>& model, vec4 tint, vec3 vel, vec3 from, f32 hard, u32 seed);
void bare_draw(Scene& out, const Bare& b, MeshId mesh, const mat4& x, const std::vector<mat4>& skin, vec3 neck, u32 key, vec4 tint, u64 gone);
void hats_draw(const Sim& s, const View& v, Scene& out); void hats_clear(); int hats_lying(f32* lowest = nullptr, bool* all_rest = nullptr);
struct Gun { MeshId whole = 0, body = 0, mag = 0, loader = 0; vec3 mag_at, muzzle{0, .07f, -.5f}, grip_l{0, .04f, -.28f}, eye{0, .146f, .182f}, bolt{0, .072f, .01f}, hinge{0, .106f, -.252f}, well; quat mag_rot; mat4 hold, push; f32 spread = 0; bool two_handed = true, pump = false, bolts = false, covered = false, any = false; enum Fore : u8 { Plain, Bar, Iron } fore = Plain; vec3 knob, handle{.060f, -.022f, .012f}; f32 rack = .07f, lifts = 65 * DEG, draws = .095f, lever = 0, breaks = 0, twin = 0, thick = 0, nearer = 0; bool spins = false; explicit operator bool() const { return any; } };      // fore: what his left hand holds, a plain fore-end or a grip of its own. knob: the handle of the bolt, where the left hand pulls it back by `rack` (0,0,0: nobody pulls). bolts: his right hand works the bolt after every shot, by its `handle` (as seen from the bolt): up by `lifts`, back by `draws`. lever: that hand swings a lever down around `hinge` instead, this far. breaks: how far the barrels drop around `hinge` to load. twin: two loaders side by side, this far from the middle. spins: its barrels turn. thick: how much more room it needs on his back. nearer: what goes into this tube is so much shorter than the rocket the clip was made for.
                                                            // any: such a gun exists (its mesh may be missing). covered: a cover on its hinge has to be opened before the box comes off. eye: where the eye looks through the sights. loader: comes in the hand in place of a magazine. well: where a magazine, box, bolt or loader goes in while he loads (the revolver: its open cylinder). hold: where the carbine's magazine would be in the axes of what this gun wants, on the way; push: the same at the well. So the hand holds a box from below, a flat magazine further down, a bolt like a stick. spread: how far the fingers open (0..1)
const Gun& gun_of(WeaponId id);
mat4 hook_of(const Rig& r, const std::vector<mat4>& M, WeaponId gun, int slot, f32 back, f32 floor);      // where this gun hangs while it is not in his hands, in the body's space: a long one on his back, a pistol at his hip. slot 0 and 1 have a hook each. back: as in Ask. floor: nothing hangs lower than that
constexpr f32 COVER_UP = -75.f * DEG; constexpr vec3 COVER_EDGE{-.034f, .014f, .15f};      // how far the machine gun's cover opens, and where the hand holds it, as seen from its hinge
constexpr vec3 CLIP_WELL_L{0, .010f, -.095f}, CLIP_WELL_S{0, -.045f, .008f}, CLIP_WELL_T{0, .122f, -.200f}, CLIP_WELL_H{0, .014f, -.149f};      // where the clips put a magazine: in the carbine, in the pistol, a rocket in the bazooka, a tub in the Spin Cycle
constexpr f32 STOW = 5.5f;                                 // how fast a gun goes to his back when he needs both hands for a ladder (ways a second)
constexpr vec3 FIST_L{.030f, .004f, -.076f};      // the middle of what his left fingers close around, in the axes of the hand: they point along its -Z, the thumb lies toward +Y
inline mat4 grip_of(const Gun& g, f32 dock) { return mat_trs(lerp(g.hold.pos(), g.push.pos(), dock), slerp(quat_from_mat(g.hold), quat_from_mat(g.push), dock)); }      // dock: 0 on the way, 1 at the well
void gun_draw(Scene& out, const mat4& x, WeaponId id, u16 attach, u32 key, u32 flags, f32 slide, f32 turn, const mat4* mag, f32 lid = 0, f32 whirl = 0, int rounds = -1);     // slide, turn, lid 0..1: how far the bolt or pump is back, and turned, and what a reload opens. mag: nullptr = seated, else its place in the world (all zero = gone). whirl: how far spinning barrels have turned. rounds: how many one can see in it (rockets, the belt; -1 = all)
MeshId thing(const char* name);                             // 0 when the file does not exist
void thing_is(const char* name, MeshId mesh);               // for tests: without a renderer there are no meshes, and nothing would be drawn in a hand
void gear_load();                                           // everything at once, so nothing has to be read in the middle of a fight

// ---- animals and machines ----
struct Beast : Ground { f32 paw[4] = {}; f32 t = 0, spin = 0, gait = 0, bank = 0, wag = 0; int clip = -1; PoseInertia flow; vec3 lean, vel; f32 shot = 9, hurt = 9, bite = 9; bool fresh = true; std::vector<mat4> model; mat4 x; };
struct Moving { vec3 pos, vel; f32 yaw = 0, aim = 0, pitch = 0; bool dead = false; f32 near = 1e9f; const CollisionWorld* world = nullptr; };      // world: only for those close enough to see their paws
bool dog_pose(const Skeleton& sk, Beast& b, const Enemy& e, const Moving& m, f32 dt, f64 time);
void robodog_draw(Scene& out, Beast& b, u32 id, const Enemy& e, const Moving& m); void drone_draw(Scene& out, Beast& b, u32 id, const Enemy& e, const Moving& m);
void show_shapes(const Enemy& e, const Person& p, const Outfit& w, bool shield); void show_shapes(const Enemy& e, const Beast& b);      // characters_shapes.cpp: where bullets meet what was just drawn. shield: he still has it in his hand
const Skeleton* dog_skeleton(); MeshId dog_mesh(); void dog_slack(const Skeleton& sk, std::vector<mat4>& model, f32 w); void dog_tips(Ragdoll& r, f32 way, f32 dt);

// For tests and films: what was drawn for this one in the last frame. nullptr = not there.
const Person* person_shown(bool enemy, int index); const Beast* beast_shown(int index); int bodies_on_floor(); bool body_lies(int i, vec3& at, vec3* up = nullptr); const Ragdoll* body_fall(int i); f64 cpu_ms();                              // cpu_ms: time of the last characters_draw
} // namespace bf::people
