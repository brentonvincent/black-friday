"""Writes data/materials/weapons_a.json from what is painted so far, and the fine grain every gun shares (art/out/tex/wpn_grain_n.png).
Run with plain python after painting: python3 art/weapons/a_materials.py            (--grain draws the grain again, needs the venv python)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex"); WORK = os.path.join(ROOT, "build", "scratch", "weapons_a", "work"); OUT = os.path.join(ROOT, "data", "materials", "weapons_a.json")
FLAT = dict(wpn_pistol=([.030, .036, .034], .50, .3), wpn_mpistol=([.050, .052, .055], .46, .5), wpn_revolver=([.050, .054, .070], .30, .85), wpn_smg=([.050, .052, .055], .46, .5), wpn_rifle=([.050, .052, .055], .46, .5), wpn_hrifle=([.075, .060, .050], .44, .4),
            att_reddot=([.045, .046, .050], .46, .5), att_reddot_low=([.045, .046, .050], .46, .5), att_holo=([.045, .046, .050], .46, .5), att_scope4=([.045, .046, .050], .46, .5), att_suppressor=([.050, .050, .052], .50, .6), att_grip=([.024, .024, .025], .55, 0), att_laser=([.030, .030, .031], .52, 0))
IRONS = ("wpn_smg", "wpn_rifle", "wpn_hrifle"); GRAIN_MM = 26.0


def grain():
    """Tileable bead-blast texture: soft pits of two sizes (0.15 to 0.6 mm), 512 px for 26 mm. Only seen when a gun is close to the eye."""
    import numpy as np, cv2
    n = 512; r = np.random.default_rng(7); f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None] ** 2; h = 0
    for lo, hi, a in ((.05, .16, 1.0), (.14, .34, .8)): h = h + a * (lambda q: q / q.std())(np.real(np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * (np.exp(-f / hi ** 2) - np.exp(-f / lo ** 2)))))
    h = np.where(h > 0, h * .6, h); gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; k = .030 / np.sqrt((gx ** 2).mean()); v = np.stack([-gx * k, gy * k, np.ones_like(gx)], 2); v /= np.linalg.norm(v, axis=2, keepdims=True)
    cv2.imwrite(os.path.join(TEX, "wpn_grain_n.png"), np.round((v * .5 + .5) * 255).astype(np.uint8)[..., ::-1]); print("grain written, mean slope", round(float(np.sqrt((gx ** 2 + gy ** 2).mean()) * k), 3))


def main():
    out = {}; old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for n, (tint, rough, metal) in FLAT.items():
        surf = "plastic" if n in ("att_grip", "att_laser") else "metal"
        if os.path.exists(os.path.join(TEX, n + "_orm.png")):
            m = dict(albedo=f"tex/{n}_a", normal=f"tex/{n}_n", orm=f"tex/{n}_orm", surface=surf)
            try: s = json.load(open(os.path.join(WORK, n + ".json"))); m.update(detail="tex/wpn_grain_n", detail_scale=round(s["tex"] / s["info"]["texels_per_mm"] / GRAIN_MM, 2))
            except OSError: m.update({k: v for k, v in old.get(n, {}).items() if k.startswith("detail")})                             # work files are temporary: without them the last known grain size stays
        else: m = dict(tint=tint, rough=rough, metal=metal, surface=surf)
        out[n] = m
        if n in IRONS: out[n + "_irons"] = dict(m)
    out["optic_glass"] = dict(tint=[.42, .50, .62], rough=.03, metal=0, mode="glass", surface="glass")
    out["wpn_glow_green"] = dict(tint=[.05, .12, .06], rough=.4, metal=0, emissive_color=[.12, 1.0, .30], emissive_scale=.9, surface="glass"); out["wpn_glow_orange"] = dict(tint=[.30, .09, .02], rough=.4, metal=0, emissive_color=[1.0, .30, .05], emissive_scale=.9, surface="glass")
    p = OUT; open(p + ".tmp", "w").write("{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in out.items()) + "\n}\n"); os.replace(p + ".tmp", p); print("materials:", sum("albedo" in v for v in out.values()), "textured of", len(out))


if __name__ == "__main__":
    if "--grain" in sys.argv: grain()
    main()
