#!/usr/bin/env python3
"""The fireball for people who stand next to it. gas.py paints it 128 pixels wide, and from five meters away one of these pixels is as big as a thumb.
   Here the same gas is computed on a finer grid, and between its cells hang threads that swim along with the gas: every bit of gas remembers where it came from (`rest`), and what is painted at that place
   is drawn out into filaments as the gas rolls. Two such memories take turns, so that no thread gets drawn out forever.
   tools/gpu.sh light <python> art/fx/blaze.py [--size 256] [--out 384]      writes art/fx/frames/fire.npz (all 64 pictures, small, for the atlas) and art/fx/frames/blaze.npz (the 36 that burn, large: glow and cover)
   Takes two and a half minutes and 3 GB on the card."""
import os, sys, time, math, numpy as np, torch, torch.nn.functional as F
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from gas import Gas, rough_blobs, radial, shade, DEV
from lib import edge_fade
torch.set_grad_enabled(False)
FRAMES, BURN, CROP, TURN, SKIN = 64, 36, .80, 12, 7.          # pictures, pictures with fire in them, how much of the box is seen, pictures until a memory starts anew, how much thicker the soot is for the glow than in the small picture: one sees the skin of the lumps and the cracks in it, not a mist. Toward the end one looks deeper, for the last embers
def look(q, grid, mode='bilinear'): return F.grid_sample(q, grid, mode=mode, padding_mode='border', align_corners=True)

class Fine(Gas):
    """The same solver, one field after the other, so that a grid four times as big fits onto the card next to a running game."""
    def __init__(s, n, seed): super().__init__(n, seed); s.home = torch.stack([s.X, s.Y, s.Z])[None]; s.rest = [s.home.clone(), s.home.clone()]
    def step(s, lift=0., weight=0., swirl=.25, drag=0., source=None):
        k = 2. / (s.n - 1); mid = s.at(s.u, s.p - .5 * s.u.permute(0, 2, 3, 4, 1)).permute(0, 2, 3, 4, 1); back = (s.p - mid) * k - 1; ahead = (s.p + mid) * k - 1; del mid
        def carry(q):
            a = look(q, back); c = a + .5 * (q - look(a, ahead)); lo = look(-F.max_pool3d(-q, 3, 1, 1), back, 'nearest'); c = torch.maximum(c, lo); del lo; return torch.minimum(c, look(F.max_pool3d(q, 3, 1, 1), back, 'nearest'))
        for i in range(3): s.f[:, i:i + 1] = carry(s.f[:, i:i + 1]).clamp(min=0) * s.wall
        s.u = torch.cat([carry(s.u[:, i:i + 1]) * s.wall * (1 - drag) for i in range(3)], 1); s.rest = [look(q, back) for q in s.rest]; del back, ahead
        s.u[:, 1] += lift * s.f[:, 1] - weight * s.f[:, 0]
        if swirl: s.swirl(swirl)
        s.project(source)

class Threads:
    """A small block of noise that repeats: three numbers to push aside, one to brighten."""
    def __init__(s, seed, cells=32):
        g = torch.Generator(DEV).manual_seed(seed); q = torch.randn(1, 4, cells, cells, cells, generator=g, device=DEV); s.cells = cells; s.v = F.pad(q, (0, 1, 0, 1, 0, 1), mode='circular')
    def at(s, p, bumps):                              # p: -1 .. 1, last axis xyz. bumps: how many bumps fit into the box
        u = p * (bumps * .5); u = u - torch.floor(u / s.cells) * s.cells; f = u - torch.floor(u); u = torch.floor(u) + f * f * (3 - 2 * f); return F.grid_sample(s.v, u / s.cells * 2 - 1, mode='bilinear', padding_mode='border', align_corners=True)

