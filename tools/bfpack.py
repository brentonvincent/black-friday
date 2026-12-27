#!/usr/bin/env python3
"""Black Friday - packs data/ for players: one file for the game with the store, and one for every other map.

  tools/bfpack.py data blackfriday.pak          write the packs (only what the game reads), then read them back and compare: maps/<id>.pak beside it first, then the cards of the maps with size and check sum of these, then the game
  tools/bfpack.py --list blackfriday.pak        what is inside, biggest first
  tools/bfpack.py --update data old.pak blackfriday_update.pak    only what has changed since old.pak: a small file that lies next to it on a player's computer
  tools/bfpack.py --repair BlackFriday new      a finished game gets repaired files of its maps out of the folder new (they lie in there as in data, map/carrier.bfmap): their packs, then the cards in blackfriday_update.pak. blackfriday.pak stays as it is
  tools/bfpack.py --shown list ...              first of all: leave out the guns, machines and maps this version does not show yet. list: what "blackfriday --data data --shown" prints

Format (read by vfs_init in src/core/core.cpp): "BFPK", u32 count, then per file u16 name length, name, u64 offset, u64 size; then the bytes.
One entry is not a file of the game: ":sums", right behind this table, has the SHA-256 of every file that has bytes in this pack, one after the other in the order of the table. Somebody who gets a newer
version from the host sees from it what stands in his own packs already, and only the rest travels (src/session/install.h).
Files start at 4 KB borders, so the system can load them without copying. The same input always gives the same pack, byte for byte.
"""
import collections, hashlib, json, os, re, struct, sys

# folder -> what ships from it, and how each kind starts. Any other file in these folders is a leftover of the tools and stays home. A folder that is not named here stops the packing: it is new,
# and the game would miss it on the player's computer (that happened to the hands, data/viewmodel).
KINDS = {"": {".json": b"", ".txt": b""}, "mesh": {".bfm": b""}, "tex": {".bft": b"", ".json": b""}, "anim": {".bfa": b"", ".bfs": b"", ".json": b""}, "map": {".bfmap": b"", ".bflight": b"", ".json": b""}, "snd": {".bfw": b""},
         "ui": {".bfu": b"", ".bft": b"", ".json": b""}, "shaders": {".spv": b"\x03\x02\x23\x07"}, "materials": {".json": b""}, "viewmodel": {".json": b""}}
ORDER = ["", "shaders", "materials", "viewmodel", "ui", "map", "tex", "mesh", "anim", "snd"]          # the order the game loads them in
ALIGN = 4096
SUMS = ":sums"


SHOWN = None                                                             # the file behind --shown


def hidden(files):
    """The files of guns and machines that the program keeps hidden. A gun is whatever has a mesh/wpn_*_world.bfm; its sounds have the same name without wpn_."""
    has, marks = set(), []
    with open(SHOWN) as f:
        for l in f:
            w = l.split()
            if len(w) == 2 and w[0] == "has": has.add(w[1])
            elif len(w) == 2 and w[0] in ("map", "nomap"): continue      # see maps_of()
            elif len(w) == 3 and w[0] == "hid": marks.append((("mesh", "tex"), w[1])); marks.append((("snd", "tex"), w[2]))
            elif w: raise SystemExit(f"{SHOWN}: I do not understand {l!r}")
    if len(has) < 5: raise SystemExit(f"{SHOWN} names only {len(has)} guns")
    for _, rel, _, _ in files:
        if rel.startswith("mesh/wpn_") and rel.endswith("_world.bfm") and (gun := rel[5:-10]) not in has: marks += [(("mesh", "tex"), gun), (("snd",), gun[4:])]
    def out(rel):
        top, _, name = rel.partition("/"); name = os.path.splitext(name)[0]
        return any(top in tops and (name == m or name.startswith(m + "_")) for tops, m in marks)
    return {f[1] for f in files if out(f[1])}, [m for tops, m in marks if "tex" in tops]


