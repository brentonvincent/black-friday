#!/usr/bin/env python3
"""The inside of tools/two.sh: plays one scene with two to four copies of the game on this PC."""
import argparse, ctypes, filecmp, glob, hashlib, json, math, os, re, shlex, shutil, signal, struct, subprocess, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); STAND = os.path.join(ROOT, "tests/net/standins.py"); SCENES = os.path.join(ROOT, "tests/scripts/two"); FONT = os.path.join(ROOT, "docs/hud_styles/kit/bf_bold.ttf")
SAID_SO = 3                                                 # exit code of the inner side after it has printed its FAIL line
PICTURE = re.compile(r"^\s*(?:[A-Z]\w*:\s+)?(shot|film|measure|menu|click|point|text)\b", re.M)      # these need the graphics card

def options():
    ap = argparse.ArgumentParser(prog="tools/two.sh", description="Two to four copies of the game play one scene together on this PC. No window, no sound, nothing leaves the PC.", epilog="A scene can bring its own options in a line 'options: --delay 60 --homes normal,same'; what is typed here counts more. Exit: 0 all good, 1 something failed, 2 wrong use.")
    ap.add_argument("game", help="the program, for example build/app/blackfriday"); ap.add_argument("scenes", nargs="*", help="scene files; none = all in tests/scripts/two that take no pictures")
    ap.add_argument("--delay", type=float, default=30, help="milliseconds one way between any two players (30)"); ap.add_argument("--jitter", type=float, default=4, help="that varies by so many milliseconds (4)"); ap.add_argument("--loss", type=float, default=1, help="percent of the packets that get lost, each way (1)"); ap.add_argument("--rate", type=float, default=0, help="how many megabits a second the line of each home carries, each way; only with --homes (0 = no limit)")
    ap.add_argument("--homes", help="a home with a real Linux router and a firewall on the PC for each copy, in the order in which they appear: normal, upnp, nat-pmp, open, difficult, diff+upnp, provider, public (see tests/net/lab.py), or 'same' = in the same home as the copy before. Without it all copies are in one home network")
    ap.add_argument("--size", default="1920x1080", help="of the pictures (1920x1080)"); ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="a setting for every copy, may be repeated"); ap.add_argument("--out", help="folder for the pictures (shots/two/<scene>)")
    ap.add_argument("--own", action="append", default=[], metavar="NAME=PROGRAM", help="this player plays with another program than the rest, for example an older version (tools/as_version.sh makes one); may be repeated. A folder (tools/test_game.py makes one) is copied for this run: a finished game that can hand itself on and be replaced by a newer one")
    ap.add_argument("--called", default="", metavar="1.2=1.4,1.3=1.5", help="the versions that a scene speaks of have other numbers in this run (tools/test_update.py --old --new)")
    ap.add_argument("--fresh", action="store_true", help="the first evening: no copy is told what its player is called, so the game asks for it on the Host and Join screens")
    ap.add_argument("--leftovers", action="store_true", help="half-written notes lie where the copies meet, as if a copy had died while writing: nobody may take them for a player")
    ap.add_argument("--limit", type=float, default=150, help="give up after that many seconds of play (150)"); ap.add_argument("--jobs", type=int, default=3, help="that many scenes at the same time (3), those with pictures always one after the other")
    ap.add_argument("--log", action="store_true", help="print everything the copies say"); ap.add_argument("--keep", action="store_true", help="keep scripts, logs and data folders also when all went well"); ap.add_argument("--inside", action="store_true", help=argparse.SUPPRESS); return ap

