#!/usr/bin/env python3
"""A newer version of the game on its way from the host to a guest: everything that can go wrong, played with real programs in a network of their own. Nothing leaves this PC, no window, no sound.

  tools/test_update.py build/<role>                     all scenes tests/scripts/two/update*.txt, then 20 power cuts at random moments, then `old` (7 minutes)
  tools/test_update.py build/<role> update_cut kills    only these
  tools/test_update.py build/<role> kills --times 60
  tools/test_update.py build/<role> speed               40 MB from home to home at 100 Mbit/s and 5 ms, and at 20 Mbit/s
  tools/test_update.py build/<role> old                 the versions that the players have get today's, which is called by a higher number for it: tests/net/old/<version>.tar.zst are their programs, made from the sources of the day, taking the key of the tests. Everything with the oldest and the newest one, the way in both directions with those in between
  tools/test_update.py build/<role> --old 1.2 --new dist/BlackFriday      the last look before a version is handed out: the finished games themselves. A number means the package of that version in dist/, together with
                                                        its big file from dist/base/; a folder is taken as it is. What the older one can do as a guest was settled on the day it was handed out, so the new one
                                                        has to get along with it. With --old 1.4 alone its game has to refuse the next version (called 1.5 then), because this test signs that one with its own key.

build/<role>/blackfriday has to be up to date. Out of it come two programs that say they are versions 1.2 and 1.3 (tools/as_version.sh) and two finished game folders of 60 MB, a third of it the same in both, and with a map of 12 MB beside the store (tools/test_game.py), kept in build/<role>/update."""
import argparse, ctypes, fcntl, glob, os, random, re, shutil, signal, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + "/tools"); import two, test_game, bfpack; from two import number, same_game      # noqa: E401
VERSIONS = ("1.2", "1.3")                                   # what the scenes call them
OLD = ("update", "update_asleep", "update_cut", "update_gone", "update_map", "update_no", "update_older", "update_public")      # what a version of before has to manage as a guest of today's, and as the host of somebody who has today's
GUEST = """load store 7
join "Sam's store" "mop-bucket-27" wait 0
wait until update == offer 40
update yes
wait until update == ready 90
update restart %s
"""
BETWEEN = ("update", "update_map", "update_older")                        # enough for the versions between the oldest and the newest: they were played with everything while they were the newest
AGAIN = "load store 7\nupdate back\nwait until here == 1 40\nwait 30\n"
START = "load store 7\nprint version\nwait 3\n"            # the title screen counts after two seconds

# What the guest's game says, and how long the part of the way after it takes, in seconds: the power goes out at a random moment of it.
STAGES = [("update == offer", 1.6, "on its way"), (" here after ", .15, "while everything is checked"), ("lies ready beside", .25, "while the folders change places"), ("is in its place", 2.3, "in the new version, before it has proven itself"), ("has started well", .06, "while the old one is thrown away")]

