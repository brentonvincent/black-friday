#!/usr/bin/env python3
"""Simulated sprites: smoke, dust, muzzle flashes, blood mist, wisps, dust jets. A small 3D gas solver on the graphics card (torch), then a picture of the volume with its own shadows. The fireball is made by blaze.py, with the same solver.
   tools/gpu.sh light ~/gen3d/.venv/bin/python art/fx/gas.py [name ...] [--size 160]      writes art/fx/frames/<name>.npz
What is stored per pixel: see lib.py. The normal is not a surface normal: it says from which side light reaches the smoke best, measured by sending light through the volume from six sides."""
import os, sys, time, math, numpy as np, torch, torch.nn.functional as F
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from lib import edge_fade, smooth, noise, fbm
torch.set_grad_enabled(False); DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
class Gas:
    """Fields live in [1, C, z, y, x], y up, z toward the camera, x right. Velocities in cells per step."""
    def __init__(s, n, seed, channels=3):
        s.n = n; s.g = torch.Generator(DEV).manual_seed(seed); s.u = torch.zeros(1, 3, n, n, n, device=DEV); s.f = torch.zeros(1, channels, n, n, n, device=DEV)       # f: 0 smoke, 1 heat, 2 fuel
        r = torch.arange(n, device=DEV, dtype=torch.float32); z, y, x = torch.meshgrid(r, r, r, indexing='ij'); s.p = torch.stack([x, y, z], -1)[None]; s.X, s.Y, s.Z = [(a + .5) / n * 2 - 1 for a in (x, y, z)]
        k = torch.fft.fftfreq(n, device=DEV) * 2 * math.pi; kr = torch.fft.rfftfreq(n, device=DEV) * 2 * math.pi; kz, ky, kx = torch.meshgrid(k, k, kr, indexing='ij'); s.k = torch.stack([kx, ky, kz])[None]; s.k2 = (s.k ** 2).sum(1, keepdim=True); s.k2[0, 0, 0, 0, 0] = 1
        e = torch.maximum(torch.maximum(s.X.abs(), s.Y.abs()), s.Z.abs()); s.wall = (1 - ((e - .86) / .13).clamp(0, 1) ** 2)[None, None]
    def rand(s, *shape): return torch.rand(*shape, generator=s.g, device=DEV)
    def randn(s, *shape): return torch.randn(*shape, generator=s.g, device=DEV)
    def at(s, q, pos, mode='bilinear'): return F.grid_sample(q, pos / (s.n - 1) * 2 - 1, mode=mode, padding_mode='border', align_corners=True)
    def advect(s, q, sharp=True):
        v = s.u.permute(0, 2, 3, 4, 1); mid = s.at(s.u, s.p - .5 * v).permute(0, 2, 3, 4, 1); back = s.p - mid; a = s.at(q, back)
        if not sharp: return a
        b = s.at(a, s.p + mid); hi = F.max_pool3d(q, 3, 1, 1); lo = -F.max_pool3d(-q, 3, 1, 1); c = a + .5 * (q - b); return torch.minimum(torch.maximum(c, s.at(lo, back, 'nearest')), s.at(hi, back, 'nearest'))
    def project(s, source=None):
        U = torch.fft.rfftn(s.u, dim=(2, 3, 4)); d = 1j * (s.k * U).sum(1, keepdim=True)
        if source is not None: d = d - torch.fft.rfftn(source, dim=(2, 3, 4))
        s.u = torch.fft.irfftn(U + 1j * s.k * d / s.k2, s=(s.n,) * 3, dim=(2, 3, 4))
    def curl(s, a):
        d = lambda q, ax: .5 * (torch.roll(q, -1, ax) - torch.roll(q, 1, ax)); x, y, z = a[:, 0], a[:, 1], a[:, 2]; return torch.stack([d(z, 2) - d(y, 1), d(x, 1) - d(z, 3), d(y, 3) - d(x, 2)], 1)
    def swirl(s, eps):
        """Brings back the small eddies that the coarse grid swallows."""
        w = s.curl(s.u); m = w.norm(dim=1, keepdim=True); d = lambda ax: .5 * (torch.roll(m, -1, ax) - torch.roll(m, 1, ax)); N = torch.cat([d(4), d(3), d(2)], 1); N = N / (N.norm(dim=1, keepdim=True) + 1e-4); s.u = s.u + eps * torch.cross(N, w, dim=1)
    def noise(s, cells, c=1):
        g = s.randn(1, c, cells, cells, cells); return F.interpolate(g, size=(s.n,) * 3, mode='trilinear', align_corners=True)
    def noise_oct(s, cells, octaves, gain=.55, c=1): return sum(gain ** o * s.noise(min(s.n, cells * 2 ** o), c) for o in range(octaves))
    def turbulence(s, amount, cells=8, octaves=3):
        a = s.noise_oct(cells, octaves, .5, 3); v = s.curl(a); s.u = s.u + amount * v / (v.pow(2).mean().sqrt() + 1e-6)
    def step(s, lift=0., weight=0., swirl=.25, drag=.0, source=None, sharp=True):
        q = s.advect(torch.cat([s.f, s.u], 1), sharp); s.f = q[:, :-3].clamp(min=0) * s.wall; s.u = q[:, -3:] * s.wall * (1 - drag)
        s.u[:, 1] += lift * s.f[:, 1] - weight * s.f[:, 0]
        if swirl: s.swirl(swirl)
        s.project(source)
