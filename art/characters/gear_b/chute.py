"""gear_b: hangs the steel feed chute of the Heavy between his ammo crate and his gun, so that it bends well in every pose. Helper Python, processor only, about 20 seconds:
    ~/gen3d/.venv/bin/python -B art/characters/gear_b/chute.py        -> src/chute.npz (read by gear_b_looks.py)
The chute is skinned like everything else, with weights on four bones. This script searches the resting place and the weights of its middle line so that over all clips a heavy gunner uses it keeps its length, does not kink and
stays outside of legs, hip and arm. Its links are straight in the reference pose (heavy_walk)."""
import os, sys
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); sys.dont_write_bytecode = True
import anim_view as AV, base_rig as R
BONES = ["spine_03", "pelvis", "forearm_r", "weapon"]; CLIPS = dict(heavy_walk=(8, 3.), heavy_fire=(5, 3.), idle_rifle=(4, 2.), aim_rifle=(2, .7), crouch_idle=(2, .7), hit_front=(3, .7), stagger=(5, 1.), run_f=(5, .7), death_f=(2, .15), death_b=(2, .15))
torch.set_num_threads(4); torch.manual_seed(1); T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32)


def poses():
    X, w, tag = [], [], []
    for c, (n, k) in CLIPS.items():
        try: fr, _ = AV.clip_from_file(c)
        except Exception as e: print("[chute] no clip", c, e); continue
        for i in np.linspace(0, len(fr) - 1, n + 1)[:-1].astype(int): X.append(fr[i]); w.append(k / n); tag.append((c, int(i)))
    return X, np.array(w), tag