def tables(files, marks):
    """The game loads the pictures of every material when it starts, so those of hidden things leave the tables, too: one line each."""
    line = re.compile(r'^\s*"(?:' + "|".join(map(re.escape, marks)) + r')(?:_\w+)?"\s*:\s*\{.*\}\s*,?\s*(?://.*)?\n', re.M); r = []
    for f in files:
        if f[1].startswith("materials/"):
            with open(f[2]) as g: old = g.read()
            new = line.sub("", old)
            if new != old:
                full = os.path.join(os.path.dirname(SHOWN), "shown_" + os.path.basename(f[1]))
                with open(full, "w") as g: g.write(new)
                json.loads(re.sub(r',(?=\s*[}\]])', "", re.sub(r'("(?:[^"\\]|\\.)*")|//[^\n]*|/\*.*?\*/', lambda m: m[1] or "", new, flags=re.S))); f = (f[0], f[1], full, os.path.getsize(full))
        r.append(f)
    return r


# ---- maps. The store lies in the pack of the game. Every other map has a pack of its own, which the game adds to its files when it is there (src/session/map_pack.h): its level, its light, its small map, and the models and
# images that data/shared.txt lists under its name and no other. Its card, words, materials and the picture for the menu stay in the pack of the game: somebody who has not got the map yet sees them. Sounds stay there, too (the game
# reads them once, at its start), and the open sky, which is the same over every map that has one.
def plain(text): return re.sub(r'("(?:[^"\\]|\\.)*")|//[^\n]*|/\*.*?\*/', lambda m: m[1] or "", text, flags=re.S)                 # tables may have // and /* */ remarks
def table(text): return json.loads(re.sub(r'("(?:[^"\\]|\\.)*")|,(?=\s*[}\]])', lambda m: m[1] or "", plain(text)))
def maps_of(root):
    """-> {id: (its card, is it shown?)}, without the store. With --shown only those that the program calls finished ("ready": true in the card), without it all."""
    said = None
    if SHOWN:
        with open(SHOWN) as f: said = {w[1] for w in map(str.split, f) if w[:1] == ["map"]}
    r = {}
    for n in sorted(os.listdir(os.path.join(root, "map"))):
        if n.endswith("_card.json"):
            with open(os.path.join(root, "map", n)) as f: r[n[:-10]] = (table(f.read()), said is None or n[:-10] in said)
    return r
def lists_of(root):
    """data/shared.txt -> {section: names}, as src/gfx/load_list.cpp reads it"""
    r = {}; at = os.path.join(root, "shared.txt")
    if os.path.exists(at):
        with open(at) as f:
            for w in re.sub(r"#.*", "", f.read()).replace(",", " ").split():
                if w[0] == "[": now = r.setdefault(w[1:-1], [])
                else: now.append(w)
    return r
def owner(rel, maps, lists):
    """Which map alone needs this file? None: the game"""
    top, _, name = rel.partition("/"); stem = os.path.splitext(name)[0]
    for m in maps:
        if rel in (f"map/{m}.bfmap", f"map/{m}.bflight", f"map/{m}_minimap.json") or re.fullmatch(rf"tex/ui/minimap_{m}(_\w+)?\.bft", rel): return m
    if top not in ("mesh", "tex") or "/" in name or stem.startswith("sky_"): return None
    who = [s for s, names in lists.items() if any(stem.startswith(n[:-1]) if n[-1] == "*" else stem == n for n in names)]; return who[0] if len(who) == 1 and who[0] in maps else None
def only_for(rel, full, m, card, maps, lists):
    """What stays in the pack of the game for a map, but has no place there as long as the map is not shown"""
    if rel in (f"map/{m}_card.json", f"map/{m}_theme.json", f"tex/ui/map_{m}.bft", f"tex/ui/{card.get('picture')}.bft"): return True
    if not rel.startswith("materials/"): return False
    with open(full) as f: return all(owner(f"tex/{n}.bft", maps, lists) == m for n in table(f.read()))