def shade(dens, heat=None, k=1., out=128, deep=.45, crop=1.):
    """A picture of the volume seen along z. dens [z, y, x]. Returns numpy [out, out, 8] with row 0 at the top. deep: how much thinner the smoke is for the glow of the fire behind it."""
    n = dens.shape[0]; ks = k * 128 / n
    if crop < 1: m = int(n * (1 - crop) / 2); dens = dens[:, m:n - m, m:n - m]; heat = heat[:, m:n - m, m:n - m] if heat is not None else None
    d = dens * ks; tau = lambda q, ax, rev: (torch.flip(torch.cumsum(torch.flip(q, (ax,)), ax), (ax,)) if rev else torch.cumsum(q, ax)) - q * .5
    # light through the smoke: the sum of three softer and softer copies stands for light that bounces inside
    thr = lambda t: .62 * torch.exp(-.55 * t) + .26 * torch.exp(-.20 * t) + .12 * torch.exp(-.06 * t)
    R, L, U, D, FR, B = thr(tau(d, 2, True)), thr(tau(d, 2, False)), thr(tau(d, 1, True)), thr(tau(d, 1, False)), thr(tau(d, 0, True)), thr(tau(d, 0, False))
    see = torch.exp(-tau(d, 0, True)); w = see * (1 - torch.exp(-d)); W = w.sum(0) + 1e-6; av = lambda q: (w * q).sum(0) / W; al = 1 - torch.exp(-d.sum(0)); r, l, u, dn, f, b = map(av, (R, L, U, D, FR, B)); amb = (r + l + u + dn + 1.6 * f + .4 * b) / 6
    nx, ny = (r - l) * 1.5, (u - dn) * 1.5; m = torch.sqrt(nx * nx + ny * ny).clamp(min=1e-5); q = torch.tanh(m) / m * .97; nx, ny = nx * q, ny * q; g = torch.zeros_like(al)
    if heat is not None: e = d * deep; we = torch.exp(-tau(e, 0, True)) * (1 - torch.exp(-e)); g = ((we * heat.clamp(0, 1.3) ** 3).sum(0) / (1 - torch.exp(-e.sum(0)) + 1e-4)) ** (1 / 3)
    c = (amb * 1.35).clamp(0, 1); im = torch.stack([c * al, c * al, c * al, al, nx, ny, g, b.clamp(0, 1)]); e = im[3:4] + 1e-4; im[4:] = im[4:] * e; im = F.interpolate(im[None], size=(out, out), mode='area')[0] if im.shape[-1] % out == 0 else F.interpolate(im[None], size=(out, out), mode='bilinear', antialias=True, align_corners=False)[0]; im[4:] = im[4:] / (im[3:4] + 1e-4); return torch.flip(im, (1,)).permute(1, 2, 0).cpu().numpy()