def main(out0, dir0, gun1, gdir1, L=.66, N=14, step=.0235):
    """out0 / dir0: outlet of the crate in bind pose and its direction; gun1 / gdir1: feed mouth in the gun's own space (x right, y along the barrel, z up) and the direction in which the chute leaves it."""
    X, w, tag = poses(); rest = {b: R.REST[b] for b in BONES}; M = np.array([[x[b] @ np.linalg.inv(rest[b]) for b in BONES] for x in X]); M = T(M[:, :, :3]); Wt = T(w / w.sum()); G = R.REST["weapon"]
    p1 = (G @ np.array([*gun1, 1]))[:3]; d1 = G[:3, :3] @ np.array(gdir1, float); seg = L / (N - 1); A = T([out0, np.array(out0) + np.array(dir0) * seg]); B = T([p1 + d1 * seg, p1])
    joint = lambda a: T(np.array([x[a][:3, 3] for x in X])); caps = [(joint("thigh_r"), joint("calf_r"), .118), (joint("pelvis"), joint("spine_02"), .205), (joint("forearm_r"), joint("hand_r"), .080), (joint("upperarm_r"), joint("forearm_r"), .095), (joint("thigh_l"), joint("calf_l"), .118)]
    t = torch.linspace(0, 1, N)[2:-2]; P0 = T(out0) * (1 - t[:, None]) + T(p1) * t[:, None] + T((.10, 0, -.10)) * (4 * t * (1 - t))[:, None]; P = P0.clone().requires_grad_(True); lg = torch.stack([3 - 6 * t, 1.5 - 5 * (t - .4).abs(), 1.5 - 5 * (t - .7).abs(), 6 * t - 3.6], 1).requires_grad_(True); opt = torch.optim.Adam([dict(params=[P], lr=.004), dict(params=[lg], lr=.06)]); end0, end1 = T([[1, 0, 0, 0]] * 2), T([[0, 0, 0, 1]] * 2)
    def run(): Q = torch.cat([A, P, B]); W = torch.cat([end0, torch.softmax(lg, 1), end1]); Bl = torch.einsum("nb,fbij->fnij", W, M); return Q, W, Bl, torch.einsum("fnij,nj->fni", Bl, torch.cat([Q, torch.ones(N, 1)], 1))
    for it in range(1500):
        Q, W, Bl, q = run(); e = q[:, 1:] - q[:, :-1]; l = e.norm(dim=2); cur = (q[:, 2:] - 2 * q[:, 1:-1] + q[:, :-2]).norm(dim=2) / seg; hit = 0.
        for a, b, r in caps: ab = (b - a)[:, None]; u = (((q - a[:, None]) * ab).sum(2) / (ab * ab).sum(2)).clamp(0, 1)[..., None]; dd = (q - a[:, None] - ab * u).norm(dim=2); hit = hit + ((r + .030 - dd)[:, 1:-2].clamp(min=0) / .03).square().mean(1)
        det = torch.linalg.det(Bl[..., :3]); smooth = (W[1:] - W[:-1]).square().sum() + (W[2:] - 2 * W[1:-1] + W[:-2]).square().sum() * 2; loss = (Wt * ((l / seg - 1).square().mean(1) * 30 + (cur - .34).clamp(min=0).square().mean(1) * 14 + cur.square().mean(1) * .8 + hit * 1.2 + (.75 - det).clamp(min=0).square().mean(1) * 10)).sum() + smooth * .35
        opt.zero_grad(); loss.backward(); opt.step()
        if it == 1000: opt.param_groups[0]["lr"] = .0012; opt.param_groups[1]["lr"] = .02
    with torch.no_grad(): Q, W, Bl, q = run(); l = (q[:, 1:] - q[:, :-1]).norm(dim=2)
    bad = l / seg
    for c in CLIPS:
        k = [i for i, (a, _) in enumerate(tag) if a == c]
        if k: mind = min(float(((q[k] - a[k][:, None] - ((b - a)[k][:, None] * (((q[k] - a[k][:, None]) * (b - a)[k][:, None]).sum(2) / ((b - a)[k][:, None] ** 2).sum(2)).clamp(0, 1)[..., None])).norm(dim=2) - r)[:, 1:-2].min()) for a, b, r in caps); print(f"[chute] {c:12s} length {float(l[k].sum(1).min()):.2f}..{float(l[k].sum(1).max()):.2f} m, links {float(bad[k].min()):.2f}..{float(bad[k].max()):.2f} of their length, nearest to the body {mind * 1000:.0f} mm")
    # links on the finished line, straight in the reference pose
    ref = tag.index(next(x for x in tag if x[0] == "heavy_walk")); from scipy.interpolate import CubicSpline
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[ref].numpy(), axis=0), axis=1))]); n = int(round(s[-1] / step)); u = np.linspace(0, s[-1], n); C = CubicSpline(s, q[ref].numpy()); c = C(u); tg = C(u, 1); tg /= np.linalg.norm(tg, axis=1, keepdims=True); Rm = M[ref].numpy(); up = np.array((0, -1., 0)); F = []
    up = Rm[0][:, :3] @ up; Gm = Rm[3][:, :3] @ G[:3, :3]; end = Gm @ np.array((1., 0, 0))                          # the broad side: outward at the crate, to the side at the gun
    f = up - tg[0] * (up @ tg[0]); f /= np.linalg.norm(f); fr = [f]
    for i in range(1, n): f = fr[-1] - tg[i] * (fr[-1] @ tg[i]); fr.append(f / np.linalg.norm(f))
    e = end - tg[-1] * (end @ tg[-1]); e /= np.linalg.norm(e); x = np.cross(tg[-1], fr[-1]); a = np.arctan2(e @ x, e @ fr[-1]); a = (a + np.pi / 2) % np.pi - np.pi / 2
    for i in range(n): y = np.cross(tg[i], fr[i]); k = a * i / (n - 1); v = fr[i] * np.cos(k) + y * np.sin(k); F.append(np.stack([np.cross(v, tg[i]), v, tg[i]], 1))
    uu = np.linspace(-.05, s[-1] + .05, 240); Wu = np.stack([np.interp(uu, s, W[:, k].numpy()) for k in range(4)], 1)
    np.savez(os.path.join(HERE, "src", "chute.npz"), at=c, turn=np.array(F), u=u, table_u=uu, table_w=Wu / Wu.sum(1, keepdims=True), pose=Rm, bones=np.array(BONES)); print(f"[chute] {n} links, {s[-1]:.2f} m")


if __name__ == "__main__":
    main((.118, -.272, 1.018), (.10, .05, -.99), (.034, .125, -.030), (.80, -.25, -.55))                          # crate outlet (heavy.py, pack), right side of the ammo box of wpn_lmg
