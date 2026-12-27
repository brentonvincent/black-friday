// Black Friday - skeletal animation runtime. Pure CPU, no renderer dependency.
#pragma once
#include "core/math.h"
#include "asset/formats.h"
namespace bf {
struct BoneXf { quat r; vec3 t; };
struct Bone { std::string name; i32 parent = -1; BoneXf bind; mat4 inv_bind; };
struct Clip { std::string name; u32 frames = 0; f32 fps = 30, stride = 0; u32 flags = 0; std::vector<BoneXf> keys; f32 duration() const { return frames > 1 ? (frames - 1) / fps : 0.f; } };   // keys[frame * bones + bone]
struct Skeleton { std::string name; std::vector<Bone> bones; std::vector<Clip> clips; i32 find_bone(std::string_view n) const; i32 find_clip(std::string_view n) const; std::vector<mat4> bind_model; };   // parents always come before their children. find_* return -1 when missing, and every function below accepts -1 and does nothing (or gives the bind pose)
using Pose = std::vector<BoneXf>;                           // local transforms, one per bone
const Skeleton* skeleton_get(std::string_view name);        // "human", "dog", "robodog", "fparms"... loaded from anim/, cached. nullptr = no such file or damaged (logged once). Thread safe, like everything in this file
void skeleton_finish(Skeleton& s);                          // for a skeleton made in code: fills inv_bind and bind_model from the local bind poses

void pose_bind(const Skeleton& s, Pose& out);
void pose_sample(const Skeleton& s, i32 clip, f32 time, Pose& out);                       // loops when CLIP_LOOP, clamps otherwise
void pose_blend(Pose& a, const Pose& b, f32 w);                                           // a = lerp(a, b, w)
void pose_blend_masked(Pose& a, const Pose& b, f32 w, std::span<const f32> bone_mask);    // per-bone weight, e.g. upper body
void pose_add(Pose& a, const Pose& additive, f32 w);                                      // additive = pose_sample of a CLIP_ADDITIVE clip (fire_*, hit_*); w may be above 1 for stronger kicks
std::vector<f32> bone_mask_from(const Skeleton& s, std::string_view root_bone, f32 falloff_bones = 0);     // 1 for that bone and everything below it, 0 elsewhere. falloff_bones: the first bones ramp up to 1 so the seam bends softly
void pose_to_model(const Skeleton& s, const Pose& p, std::vector<mat4>& model);           // model-space bone matrices
void pose_to_model(const Skeleton& s, const Pose& p, std::vector<mat4>& model, i32 from);  // only `from` and what hangs on it, after changing its local pose
void model_to_skin(const Skeleton& s, const std::vector<mat4>& model, mat4* out);         // model * inv_bind, ready for FrameInput::bones
// Both solvers change the pose AND bring `model` up to date for everything below the changed bones. `target` and `pole` are model-space points: the elbow or knee bends toward the pole. Out of reach = straight arm toward the target.
// end_rot_model: wanted model-space rotation of the hand or foot; without it the end keeps its angle to the forearm. w = 0..1.
void ik_two_bone(const Skeleton& s, Pose& p, std::vector<mat4>& model, i32 upper, i32 mid, i32 end, vec3 target, vec3 pole, f32 w, const quat* end_rot_model = nullptr);
// Turns the chain (parent first, e.g. spine_01, spine_02, spine_03) so that the model-space direction from_dir of its last bone becomes to_dir. Every bone takes an equal share, yaw first, then pitch, so shoulders stay level.
void aim_chain(const Skeleton& s, Pose& p, std::vector<mat4>& model, std::span<const i32> bones, vec3 from_dir, vec3 to_dir, f32 w);

struct Spring { f32 x = 0, v = 0; void step(f32 target, f32 stiffness, f32 damping, f32 dt); };
struct Spring3 { vec3 x, v; void step(vec3 target, f32 stiffness, f32 damping, f32 dt); };      // exact solution, so any dt is stable. No overshoot when damping >= 2 * sqrt(stiffness)

// Changes from one clip to the next without playing both: whatever was shown last keeps its momentum and melts into the new motion. Every frame, after sampling: apply(pose, dt). When the clip changes: change(seconds) before that apply.
struct PoseInertia {
    void change(f32 seconds) { ask = seconds; } void apply(Pose& p, f32 dt); void reset() { *this = PoseInertia{}; }
    f32 ask = 0, left = 0, span = 1; Pose last, before; f32 last_dt = 0; struct Offset { vec3 r, r_v, t, t_v; }; std::vector<Offset> off;      // private
};

// Ragdoll: one rigid body per big bone, joints that stop where real ones do, and muscles that let go. Works for skeletons with the bone names of `human` and `dog`; for others `active` stays false (play a clip instead).
struct CollisionWorld;
struct Ragdoll { struct Node { i32 bone; vec3 p, prev; f32 radius, inv_mass; }; struct Link { u16 a, b; f32 rest, stiffness; }; std::vector<Node> nodes; std::vector<Link> links; bool active = false, asleep = false; f32 age = 0;       // node = the middle of a body part (prev = one step ago), link = joint between two of them
    f32 girth = 1;                                          // set before ragdoll_start: thickness of the body, about 1.2 for bulky suits
    vec3 center() const;                                    // middle of the body in the world, for culling and sounds
    // private to ragdoll.cpp
    struct Part { vec3 x; quat q; vec3 v, w, a, b, axis; f32 r, im, it, ia; vec3 mark_a, mark_b; }; struct Joint { u8 up, down; const void* def; vec3 ra, rb, hinge, dir; f32 side, give[6], quick[4]; quat keep; }; struct Pair { u8 a, b; f32 min; };
    struct Ball { u8 part; vec3 at; f32 r; vec3 good, n; f32 d; bool behind; }; struct Rider { u8 a, b; f32 mix; vec3 pa, pb; quat qa, qb; };
    struct Near { u32 user; vec3 at; f32 yaw; bool through, leans; }; Near near[8]; int nears = 0;              // the moving boxes around it
    std::vector<Part> parts; std::vector<Joint> joints; std::vector<Pair> pairs; std::vector<Ball> balls; std::vector<Rider> riders; f32 size = 1, still = 0, busy = 9; };
// Call once when the death clip hands over, or at once (better close to walls and shelves: a clip goes right through them). `world` = placement of the model, its origin is the spot where he stood; from there the first step finds out on which side of a wall each part belongs. velocity: how the body was moving. impulse in kg m/s at hit_pos: about 25 for a pistol, 50 rifle, 110 shotgun, 250 and more for explosions.
void ragdoll_start(Ragdoll& r, const Skeleton& s, const std::vector<mat4>& model, const mat4& world, vec3 velocity, vec3 hit_pos, vec3 impulse);
// Optional, right after ragdoll_start (then give that one no velocity): arms and legs keep the speed they had. `before` = the pose `seconds` earlier (one frame), world_before = its placement.
void ragdoll_motion(Ragdoll& r, const Skeleton& s, const std::vector<mat4>& before, const mat4& world_before, f32 seconds);
// Any dt, every frame; costs nothing once `asleep`. It lies on and against everything with COL_BLOCKS_MOVE, carts and closed doors too: when those move away it wakes up and falls on. A door that shuts on a body in the opening goes through it.
void ragdoll_step(Ragdoll& r, const CollisionWorld& w, f32 dt);
void ragdoll_push(Ragdoll& r, vec3 at, vec3 impulse, f32 reach = .3f);                     // shots and blasts that hit a body on the floor; wakes it
void ragdoll_pose(const Ragdoll& r, const Skeleton& s, const mat4& world, std::vector<mat4>& model);     // bone matrices relative to `world` (any placement will do). Exactly the start pose at age 0
} // namespace bf
