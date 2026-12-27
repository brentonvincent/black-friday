#!/usr/bin/env python3
"""The listening film: every new sound of the second level, numbered, with its name on the screen, exactly as loud as in the game, so that a person can say which number sounds wrong. At most one minute.
   BF_AUDIO_TMP=<rec> test_client_audio listen          records listen.wav and listen.rows (what lies where on the tape)
   audio_src/listen_film.py <rec> <folder with stills 1280 x 720> <out.mp4> [check]          check: decodes the film again and compares every number with its recording"""
import os, subprocess, sys, wave, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
REC, STILLS, OUT = sys.argv[1:4]; SR, FPS, GAP, HEAD = 48000, 30, .33, 2.2; F = lambda s, n: ImageFont.truetype(f"/usr/share/fonts/noto/NotoSans-{s}.ttf", n); BIG, MID, SMALL, NAME = F("Bold", 44), F("Regular", 25), F("Regular", 20), F("Bold", 23)
w = wave.open(f"{REC}/listen.wav"); TAPE = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32) / 32768; ROWS = {l.split()[2]: (float(l.split()[0]), float(l.split()[1])) for l in open(f"{REC}/listen.rows")}
def cut(name, sec=None, out=.06, find=False, late=0.):
    """A piece of the tape. find: starts just before the first step, so that no step is cut in two."""
    a, b = ROWS[name]; a += late; sec = sec or b - a
    if find:
        x = np.abs(TAPE[int(a * SR):int((a + .75) * SR)]).max(1); m = len(x) // 240; e = x[:m * 240].reshape(m, 240).max(1); quiet = np.array([e[max(0, i - 8):i + 1].mean() if i else 1 for i in range(m)]); jump = [i for i in range(8, m) if e[i] > .30 * e.max() and e[i] > 2.2 * quiet[i - 1]]
        if jump: a += jump[0] * .005 - .02
    x = TAPE[int(a * SR):int((a + sec) * SR)].copy(); k = min(len(x), int(out * SR)); x[-k:] *= np.linspace(1, 0, k)[:, None]; x[:144] *= np.linspace(0, 1, 144)[:, None]; return x
WHO = (("light", "Looter", .60), ("you", "You", .70), ("heavy", "Heavy", .86), ("jug", "Juggernaut", 1.20), ("dog", "Dog", .60), ("robo", "Robot dog", .64))
def floor(name, extra=0.): return [(who, cut(f"{name}_{key}", sec + extra, find=True)) for key, who, sec in WHO]
S = [("Steps on the grating", "The walkways over the store. One after the other:", "grating", floor("grating", .06)), ("Steps on tear plate", "The gallery in the dock.", "plate", floor("plate")), ("Steps on the stairs", "", "stairs2", floor("stairs")), ("Steps on tiles", "The security office.", "carpet", floor("tiles")), ("Steps on plywood", "The loft over the stock room.", "plywood", floor("plywood")),
     ("A soldier runs above you", "You stand below. Can you tell that he is up there?", "over_run3", cut("over_soldier", 1.5, find=True)), ("A Heavy above you", "", "over_heavy", cut("over_heavy", 1.9, find=True)), ("The Juggernaut above you", "The whole walkway groans.", "over_jug", cut("over_jug", 2.1, find=True)), ("A dog above you", "", "over_dog", cut("over_dog", 1.1, find=True)), ("Somebody walks in the office above you", "Heard through its floor and the ceiling.", "over_office", cut("over_office", 1.4, find=True)),
     ("Up a ladder", "Hands and boots on the rungs, then over the edge.", "ladder_up2", cut("ladder_up", 2.0, late=.65)), ("Down a ladder", "Sliding, then both feet on the floor.", "ladder_down2", cut("ladder_down", 1.6)),
     ("Shell cases on the grating", "Pistol, rifle, shotgun. Without the shots.", "cases_a", cut("cases", 2.2)), ("A gun falls on the grating", "", "gun", cut("gun", .95)), ("A hand grenade on the grating", "", "frag", cut("frag", 1.1)), ("A claymore on the grating", "", "claymore2", cut("claymore", .9)), ("Somebody jumps down on the grating", "", "land", cut("land", .8)), ("Somebody falls dead on the grating", "", "body", cut("body", 1.0)),
     ("A bullet strikes a bar of the grating", "Three shots with the silenced pistol from below.", "ping4", cut("ping", 1.65)), ("Blood drips through", "You stand below.", "blood3", cut("blood", 2.3, late=2.2)), ("A grenade on the walkway", "The steel goes on ringing.", "ring2", cut("ring", 2.8, .5))]