def blobs(s, count, spread, size, squash=1.):
    """Lumps of a cloud, as a field 0..1."""
    q = torch.zeros(s.n, s.n, s.n, device=DEV); d = s.randn(count, 3); d = d / d.norm(dim=1, keepdim=True) * s.rand(count, 1) ** .45 * spread; d[:, 1] *= squash; r = size * (.6 + .8 * s.rand(count))
    for (x, y, z), t in zip(d.tolist(), r.tolist()): q = torch.maximum(q, 1 - ((s.X - x) ** 2 + (s.Y - y) ** 2 + (s.Z - z) ** 2).sqrt() / t)
    return (q * 2.2).clamp(0, 1), d
def radial(s, y0=0.): d = torch.stack([s.X, s.Y - y0, s.Z]); r = d.norm(dim=0, keepdim=True); return (d / (r + .02))[None], r[0]

def rough_blobs(s, count, spread, size, squash=1., bend=.10, bite=.55):
    """Lumps of a cloud that nobody takes for balls: the space they stand in is bent, and their skin is bitten."""
    w = s.noise_oct(5, 4, .55, 3)[0]; w = w / w.std() * bend * size / .2; X, Y, Z = s.X + w[0], s.Y + w[1], s.Z + w[2]; q = torch.zeros(s.n, s.n, s.n, device=DEV); d = s.randn(count, 3); d = d / d.norm(dim=1, keepdim=True) * s.rand(count, 1) ** .45 * spread; d[:, 1] *= squash; r = size * (.45 + 1.05 * s.rand(count))
    for (x, y, z), t in zip(d.tolist(), r.tolist()): q = torch.maximum(q, 1 - ((X - x) ** 2 + (Y - y) ** 2 + (Z - z) ** 2).sqrt() / t)
    g = s.noise_oct(11, 4, .62)[0, 0]; g = g / g.std(); return ((q - bite * (.18 + .13 * g).clamp(min=0)) * 1.7).clamp(0, 1), d
def smoke(n, out=128, frames=32):
    """A thick lump of smoke that rolls apart, thins out and is gone. It has rolled for a moment before the first picture: a young cloud is torn, too."""
    s = Gas(n, 13); b, dirs = rough_blobs(s, 34, .275, .215, 1., .055, .22); s.f[0, 0] = b * (.85 + .30 * s.noise_oct(7, 3)[0, 0]).clamp(.1, 2); d, r = radial(s); s.u = d * b * .45 * n / 128 * (1 + .5 * s.noise(7)[0, 0]); s.turbulence(.66 * n / 128, 5, 3); s.project(); pics = []
    for i in range(-3, frames):
        t = max(i, 0) / (frames - 1)
        if i >= 0: pics.append(shade(s.f[0, 0], k=.125 * (1 - .25 * t), out=out))
        for _ in range(5): s.turbulence(.032 * n / 128, 6, 3); s.step(swirl=.09, drag=.012); s.f[:, 0] = torch.lerp(s.f[:, 0], F.avg_pool3d(s.f[:, 0:1], 3, 1, 1)[:, 0], .07 + .20 * t); s.f[:, 0] = (s.f[:, 0] - .0012 * (.3 + .9 * t)).clamp(min=0) * (1 - .0068 * (.4 + 1.5 * t))
    return np.stack(pics)
