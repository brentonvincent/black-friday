"""Black Friday - puts a gloved hand on a thing: finds wrist place and 21 finger angles so that the pads of the fingers touch the real surface of the mesh and nothing goes into it.
The hand is always solved as a right hand; for the left one the thing is mirrored first and the answer mirrored back. Millimetres and degrees. grasp.py holds the list of what is gripped and how."""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from work import WORK
import numba as nb, torch
from scipy import ndimage as ndi
import rig as R, glove as GL, sleeve as SL
torch.set_num_threads(1)          # the PC is shared: waiting for a second core costs more than it brings
VOX = 1.25
DEV = "cuda" if torch.cuda.is_available() else "cpu"          # start it with tools/gpu.sh light. Without a graphics card (CUDA_VISIBLE_DEVICES= in front of the command) a hold takes about half a minute
torch.set_default_device(DEV)


def edt(mask):
    """Distance in cells to the nearest True, one axis after the other."""
    if DEV == "cpu": return torch.as_tensor(ndi.distance_transform_edt(~np.asarray(mask, bool)), dtype=torch.float32)
    d = torch.where(torch.as_tensor(mask, device=DEV), 0.0, 1e6)
    for ax in range(3):
        d = d.movedim(ax, 0); n = d.shape[0]; k = torch.arange(n, dtype=torch.float32); w = (k[:, None] - k[None]) ** 2; s = d.shape; f = d.reshape(n, -1); o = torch.empty_like(f)
        for i in range(0, n, 8): o[i:i + 8] = (f[None] + w[i:i + 8, :, None]).amin(1)
        d = o.reshape(s).movedim(0, ax)
    return torch.sqrt(d)


@nb.njit(cache=True, fastmath=True)
def _splat(P, F, lo, h, g):
    nx, ny, nz = g.shape
    for t in range(len(F)):
        a, b, c = P[F[t, 0]], P[F[t, 1]], P[F[t, 2]]; e = max(np.sqrt(((b - a) ** 2).sum()), np.sqrt(((c - a) ** 2).sum()), np.sqrt(((c - b) ** 2).sum())); n = max(1, int(np.ceil(e / (h * .55))))
        for i in range(n + 1):
            for j in range(n + 1 - i):
                u, v = i / n, j / n; x = int((a[0] + (b[0] - a[0]) * u + (c[0] - a[0]) * v - lo[0]) / h); y = int((a[1] + (b[1] - a[1]) * u + (c[1] - a[1]) * v - lo[1]) / h); z = int((a[2] + (b[2] - a[2]) * u + (c[2] - a[2]) * v - lo[2]) / h)
                if 0 <= x < nx and 0 <= y < ny and 0 <= z < nz: g[x, y, z] = 1


class Field:
    """Signed distance on a grid around the place where the hand goes. Works for our meshes with their many loose shells: inside = cannot be reached from outside."""
    def __init__(self, meshes, lo, hi):
        self.lo = np.asarray(lo, float); self.n = np.ceil((np.asarray(hi) - lo) / VOX).astype(int); g = np.zeros(self.n, np.uint8)
        for P, F in meshes: _splat(P, F, self.lo, VOX, g)
        s = ndi.binary_dilation(g.astype(bool), iterations=1); lab, _ = ndi.label(~s); border = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, 0].ravel(), lab[:, :, -1].ravel()])); out = np.isin(lab, border[border > 0]); solid = ndi.binary_erosion(~out, iterations=1, border_value=1) | g.astype(bool)
        d = (edt(solid) - edt(~solid)) if solid.any() else torch.full(tuple(self.n), 99.0); d = (d - torch.sign(d) * .5) * VOX; k = torch.exp(-torch.arange(-2, 3, dtype=torch.float32) ** 2 / (2 * .6 ** 2)); k = k / k.sum(); d = d[None, None]
        for ax in range(3): sh = [1, 1, 1, 1, 1]; sh[2 + ax] = 5; pad = [0] * 6; pad[4 - 2 * ax] = pad[5 - 2 * ax] = 2; d = torch.nn.functional.conv3d(torch.nn.functional.pad(d, pad, mode="replicate"), k.reshape(sh))
        self.g = d; self.lot = torch.tensor(self.lo, dtype=torch.float32); self.sz = torch.tensor(self.n, dtype=torch.float32)
    def __call__(self, p):                       # p: (..., 3)
        q = (p - self.lot) / VOX / self.sz * 2 - 1; s = q.shape; v = torch.nn.functional.grid_sample(self.g, q.reshape(1, 1, 1, -1, 3).flip(-1), align_corners=False, padding_mode="border", mode="bilinear").reshape(s[:-1]); return v


