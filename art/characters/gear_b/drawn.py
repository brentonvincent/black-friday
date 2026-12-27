"""gear_b: how deep do arms and legs of Heavy and Juggernaut lie in their armor, in the poses the GAME draws (clash.py looks at the raw clips)? The character code of a build folder poses them, no window, no graphics card.
    ~/gen3d/.venv/bin/python -B art/characters/gear_b/drawn.py build/<you> [juggernaut,heavy] [walks,fires_standing ...] [--every 6]
The build folder must hold test_client_characters. Two minutes for everything, 20 s for one scene. For every limb: the shortest way of its deepest point out of the torso, and how much of its surface (all layers) is deeper than 2 and 4 cm in the worst pose.
What already lies inside in the rest pose (a sleeve below a shoulder cap) does not count. Padding on padding: 2 to 4 cm look like a hug, an arm that is mostly deeper than 4 cm has vanished."""
import os, subprocess, sys, numpy as np, numba as nb
import look as L, clash as C
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
CPP = r'''
#include "test_client_characters_kit.h"
#include "anim/anim.h"
int main(int, char** argv) {
    start_data(); if (!rig()) return 1; static Stage st; st.open("test"); const Skeleton& sk = rig()->sk; std::FILE* f = std::fopen(argv[1], "wb");
    std::printf("bones"); for (const Bone& b : sk.bones) std::printf(" %s", b.name.c_str()); std::puts("");
    struct Do { const char* n; EState s; f32 len, v, way, pitch, side; bool fires; };
    static const Do D[] = {{"stands", EState::Idle, 2, 0, 0, 0, 0, false}, {"fires_standing", EState::Fire, 2, 0, 0, 0, 0, true}, {"fires_up", EState::Fire, 1.2f, 0, 0, .45f, 0, true}, {"fires_down", EState::Fire, 1.2f, 0, 0, -.45f, 0, true}, {"fires_swinging", EState::Fire, 3, 0, 0, 0, .9f, true},
        {"walks", EState::Move, 2.4f, 1.25f, 0, 0, 0, false}, {"walks_firing", EState::Fire, 2.4f, 1.25f, 0, 0, 0, true}, {"walks_back_firing", EState::Fire, 2, 1.1f, PI, 0, 0, true}, {"walks_left_firing", EState::Fire, 2, 1.1f, PI * .5f, 0, 0, true}, {"walks_right_firing", EState::Fire, 2, 1.1f, -PI * .5f, 0, 0, true},
        {"staggers", EState::Stagger, 1.1f, 0, 0, 0, 0, false}, {"reloads", EState::Reload, 4.4f, 0, 0, 0, 0, false}};
    for (const EnemyType type : {EnemyType::Heavy, EnemyType::Juggernaut}) for (const Do& d : D) {
        st.begin(); st.foe(0, type, {}, 0); const bool stag = d.s == EState::Stagger; const f32 warm = stag ? .5f : 1.f;
        st.script = [&](Stage& s) {
            Enemy& e = s.s.enemies[0]; const f32 t = s.t - warm; const bool now = stag && t >= 0; if (d.v > 0) Stage::go(e, dir_from_yaw_pitch(d.way, 0) * d.v);
            e.state = stag && !now ? EState::Fire : d.s; e.state_t = now || d.s == EState::Reload ? std::max(0.f, t) : s.t; if (now) e.hit_dir = {0, 0, 1};
            e.aim_pitch = d.pitch; e.aim_yaw = d.side * std::sin(s.t * 2.1f); if ((d.fires || (stag && !now)) && s.s.tick % 7 == 0) e.shot_seq++;
        };
        const int skip = (int)(warm * 120), total = skip + (int)(d.len * 120); int kept = 0; std::vector<mat4> skin(sk.bones.size());
        for (int i = 0; i < total; i++) { st.frame(1 / 120.f); if (i < skip || (i - skip) % 4) continue; const Person* p = person_shown(true, 0); if (!p) return 1; model_to_skin(sk, p->model, skin.data()); std::fwrite(skin.data(), sizeof(mat4), skin.size(), f); kept++; }
        std::printf("%s %s %d\n", type == EnemyType::Heavy ? "heavy" : "juggernaut", d.n, kept);
    }
    std::fclose(f); return 0;
}
'''