def dust(n, out=128, frames=32):
    """Dust that was thrown up: wide, low, soft, with thin streaks, and sinks a little."""
    s = Gas(n, 24); b, _ = rough_blobs(s, 30, .32, .185, .62, .07, .30); nz = s.noise_oct(9, 5, .62)[0, 0]; s.f[0, 0] = b * (.55 + .75 * nz).clamp(0, 2); d, r = radial(s, -.25); s.u = d * b * 1.6 * (.5 + s.noise(12)[0, 0].abs()) * n / 128; s.turbulence(.8 * n / 128, 9, 4); s.project(); pics = []
    for i in range(-2, frames):
        t = max(i, 0) / (frames - 1)
        if i >= 0: pics.append(shade(s.f[0, 0], k=.070, out=out))
        for _ in range(4): s.turbulence(.05 * n / 128, 12, 3); s.step(weight=.0025 * n / 128, swirl=.16, drag=.035); s.f[:, 0] = F.avg_pool3d(s.f[:, 0:1], 3, 1, 1)[:, 0] * .10 + s.f[:, 0] * .90; s.f[:, 0] *= 1 - .016 * (.3 + 1.7 * t)
    return np.stack(pics)
def grit(out, t, seed, wide=.21, lanes=46, N=22000):
    """Grit that flies ahead of the dust: thousands of grains in four dozen lanes, dense near the wall and thin at the tip, so that every lane ends in a point. t: 0 .. 1."""
    import cv2; rng = np.random.default_rng(seed); S = out * 2; la, lr, lw = rng.normal(0, wide, lanes), rng.beta(1.5, 1.7, lanes) * 1.55 + .45, rng.gamma(2.4, 1., lanes); who = rng.choice(lanes, N, p=lw / lw.sum()); part = rng.beta(1.9, 2.5, N); a = la[who] + rng.normal(0, .021, N) * (1.7 - part); size = rng.gamma(1.4, .5, N); far = lr[who] * part * (1 - math.exp(-8.5 * t)); x = far * np.cos(a); y = far * np.sin(a) - .30 * t * t * part
    x += rng.normal(0, .022, N) * t; y += rng.normal(0, .022, N) * t; px, py = x / 2 * S, (1 - y) / 2 * S; ok = (px >= 0) & (px < S - 1) & (py >= 0) & (py < S - 1); f = np.zeros((S, S), np.float32); np.add.at(f, (py[ok].astype(int), px[ok].astype(int)), size[ok]); area = (1 - math.exp(-8.5 * t)) ** 1.6 * .62 + .02
    e = .55 * cv2.GaussianBlur(f, (0, 0), .9) + .62 * cv2.GaussianBlur(f, (0, 0), 1.8 + 5. * t); e *= 1.15 * area * (1 - t) ** 1.2 * smooth(0, .04 + .75 * t, (np.arange(S) + .5) / S * 2)[None, :]; return (1 - np.exp(-e)).reshape(out, 2, out, 2).mean((1, 3))
def torn(s, d, seed, t, cells=9, least=.40, more=.78):
    """Tears the round head of a jet: every direction out of the root has its own reach. Later the cloud rolls together and is whole again. d: density, t: 0 .. 1."""
    g = torch.Generator(device=DEV).manual_seed(seed); x = s.X + 1; q = torch.stack([s.Y / (x + .06), s.Z / (x + .06)], -1).clamp(-.98, .98); far = torch.rand((1, 1, cells, cells), generator=g, device=DEV) * .65 + F.interpolate(torch.rand((1, 1, cells * 2 + 1, cells * 2 + 1), generator=g, device=DEV), size=(cells, cells), mode='bilinear') * .35
    r = least + more * F.grid_sample(F.interpolate(far, scale_factor=6, mode='bicubic', align_corners=False), q.reshape(1, -1, s.n, 2), mode='bilinear', align_corners=False).reshape(s.X.shape).clamp(0, 1) ** 1.3 + .20 * (s.noise_oct(12, 3, .6)[0, 0] - .5)
    line = d.reshape(-1, s.n).sum(0); front = (torch.cumsum(line, 0) / (line.sum() + 1e-6) < .97).sum() / s.n * 2.; k = (1 - ((x / (front + 1e-3) - r * .62) / (r * .38 + 1e-3)).clamp(0, 1)); k = k * k * (3 - 2 * k); whole = float(smooth(.38, .85, t)); return d * (k * (1 - whole) + whole)