_rx = lambda a: _m([[1, 0, 0], [0, "c", "-s"], [0, "s", "c"]], a)
_ry = lambda a: _m([["c", 0, "s"], [0, 1, 0], ["-s", 0, "c"]], a)
_rz = lambda a: _m([["c", "-s", 0], ["s", "c", 0], [0, 0, 1]], a)
def _m(t, deg):
    r = deg * np.pi / 180; c, s = torch.cos(r), torch.sin(r); o, z = torch.ones_like(c), torch.zeros_like(c); pick = {1: o, 0: z, "c": c, "s": s, "-s": -s}; return torch.stack([torch.stack([pick[v] for v in row], -1) for row in t], -2)
def rodrigues(w):
    a = torch.sqrt((w * w).sum(-1, keepdim=True) + 1e-12); k = w / a; K = torch.zeros(*w.shape[:-1], 3, 3); K[..., 0, 1] = -k[..., 2]; K[..., 0, 2] = k[..., 1]; K[..., 1, 0] = k[..., 2]; K[..., 1, 2] = -k[..., 0]; K[..., 2, 0] = -k[..., 1]; K[..., 2, 1] = k[..., 0]; s, c = torch.sin(a)[..., None], torch.cos(a)[..., None]; return torch.eye(3) + s * K + (1 - c) * K @ K