def card(title, sub, still, no, x):
    q = cv2.resize(cv2.imread(f"{STILLS}/{still}.png"), (1280, 720), interpolation=cv2.INTER_AREA).astype(np.float32); q = np.clip(255 * (q / 255) ** .80, 0, 255); y = np.linspace(0, 1, 720)[:, None, None]; q *= 1 - .88 * np.clip((y - .56) / .30, 0, 1) ** 1.1; im = Image.fromarray(cv2.cvtColor(q.astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im)
    if no: d.text((40, 462), str(no), font=F("Bold", 92), fill=(255, 200, 90)); d.text((1240, 686), f"{no} of {len(S)}", font=SMALL, fill=(170, 170, 166), anchor="rs")
    left = 40 + (int(d.textlength(str(no), font=F("Bold", 92))) + 28 if no else 0); d.text((left, 490), title, font=BIG, fill=(255, 255, 255)); d.text((left, 548), sub, font=MID, fill=(205, 205, 200))
    if x is not None:
        for i, p in enumerate(np.array_split(np.abs(x).max(1), 300)): a = max(1, int(30 * float(p.max()) ** .6)); d.rectangle((40 + i * 4, 652 - a, 42 + i * 4, 652 + a), fill=(150, 150, 146))
    return im
sound = [np.zeros((round(HEAD * SR), 2), np.float32)]; plan = []; t = HEAD
for title, sub, still, x in S:
    parts = x if isinstance(x, list) else [("", x)]; x = np.concatenate([p for _, p in parts]); plan.append((t, title, sub, still, parts, x)); pad = round((round((t + len(x) / SR + GAP) * FPS) / FPS) * SR) - round(t * SR) - len(x); sound += [x, np.zeros((pad, 2), np.float32)]; t += (len(x) + pad) / SR
a = np.concatenate(sound); wav = OUT + ".wav"; o = wave.open(wav, "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()); o.close()
f = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1280x720", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-threads", "4", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
bgr = lambda im: cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR); n = 0; words = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty twenty-one twenty-two twenty-three".split()[len(S)].capitalize()
c = bgr(card("The second level, to listen to", f"{words} numbers in one minute, exactly as loud as in the game. Which ones sound wrong?", "grating", 0, None)).tobytes()
while n / FPS < HEAD - 1e-6: f.stdin.write(c); n += 1
for i, (t0, title, sub, still, parts, x) in enumerate(plan):
    base = card(title, sub, still, i + 1, x); at = t0; pics = []
    for k, (who, p) in enumerate(parts):
        im = base.copy(); d = ImageDraw.Draw(im); px = 40
        if len(parts) > 1:
            for j, (other, _) in enumerate(parts): d.text((px, 592), other, font=NAME, fill=(255, 200, 90) if j == k else (140, 140, 136)); px += int(d.textlength(other, font=NAME)) + 34
        pics.append((at, bgr(im))); at += len(p) / SR
    end = plan[i + 1][0] if i + 1 < len(plan) else len(a) / SR
    while n / FPS < end - 1e-6:
        now = n / FPS + .5 / FPS; q = [p for s, p in pics if s <= now + 1e-6][-1] if now >= pics[0][0] else pics[0][1]; k = (now - t0) / (len(x) / SR); z = q
        if 0 <= k <= 1: z = q.copy(); px = 40 + int(1200 * k); z[616:688, px:px + 3] = (90, 200, 255)
        f.stdin.write(z.tobytes()); n += 1
f.stdin.close(); print("exit", f.wait(), f"{len(a) / SR:.1f} s, {len(S)} numbers, peak {20 * np.log10(np.abs(a).max()):.1f} dB")
if "check" in sys.argv:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", OUT, "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True).stdout; b = np.frombuffer(raw, np.int16).reshape(-1, 2).astype(np.float32) / 32768; bad = 0
    for i, (t0, title, _, _, _, x) in enumerate(plan):
        s = round(t0 * SR); y = b[s:s + len(x)]; m, u = x.mean(1), y.mean(1); k = min(len(m), len(u)); r = float((m[:k] * u[:k]).sum() / np.sqrt((m[:k] ** 2).sum() * (u[:k] ** 2).sum() + 1e-12)); lv = 10 * np.log10((y ** 2).mean() / (x ** 2).mean()); bad += r < .97 or abs(lv) > .3; print(f"  {i + 1:2d} {t0:6.2f} s {len(x) / SR:5.2f} s  loudest {20 * np.log10(np.abs(x).max()):6.1f} dB  same as the recording {r:.3f}, level {lv:+.2f} dB  {title}")
    print("film", "ok" if not bad else f"{bad} numbers differ", f"{len(b) / SR:.1f} s"); os.remove(wav); sys.exit(bad > 0)