def made(build, v):                                         # today's program saying that it is this version, in a finished game of 60 MB -> its folder
    build = os.path.abspath(build); program = build + "/blackfriday"; at = "%s/update/%s" % (build, v); stamp = at + ".made"; os.makedirs(build + "/update", exist_ok=True)
    held = open(build + "/update/lock", "w"); fcntl.flock(held, fcntl.LOCK_EX)                              # two runs at once must not write the same game: until this function returns
    if not os.access(program, os.X_OK): sys.exit("no program at %s: build it first (tools/make.sh %s blackfriday)" % (program, build))
    if os.path.exists(stamp) and all(os.path.getmtime(stamp) > os.path.getmtime(f) for f in (program, ROOT + "/tools/release/play.sh", ROOT + "/tools/test_game.py", ROOT + "/tools/bfpack.py")): return at
    subprocess.run([ROOT + "/tools/as_version.sh", build, v, at + ".program"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE); test_game.make(at + ".program", at, 34, maps=12); open(stamp, "w").close(); print("made: version %s, %d MB" % (v, sum(e.stat().st_size for e in os.scandir(at)) // 1000000), flush=True); return at
def after(versions): n = [int(x) for x in max(versions, key=lambda v: [int(x) for x in v.split(".")]).split(".")]; return "%d.%d" % (n[0], n[1] + 1)        # 1.2 and 1.3.1 -> 1.4

def package(build, v):                                      # the finished game of this number, put together from what the players got -> its folder
    if os.path.isdir(v): return os.path.realpath(v)
    tar = next((t for t in ("dist/BlackFriday-%s-linux-x86_64.tar.zst" % v, "dist/BlackFriday-%s-update.tar.zst" % v) if os.path.exists(ROOT + "/" + t)), None); at = os.path.abspath(build) + "/update/package-" + v
    if not tar: sys.exit("%s is neither a folder nor a version with a package in dist/" % v)
    shutil.rmtree(at, ignore_errors=True); os.makedirs(at); subprocess.run("zstd -dc '%s/%s' | tar -xf - -C '%s'" % (ROOT, tar, at), shell=True, check=True); game = at + "/BlackFriday"; big = game + "/blackfriday.pak"
    if not os.path.exists(big):                             # an update for players who have the big file already
        size = int(re.search(r"^file blackfriday\.pak (\d+) ", open(game + "/blackfriday.list").read(), re.M)[1]); base = next((b for b in sorted(glob.glob(ROOT + "/dist/base/*.pak")) if os.path.getsize(b) == size), None)
        if not base: sys.exit("no file in dist/base/ has the size that version %s needs" % v)
        subprocess.run(["cp", "--reflink=auto", base, big], check=True)
    return game
def kept(build):                                            # the versions of before, small and with the key of the tests -> {version: folder}
    out = {}
    for t in sorted(glob.glob(ROOT + "/tests/net/old/*.tar.zst")):
        v = os.path.basename(t)[:-8]; at = os.path.abspath(build) + "/update/old-" + v; shutil.rmtree(at, ignore_errors=True); os.makedirs(at); subprocess.run("zstd -dc '%s' | tar -xf - -C '%s'" % (t, at), shell=True, check=True); out[v] = at + "/BlackFriday"
    return out
def one_of(build, games, v):                                # "1.3", "1.3!damaged": the list is right, but one byte of the news is not, or "1.3!table": signed as it is, but its table of contents says that everything in it is what the older game has. "1.2!bare": without the maps beside the store
    if v in games: return games[v]
    v, how = v.split("!"); at = os.path.abspath(build) + "/update/" + how; shutil.rmtree(at, ignore_errors=True); os.makedirs(os.path.dirname(at), exist_ok=True); subprocess.run(["cp", "-a", "--reflink=auto", games[v], at], check=True)
    if how == "bare": shutil.rmtree(at + "/maps", ignore_errors=True); return at
    if how == "table":
        packs = [g + "/blackfriday_update.pak" for g in (games[VERSIONS[0]], at)]; (a, n), (b, m) = (bfpack.read(p)[bfpack.SUMS] for p in packs); assert n == m
        with open(packs[0], "rb") as f, open(packs[1], "r+b") as g: f.seek(a); g.seek(b); g.write(f.read(n))
        test_game.sign(at, v); return at
    with open(at + "/blackfriday_update.pak", "r+b") as f: f.seek(os.path.getsize(at + "/blackfriday_update.pak") * 6 // 10); b = f.read(1); f.seek(-1, 1); f.write(bytes([b[0] ^ 1]))
    return at
def scene(build, games, name, more=()):                     # -> did it go well, what it says
    path = name if os.path.exists(name) else "%s/%s.txt" % (two.SCENES, name); s = two.Scene(path); folders = s.folders or {"Sam": "1.3", "Alex": "1.2"}
    r = subprocess.run([ROOT + "/tools/two.sh", build + "/blackfriday", path] + [x for n, v in folders.items() for x in ("--own", "%s=%s" % (n, one_of(build, games, v)))] + ["--called", ",".join("%s=%s" % (v, number(games[v])) for v in VERSIONS), "--limit", "600"] + list(more), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); return r.returncode == 0, r.stdout
def scenes(build, games, names, more=()):                   # several at a time as long as the games are small: two gigabytes of game for every player would be too much for the memory
    alone = {n for n in names if two.Scene(n if os.path.exists(n) else "%s/%s.txt" % (two.SCENES, n)).pictures}; big = any(sum(e.stat().st_size for e in os.scandir(g)) > 300e6 for g in games.values()); good = True
    with ThreadPoolExecutor(1 if big or alone else 3) as ex:
        for ok, text in ex.map(lambda n: scene(build, games, n, more), names): print(text, end="", flush=True); good &= ok
    return good

# ---- the power goes out ----
def kills(games, times, seed, jobs):                        # the inner side: a network of our own
    tmp = ROOT + "/build/two/kills.%d" % os.getpid(); os.makedirs(tmp + "/bin"); os.makedirs(tmp + "/meet"); open(tmp + "/bin/notify-send", "w").write("#!/bin/sh\necho \"$*\" >> \"$(dirname \"$0\")/../notes\"\n"); os.chmod(tmp + "/bin/notify-send", 0o755)
    subprocess.run("ip link set lo up", shell=True, check=True); servers = [subprocess.Popen([sys.executable, two.STAND, what, "127.0.0.1", port], preexec_fn=two.die_with_parent) for what, port in (("broker", "1883"), ("stun", "3478"))]; time.sleep(.4)
    net = ["--net", "broker=127.0.0.1:1883", "--net", "stun=127.0.0.1:3478", "--net", "delay=10", "--size", "640x360"]
    def env(who): return dict({k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "PULSE_SERVER", "DBUS_SESSION_BUS_ADDRESS", "XDG_RUNTIME_DIR")}, PATH=tmp + "/bin:" + os.environ.get("PATH", ""), XDG_DATA_HOME=tmp + "/" + who, BF_UPDATE_TEST="1", BF_WATCHDOG="3000", BF_MEET=tmp + "/meet", BF_COPY="1", BF_COPIES="2")            # the last three: the clock is a real one
    def write(name, text): p = tmp + "/" + name; open(p, "w").write(text); return p
    def run(cmd, who, log): os.makedirs(tmp + "/" + who, exist_ok=True); return subprocess.Popen(cmd, env=env(who), stdin=subprocess.DEVNULL, stdout=open(log, "a"), stderr=subprocess.STDOUT, start_new_session=True, preexec_fn=two.die_with_parent)
    numbers = [number(games[v]) for v in VERSIONS]; host = run([games["1.3"] + "/blackfriday", "--script", write("host.txt", 'load store 7\nhost "Sam\'s store" "mop-bucket-27"\nwait 3000\n'), "--name", "Sam"] + net, "Sam", tmp + "/Sam.log"); time.sleep(4.5); seen = {}
    def one(i):                                             # each of the guests is the same player every time: a host knows them again
        word, length, stage = STAGES[i % len(STAGES)]; wait = random.Random(seed * 1000 + i).random() * length
        who = "guest%d" % (i % jobs); at = "%s/%s.game.%d/BlackFriday" % (tmp, who, i); os.makedirs(os.path.dirname(at)); subprocess.run(["cp", "-a", "--reflink=auto", games["1.2"], at], check=True); open(at + "/my notes.txt", "w").write("mine\n"); names = set(os.listdir(at)); log = "%s/%d.log" % (tmp, i); again = write("%d.2.txt" % i, AGAIN)
        p = run([at + "/play.sh", "--script", write("%d.1.txt" % i, GUEST % again), "--name", who] + net, who, log); t0 = time.time()
        while word not in open(log, errors="replace").read():
            if p.poll() is not None or time.time() - t0 > 60: p.poll() is None and os.killpg(p.pid, signal.SIGKILL); return "%d: '%s' did not come:\n%s" % (i, word, open(log, errors="replace").read()[-1500:])
            time.sleep(.004)
        time.sleep(wait); os.killpg(p.pid, signal.SIGKILL); p.wait()
        q = run([at + "/play.sh", "--script", write("%d.3.txt" % i, START), "--name", who] + net, who, log + ".after"); rc = q.wait(timeout=60); text = open(log + ".after", errors="replace").read(); version = (re.search(r"version=(\S+)", text) or [0, "?"])[1]
        seen[(stage, version)] = seen.get((stage, version), 0) + 1; game = same_game(at, games.values()); left = sorted(set(os.listdir(os.path.dirname(at))) - {"BlackFriday"}); more = set(os.listdir(at)) ^ names
        good = rc == 0 and version in numbers and game and number(game) == version and not left and not more and open(at + "/my notes.txt").read() == "mine\n"
        if good: shutil.rmtree(os.path.dirname(at)); return ""
        return "%d, killed %s, %.2f s after '%s': exit %s, version %s, %s, beside it %s, other files %s\n%s" % (i, stage, wait, word, rc, version, "all its files as they were made" if game else "not all its files are right", left, sorted(more), text[-1200:])
    t0 = time.time()
    with ThreadPoolExecutor(jobs) as ex: bad = [b for l in ex.map(lambda k: [one(i) for i in range(k, times, jobs)], range(jobs)) for b in l if b]
    alive = host.poll() is None; os.killpg(host.pid, signal.SIGKILL); [s.kill() for s in servers]
    print("%s kills          %d power cuts between the click and the title screen of the new version, %d times something was wrong afterwards. %.0f s, seed %d" % ("ok   " if not bad and alive else "FAIL ", times, len(bad), time.time() - t0, seed))
    for _, _, stage in STAGES: print("      %-50s %s" % (stage, ", ".join("%d times version %s started" % (n, v) for (s, v), n in sorted(seen.items()) if s == stage)))
    if not alive: print("      the host ended, too:\n" + open(tmp + "/Sam.log", errors="replace").read()[-1500:])
    for b in bad[:5]: print("      " + b.replace("\n", "\n      "))
    if not bad and alive: shutil.rmtree(tmp, ignore_errors=True)
    else: print("      everything of it: " + os.path.relpath(tmp, ROOT))
    return not bad and alive

def main():
    ap = argparse.ArgumentParser(prog="tools/test_update.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("build"); ap.add_argument("what", nargs="*", help="names of scenes, kills, speed; none = all scenes and kills"); ap.add_argument("--times", type=int, default=20, help="how many power cuts (20)"); ap.add_argument("--seed", type=int); ap.add_argument("--log", action="store_true", help="print everything the games say"); ap.add_argument("--old", metavar="GAME", help="a finished game instead of version 1.2: a folder, or the number of a package in dist/"); ap.add_argument("--new", metavar="GAME", help="the same instead of version 1.3"); ap.add_argument("--inside", action="store_true", help=argparse.SUPPRESS); a = ap.parse_args()
    if a.inside: sys.exit(0 if kills({"1.2": a.old, "1.3": a.new}, a.times, a.seed, 2) else 3)
    games = {v: package(a.build, g) for v, g in zip(VERSIONS, (a.old, a.new)) if g}; games = {v: games.get(v) or made(a.build, after([number(games["1.2"])]) if v == "1.3" and a.old else v) for v in VERSIONS}      # where both games lie: {"1.2": folder, "1.3": folder}. What this test makes has to be newer than the one it is given
    a.build = os.path.abspath(a.build); good = True; names = a.what or sorted(os.path.splitext(os.path.basename(f))[0] for f in glob.glob(two.SCENES + "/update*.txt")) + ["kills"] + ([] if a.old or a.new else ["old"])
    if a.old or a.new: print("from version %s to version %s" % tuple(number(games[v]) for v in VERSIONS), flush=True)
    if not a.what:
        def without(gone, why): names[:] = [n for n in names if n not in gone]; print("left out: %s, %s" % (" and ".join(gone), why), flush=True)
        if test_game.for_tests(games["1.2"]) != test_game.for_tests(games["1.3"]): names = ["update_foreign"]; print("the two are not signed with the same key, so there is one thing to see: nothing is taken", flush=True)
        else:
            names.remove("update_foreign")                  # needs exactly that
            if a.old or a.new: without(["update_table"], "which signs a wrong pack")
            if any(os.path.getsize(g + "/blackfriday.pak") < 500e6 for g in games.values()): without([n for n in names if os.path.exists("%s/%s.txt" % (two.SCENES, n)) and two.Scene("%s/%s.txt" % (two.SCENES, n)).pictures], "which need finished games with all their data and the graphics card")
            if a.old and number(games["1.2"]) == "1.2": without(["update_breaks", "update_listed"], "for which version 1.2 lacks two words of the script language")
            if any(sum(e.stat().st_size for e in os.scandir(g)) > 300e6 for g in games.values()): without(["update_full"], "whose small disk would lie in memory")
    log = ["--log"] if a.log else []; good &= scenes(a.build, games, [n for n in names if n not in ("kills", "old", "speed")], log)
    if "kills" in names: good &= subprocess.run(["unshare", "-Urnm", "--kill-child", "--fork", sys.executable, os.path.abspath(__file__), a.build, "--inside", "--old", games["1.2"], "--new", games["1.3"], "--times", str(a.times), "--seed", str(a.seed if a.seed is not None else int(time.time()))], stdin=subprocess.DEVNULL, preexec_fn=two.die_with_parent).returncode == 0
    if "old" in names:
        before = kept(a.build); today = made(a.build, after(before))     # today's program needs a number above all of theirs
        by_age = sorted(before, key=lambda v: [int(x) for x in v.split(".")])
        for v in by_age: print("version %s, as the players have it, gets today's (called %s here)" % (v, number(today)), flush=True); good &= scenes(a.build, {VERSIONS[0]: before[v], VERSIONS[1]: today}, OLD if v in (by_age[0], by_age[-1]) else BETWEEN, log)
    if "speed" in names:
        for line in (["--rate", "100", "--delay", "5"], ["--rate", "20", "--delay", "15"]): print("speed: %s Mbit/s, %s ms one way, from home to home" % (line[1], line[3]), flush=True); good &= scenes(a.build, games, ["update"], ["--homes", "open,normal", "--loss", "0", "--jitter", "1", "--log"] + line)
    print("everything went well" if good else "something went wrong"); sys.exit(0 if good else 1)
if __name__ == "__main__": main()