class Scene:
    """Lines 'Sam: start' are for that copy, lines without a name for everybody. Each copy gets the whole file with the lines of the others left empty, so that every message names the right line."""
    def __init__(self, path, called=""):
        names = dict(w.split("=") for w in called.split(",") if w)
        self.name = os.path.splitext(os.path.basename(path))[0]; self.players = []; self.lines = []; self.options = []; self.about = ""; self.folders = {}; self.after = {}; self.disk = {}; self.hurt = {}; self.text = re.sub(r"(?<![\w.])\d+\.\d+(?:\.\d+)?(?!\.?\w)", lambda m: names.get(m[0], m[0]), open(path, encoding="utf-8").read())
        for line in self.text.split("\n"):
            who = re.match(r"\s*([A-Z]\w*):\s+(.*)", line); opt = re.match(r"\s*(options|folders|after|disk|hurt):\s*(.*)", line)
            if opt and opt[1] == "options": self.options += shlex.split(opt[2], comments=True); self.lines.append(("", ""))
            elif opt: getattr(self, opt[1]).update(w.split() for w in opt[2].split(",")); self.lines.append(("", ""))             # folders: Sam 1.3, Alex 1.2 = who needs which finished game (--own); after: Alex 1.3 = the version in that folder at the end; disk: Alex full, Kim locked = see disks()
            elif who:
                if who[1] not in self.players: self.players.append(who[1])
                self.lines.append((who[1], who[2]))
            else:
                if not self.about and line.startswith("#"): self.about = line.strip("# ")
                self.lines.append(("", line))
        self.pictures = bool(PICTURE.search(self.text)); self.sleeps = bool(re.search(r"^\s*[A-Z]\w*:\s+asleep\b", self.text, re.M))
    def script(self, who, out):
        """-> [(seconds to wait before, text)]: more than one when this copy crashes and comes back. Before 'update restart': None, the same program goes on with it by itself, as a newer version."""
        parts = [[0, []]]
        for n, (name, line) in enumerate(self.lines):
            mine = line if name in ("", who) else ""; w = mine.split()
            if w[:1] == ["shot"] and len(w) > 1:                                                          # a picture that everybody takes is taken at the same moment
                pic = w[1][:-4] if w[1].endswith(".png") else w[1]; mine = "shot %s/%s_%s.png" % (out, pic, who)
                if not name or "together" in w: mine += " together %s %s" % (w[3] if len(w) > 3 else "1", os.path.basename(pic))
            elif w[:1] == ["film"] and len(w) > 1 and w[1] != "off": mine = "film %s/%s_%s %s" % (out, w[1], who, " ".join(w[2:]))
            elif w[:1] == ["asleep"]: mine = "cut -" + w[1]                                               # the copy itself only asks for it, like for a cut, so older versions of the game can do it, too
            elif w[:1] == ["crash"]: parts[-1][1].append("crash"); parts.append([float(w[1]) if len(w) > 1 else 1.0, [""] * (n + 1)]); continue
            elif w[:2] == ["update", "restart"]: parts[-1][1].append("update restart {next}"); parts.append([None, [""] * (n + 1)]); continue
            parts[-1][1].append(mine)
        parts[-1][1].append("meet the_end 0"); return [(t, "\n".join(l) + "\n") for t, l in parts]

def die_with_parent(): ctypes.CDLL(None).prctl(1, signal.SIGKILL)
def sh(cmd): return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True).stdout
CUT = "table inet cut {\n chain i { type filter hook input priority -300; %s drop; }\n chain o { type filter hook output priority -300; %s drop; }\n}\n"

class Network:
    """Everything here lives in network namespaces that belong to this run only and disappear with it."""
    def __init__(self, a, copies):
        self.homes = a.homes.split(",") if a.homes else []; self.procs = []; self.cuts = {}
        if self.homes:
            sys.path.insert(0, os.path.join(ROOT, "tests/net")); import lab
            if len(self.homes) != copies: sys.exit("--homes needs one word for each of the %d copies" % copies)
            wrong = [h for h in self.homes if h != "same" and h not in lab.ROUTERS]
            if wrong or self.homes[0] == "same": sys.exit("--homes knows: %s, and 'same' for everybody but the first" % ", ".join(lab.ROUTERS))
            self.lab = lab.Lab(a.rate); h = self.homes; line = (a.delay, a.loss, a.jitter); self.lab.build(h[0], h[1] if h[1] != "same" else h[0], same_home=h[1] == "same", delay=a.delay, loss=a.loss, jitter=a.jitter); at = "A" if h[1] == "same" else "B"
            for i in range(2, copies):
                side = "ABCD"[i]
                if h[i] == "same": self.lab.pc(side, "r" + at, 20 + i, True)
                else: self.lab.home(side, lab.ROUTERS[h[i]], i + 1, *line, True); at = side
            self.options = ["--net", "broker=" + ",".join(b + ":1883" for b in lab.BROKERS), "--net", "stun=" + ",".join(s + ":3478" for s in lab.STUNS)]
        else:
            sh("ip link set lo up")
            for what in ("broker", "stun"): self.procs.append(subprocess.Popen([sys.executable, STAND, what, "127.0.0.1", "1883" if what == "broker" else "3478"], preexec_fn=die_with_parent))
            self.options = ["--net", "broker=127.0.0.1:1883", "--net", "stun=127.0.0.1:3478", "--net", "delay=%g" % a.delay, "--net", "jitter=%g" % a.jitter, "--net", "loss=%g" % a.loss]; time.sleep(.3)
    def at(self, i): return ["ip", "netns", "exec", "pc" + "ABCD"[i]] if self.homes else []
    def cut(self, i, seconds):                              # one home: nobody hears anybody. Otherwise the cable of that PC is out
        rest = "meta l4proto { tcp, udp } oifname \"lo\"" if not self.homes else "oifname != \"lo\""; subprocess.run(self.at(i) + ["nft", "-f", "-"], input=CUT % (rest.replace("oifname", "iifname"), rest), text=True, check=True); self.cuts[i] = time.time() + seconds
    def mend(self):
        for i, t in list(self.cuts.items()):
            if time.time() >= t: subprocess.run(self.at(i) + ["nft", "delete", "table", "inet", "cut"], check=True); del self.cuts[i]