def with_cards(files, packs, folder):
    """Map packs first, then their cards with size and check sum. packs: {id: files}. -> (files for the pack of the game, {id: (files, bytes)})"""
    told = {}; cards = {}
    for m, its in packs.items():
        os.makedirs(folder, exist_ok=True); out = os.path.join(folder, m + ".pak"); put(out, [(rel, full, size) for _, rel, full, size in its]); h = hashlib.sha256()
        with open(out, "rb") as f:
            while d := f.read(1 << 22): h.update(d)
        told[m] = (len(its), os.path.getsize(out)); cards[f"map/{m}_card.json"] = (told[m][1], h.hexdigest())
        if told[m][1] > 300e6: print(f"maps/{m}.pak is larger than the 300 MB that a map may have", file=sys.stderr)
    r = []
    for top, rel, full, size in files:
        if rel in cards:
            if not isinstance(full, bytes):
                with open(full, "rb") as f: full = f.read()
            text = re.sub(r'\s*"pack_(?:bytes|sum)"\s*:\s*(?:\d+|"\w*")\s*,', "", full.decode())
            full = re.sub(r"\{", '{\n "pack_bytes": %d,\n "pack_sum": "%s",' % cards[rel], text, count=1).encode(); size = len(full); assert table(full.decode())["pack_sum"] == cards[rel][1], rel
        r.append((top, rel, full, size))
    return r, told


def collect(root):
    files, skipped = [], []
    for base, dirs, names in os.walk(root):
        dirs.sort()
        for n in sorted(names):
            full = os.path.join(base, n); rel = os.path.relpath(full, root).replace(os.sep, "/"); top = rel.split("/")[0] if "/" in rel else ""; ext = os.path.splitext(n)[1]
            if top not in KINDS: raise SystemExit(f"data/{top} is a new folder. Say in KINDS of tools/bfpack.py what ships from it")
            if n.startswith(".") or n.endswith(".tmp") or ext not in KINDS[top]: skipped.append(rel); continue
            size = os.path.getsize(full)
            if not size: raise SystemExit(f"{rel} is empty")
            with open(full, "rb") as f: head = f.read(4)
            if not head.startswith(KINDS[top][ext][:4]): raise SystemExit(f"{rel} is not a {ext} file")
            if ext == ".json":
                with open(full) as f: table(f.read())                    # a broken table would only show on the player's computer
            files.append((ORDER.index(top) if top in ORDER else 99, rel, full, size))
    files.sort(); return files, skipped


def shipped(root):
    """-> (files for the pack of the game, {map: files for its own}, what stays home, what is hidden)"""
    files, skipped = collect(root); maps = maps_of(root); lists = lists_of(root); packs = {m: [] for m, (_, shown) in maps.items() if shown}; away = set(); main = []
    for f in files:
        m = owner(f[1], maps, lists)
        if m is None: m = next((k for k, (card, shown) in maps.items() if not shown and only_for(f[1], f[2], k, card, maps, lists)), None)
        if m is None: main.append(f)
        elif m in packs: packs[m].append(f)
        else: away.add(f[1])
    for m, its in packs.items():
        if not any(f[1] == f"map/{m}.bfmap" for f in its) or not any(f[1] == f"map/{m}.bflight" for f in its): raise SystemExit(f"map/{m}.bfmap or its light is missing, but {m} is among the maps that are shown")
    if not SHOWN: return main, packs, skipped, away
    no, marks = hidden(main); return tables([f for f in main if f[1] not in no], marks), packs, skipped, away | no