class Hand:
    def __init__(self):
        L = np.load(f"{WORK}/layout.npz"); P, N, W = L["P"], L["N"], L["W"]; names = [str(n) for n in L["names"]]; W = W / W.sum(1, keepdims=True); hand = names.index("hand"); keep = P[:, 2] < 12
        W = W.copy(); W[:, hand] += W[:, names.index("forearm_end")] + W[:, names.index("wrist_k")]; W[:, names.index("forearm_end")] = 0; W[:, names.index("wrist_k")] = 0
        self.names = names; self.all = P; self.allW = W; self.Q = L["Q"]; ch = np.zeros(len(P), int)
        for c, q in zip(L["C"], L["Q"]): ch[q] = np.maximum(ch[q], GL.CH[str(c)])
        co = GL.coords(P, N, ch); self.co = co; self.ch = ch; rest = R.pose(R.REST); self.inv = {n: np.linalg.inv(m) for n, m in rest.items()}; ix = np.where(keep)[0]; self.ix = ix
        T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32); self.p = T(np.c_[P[ix], np.ones(len(ix))]); self.bones = [n for n in names if n not in ("forearm_end", "wrist_k")]; self.w = T(W[np.ix_(ix, [names.index(n) for n in self.bones])]); self.invb = T(np.stack([self.inv[n] for n in self.bones]))
        # pads: the parts of the glove that touch things
        a, t, L0, L1 = np.abs(co["a"]), co["t"], co["L"][:, 0], co["L"][:, 1]; self.pads = {}
        def pad(n, m): i = np.where(m[ix])[0]; assert len(i) > 1, n; self.pads[n] = torch.tensor(i)
        for k, f in enumerate(R.FINGERS): c = ch == k + 2; pad(f"{f}1", c & (a > 140) & (t > 14) & (t < L0 - 6)); pad(f"{f}2", c & (a > 140) & (t > L0 + 6) & (t < L0 + L1 - 5)); pad(f"{f}3", c & (a > 138) & (t > L0 + L1 + 6) & (t < L0 + L1 + 21))
        c = ch == 1; pad("thumb2", c & (a > 130) & (t > L0 + 8) & (t < L0 + 28)); pad("thumb3", c & (a > 125) & (t > L0 + L1 + 6) & (t < L0 + L1 + 25)); pad("thumbside", c & (co["a"] > 40) & (co["a"] < 130) & (t > L0 + 6) & (t < L0 + L1 + 22)); pad("indexside", (ch == 2) & (co["a"] < -50) & (co["a"] > -130) & (t > L0 + 4) & (t < L0 + L1 + 22)); x, y, z, ny = P[:, 0], P[:, 1], P[:, 2], N[:, 1]; pal = (ch == 0) & (ny < -.55)
        pad("ball", pal & (x < -8) & (z < -18) & (z > -56)); pad("heel", pal & (x > 8) & (z < -14) & (z > -60)); pad("roots", pal & (z < -70) & (z > -98)); pad("web", (ch <= 1) & (np.hypot(x + 36, z + 60) < 18) & (N[:, 2] < -.2)); pad("palm", pal & (z < -30) & (z > -70))
        self.rad = {f: (R.THUMB if f == "thumb" else R.FINGER[f])["r"] for f in ["thumb"] + R.FINGERS}
    def matrices(self, q):
        """q (B, 21) -> bone matrices (B, bones, 4, 4) in hand space in the order of self.bones, and the joint points for the finger capsules (B, 5, 8, 3). The same as rig.pose, all fingers at once."""
        B = q.shape[0]
        if not hasattr(self, "c"):
            T = lambda v: torch.tensor(np.asarray(v, float), dtype=torch.float32); D = [R.THUMB] + [R.FINGER[f] for f in R.FINGERS]; self.c = dict(at=T([d["at"] for d in D]), len=T([d["len"] for d in D]), F=T(np.stack([R.frame(R.THUMB["dir"], R.THUMB["up"])] + [np.eye(3)] * 4))); r = T([d["r"] for d in D]); s = T([[.2, .5, .8, .2, .5, .8, .25, .62]]); j = [0, 0, 0, 1, 1, 1, 2, 2]; self.c["s"] = s[0]; self.c["j"] = torch.tensor(j); self.c["rad"] = r[:, j] * (1 - s) + r[:, [k + 1 for k in j]] * s
            names = ["hand"] + [f"{f}_{p}" for p in ("k1", "01", "k2", "02", "k3", "03") for f in ["thumb"] + R.FINGERS]; self.order = torch.tensor([names.index(n) for n in self.bones]); self.at = {n: i for i, n in enumerate(self.bones)}
            pair = torch.zeros(5, 5); 
            for a, b in [(1, 2), (2, 3), (3, 4), (1, 3), (2, 4), (0, 1), (0, 2), (0, 3)]: pair[a, b] = 1
            self.c["pair"] = pair[:, None, :, None].expand(5, 8, 5, 8) * torch.cat([torch.tensor([0., 0, 0, 1, 1, 1, 1, 1])[None], torch.ones(4, 8)]).reshape(5, 8, 1, 1)
        c = self.c; f = q[:, 5:].reshape(B, 4, 4); a = torch.stack([torch.cat([-q[:, 0:1], -f[..., 0]], 1), torch.cat([-q[:, 0:1] * .5, -f[..., 0]], 1)]); fl = torch.cat([q[:, 1:2], f[..., 1]], 1); tw = torch.cat([q[:, 2:3], 0 * f[..., 0]], 1); b2 = torch.cat([q[:, 3:4], f[..., 2]], 1); b3 = torch.cat([q[:, 4:5], f[..., 3]], 1)
        base = c["F"] @ _ry(a); rx = _rx(-torch.stack([fl, fl * .5, b2, b2 * .5, b3, b3 * .5])); tz = _rz(torch.stack([tw, tw * .5])); R1 = base[0] @ rx[0] @ tz[0]; K1 = base[1] @ rx[1] @ tz[1]; at = c["at"].expand(B, 5, 3); L = c["len"]
        p2 = at - R1[..., 2] * L[None, :, 0:1]; R2 = R1 @ rx[2]; K2 = R1 @ rx[3]; p3 = p2 - R2[..., 2] * L[None, :, 1:2]; R3 = R2 @ rx[4]; K3 = R2 @ rx[5]
        Rm = torch.stack([K1, R1, K2, R2, K3, R3], 1); P = torch.stack([at, at, p2, p2, p3, p3], 1); m = torch.cat([torch.cat([Rm, P[..., None]], -1), torch.tensor([0., 0, 0, 1]).expand(B, 6, 5, 1, 4)], -2).reshape(B, 30, 4, 4); m = torch.cat([torch.eye(4).expand(B, 1, 4, 4), m], 1)[:, self.order]
        J = torch.stack([at, p2, p3], 2); Z = torch.stack([R1[..., 2], R2[..., 2], R3[..., 2]], 2); cap = J[:, :, c["j"]] - Z[:, :, c["j"]] * (L[:, c["j"]] * c["s"])[None, :, :, None]; return m, cap
    def at_(self, bone): return self.bones.index(bone)
    def points(self, M):
        S = M @ self.invb; v = torch.einsum("bnij,pj->bpni", S, self.p); return (v * self.w[None, :, :, None]).sum(2)[..., :3]
    def mesh(self, q, T):
        """Posed glove (all points) with wrist at T, numpy."""
        M = R.pose(R.unpack(list(q))); P = np.c_[self.all, np.ones(len(self.all))]; o = np.zeros((len(P), 4))
        for k, n in enumerate(self.names):
            w = self.allW[:, k]; s = w > 0
            if s.any(): o[s] += w[s, None] * (P[s] @ (M[n if n in M else "hand"] @ self.inv.get(n, np.eye(4))).T)
        return (o @ T.T)[:, :3]