def poses(build):
    """{(who, scene): [bone matrices, 30 a second]} as the character code of this build folder draws them."""
    B = os.path.join(ROOT, build); obj = "CMakeFiles/test_client_characters.dir/tests/test_client_characters.cpp.o"; src, out = os.path.join(B, "drawn_poses.cpp"), os.path.join(B, "drawn_poses"); open(src, "w").write(CPP); say = lambda goal: subprocess.run(["ninja", "-t", "commands", goal], cwd=B, capture_output=True, text=True, check=True).stdout.strip().split("\n")[-1]
    c = say(obj).replace(os.path.join(ROOT, "tests/test_client_characters.cpp"), src).replace(obj, "drawn_poses.o") + f" -I{ROOT}/tests"; l = say("test_client_characters").replace("-Wl,--dependency-file=CMakeFiles/test_client_characters.dir/link.d", "").replace(obj, "drawn_poses.o").replace("-o test_client_characters ", "-o drawn_poses ")
    for x in (c, l): subprocess.run(x, shell=True, cwd=B, check=True)
    t = subprocess.run([out, out + ".bin"], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=True).stdout.strip().split("\n"); bones = t[0].split()[1:]; K = np.fromfile(out + ".bin", np.float32).reshape(-1, len(bones), 4, 4).transpose(0, 1, 3, 2).astype(float)
    G = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]]); K = np.linalg.inv(G) @ K @ G; res = {}; n = 0          # the game has y up, Blender z
    for who, scene, k in (x.split() for x in t[1:]): res[who, scene] = [{b: K[i, j] @ np.asarray(L.R.REST[b]) for j, b in enumerate(bones) if b in L.R.REST} for i in range(n, n + int(k))]; n += int(k)
    for x in ("", ".cpp", ".o", ".o.d", ".bin"): os.path.exists(out + x) and os.remove(out + x)
    return res


@nb.njit(parallel=True, fastmath=True, cache=True)
def inside(Q, T):
    """How much of all directions the surface T covers around the points Q, seen from within: about 1 in the middle of a body, 0 outside (faces nobody can see are missing in the mesh, so it is never quite 1)."""
    out = np.zeros(len(Q))
    for i in nb.prange(len(Q)):
        s = 0.
        for j in range(len(T)):
            a0 = T[j, 0, 0] - Q[i, 0]; a1 = T[j, 0, 1] - Q[i, 1]; a2 = T[j, 0, 2] - Q[i, 2]; b0 = T[j, 1, 0] - Q[i, 0]; b1 = T[j, 1, 1] - Q[i, 1]; b2 = T[j, 1, 2] - Q[i, 2]; c0 = T[j, 2, 0] - Q[i, 0]; c1 = T[j, 2, 1] - Q[i, 1]; c2 = T[j, 2, 2] - Q[i, 2]
            la = np.sqrt(a0 * a0 + a1 * a1 + a2 * a2); lb = np.sqrt(b0 * b0 + b1 * b1 + b2 * b2); lc = np.sqrt(c0 * c0 + c1 * c1 + c2 * c2)
            s += np.arctan2(a0 * (b1 * c2 - b2 * c1) + a1 * (b2 * c0 - b0 * c2) + a2 * (b0 * c1 - b1 * c0), la * lb * lc + (a0 * b0 + a1 * b1 + a2 * b2) * lc + (b0 * c0 + b1 * c1 + b2 * c2) * la + (c0 * a0 + c1 * a1 + c2 * a2) * lb)
        out[i] = s / (2 * np.pi)
    return out