def burst(n, out=128, frames=16, seed=46, count=16, wide=.36, fast=17.):
    """What a bullet throws out of a wall, seen from the side: starts at the left edge in the middle and shoots to the right. A dozen thin jets, each with its own way, speed and length, so that the head is torn; where they come out it thins, or the picture would end there like cut with scissors."""
    s = Gas(n, seed); pics = []; nz = s.noise_oct(14, 4, .6)[0, 0]; rng = np.random.default_rng(seed); J = [(rng.normal(0, .030), rng.normal(0, .030), rng.normal(0, wide), rng.normal(0, wide), rng.uniform(.45, 1.25), rng.uniform(1.2, 3.6), rng.uniform(.018, .040)) for _ in range(count)]
    for i in range(frames):
        t = i / (frames - 1)
        for k in range(4):
            now = i + k / 4
            if now < 3.6:
                near = ((s.X > -.985) & (s.X < -.87)).float(); m = torch.zeros_like(s.X); V = torch.zeros(3, s.n, s.n, s.n, device=DEV)
                for y, z, ty, tz, sp, till, r in J:
                    if now > till: continue
                    g = torch.exp(-((s.Y - y - ty * (s.X + .93) * .5) ** 2 + (s.Z - z - tz * (s.X + .93) * .5) ** 2) / r ** 2) * near * (1 - now / (till + .3)); m = m + g; v = fast * sp * n / 128
                    V[0] += g * v; V[1] += g * v * ty; V[2] += g * v * tz
                a = m.clamp(0, 1); s.f[0, 0] += a * (.60 + .55 * nz).clamp(0, 2) * 1.5; s.u[0] = torch.lerp(s.u[0], V / (m + 1e-3), a[None])
            s.turbulence(.13 * n / 128, 16, 3); s.wall[0, 0][s.X < -.8] = 1; s.step(weight=.004, swirl=.20, drag=.045); s.f[:, 0] *= 1 - .012 - .05 * t * t
        root = ((s.X + 1) / (.05 + .75 * t)).clamp(0, 1); root = root * root * (3 - 2 * root); p = shade(torn(s, s.f[0, 0] * root, seed + 7, t), k=.095, out=out); g = grit(out, (i + .35) / frames, seed)[..., None]; al = p[..., 3:4].copy(); p[..., 3:4] = 1 - (1 - al) * (1 - g); lum = (p[..., :1] / (al + 1e-3) * al + .88 * g * (1 - .5 * al)) / (al + g * (1 - .5 * al) + 1e-3); p[..., :3] = lum * p[..., 3:4]; pics.append(p)
    return np.stack(pics)