class Copy:
    def __init__(self, i, name, parts, a, net, tmp, scene):
        self.i, self.name, self.parts, self.net, self.tmp = i, name, parts, net, tmp; self.k = 0; self.proc = None; self.wake = self.fell = 0; self.next = time.time(); self.done = False; self.bad = ""; self.logfile = "%s/%s.log" % (tmp, name); self.scene = scene; self.a = a; os.makedirs("%s/%s" % (tmp, name), exist_ok=True); open(self.logfile, "w").close()
    def told(self):                                         # {room} and {password} in a line are what the first player has printed (print room password). He reads it to the others, so a copy with such a line starts only then
        at, text = self.parts[self.k]; rest = [k for k in range(self.k + 1, len(self.parts))]
        for word in set(re.findall(r"\{(room|password)\}", text)):
            said = re.search(r"\b%s=(.+?)(?=  |$)" % word, open("%s/%s.log" % (self.tmp, self.a.first), errors="replace").read(), re.M)
            if not said: return False
            text = text.replace("{%s}" % word, said[1])
            for k in rest: self.parts[k] = (self.parts[k][0], self.parts[k][1].replace("{%s}" % word, said[1]))
        self.parts[self.k] = (at, text); return True
    def start(self):
        path = lambda k: "%s/%s.%s%s.txt" % (self.tmp, self.scene, self.name, "" if not k else ".%d" % (k + 1)); script = path(self.k); last = self.k + 1
        while last < len(self.parts) and self.parts[last][0] is None: last += 1
        for k in range(self.k, last): open(path(k), "w").write(self.parts[k][1].replace("{next}", path(k + 1)))
        self.k = last - 1
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "PULSE_SERVER", "DBUS_SESSION_BUS_ADDRESS", "XDG_RUNTIME_DIR")}; env.update(PATH=self.tmp + "/bin:" + env.get("PATH", ""), XDG_DATA_HOME="%s/%s" % (self.tmp, self.name), BF_MEET=self.tmp + "/meet", BF_COPY=str(self.i + 1), BF_COPIES=str(self.a.copies))
        if self.name in self.a.folders: env["BF_UPDATE_TEST"] = "1"
        if self.a.asleep:
            env.update(LD_PRELOAD=self.a.asleep, BF_SLEPT="%s/%s.slept" % (self.tmp, self.name), ASAN_OPTIONS="verify_asan_link_order=0:" + env.get("ASAN_OPTIONS", ""))
            if not os.path.exists(env["BF_SLEPT"]): open(env["BF_SLEPT"], "wb").write(struct.pack("d", 0))
        cmd = self.net.at(self.i) + [self.a.programs.get(self.name, self.a.game), "--script", script, "--size", self.a.size] + ([] if self.a.fresh else ["--name", self.name]) + self.net.options + ([] if self.name in self.a.folders else self.net.data)
        for s in self.a.set: cmd += ["--set", s]
        self.proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=open(self.logfile, "a"), stderr=subprocess.STDOUT, preexec_fn=die_with_parent)
    def family(self, pid):                                  # after an update the game is a child of its start script
        try: return [pid] + [q for t in os.listdir("/proc/%d/task" % pid) for c in open("/proc/%d/task/%s/children" % (pid, t)).read().split() for q in self.family(int(c))]
        except OSError: return []
    def asleep(self, seconds):                              # the lid is closed: the program and its clock stand still, all others go on
        for p in self.family(self.proc.pid): os.kill(p, signal.SIGSTOP)
        self.fell = time.time(); self.wake = self.fell + seconds
    def awake(self):
        f = "%s/%s.slept" % (self.tmp, self.name); k = open(f, "r+b"); all = struct.unpack("d", k.read(8))[0] + time.time() - self.fell; k.seek(0); k.write(struct.pack("d", all)); k.close(); self.wake = 0
        for p in self.family(self.proc.pid): os.kill(p, signal.SIGCONT)
        self.net.cut(self.i, 2)                             # Wi-Fi needs a moment
    def step(self):
        if self.done: return
        if self.wake:
            if time.time() >= self.wake: self.awake()
            return
        if not self.proc:
            if time.time() >= self.next and self.told(): self.start()
            return
        rc = self.proc.poll()
        if rc is None: return
        self.proc = None
        if self.k + 1 < len(self.parts) and rc == -signal.SIGKILL: self.k += 1; self.next = time.time() + self.parts[self.k][0]; return            # it crashed as the scene wanted, and comes back
        self.done = True
        if rc: self.bad = "ended with %d" % rc if rc != 1 else "a check failed"
        if rc not in (0, 1) or self.k + 1 < len(self.parts): open(self.tmp + "/meet/stop", "w").close()                                          # nobody should wait for this one any more