@nb.njit(parallel=True, fastmath=True, cache=True)
def way_out(Q, T, D, far):
    """The shortest way from Q through all layers of T (second shortest of all directions, one may slip through a gap). Directions without any surface lead through an opening and do not count."""
    out = np.zeros(len(Q))
    for i in nb.prange(len(Q)):
        best = second = 9.
        for k in range(len(D)):
            last = 0.; d0 = D[k, 0]; d1 = D[k, 1]; d2 = D[k, 2]
            for j in range(len(T)):
                e0 = T[j, 1, 0] - T[j, 0, 0]; e1 = T[j, 1, 1] - T[j, 0, 1]; e2 = T[j, 1, 2] - T[j, 0, 2]; g0 = T[j, 2, 0] - T[j, 0, 0]; g1 = T[j, 2, 1] - T[j, 0, 1]; g2 = T[j, 2, 2] - T[j, 0, 2]; h0 = d1 * g2 - d2 * g1; h1 = d2 * g0 - d0 * g2; h2 = d0 * g1 - d1 * g0; det = e0 * h0 + e1 * h1 + e2 * h2
                if abs(det) < 1e-14: continue
                s0 = Q[i, 0] - T[j, 0, 0]; s1 = Q[i, 1] - T[j, 0, 1]; s2 = Q[i, 2] - T[j, 0, 2]; u = (s0 * h0 + s1 * h1 + s2 * h2) / det
                if u < 0 or u > 1: continue
                q0 = s1 * e2 - s2 * e1; q1 = s2 * e0 - s0 * e2; q2 = s0 * e1 - s1 * e0; v = (d0 * q0 + d1 * q1 + d2 * q2) / det
                if v < 0 or u + v > 1: continue
                t = (g0 * q0 + g1 * q1 + g2 * q2) / det
                if last < t < far: last = t
            if 0 < last < best: second, best = best, last
            elif 0 < last < second: second = last
        out[i] = second if second < 9 else 0.
    return out


def main():
    a = sys.argv[1:]; every = int(a.pop(a.index("--every") + 1)) if "--every" in a else 6; a = [x for x in a if x != "--every"]; nb.set_num_threads(min(4, nb.get_num_threads())); P_ = poses(a[0]); who = a[1].split(",") if len(a) > 1 else ["juggernaut", "heavy"]; only = a[2].split(",") if len(a) > 2 else None
    k = np.arange(60) + .5; z = 1 - 2 * k / 60; w = k * 2.399963; s = np.sqrt(1 - z * z); D = np.stack([np.cos(w) * s, np.sin(w) * s, z], 1)
    for n in who:
        m = L.load(f"fit_{n}_a"); g = C.groups(m); P, T = m["P"], m["T"]; body = T[g == "torso"]; limbs = {x: np.unique(T[g == x]) for x in ("upper arm l", "forearm l", "upper arm r", "forearm r", "thigh l", "thigh r")}; rest = {x: inside(P[v], P[body]) > .35 for x, v in limbs.items()}; share = np.zeros(len(P)); A = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) / 6; [np.add.at(share, T[:, i], A) for i in range(3)]
        for (x, scene), fr in P_.items():
            if x != n or only and scene not in only: continue
            worst = {}
            for i in range(0, len(fr), every):
                X = L.pose(m, fr[i])[0]; B = X[body]
                for l, v in limbs.items():
                    c = (inside(X[v], B) > .35) & ~rest[l]
                    if not c.any(): continue
                    d = way_out(X[v[c]], B, D, .30); r = worst.setdefault(l, [0., 0., 0., 0.]); r[0], r[1] = max((r[0], r[1]), (d.max(), i / 30)); r[2] = max(r[2], share[v[c]][d > .02].sum() * 1e4); r[3] = max(r[3], share[v[c]][d > .04].sum() * 1e4)
            print(f"[drawn] {n:10s} {scene:18s} " + ("; ".join(f"{l} {r[0] * 100:.0f} cm at {r[1]:.1f} s, {r[2]:.0f} cm2 deeper than 2 cm, {r[3]:.0f} than 4" for l, r in sorted(worst.items(), key=lambda q: -q[1][3]) if r[2] > 20) or "nothing deeper than 2 cm"), flush=True)


if __name__ == "__main__": main()
