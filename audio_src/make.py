"""Builds data/snd. Usage: run.sh make.py [group or sound name ...]   (no arguments: everything)
run.sh make.py regain: only writes changed levels (punch, lufs, pitch, vary_db, prio of the recipes) into the existing files, without synthesizing anything. For mixing.
Runs a few worker processes; a full build takes a couple of minutes. Files that are no longer in the registry are removed."""
import json, os, struct, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bfw, recipes
import synth as S

GROUPS = ["guns", "guns_more", "raygun", "sight", "impacts", "foley", "upper", "launchers", "creatures", "voices", "machines", "vehicles", "tank", "doors", "ambience", "sky", "ui", "music"]
MANIFEST = os.path.join(HERE, "manifest.json")


def load_all():
    for g in GROUPS:
        if os.path.exists(os.path.join(HERE, g + ".py")):
            __import__(g)
    return recipes.SOUNDS


def build(job):
    name, file, v = job
    load_all(); s = recipes.SOUNDS[name]; t = time.time(); x = np.asarray(s.render(v), float)
    if not np.isfinite(x).all():
        raise ValueError(file + " is not finite")
    if not s.loop:                                                        # one-shots start and end in silence
        x = S.fades(x, .00025, min(.01, len(x) / S.SR * .2))
    x = x - (x.mean(0) if s.loop else 0); x = S.norm(x, s.peak); pu, lu = S.punch(x), S.lufs(x)
    gain = float(S.db(s.punch - pu)) if s.punch is not None else float(S.db((s.lufs if s.lufs is not None else -30) - lu))
    y = bfw.halve(x, s.loop) if s.half else x; k = min(1.0, .99 / np.abs(y).max())            # filtering can lift a peak
    size, snr = bfw.write(file, y * k, gain=gain / k, rate=24000 if s.half else 48000, pitch_var=s.pitch, gain_var_db=s.vary_db, priority=s.prio, loop=True if s.loop else None, stream=s.stream, adpcm=not s.pcm, loudness=lu)
    return file, dict(sound=name, group=s.group, seconds=round(len(x) / S.SR, 3), channels=1 if x.ndim == 1 else 2, bytes=size, play_gain_db=round(20 * np.log10(gain), 2), punch=round(pu + 20 * np.log10(gain), 1), lufs=round(lu + 20 * np.log10(gain), 1), peak_at_play_db=round(20 * np.log10(np.abs(x).max() * gain), 1), codec_snr_db=round(snr, 1), loop=s.loop), time.time() - t


def regain():
    man = json.load(open(MANIFEST)); n = 0
    for s in load_all().values():
        for f, _ in s.files():
            p = os.path.join(bfw.OUT, f + ".bfw"); m = man.get(f)
            if m is None or not os.path.exists(p):
                print("not built yet:", f); continue
            d = (s.punch - m["punch"]) if s.punch is not None else ((s.lufs if s.lufs is not None else -30) - m["lufs"]); b = bytearray(open(p, "rb").read()); g, pv, gv = struct.unpack_from("<fff", b, 24); new = (g * 10 ** (d / 20) if abs(d) > .04 else g, s.pitch, s.vary_db)
            if abs(d) <= .04 and b[7] == s.prio and np.allclose((pv, gv), new[1:], atol=1e-6):
                continue
            b[7] = s.prio; struct.pack_into("<fff", b, 24, *new); tmp = p + ".tmp"; open(tmp, "wb").write(b); os.replace(tmp, p); n += 1
            if abs(d) > .04:
                m["play_gain_db"] = round(m["play_gain_db"] + d, 2); m["punch"] = round(m["punch"] + d, 2); m["lufs"] = round(m["lufs"] + d, 2); m["peak_at_play_db"] = round(m["peak_at_play_db"] + d, 2)
    json.dump(man, open(MANIFEST, "w"), indent=0); print(n, "files changed"); return 0


def main():
    if sys.argv[1:] == ["regain"]:
        return regain()
    want = sys.argv[1:]; all_ = load_all(); jobs = [(s.name, f, v) for s in all_.values() if not want or s.group in want or s.name in want or any(s.name.startswith(w[:-1]) for w in want if w.endswith("*")) for f, v in s.files()]
    man = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}; t = time.time(); bad = 0
    with ProcessPoolExecutor(int(os.environ.get("BF_JOBS", "4"))) as ex:
        for j, f in [(j, ex.submit(build, j)) for j in jobs]:
            try:
                file, info, _ = f.result(); man[file] = info
            except Exception as e:                                        # one broken recipe must not hide the others
                bad += 1; print("FAILED", j[1], type(e).__name__, e, file=sys.stderr)
    names = {f for s in all_.values() for f, _ in s.files()}
    for f in os.listdir(bfw.OUT):
        if f.endswith(".bfw") and f[:-4] not in names:
            os.remove(os.path.join(bfw.OUT, f))
    man = {k: man[k] for k in sorted(man) if k in names}; json.dump(man, open(MANIFEST, "w"), indent=0)
    print(f"{len(jobs)} files in {time.time() - t:.0f} s, {bad} failed; all sounds: {len(man)} files, {sum(m['bytes'] for m in man.values()) / 1e6:.1f} MB, {sum(m['seconds'] for m in man.values()):.0f} s")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