def trickle(n, out=128, frames=8):
    """Dust and crumbs that trickle out of a crack in the ceiling. Top of the stream = left edge of the picture (it is drawn along the way down)."""
    rng = np.random.default_rng(54); N = 9000; born = rng.uniform(0, 1., N) ** 1.5; lane = rng.choice([-.62, -.20, .16, .60], N, p=[.2, .4, .25, .15]); y0 = lane * .62 + rng.normal(0, .035, N); side = rng.normal(0, .13, N) + lane * .20; size = rng.gamma(1.6, .30, N) + .35; speed = rng.uniform(.75, 1.15, N); wob = rng.uniform(0, 6.28, N); S = out * 2; pics = []
    for i in range(frames):
        t = (i + 1) / frames * 1.55; a = np.clip(t - born, 0, None); ok = a > 0; x = -.96 + 1.5 * speed * a * a + .16 * a; y = y0 + side * a + .015 * np.sin(wob + a * 7) * a; px = (x + 1) / 2 * S; py = (1 - y) / 2 * S; f = np.zeros((S, S), np.float32); w = (size * np.clip(1.25 - .55 * a, 0, 1))[ok]; np.add.at(f, (np.clip(py[ok], 0, S - 1).astype(int), np.clip(px[ok], 0, S - 1).astype(int)), w * (px[ok] < S - 2) * (np.abs(y[ok]) < .97))
        import cv2; grains = cv2.GaussianBlur(f, (0, 0), .8); streaks = cv2.GaussianBlur(f, (0, 0), sigmaX=S * .022, sigmaY=S * .009); cloud = cv2.GaussianBlur(f, (0, 0), sigmaX=S * .050, sigmaY=S * .034); soft = noise((S, S), S / 9, 540 + i // 3); q = 1 - np.exp(-(.30 * grains + .75 * streaks + 1.0 * cloud * (.4 + 1.2 * soft))); q *= smooth(1., .70, np.linspace(-1, 1, S)[None, :]) * smooth(-1., -.93, np.linspace(-1, 1, S)[None, :]); q *= 1 - smooth(.62, 1., i / (frames - 1)) * .75; gy, gx = np.gradient(cv2.GaussianBlur(q, (0, 0), S * .012)); k = 9.; o = np.zeros((S, S, 8), np.float32); g = .80 + .20 * np.clip(grains, 0, 1); o[..., :3] = (g * q)[..., None]; o[..., 3] = q; o[..., 4] = np.clip(-gx * k * 2, -.8, .8); o[..., 5] = np.clip(gy * k * 2, -.8, .8); o[..., 7] = .8; pics.append(o.reshape(out, 2, out, 2, 8).mean((1, 3)))
    return np.stack(pics)
def haze(n, out=256, frames=1):
    """One big quiet cloud."""
    s = Gas(n, 61); b, _ = blobs(s, 60, .55, .30, .7); s.f[0, 0] = b * (.55 + .5 * s.noise_oct(5, 5, .55)[0, 0]).clamp(0, 2); s.turbulence(.9 * n / 128, 5, 4); s.project()
    for _ in range(26): s.turbulence(.05, 8, 3); s.step(swirl=.12, drag=.01); s.f[:, 0] = F.avg_pool3d(s.f[:, 0:1], 3, 1, 1)[:, 0] * .25 + s.f[:, 0] * .75
    r = (s.X ** 2 + s.Y ** 2).sqrt(); s.f[0, 0] *= ((.97 - r) / .45).clamp(0, 1) ** 1.5; return shade(s.f[0, 0], k=.030, out=out)[None]
def blood_puff(n, out=64, frames=16):
    """Fine mist with drops in it, gone within a third of a second. Seen from the side it was thrown to: right."""
    s = Gas(n, 71); pics = []; b, _ = blobs(s, 16, .16, .10); X0 = -.55; b = torch.roll(b, int(X0 * n / 2), 2); s.f[0, 0] = b * (.5 + .8 * s.noise_oct(16, 4, .7)[0, 0]).clamp(0, 2.4); d, r = radial(s); d = torch.roll(d, int(X0 * n / 2), 4); s.u = b * (d * 2.0 + torch.tensor([3.4, .5, 0.], device=DEV).view(1, 3, 1, 1, 1)) * (.35 + s.noise(18)[0, 0].abs() * 1.2) * n / 128; s.turbulence(.7 * n / 128, 16, 3); s.project(); rng = np.random.default_rng(72); N = 90; ang = rng.normal(0, .55, N); sp = rng.gamma(3., .22, N); sz = rng.gamma(2., .010, N) + .010
    for i in range(frames):
        t = (i + .5) / frames; p = shade(s.f[0, 0], k=.15 * (1 - t) ** 1.2 + .01, out=out); c = np.array([.30, .014, .010], np.float32); a = p[..., 3:4]; lum = p[..., :1] / (a + 1e-4); p[..., :3] = c * (.45 + .8 * lum) * a
        yy, xx = np.meshgrid(np.arange(out) + .5, np.arange(out) + .5, indexing='ij'); q = np.zeros((out, out), np.float32); tt = t * 1.05; px = (X0 + np.cos(ang) * sp * tt * 1.6 + 1) / 2 * out; py = (1 - (np.sin(ang) * sp * tt * 1.6 - .5 * tt * tt + 1) / 2) * out
        for x, y, z in zip(px, py, sz * out * .5 * (1 - .5 * t)): q = np.maximum(q, np.clip(1.3 - np.hypot(xx - x, yy - y) / max(z, .35), 0, 1))
        q = (q * (1 - t) ** .5)[..., None]; p[..., :3] = p[..., :3] * (1 - q) + q * np.array([.16, .006, .004]); p[..., 3:4] = p[..., 3:4] * (1 - q) + q; p[..., 7] = .6; pics.append(p)
        for _ in range(3): s.step(weight=.01, swirl=.12, drag=.09); s.f[:, 0] *= .93
    return np.stack(pics)
def flash(e):
    """Brightness of glowing gas -> color: nearly white in the middle, orange, deep red at the edge."""
    q = 1 - np.exp(-np.clip(e, 0, None)); c = np.stack([np.clip(q * 1.05, 0, 1), .70 * q ** 1.75 + .28 * q ** 6, .30 * q ** 3.2 + .62 * q ** 9], -1); o = np.zeros((*q.shape, 8), np.float32); o[..., :3] = np.clip(c, 0, 1); o[..., 3] = q; o[..., 7] = 1; return o
def warped(out, seed, amount):
    """Coordinates that swim a little, more toward the outside: gas is never straight."""
    y, x = np.mgrid[0:out, 0:out].astype(np.float32); x = (x + .5) / out * 2 - 1; y = 1 - (y + .5) / out * 2; r = np.hypot(x, y); w = amount * np.clip(r * 1.5, .1, 1); return x + w * (fbm((out, out), out / 7, seed, 4) - .5), y + w * (fbm((out, out), out / 7, seed + 1, 4) - .5)
def tongue(u, v, length, wide, seed, soft=1.):
    """One tongue of flame along u from 0 to length: thin at its root, widest at 45 %, frayed at the tip, made of threads."""
    from lib import polar_noise; t = u / length; w = wide * (np.clip(t, 0, 1) ** .55) * np.sqrt(np.clip(1.06 - t, 0, 1)) * 1.6 + 1e-3; n = noise(u.shape, 5., seed) * 0; a = np.arctan2(v, np.clip(u, 1e-3, None) + .10); th = np.interp(a * 26 + 100 * (seed % 7), np.arange(-400, 1200), np.random.default_rng(seed).random(1600)); body = np.exp(-(v / w) ** 2 * 1.4) * (t > 0); fade = np.clip(1 - t, 0, 1) ** (.75 * soft) * smooth(-.02, .06, t); return body * fade * (.40 + 1.15 * th) + n
def muzzle_a(n, out=192):
    """Straight from the front or from behind: petals around the bore, as a flash hider makes them."""
    pics = []
    for v, petals in enumerate((5, 4, 6, 3)):
        rng = np.random.default_rng(910 + v); x, y = warped(out, 911 + 10 * v, .20); r = np.hypot(x, y); e = 2.6 * np.exp(-(r / .115) ** 2) + .55 * np.exp(-r / .13); a0 = rng.uniform(0, 6.28)
        for i in range(petals): a = a0 + i / petals * 2 * math.pi + rng.normal(0, .17); l = rng.uniform(.50, .93); c, s = math.cos(a), math.sin(a); e = e + 1.9 * tongue(x * c + y * s, -x * s + y * c, l, rng.uniform(.075, .125), 920 + 10 * v + i)
        for i in range(9): a = rng.uniform(0, 6.28); l = rng.uniform(.25, .6); c, s = math.cos(a), math.sin(a); e = e + .7 * tongue(x * c + y * s, -x * s + y * c, l, rng.uniform(.03, .06), 960 + 10 * v + i)
        e *= smooth(1., .80, np.hypot(*(np.mgrid[0:out, 0:out] + .5 - out / 2) / (out / 2))); pics.append(flash(e.astype(np.float32)))
    return np.stack(pics)
def muzzle_b(n, out=192):
    """From the side: a long tongue forward and short ones that burst out sideways close to the bore. The bore is at the left edge in the middle."""
    pics = []
    for v in range(4):
        rng = np.random.default_rng(930 + v); x, y = warped(out, 931 + 10 * v, .16); x = x + .93; e = 1.8 * np.exp(-((x - .03) / .075) ** 2 - (y / .075) ** 2) + 2.3 * tongue(x, y + .03 * rng.normal() * x, rng.uniform(1.35, 1.80), rng.uniform(.15, .21), 940 + 10 * v) + .9 * tongue(x - .45, y, rng.uniform(.8, 1.2), .22, 941 + 10 * v)
        for i in range(5): a = rng.choice([-1, 1]) * rng.uniform(.45, 1.15); l = rng.uniform(.35, .80); c, s = math.cos(a), math.sin(a); e = e + 1.2 * tongue(x * c + y * s, -x * s + y * c, l, rng.uniform(.06, .11), 944 + 10 * v + i)
        yy, xx = (np.mgrid[0:out, 0:out] + .5) / out * 2 - 1; e *= smooth(1., .84, np.abs(yy)) * smooth(1., .86, xx); pics.append(flash(e.astype(np.float32)))
    return np.stack(pics)
def muzzle_c(n, out=192):
    """A ball of burning powder: shotguns, pistols, short barrels."""
    from lib import polar_noise; pics = []
    for v in range(4):
        s = Gas(n, 120 + v, 3); rng = np.random.default_rng(920 + v); b, _ = blobs(s, 20, .30, .17); s.f[0, 1] = b * 1.1; d, r = radial(s); s.u = d * b * 2.6 * n / 128 * (1 + .8 * s.noise(7)[0, 0]).clamp(.1, 3); s.turbulence(1.2 * n / 128, 7, 3); s.project()
        for i in range(11): s.turbulence(.12 * n / 128, 8, 2); s.step(swirl=.10, drag=.03, source=s.f[:, 1:2] * .03); s.f[:, 1] = (s.f[:, 1] * .97 - .012).clamp(min=0)
        e = (s.f[0, 1].clamp(0, 1.5) ** 1.5).sum(0) * .17 * 128 / n; e = torch.flip(F.interpolate(e[None, None], size=(out, out), mode='bilinear', antialias=True, align_corners=False)[0, 0], (0,)).cpu().numpy(); y, x = np.mgrid[0:out, 0:out]; x = (x + .5) / out * 2 - 1; y = 1 - (y + .5) / out * 2; r = np.hypot(x, y); rays = polar_noise(np.arctan2(y, x), r * .3, 18, 1, 720 + v, 3); pics.append(flash((e * (.55 + .95 * rays) + 1.6 * np.exp(-(r / .13) ** 2)).astype(np.float32) * smooth(1., .8, r)))
    return np.stack(pics)
ALL = ['smoke', 'dust', 'burst', 'trickle', 'haze', 'blood_puff', 'muzzle_a', 'muzzle_b', 'muzzle_c']
if __name__ == '__main__':
    a = sys.argv[1:]; n = 160
    if '--size' in a: i = a.index('--size'); n = int(a[i + 1]); del a[i:i + 2]
    os.makedirs(os.path.join(here, 'frames'), exist_ok=True)
    for name in a or ALL: t = time.time(); f = edge_fade(globals()[name](n).astype(np.float32), 3); np.savez_compressed(os.path.join(here, 'frames', name + '.npz'), f=f.astype(np.float16)); print(f'{name} {f.shape} {time.time() - t:.1f} s, alpha up to {f[..., 3].max():.2f}, at the border {max(f[:, 5].max(), f[:, :, 5].max(), f[:, -6].max(), f[:, :, -6].max()):.2f}, {torch.cuda.max_memory_allocated() / 1e6 if DEV == "cuda" else 0:.0f} MB', flush=True)
