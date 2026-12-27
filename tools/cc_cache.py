#!/usr/bin/env python3
"""Compiles like the compiler behind it, but looks first whether somebody on this PC has already compiled exactly the same thing (build/cache/cc). CMakeLists.txt puts it in front of g++.

Several builders compile the same tree into folders of their own. A file that is found costs the preprocessor (.3 s) instead of 5 to 15 s of computing. The key is everything the compiler gets to see: its
version, all options and the whole text after preprocessing, so an object file can only be used again for the very same input. If two want the same file at the same time, one compiles and the other waits.
CC_CACHE=off switches it off. Entries that nobody has used for a day are thrown away."""
import fcntl, hashlib, os, random, shutil, subprocess, sys, time


def main():
    args = sys.argv[1:]
    try: out, src = args[args.index("-o") + 1], args[args.index("-c") + 1]
    except (ValueError, IndexError): return None
    if os.environ.get("CC_CACHE") == "off" or not src.endswith((".cpp", ".cc")) or any(a in ("-E", "-S", "-save-temps", "-fmodules-ts", "--coverage") for a in args): return None
    home = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "cache", "cc"); os.makedirs(home, exist_ok=True)
    tool = shutil.which(args[0]) or args[0]; real = os.path.realpath(tool); st = os.stat(real)
    look = [a for a in args]; look[look.index("-c")] = "-E"; at = look.index("-o"); del look[at:at + 2]; look.append("-fno-working-directory")      # with -g the text would name the folder we stand in, and that is a different one for everybody
    # what decides about the result: every option except where the results go
    same = []; skip = False
    for a in args[1:]:
        if skip: skip = False; continue
        if a in ("-o", "-MF", "-MT", "-MQ"): skip = True; continue
        same.append(a)
    head = "\0".join([real, str(st.st_size), str(st.st_mtime_ns)] + same).encode()

    def key():
        r = subprocess.run(look, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)      # writes the list of headers (-MF) as well
        return hashlib.sha256(head + b"\0" + r.stdout).hexdigest() if r.returncode == 0 else None

    k = key()
    if not k: return None                                                                # it does not even get through the preprocessor: let the compiler say why
    place = os.path.join(home, k[:2]); os.makedirs(place, exist_ok=True); o = os.path.join(place, k + ".o"); says = o[:-2] + ".txt"

    def take():
        try:
            shutil.copyfile(o, out + ".cc"); text = open(says, "rb").read(); os.replace(out + ".cc", out); os.utime(o)
        except OSError: return False
        sys.stderr.buffer.write(text); open(os.path.join(home, "hits"), "ab").write(b"."); return True

    if take(): return 0
    with open(os.path.join(place, k + ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)                                                 # freed by the system when the one who holds it is stopped
        if take(): return 0
        r = subprocess.run(args, stderr=subprocess.PIPE); sys.stderr.buffer.write(r.stderr)
        if r.returncode == 0 and key() == k:                                             # nobody has changed a file while we were compiling
            mine = "%s.%d" % (o, os.getpid())
            try: open(says + ".%d" % os.getpid(), "wb").write(r.stderr); os.replace(says + ".%d" % os.getpid(), says); shutil.copyfile(out, mine); os.replace(mine, o)
            except OSError: pass
        open(os.path.join(home, "misses"), "ab").write(b".")
    if random.random() < .004:
        old = time.time() - 86400
        for p, _, names in os.walk(home):
            for n in names:
                if len(n) < 60: continue
                try:
                    if os.stat(os.path.join(p, n)).st_mtime < old: os.remove(os.path.join(p, n))
                except OSError: pass
    return r.returncode


code = main()
if code is None: os.execvp(sys.argv[1], sys.argv[1:])
sys.exit(code)