# ---- do they see the same? ----
def read_state(path):
    things = {}
    for line in open(path):
        head, _, rest = line.rstrip("\n").partition(" | "); w = head.split(); key = w[0]; nums = []
        for x in w[1:]:
            try: nums.append(float(x))
            except ValueError: nums.append(x)
        while key in things: key += "'"
        things[key] = (nums, rest)
    return things
def compare(tmp, copies):
    """What each copy had on its screen when they met: the same enemies, doors, lights, carts, money? -> lines for people"""
    out = []; when = {}                                     # in the order in which it happened
    for f in glob.glob(glob.escape(tmp) + "/meet/state.*"): w = os.path.basename(f)[6:].rsplit(".", 1)[0]; when[w] = min(when.get(w, 1e18), os.path.getmtime(f))
    words = sorted(when, key=when.get)
    for word in words:
        seen = {c.name: read_state(f) for c in copies for f in ["%s/meet/state.%s.%d" % (tmp, word, c.i + 1)] if os.path.exists(f)}
        if len(seen) < 2: continue
        names = list(seen); base = seen[names[0]]; me = {n: s.pop("me") for n, s in seen.items()}; own = {n: "player%d" % m[0][0] for n, m in me.items()}
        for other in names[1:]:
            if me[other][1] != me[names[0]][1]: continue    # he is in another room
            far, lone, odd, count = {}, [], [], {}
            for key in sorted(set(base) | set(seen[other])):
                kind = re.match(r"[a-z]+", key)[0]
                if kind == "flying": continue
                if key in (own[names[0]], own[other]): kind = "himself" if key == own[other] else "host" if key == own[names[0]] and own[names[0]] == "player0" else "himself"      # his own body is ahead of what the others have heard from him: that is the time on the way, not a fault
                if key not in base or key not in seen[other]: lone.append("%s only for %s" % (key, names[0] if key in base else other)); continue
                (n0, t0), (n1, t1) = base[key], seen[other][key]; count[kind] = count.get(kind, 0) + 1
                if kind in ("player", "enemy", "cart", "pickup", "himself", "host"): far[kind] = max(far.get(kind, (0, "")), (math.dist(n0[:3], n1[:3]), key))
                same = n0 == n1 if kind == "circuit" else n0[:2] == n1[:2] and abs(n0[2] - n1[2]) < .3 if kind == "wave" else t0 == t1
                if not same: odd.append("%s: %s has '%s', %s has '%s'" % (key, names[0], t0 or n0, other, t1 or n1))
            words_for = {"enemy": "enemies", "circuit": "power circuits", "wave": "the wave", "player": "other players", "host": "the host", "himself": other + "'s own body"}
            out.append("%s, %s and %s: %s" % (word, names[0], other, ", ".join((words_for[k] if k in ("wave", "host", "himself") else "%d %s" % (n, words_for.get(k, k + "s"))) + (" (at most %.0f cm apart)" % (far[k][0] * 100) if k in far else "") for k, n in count.items())))
            out += ["   " + x for x in (odd + lone)[:12]]
    return out

def number(game): r = subprocess.run([game + "/blackfriday", "--version"], capture_output=True, text=True); return (r.stdout.split() or ["?"])[-1]
def same_game(at, games):
    """Which of these finished games lies in the folder, byte for byte and with the same rights? The maps beside the store need not be there: an update does not bring them. -> its folder or None"""
    def same(x, y):
        if os.path.isdir(x): return os.path.isdir(y) and not os.path.islink(y) and sorted(os.listdir(x)) == sorted(os.listdir(y)) and all(same(x + "/" + n, y + "/" + n) for n in os.listdir(x))
        return os.path.isfile(y) and not os.path.islink(y) and os.stat(x).st_mode == os.stat(y).st_mode and filecmp.cmp(x, y, shallow=False)
    return next((g for g in games if all(same(g + "/" + n, at + "/" + n) for n in os.listdir(g) if n != "maps" or os.path.lexists(at + "/maps"))), None)
