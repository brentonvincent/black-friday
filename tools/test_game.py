#!/usr/bin/env python3
"""Makes a finished game folder for tests: like the one a player has, but signed with the key of the tests, and as small as you like. Development builds take that key only while BF_UPDATE_TEST is set, a release never does.

  tools/test_game.py build/<role>/v/1.3/blackfriday build/<role>/games/1.3 [--extra 34] [--maps 12] [--pack dist/base/blackfriday-1.1.pak]

The version is what the program says itself (tools/as_version.sh makes programs of other versions). --extra: megabytes of noise in blackfriday_update.pak, another noise for every version: that is what an update has to carry. Half as much again is the same in all of them.
--maps: the maps besides the store get packs of their own, maps/<id>.pak, with so many megabytes of noise in them. Without it they lie in the small file.
--pack: the big file; without it a small one with the map and the tables, enough for scripts without pictures."""
import argparse, base64, os, random, re, shutil, struct, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SEED = b"only for tests, never for users!"; sys.path.insert(0, ROOT + "/tools"); import bfpack      # noqa: E401, E402
def print_of(path):                                         # the fingerprint that the update pack names
    f = open(path, "rb"); f.read(4); n, = struct.unpack("<I", f.read(4)); p = 2166136261
    for _ in range(n):
        l, = struct.unpack("<H", f.read(2))
        for b in f.read(l + 16): p = (p ^ b) * 16777619 & 0xffffffff
    return p
def small():
    d = os.path.join(ROOT, "data"); r = []
    for base, dirs, names in os.walk(d, followlinks=True):
        dirs.sort(); top = os.path.relpath(base, d).split(os.sep)[0]
        if top not in (".", "map", "materials", "viewmodel"): dirs[:] = []; continue
        for n in sorted(names):
            if n.endswith((".json", ".bfmap")): b = open(os.path.join(base, n), "rb").read(); r.append((os.path.relpath(os.path.join(base, n), d), b, len(b)))
    return r
def key(path):
    text = base64.b64encode(bytes([0x30, 0x2e, 2, 1, 0, 0x30, 5, 6, 3, 0x2b, 0x65, 0x70, 4, 0x22, 4, 0x20]) + SEED).decode(); open(path, "w").write("-----BEGIN PRIVATE KEY-----\n%s\n-----END PRIVATE KEY-----\n" % text)
def with_maps(files, out, mb):                              # map packs first, then the cards that name them, as tools/bfpack.py does it for the players
    known, lists, packs, main = bfpack.maps_of(ROOT + "/data"), bfpack.lists_of(ROOT + "/data"), {}, []
    for rel, b, size in files: m = bfpack.owner(rel, known, lists); (packs.setdefault(m, []) if m else main).append((0, rel, b, size))
    for m in packs: b = random.Random(m).randbytes(int(mb * 1e6)); packs[m].append((0, "tests/%s.bin" % m, b, len(b)))
    return [(rel, b, size) for _, rel, b, size in bfpack.with_cards(main, packs, out + "/maps")[0]]
def make(program, out, extra=0, big=None, version=None, maps=0):
    said = subprocess.run([program, "--version"], capture_output=True, text=True).stdout.strip(); version = version or re.fullmatch(r"Black Friday (\S+)", said)[1]
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out); subprocess.run(["strip", "-o", out + "/blackfriday", program], check=True); os.chmod(out + "/blackfriday", 0o755)
    for n, mode in (("play.sh", 0o755), ("blackfriday.png", 0o644), ("blackfriday.desktop", 0o644), ("README.txt", 0o644)): shutil.copyfile(ROOT + "/tools/release/" + n, out + "/" + n); os.chmod(out + "/" + n, mode)
    shutil.copyfile(ROOT + "/data/ui/LICENSES.txt", out + "/LICENSES.txt")
    if big: subprocess.run(["cp", "--reflink=auto", big, out + "/blackfriday.pak"], check=True)
    else: bfpack.lay(out + "/blackfriday.pak", [], with_maps(small(), out, maps) if maps else small())
    def noise(name, seed, mb): b = random.Random(seed).randbytes(int(mb * 1e6)); return ("tests/%s.bin" % name, b, len(b))
    news = [noise("same_a", "a", extra * .3), noise("news", version, extra * .9), noise("same_b", "b", extra * .2), noise("little", version + "little", extra * .1)] + [noise("same_%d" % k, "c%d" % k, extra * .0003) for k in range(30)] if extra else []        # half as much again is the same in every version: that has no need to travel
    bfpack.lay(out + "/blackfriday_update.pak", [(":for %08x" % print_of(out + "/blackfriday.pak"), 0)], news)
    sign(out, version); return version
def sign(folder, version, pem=None):                        # once more after something has been changed
    k = pem or folder + "/../.test_key.%d.pem" % os.getpid()
    if not pem: key(k)
    try: subprocess.run([ROOT + "/tools/sign_list.sh", folder, version, k], check=True)
    finally: pem or os.remove(k)
def for_tests(folder):                                      # is this game signed with the key of the tests? The same key and the same text always give the same signature
    text = open(folder + "/blackfriday.list").read(); body, _, last = text.rpartition("signed "); part = tempfile.mkdtemp(prefix="bf_key.")
    try: key(part + "/k"); open(part + "/list", "w").write(body); subprocess.run(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", part + "/k", "-in", part + "/list", "-out", part + "/sig"], check=True); return open(part + "/sig", "rb").read().hex() == last.strip()
    finally: shutil.rmtree(part, ignore_errors=True)
if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("program"); ap.add_argument("folder"); ap.add_argument("--extra", type=float, default=0); ap.add_argument("--maps", type=float, default=0); ap.add_argument("--pack"); a = ap.parse_args()
    print("%s: version %s, %d bytes" % (a.folder, make(os.path.abspath(a.program), os.path.abspath(a.folder), a.extra, a.pack, maps=a.maps), sum(e.stat().st_size for e in os.scandir(a.folder))))