def lay(out, marks, files):
    """Writes a pack. marks: entries without bytes, (name, size). files: (name, where it lies or its bytes, size). Gives back the table: (name, offset, size)."""
    at = 8 + sum(18 + len(n.encode()) for n in [m[0] for m in marks] + [SUMS] + [f[0] for f in files]); rows = [(n, 0, size) for n, size in marks] + [(SUMS, at, 32 * len(files))]; at += 32 * len(files)
    for n, _, size in files: at = -(-at // ALIGN) * ALIGN; rows.append((n, at, size)); at += size
    with open(out, "wb") as f:
        f.write(b"BFPK" + struct.pack("<I", len(rows)))
        for n, off, size in rows: f.write(struct.pack("<H", len(n.encode())) + n.encode() + struct.pack("<QQ", off, size))
        place = f.tell(); sums = b""; f.write(bytes(32 * len(files)))
        for (n, full, size), (_, off, _) in zip(files, rows[len(marks) + 1:]):
            f.write(b"\0" * (off - f.tell())); data = full
            if not isinstance(data, bytes):
                with open(full, "rb") as g: data = g.read()
            if len(data) != size: raise SystemExit(f"{n} changed while packing, run it again")
            f.write(data); sums += hashlib.sha256(data).digest()
        f.seek(place); f.write(sums)
    return rows


def same(full, data):
    if isinstance(full, bytes): return full == data
    with open(full, "rb") as g: return g.read() == data


def put(out, files):
    """A whole pack, read back afterwards: names, places and contents must match. files: (name, where it lies or its bytes, size)"""
    tmp = out + ".tmp"; rows = lay(tmp, [], files); inside = read(tmp)
    with open(tmp, "rb") as f:
        for (rel, full, size), (_, off, _) in zip(files, rows[1:]):
            assert inside[rel] == (off, size), rel
            f.seek(off)
            if not same(full, f.read(size)): raise SystemExit(f"{rel} changed while packing, run it again")
    os.replace(tmp, out)


def beside(out): return os.path.join(os.path.dirname(os.path.abspath(out)), "maps")


def write(root, out):
    files, packs, skipped, away = shipped(root)
    for need in ("shaders/", "materials/", "mesh/", "map/store.bfmap", "ui/"):
        if not any(f[1].startswith(need) for f in files): raise SystemExit(f"data has no {need}: this pack would not start")
    files, told = with_cards(files, packs, beside(out)); put(out, [(rel, full, size) for _, rel, full, size in files]); return files, told, skipped, away


def read(pak):
    with open(pak, "rb") as f:
        if f.read(4) != b"BFPK": raise SystemExit(f"{pak} is not a pack")
        n, = struct.unpack("<I", f.read(4)); r = {}
        for _ in range(n):
            l, = struct.unpack("<H", f.read(2)); name = f.read(l).decode(); r[name] = struct.unpack("<QQ", f.read(16))
    return r


def update(root, base, out):
    old = read(base); print_ = 2166136261
    for name, at in old.items():
        for b in name.encode() + struct.pack("<QQ", *at): print_ = (print_ ^ b) * 16777619 & 0xffffffff
    files, packs, _, away = shipped(root); files, told = with_cards(files, packs, beside(out)); new = []; gone = [n for n in old if n not in {f[1] for f in files} and n not in away and n != SUMS]
    with open(base, "rb") as f:
        for _, rel, full, size in files:
            if rel in old and old[rel][1] == size:
                f.seek(old[rel][0])
                if same(full, f.read(size)): continue
            new.append((rel, full, size))
    lay(out + ".tmp", [(f":for {print_:08x}", 0)] + [(n, (1 << 64) - 1) for n in gone], new); os.replace(out + ".tmp", out); return new, gone, told, away


def repair(game, new):
    """-> the files of the game that are new now. The list of the game has to be signed again afterwards (tools/sign_list.sh)."""
    big, up = game + "/blackfriday.pak", game + "/blackfriday_update.pak"; fresh = {}; done = []; GONE = (1 << 64) - 1
    def all_of(pak):
        with open(pak, "rb") as f: return {n: (f.seek(at), f.read(size))[1] for n, (at, size) in read(pak).items() if n[0] != ":" and size != GONE}
    for base, _, names in os.walk(new):
        for n in names:
            with open(os.path.join(base, n), "rb") as f: fresh[os.path.relpath(os.path.join(base, n), new).replace(os.sep, "/")] = f.read()
    marks = [(n, v[1]) for n, v in read(up).items() if n.startswith(":for") or v[1] == GONE]; news = all_of(up); packs = {}; folder = os.path.join(game, "maps"); lists = {}
    for m in sorted(n[:-4] for n in os.listdir(folder) if n.endswith(".pak")):
        its = all_of(os.path.join(folder, m + ".pak")); mine = [r for r in fresh if r in its or r in (f"map/{m}.bfmap", f"map/{m}.bflight", f"map/{m}_minimap.json")]; card = f"map/{m}_card.json"
        if not mine and card not in fresh: continue
        its.update({r: fresh.pop(r) for r in mine}); packs[m] = [(0, r, b, len(b)) for r, b in sorted(its.items(), key=lambda x: (ORDER.index(x[0].split("/")[0]) if x[0].split("/")[0] in ORDER else 99, x[0]))]
        if card not in fresh:
            if card not in news: news[card] = all_of(big)[card]
        done.append(f"maps/{m}.pak")
    other = [r for r in fresh if not re.fullmatch(r"map/\w+_(card|theme)\.json", r)]
    if other: raise SystemExit("not files of a map that this game has: " + ", ".join(other) + ". That needs a whole package (tools/package.sh)")
    news.update(fresh)
    if not packs and not fresh: raise SystemExit(f"nothing in {new}")
    files, _ = with_cards([(0, r, b, len(b)) for r, b in sorted(news.items())], packs, folder); lay(up + ".tmp", marks, [(r, b, size) for _, r, b, size in files]); os.replace(up + ".tmp", up); return done + ["blackfriday_update.pak"]


def summary(sizes):
    by = collections.Counter(); num = collections.Counter()
    for rel, size in sizes: by[rel.split("/")[0]] += size; num[rel.split("/")[0]] += 1
    for k, v in by.most_common(): print(f"  {k:<10} {num[k]:5d} files  {v / 1048576:8.1f} MB")


if __name__ == "__main__":
    a = sys.argv[1:]; told = lambda away: print(f"not shown yet, left out: {len(away)} files of " + ", ".join(sorted({re.sub(r"_world$", "", n[5:-4]) for n in away if n.startswith("mesh/") and n.endswith("_world.bfm")} | {re.match(r"mesh/(veh_[a-z]+)", n)[1] for n in away if n.startswith("mesh/veh_")}))) if away else None
    if len(a) > 2 and a[0] == "--shown": SHOWN = a[1]; a = a[2:]
    def maps(root, told):
        for m, (n, size) in told.items(): print(f"maps/{m}.pak: {n} files, {size / 1048576:.1f} MB")
        no = [f"{card.get('name', m)} ({m})" for m, (card, _) in maps_of(root).items() if m not in told]
        if no: print("maps that are not finished, left out: " + ", ".join(no))
    if len(a) == 2 and a[0] == "--list":
        r = read(a[1]); summary([(k, v[1]) for k, v in r.items()])
        for k, (o, s) in sorted(r.items(), key=lambda x: -x[1][1]): print(f"{s:12d}  {k}")
    elif len(a) == 3 and a[0] == "--repair": print("\n".join(repair(a[1], a[2])))
    elif len(a) == 4 and a[0] == "--update":
        new, gone, packs, away = update(*a[1:]); maps(a[1], packs); summary([(r, s) for r, _, s in new]); told(away); print(f"{a[3]}: {len(new)} new or changed files, {len(gone)} gone, {os.path.getsize(a[3]) / 1048576:.1f} MB")
    elif len(a) == 2:
        t, packs, skipped, away = write(a[0], a[1]); maps(a[0], packs); told(away); summary([(r, s) for _, r, _, s in t]); print(f"{a[1]}: {len(t)} files, {os.path.getsize(a[1]) / 1048576:.1f} MB")
        if skipped: print(f"left out {len(skipped)}: " + ", ".join(skipped))
    else: print(__doc__); sys.exit(2)