def disks(a, tmp, scene):
    """disk: Alex full = his game lies on a small disk of its own, with 20 MB free until he comes to the meeting point 'room'. disk: Kim locked = nobody may write into the folder of the game or beside it. disk: Alex small = where his game keeps its own things, with the maps he gets, there are 20 MB, and more from the meeting point 'room' on."""
    for n, how in scene.disk.items():
        if how == "small":
            os.makedirs("%s/%s" % (tmp, n)); sh("mount -t tmpfs -o size=120m none '%s/%s'" % (tmp, n))
            with open("%s/%s/evening.mkv" % (tmp, n), "wb") as f: os.posix_fallocate(f.fileno(), 0, 100 << 20)
            continue
        at = os.path.dirname(os.path.dirname(a.programs[n])); size = sum(e.stat().st_size for e in os.scandir(at + "/BlackFriday"))
        if how == "locked": sh("mount --bind '%s' '%s' && mount -o remount,bind,ro '%s'" % (at, at, at)); continue
        os.rename(at, at + ".was"); os.makedirs(at); sh("mount -t tmpfs -o size=%d none '%s' && cp -a '%s.was/BlackFriday' '%s/'" % (size * 2 + (90 << 20), at, at, at)); shutil.rmtree(at + ".was"); os.makedirs(at + "/BlackFriday/films")
        with open(at + "/BlackFriday/films/evening.mkv", "wb") as f: v = os.statvfs(at); os.posix_fallocate(f.fileno(), 0, v.f_bavail * v.f_frsize - (20 << 20))
        a.files[n] |= {"films"}
def no_disks(a, scene):                                     # what lies on the small disk stays to be looked at, as long as the run folder does
    for n, how in scene.disk.items():
        if how == "small": continue
        at = os.path.dirname(os.path.dirname(a.programs[n])); sh("umount '%s'" % at if how == "locked" else "mkdir '%s.then' && cp -a '%s/.' '%s.then/' && umount '%s' && rmdir '%s' && mv '%s.then' '%s'" % ((at,) * 7))
def make_room(a, tmp, scene):
    for n, how in list(scene.disk.items()):
        if how == "small":
            f = "%s/%s/evening.mkv" % (tmp, n); os.path.exists(f) and os.path.exists("%s/meet/room.%d" % (tmp, scene.players.index(n) + 1)) and os.remove(f); continue
        f = "%s/BlackFriday/films/evening.mkv" % os.path.dirname(os.path.dirname(a.programs[n]))
        if how == "full" and os.path.exists(f) and os.path.exists("%s/meet/room.%d" % (tmp, scene.players.index(n) + 1)): os.remove(f)