def picture(s, th, weights, k, deep, out, rough, ss=2):
    """Looks into the box from the front, `ss` times finer than the picture. Returns glow and cover."""
    W = out * ss; a = (torch.arange(W, device=DEV) + .5) / W * 2 - 1; y, x = torch.meshgrid(-a * CROP, a * CROP, indexing='ij'); dz = 2. / s.n / 1.5; zs = torch.arange(.92, -.92, -dz, device=DEV); field = torch.stack([s.f[0, 0] + .10 * s.f[0, 1], s.f[0, 1]])[None]
    thick = torch.zeros(W, W, device=DEV); thin = torch.zeros(W, W, device=DEV); light = torch.zeros(W, W, device=DEV); per = k * 128 * dz * .5; cell = 2. / s.n
    for z in torch.split(zs, 6):
        p = torch.stack([x.expand(len(z), W, W), y.expand(len(z), W, W), z[:, None, None].expand(len(z), W, W)], -1)[None]
        if look(field[:, :1], p[:, :, ::8, ::8]).max() < 1e-3: continue
        push = 0
        for r, w in zip(s.rest, weights):
            if w < .02: continue
            h = look(r, p).permute(0, 2, 3, 4, 1); push = push + w * sum(g * th.at(h + o * .37, b) for o, (b, g) in enumerate(((s.n / 5., 1.), (s.n / 2.4, .55), (s.n / 1.2, .30)))); del h
        q = p + push[:, :3].permute(0, 2, 3, 4, 1) * (rough * cell); v = look(field, q)[0]; del q, p; n = push[0, 3]; d = v[0] * (1 + .22 * n).clamp(.3, 2) * per; hot = (v[1] * (1 + .10 * n)).clamp(0, 1.3); del v, push
        for i in range(len(z)): e = d[i] * deep; light += torch.exp(-thin) * (1 - torch.exp(-e)) * hot[i] ** 3; thin += e; thick += d[i]
    glow = (light / (1 - torch.exp(-thin) + 1e-4)) ** (1 / 3); cover = 1 - torch.exp(-thick); w = cover + 1e-3; m = lambda q: F.avg_pool2d(q[None, None], ss)[0, 0]; return (m(glow * w) / m(w)).cpu().numpy(), m(cover).cpu().numpy()

def main():
    a = sys.argv[1:]; val = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d; n, out, last, to = val('--size', 256), val('--out', 384), val('--frames', FRAMES), val('--to', os.path.join(here, 'frames')); t0 = time.time()
    s = Fine(n, 31); th = Threads(5); b, _ = rough_blobs(s, 38, .262, .185, 1., .050, .20); s.f[0, 2] = b * (.9 + .5 * s.noise_oct(6, 3)[0, 0]).clamp(.1, 2); s.f[0, 1] = b * .9; s.f[0, 0] = b * .15; d, r = radial(s, -.05); s.u = d * b * (1.1 + 1.0 * s.noise(7)[0, 0]).clamp(.2, 4) * 1.15 * n / 128; s.turbulence(.80 * n / 128, 6, 3); s.project(); small, large = [], []; cells = n / 160
    for i in range(last):
        t = i / (FRAMES - 1); k, deep = .34 * (1 - .45 * t), .30 - .12 * t; small.append(shade(s.f[0, 0] + .10 * s.f[0, 1], s.f[0, 1], k=k, out=128, deep=deep, crop=CROP))
        if i < BURN: u = i / TURN; w = [abs(math.sin(math.pi * (u * .5 + o * .5))) for o in (0., 1.)]; large.append(np.stack(picture(s, th, w, k, deep * np.interp(i, [0, 13, 34], [SKIN, SKIN, 1.]), out, np.interp(i, [0, 3, 10, 35], [.5, 1.0, 1.7, 2.0])), -1))
        for j, o in enumerate((0, TURN)):             # a memory starts anew when nobody looks at it
            if (i + 1 + o) % (2 * TURN) == 0: s.rest[j] = s.home.clone()
        for _ in range(3):
            burn = torch.minimum(s.f[:, 2:3], torch.full_like(s.f[:, 2:3], .050)); s.f[:, 2:3] -= burn; s.f[:, 1:2] += burn * 1.5; s.f[:, 0:1] += burn * 1.5; s.turbulence((.055 * (1 - t) + .012) * n / 128, 7, 2); s.step(lift=.0085 * n / 128, swirl=.10 * (1 - .5 * t), drag=.050 * (1 - t) + .012, source=burn * .14); del burn
            # the skin of the lumps cools first: where the heat falls off, soot forms
            h = s.f[:, 1:2]; w = 2 * round(2 * cells) + 1; edge = (F.max_pool3d(h, w, 1, w // 2) - F.avg_pool3d(h, w, 1, w // 2)).clamp(0, 1); s.f[:, 1:2] = (h * (1 - .006) - .030 * h ** 4 - .0045 - .030 * edge).clamp(0, 1.4); s.f[:, 0:1] += .05 * edge * (h > .05); s.f[:, 0] = (s.f[:, 0] - .0012 * t).clamp(min=0) * (1 - .0045 * (1 + 2.5 * t)); del h, edge
        if i % 8 == 0: print(f'{i} of {last}, {time.time() - t0:.0f} s, {torch.cuda.max_memory_allocated() / 2 ** 20 if DEV == "cuda" else 0:.0f} MB at most', flush=True)
    os.makedirs(to, exist_ok=True); np.savez_compressed(os.path.join(to, 'fire.npz'), f=edge_fade(np.stack(small).astype(np.float32), 3).astype(np.float16)); np.savez_compressed(os.path.join(to, 'blaze.npz'), f=np.stack(large).astype(np.float16)); print(f'{len(small)} small, {len(large)} large pictures, {time.time() - t0:.0f} s')
if __name__ == '__main__': main()