LIM = np.array([R.LIMITS["t_abd"], R.LIMITS["t_flex"], R.LIMITS["t_twist"], R.LIMITS["t_mcp"], R.LIMITS["t_ip"]] + [R.LIMITS[k] for _ in range(4) for k in ("spread", "mcp", "pip", "dip")], float)


def solve(hand, con, col, T0, q0, touch, targets=(), free=None, wrist=1.0, tries=6, steps=260, seed=0, prior=.0016, spread_prior=.02, keep=.004, loose=0.0, wiggle=(9, 10, 12), verbose=""):
    """con: field to touch, col: field not to enter. T0: 4x4 start of the wrist, q0: start angles. touch: pad -> weight. targets: [(bone, point in bone space mm, wanted point, weight)]. free: which of the 21 angles may move. wrist: 0 = keep it. Returns T, q, info."""
    B = tries; rng = np.random.default_rng(seed); tt = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32); q0 = np.asarray(q0, float); n = rng.normal(size=(B, 27)); n[0] = 0; mask = np.ones(21) if free is None else np.array([1.0 if i in free else 0.0 for i in range(21)])
    dq = tt(n[:, :21] * wiggle[2] / 10 * .5 * mask).requires_grad_(True); dp = tt(n[:, 21:24] * wiggle[0] / 10 * wrist).requires_grad_(True); dr = tt(n[:, 24:27] * np.radians(wiggle[1]) * .7 * wrist).requires_grad_(True); Q0 = tt(q0); M_ = tt(mask); T0t = tt(T0); lo, hi = tt(LIM[:, 0]), tt(LIM[:, 1])
    opt = torch.optim.Adam([{"params": [dq], "lr": .11}, {"params": [dp], "lr": .06}, {"params": [dr], "lr": .012}]); sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps, 1e-3)
    def run():
        q = Q0 + dq * 10 * M_; m, caps = hand.matrices(q); Rw = T0t[:3, :3] @ rodrigues(dr * wrist); t = T0t[:3, 3] + dp * 10 * wrist; pts = hand.points(m); w = torch.einsum("bij,bpj->bpi", Rw, pts) + t[:, None]; return q, m, caps, Rw, t, w
    K = max(len(hand.pads[n_]) for n_ in touch); gi = torch.zeros(len(touch), K, dtype=torch.long); gm = torch.full((len(touch), K), -1e9); gl = tt([np.log(len(hand.pads[n_])) for n_ in touch]); gw = tt(list(touch.values()))
    for i, n_ in enumerate(touch): k = len(hand.pads[n_]); gi[i, :k] = hand.pads[n_]; gm[i, :k] = 0
    if targets: bi = torch.tensor([hand.at_(b) for b, *_ in targets]); pb = tt([p for _, p, _, _ in targets]); want = tt([w for *_, w, _ in targets]); wt = tt([w for *_, w in targets])
    for it in range(steps):
        opt.zero_grad(); q, m, caps, Rw, t, w = run(); k = min(1.0, .25 + it / (steps * .5)); d = col(w); pen = torch.relu(-(d + .35 + loose)); L = (pen ** 2).sum(1) * .035 * k + (pen ** 2).mean(1) * 3 * k; c = con(w) if con is not col else d
        v = -torch.logsumexp(-c[:, gi] / 1.2 + gm, 2) * 1.2 + .6 * gl; L = L + (gw * torch.where(v.abs() < 6, v * v * .05, v.abs() * .6 - 1.8)).sum(1)
        if targets: x = torch.einsum("bnij,nj->bni", m[:, bi][..., :3, :3], pb) + m[:, bi][..., :3, 3]; x = torch.einsum("bij,bnj->bni", Rw, x) + t[:, None]; L = L + (wt * ((x - want) ** 2).sum(-1) * .05).sum(1)
        # joints: limits, natural bend of the last joint, small sideways angles, stay near the start
        L = L + (torch.relu(lo - q) ** 2 + torch.relu(q - hi) ** 2).sum(1) * .02; f = q[:, 5:].reshape(B, 4, 4); L = L + ((f[..., 3] - .55 * f[..., 2]) ** 2).sum(1) * .0010 + (f[..., 0] ** 2).sum(1) * spread_prior + ((f[:, 2:, 1] - f[:, 1:-1, 1]) ** 2).sum(1) * .0005 + (((q - Q0) * M_) ** 2).sum(1) * prior * .3 + (dp ** 2).sum(1) * 100 * keep * wrist + (dr ** 2).sum(1) * 3283 * keep * .5 * wrist
        # fingers do not go through each other
        rr = hand.c["rad"]; D = torch.sqrt(((caps[:, :, :, None, None] - caps[:, None, None]) ** 2).sum(-1) + 1e-6); L = L + (torch.relu(rr[None, :, :, None, None] + rr[None, None, None] - 1.6 - D) ** 2 * hand.c["pair"]).sum((1, 2, 3, 4)) * .05
        L.sum().backward(); opt.step(); sched.step()
    with torch.no_grad():
        q, m, caps, Rw, t, w = run(); d = col(w); c = con(w); worst = d.min(1).values; best = int(torch.argmin(L)); T = np.eye(4); T[:3, :3] = Rw[best].cpu().numpy(); T[:3, 3] = t[best].cpu().numpy(); qq = q[best].cpu().numpy().copy(); qq = np.clip(qq, LIM[:, 0], LIM[:, 1])
        gap = {n_: round(float(c[best, hand.pads[n_]].min()), 1) for n_ in touch}; info = dict(loss=round(float(L[best]), 2), deepest=round(float(worst[best]), 2), inside=int((d[best] < -1.2).sum()), gap=gap)
    if verbose: print(f"{verbose:34s} loss {info['loss']:6.2f} deepest {info['deepest']:5.2f} mm, points deeper than 1.2 mm: {info['inside']:3d}, gaps {info['gap']}", flush=True)
    return T, qq, info


def wrist_at(at, palm, dir, hold):
    """Start of the wrist: the palm faces `palm`, the fingers would point along `dir` when straight, and the point `hold` of hand space lies at `at`."""
    z = -R.unit(dir); y = -np.asarray(palm, float); y = R.unit(y - z * (y @ z)); x = np.cross(y, z); T = np.eye(4); T[:3, :3] = np.stack([x, y, z], 1); T[:3, 3] = np.asarray(at, float) - T[:3, :3] @ np.asarray(hold, float); return T