def hurt(a, tmp, scene):
    """hurt: Sam map = one byte of each of his map packs is wrong, and his game does not know it: a disk that forgets. hurt: Alex old = he still has the maps of another packaging, which do not fit his game any more"""
    for n, how in scene.hurt.items():
        if how == "old":
            for p in {q for g in a.sources for q in glob.glob(g + "/maps/*.pak")}:
                home = "%s/%s/blackfriday/maps" % (tmp, n); os.makedirs(home, exist_ok=True); shutil.copyfile(p, home + "/" + os.path.basename(p))
                with open(home + "/" + os.path.basename(p), "r+b") as f: f.seek(-1, 2); b = f.read(1); f.seek(-1, 1); f.write(bytes([b[0] ^ 1]))
            continue
        for p in glob.glob(os.path.dirname(a.programs[n]) + "/maps/*.pak"):
            home = "%s/%s/blackfriday/maps" % (tmp, n); q = home + "/" + os.path.basename(p); os.makedirs(home, exist_ok=True); shutil.copyfile(p, q); right = hashlib.sha256(open(p, "rb").read()).hexdigest()
            with open(q, "r+b") as f: f.seek(os.path.getsize(q) * 6 // 10); b = f.read(1); f.seek(-1, 1); f.write(bytes([b[0] ^ 1]))
            s = os.stat(q); open(home + "/checked", "a").write("%d %d.%09d %d %s\n" % (s.st_size, s.st_mtime_ns // 10**9, s.st_mtime_ns % 10**9, s.st_ino, right))
def maps_after(a, tmp, scene):
    """The maps that a player with a folder of his own has got: whole, and no pieces of others left over. -> (lines, all right?)"""
    out = []; good = True; packs = {f for g in a.sources for f in glob.glob(g + "/maps/*.pak")}
    for n in sorted(a.folders - {n for n, how in scene.hurt.items() if how == "map"}):
        home = "%s/%s/blackfriday/maps" % (tmp, n); here = sorted(set(os.listdir(home)) - {"checked"}) if os.path.isdir(home) else []
        if not here: continue
        for f in here: ok = any(os.path.basename(p) == f and filecmp.cmp(p, home + "/" + f, shallow=False) for p in packs); good &= ok; out.append("%s's maps: %s, %d MB, %s" % (n, f, os.path.getsize(home + "/" + f) // 1000000, "byte for byte" if ok else "not one of the maps as they were made  <- wrong"))
    return out, good
def folders_after(a, tmp, scene):
    """A player with a folder of their own (--own Sam=<folder>) must have a whole game in it at the end, of the right version, and nothing may lie beside it or be left over inside. -> (lines, all right?)"""
    out = []; good = True
    for n in sorted(a.folders):
        at = os.path.dirname(a.programs[n]); game = same_game(at, a.sources); version = number(game) if game else "?"; said = "version %s, %d files, %d MB, byte for byte" % (version, len(os.listdir(game)), sum(e.stat().st_size for e in os.scandir(game)) // 1000000) if game else "not one of the games as they were made"
        beside = sorted(set(os.listdir(os.path.dirname(at))) - {"BlackFriday"}); more = sorted(set(os.listdir(at)) - a.files[n]); want = scene.after.get(n); lost = "maps" in a.files[n] and not os.path.isdir(at + "/maps"); wrong = not game or beside or more or lost or (want and version != want)
        good = good and not wrong; out.append("%s's folder: %s%s%s%s" % (n, said, ", beside it " + ", ".join(beside) if beside else ", nothing beside it", ", left over " + ", ".join(more) if more else ", his maps are gone" if lost else "", "  <- wrong" + (", it should be version " + want if want else "") if wrong else ""))
    return out, good

def hurried(tmp, scene, copies):
    """Who came to a meeting point in the match and went on without the others? Everything after that would be compared at two different moments."""
    out = []
    for word, ahead in re.findall(r"^\s*(?:[A-Z]\w*:\s+)?meet\s+(\S+)(?:\s+([\d.]+))?", scene.text, re.M):
        notes = [open(f).read() for c in copies for f in ["%s/meet/%s.%d" % (tmp, word, c.i + 1)] if os.path.exists(f)]
        if len(notes) < len(copies) or "-" in notes or (ahead and float(ahead) == 0): continue                                                 # somebody was not in the match: then it is only waiting for each other
        out += ["%s did not wait for the others at '%s'" % (c.name, word) for c in copies if not os.path.exists("%s/meet/state.%s.%d" % (tmp, word, c.i + 1))]
    return out

def sheets(scene, out):
    """The pictures that several copies took under one name, one above the other, with the player's name."""
    jobs = []; names = scene.players; magick = shutil.which("magick")
    if not magick: return []
    for first in sorted(glob.glob("%s/*_%s.png" % (glob.escape(out), names[0]))):
        word = first[len(out) + 1:-len(names[0]) - 5]; pics = [(n, "%s/%s_%s.png" % (out, word, n)) for n in names]; pics = [(n, p) for n, p in pics if os.path.exists(p)]
        if len(pics) < 2 or not re.search(r"^\s*(?:[A-Z]\w*:\s+)?shot\s+%s(\.png)?\b" % re.escape(word), scene.text, re.M): continue
        cmd = [magick, "montage", "-limit", "thread", "2", "-background", "#101214", "-fill", "#e8ecef", "-pointsize", "26"] + (["-font", FONT] if os.path.exists(FONT) else [])
        for n, p in pics: cmd += ["-label", n, p]
        jobs.append((cmd + ["-tile", "1x" if len(pics) == 2 else "2x", "-geometry", "1280x720+0+6" if len(pics) == 2 else "960x540+6+6", "-depth", "8", "-quality", "30", "%s/%s.png" % (out, word)]))
    with ThreadPoolExecutor(4) as ex: return [j[-1] for j, r in zip(jobs, ex.map(lambda j: subprocess.run(j, capture_output=True).returncode, jobs)) if r == 0]
def pictures_of(a, scene): return os.path.abspath(a.out or os.path.join(ROOT, "shots/two", scene.name))

def own_data(a, tmp, words):
    """Somebody may write a new map while the scene runs, and copies with different maps refuse each other. So the whole scene keeps the map of its beginning, everything else is only linked."""
    near = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(a.game)), "..", "..", "data")); data, mine = near if os.path.isdir(near + "/map") else os.path.join(ROOT, "data"), tmp + "/data"      # what belongs to this program: build/next/build/check plays with build/next/data
    if os.path.exists(os.path.join(os.path.dirname(a.game), "blackfriday.pak")) or not os.path.isdir(data + "/map"): return []                # a finished game brings its own files
    def state(): return sorted((e.name, e.stat().st_size, e.stat().st_mtime_ns) for e in os.scandir(data + "/map"))
    os.makedirs(mine)
    for _ in range(60):                                     # somebody may be writing it at this very moment: once more until nothing has changed while it was copied
        try:
            before = state(); shutil.copytree(data + "/map", mine + "/map")
            if state() == before: break
        except OSError: pass                                # shutil.Error is one, too: a file that was in the list is gone or has got its real name
        shutil.rmtree(mine + "/map", ignore_errors=True); time.sleep(.5)
    else: raise RuntimeError("somebody has been writing data/map for the last 30 seconds")
    for card in glob.glob(mine + "/map/*_card.json"):       # a map that is not ready does not go into the package, so nobody has it here either; only a scene that names it does
        name = os.path.basename(card)[:-len("_card.json")]
        if not json.load(open(card)).get("ready", False) and not re.search(r"\b%s\b" % re.escape(name), words):
            for f in glob.glob("%s/map/%s[_.]*" % (mine, name)): os.remove(f)
    for n in os.listdir(data):
        if n != "map": os.symlink(os.path.join(data, n), os.path.join(mine, n))
    return ["--data", mine]

def play(a, scene):                                         # the inner side: we are alone in a network of our own
    out = pictures_of(a, scene); a.copies = len(scene.players); a.first = scene.players[0]; a.programs = {n: os.path.abspath(p) for n, p in (o.split("=", 1) for o in a.own)}; tmp = os.path.join(ROOT, "build/two", "%s.%d" % (scene.name, os.getpid())); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp + "/meet"); os.makedirs(tmp + "/bin"); a.folders = {n for n, p in a.programs.items() if os.path.isdir(p)}; a.sources = sorted({a.programs[n] for n in a.folders}); a.files = {}
    open(tmp + "/bin/notify-send", "w").write("#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$(dirname \"$0\")/../notes\"\n"); os.chmod(tmp + "/bin/notify-send", 0o755)      # nothing of this shows up on the desktop
    for n in a.folders: at = "%s/%s.game/BlackFriday" % (tmp, n); os.makedirs(os.path.dirname(at)); subprocess.run(["cp", "-a", "--reflink=auto", a.programs[n], at], check=True); a.programs[n] = at + "/blackfriday"; a.files[n] = set(os.listdir(at))
    disks(a, tmp, scene); hurt(a, tmp, scene); a.asleep = tmp + "/asleep.so" if scene.sleeps else ""
    if a.asleep: subprocess.run(["cc", "-shared", "-fPIC", "-O1", "-Wall", "-o", a.asleep, os.path.join(ROOT, "tests/net/asleep.c"), "-ldl"], check=True)
    if scene.pictures: os.makedirs(out, exist_ok=True)
    if a.leftovers:
        for word in re.findall(r"^\s*(?:[A-Z]\w*:\s+)?(?:meet|shot)\s+(\S+)", scene.text, re.M): open("%s/meet/%s.9.tmp" % (tmp, word), "w").close()
    net = Network(a, a.copies); net.data = own_data(a, tmp, scene.text) if set(scene.players) - a.folders else []; copies = [Copy(i, n, scene.script(n, out), a, net, tmp, scene.name) for i, n in enumerate(scene.players)]; t0 = time.time(); late = False
    while not all(c.done for c in copies):
        for c in copies:
            c.step(); f = "%s/meet/cut.%d" % (tmp, c.i + 1)
            if os.path.exists(f): s = float(open(f).read()); net.cut(c.i, s) if s > 0 else c.asleep(-s); os.remove(f)
        net.mend(); make_room(a, tmp, scene); time.sleep(.02)
        if time.time() - t0 > a.limit:
            late = True
            for c in copies:
                if not c.done: c.done = True; c.bad = "not finished after %.0f s" % a.limit; c.proc and c.proc.kill()
    early = hurried(tmp, scene, copies); left, whole = folders_after(a, tmp, scene); maps, right = maps_after(a, tmp, scene); left += maps; no_disks(a, scene); good = not any(c.bad for c in copies) and not early and whole and right; say = ["%s %-14s %s" % ("ok   " if good else "FAIL ", scene.name, scene.about)]; wide = max(len(c.name) for c in copies)
    for c in copies:
        log = open(c.logfile, errors="replace").read().splitlines(); last = next((l.split(".txt: ", 1)[1] for l in reversed(log) if re.search(r"\.txt: \d+ checks", l)), log[-1] if log else "it said nothing")
        say.append("      %-*s %s%s" % (wide, c.name, last, "  <- " + c.bad if c.bad else ""))
        if a.log: say += ["         " + l for l in log]
        elif c.bad: say += ["         " + l for l in ([l for l in log if re.search(r"ERROR|crash|signal|hangs", l)] or log[-6:])[:10]]
    say += ["      " + l for l in early + left + compare(tmp, copies)]
    if os.path.exists(tmp + "/notes"): say += ["      on the desktop: " + l.strip() for l in open(tmp + "/notes")]
    if good and not a.keep: shutil.rmtree(tmp, ignore_errors=True)
    else: say.append("      scripts, logs and data folders: " + os.path.relpath(tmp, ROOT))
    print("\n".join(say), flush=True); return 0 if good else SAID_SO

def main():
    ap = options(); a = ap.parse_args(); a.game = os.path.abspath(a.game)
    if not os.access(a.game, os.X_OK) or os.path.isdir(a.game): ap.error("no program at %s (build it first: tests/scripts/README.md)" % a.game)
    for o in a.own:
        if "=" not in o or not os.access(o.split("=", 1)[1], os.X_OK) or (os.path.isdir(o.split("=", 1)[1]) and not os.access(o.split("=", 1)[1] + "/blackfriday", os.X_OK)): ap.error("--own needs Name=program, and that program has to be there: " + o)
    for f in a.scenes:
        if not os.path.exists(f): ap.error("no scene at " + f)
    scenes = [(f, Scene(f, a.called)) for f in a.scenes or sorted(glob.glob(SCENES + "/*.txt"))]
    if not a.scenes: scenes = [(f, s) for f, s in scenes if not s.pictures and "--own" not in s.text and not s.after and not s.folders]    # a scene that speaks of --own needs a second program, one with folders finished games: tools/test_update.py
    for f, s in scenes:
        if not 2 <= len(s.players) <= 4: ap.error("%s: a scene needs two to four players ('Sam: ...', 'Alex: ...'), here are %d" % (f, len(s.players)))
    if a.inside:
        a = ap.parse_args(scenes[0][1].options + sys.argv[1:]); a.game = os.path.abspath(a.game)
        try: sys.exit(play(a, scenes[0][1]))
        except Exception as e: traceback.print_exc(); print("FAIL  %-14s two.py itself has stopped: %s" % (scenes[0][1].name, e), flush=True); sys.exit(SAID_SO)
    if any(s.pictures for f, s in scenes) and "BF_GPU_SLOT" not in os.environ:                    # one place at the graphics card for the whole run, given back before the sheets are made
        rc = subprocess.run([os.path.join(ROOT, "tools/gpu.sh"), "light", sys.executable, os.path.abspath(__file__)] + sys.argv[1:], env=dict(os.environ, BF_GPU_SLOT="1")).returncode
        for f, s in scenes:
            if s.pictures: print("\n".join("      picture " + (os.path.relpath(p, ROOT) if os.path.abspath(p).startswith(ROOT + os.sep) else p) for p in sheets(s, pictures_of(a, s))), flush=True)
        sys.exit(rc)
    rest = [x for x in sys.argv[1:] if x not in a.scenes and os.path.abspath(x) != a.game]        # everything typed except the scenes goes on to the inner side
    def run(job):                                           # every scene ends with a line "ok" or "FAIL", whatever happens
        rc = subprocess.run(["unshare", "-Urnm", "--kill-child", "--fork", sys.executable, os.path.abspath(__file__), "--inside", a.game, os.path.abspath(job[0])] + rest, stdin=subprocess.DEVNULL).returncode
        if rc not in (0, SAID_SO): print("FAIL  %-14s could not be played (code %d), the reason stands above" % (job[1].name, rc), flush=True)
        return rc
    with ThreadPoolExecutor(max(1, a.jobs)) as ex: results = list(ex.map(run, [j for j in scenes if not j[1].pictures]))
    results += [run(j) for j in scenes if j[1].pictures]; bad = sum(r != 0 for r in results)
    if len(results) != 1: print("%d scenes, all good" % len(results) if not bad else "%d of %d scenes failed" % (bad, len(results)))
    sys.exit(1 if bad else 0)
if __name__ == "__main__": main()
