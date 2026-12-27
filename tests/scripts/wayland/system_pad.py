#!/usr/bin/env python3
"""A gamepad made by the kernel (uinput), as Linux shows a Bluetooth one, for the game in the window test: the whole way through /dev/input, udev and SDL's own table of controllers.
Only the test's game listens to it (PAD_ONLY). It has two motors and says what they were told. Needs write access to /dev/uinput.
  system_pad.py <xbox|ps5|ps4|switch|plain> <the game's log>      plays the times that system_pad.txt takes its pictures at"""
import fcntl, os, select, struct, sys, threading, time
KEY, ABS, SYN = 1, 3, 0; X, Y, Z, RX, RY, RZ, GAS, BRAKE, HX, HY = 0, 1, 2, 3, 4, 5, 9, 10, 16, 17
A, B, NORTH, WEST, TL, TR, TL2, TR2, SELECT, START, MODE, L3, R3 = 0x130, 0x131, 0x133, 0x134, 0x136, 0x137, 0x138, 0x139, 0x13a, 0x13b, 0x13c, 0x13d, 0x13e
PADS = {  # name, vendor, product, version, sticks 0..max, right stick, triggers (left, right, max), buttons
    "xbox": ("Xbox Wireless Controller", 0x045e, 0x0b13, 0x0517, 65535, (Z, RZ), (BRAKE, GAS, 1023), [A, B, NORTH, WEST, TL, TR, SELECT, START, MODE, L3, R3]),
    "ps4": ("Wireless Controller", 0x054c, 0x09cc, 0x8100, 255, (RX, RY), (Z, RZ, 255), [A, B, NORTH, WEST, TL, TR, TL2, TR2, SELECT, START, MODE, L3, R3]),
    "switch": ("Pro Controller", 0x057e, 0x2009, 0x8001, 65535, (RX, RY), (TL2, TR2, 0), [A, B, NORTH, WEST, TL, TR, TL2, TR2, SELECT, START, MODE, L3, R3, 0x135]),      # its triggers are plain buttons
    "plain": ("Gamepad", 0xf055, 0x0016, 0x0100, 255, (Z, RZ), (BRAKE, GAS, 255), [A, B, 0x132, NORTH, WEST, 0x135, TL, TR, TL2, TR2, SELECT, START, MODE, L3, R3]),       # a brand that nobody knows, as many of them come in their Android mode: no motor either
    "ps5": ("DualSense Wireless Controller", 0x054c, 0x0ce6, 0x8100, 255, (RX, RY), (Z, RZ, 255), [A, B, NORTH, WEST, TL, TR, TL2, TR2, SELECT, START, MODE, L3, R3])}
name, vendor, product, version, top, right, (LT, RT, pull), buttons = PADS[sys.argv[1]]; log = sys.argv[2]; mid = (top + 1) // 2
fd = os.open("/dev/uinput", os.O_RDWR | os.O_NONBLOCK)
motor = sys.argv[1] != "plain"
for bit in (KEY, ABS, 0x15)[:3 if motor else 2]: fcntl.ioctl(fd, 0x40045564, bit)
if motor: fcntl.ioctl(fd, 0x4004556b, 0x50)
for b in buttons: fcntl.ioctl(fd, 0x40045565, b)
def axis(code, value, lo, hi, flat=0): fcntl.ioctl(fd, 0x40045567, code); fcntl.ioctl(fd, 0x401c5504, struct.pack("<HxxiiiiiI", code, value, lo, hi, 0, flat, 0))
for a in (X, Y, *right): axis(a, mid, 0, top, top // 16)
if pull:
    for a in (LT, RT): axis(a, 0, 0, pull)
for a in (HX, HY): axis(a, 0, -1, 1)
fcntl.ioctl(fd, 0x405c5503, struct.pack("<HHHH80sI", 5, vendor, product, version, name.encode(), 16 if motor else 0)); fcntl.ioctl(fd, 0x5501)
felt, effects = [], {}                                      # (time, big motor, small motor) each time the game starts them
def motors():                                               # the kernel asks for every effect and waits for the answer, like the driver of a real controller
    while True:
        try:
            if not select.select([fd], [], [], .2)[0]: continue
            _, _, kind, code, value = struct.unpack("<qqHHi", os.read(fd, 24))
        except (OSError, ValueError): return
        if kind == 0x101 and code == 1:
            b = bytearray(struct.pack("<Ii96x", value & 0xffffffff, 0)); fcntl.ioctl(fd, 0xc06855c8, b); effects[struct.unpack_from("<h", b, 10)[0]] = struct.unpack_from("<HH", b, 24); fcntl.ioctl(fd, 0x406855c9, b)
        elif kind == 0x101 and code == 2: b = bytearray(struct.pack("<IiI", value & 0xffffffff, 0, 0)); fcntl.ioctl(fd, 0xc00c55ca, b); fcntl.ioctl(fd, 0x400c55cb, b)
        elif kind == 0x15 and value and code in effects and any(effects[code]): felt.append((time.time(), *effects[code]))
threading.Thread(target=motors, daemon=True).start()
def send(*what):
    for kind, code, value in (*what, (SYN, 0, 0)): os.write(fd, struct.pack("<qqHHi", 0, 0, kind, code, value))
def press(b): send((KEY, b, 1)); time.sleep(.09); send((KEY, b, 0))
def seen(text, limit=40):
    end = time.time() + limit
    while time.time() < end:
        try:
            if text in open(log, errors="replace").read(): return time.time()
        except OSError: pass
        time.sleep(.05)
    print("BAD   the log never said:", text); fcntl.ioctl(fd, 0x5502); sys.exit(1)
def at(t): time.sleep(max(0, t - time.time()))
t = seen("sound device opened"); t = seen("not in use"); print("made and found:", name)
at(t + 1.5); press(B); at(t + 3.5); press(A); t = seen("the player uses the controller"); at(t + 1.6); send((ABS, HY, -1)); time.sleep(.09); send((ABS, HY, 0)); at(t + 2.2); press(A); at(t + 3.2); press(A)      # PLAY SOLO, then the map that is chosen already
t = seen("match started"); at(t + 5); send((ABS, right[0], int(mid + .75 * (mid - 1)))); time.sleep(.6); send((ABS, right[0], mid)); at(t + 6.2); send((ABS, Y, 0)); time.sleep(1.5); send((ABS, Y, mid))
at(t + 9); T = ABS if pull else KEY; send((T, LT, pull or 1)); at(t + 9.9); send((T, RT, pull or 1)); at(t + 10.9); send((T, RT, 0)); send((T, LT, 0)); at(t + 12); press(START); at(t + 13.6); press(B); at(t + 14.6); fcntl.ioctl(fd, 0x5502)
shots = [q for q in felt if t + 9.8 < q[0] < t + 11.4]; print("felt: %d times in all, %d of them while shooting, the strongest %d %% big motor, %d %% small motor" % (len(felt), len(shots), max((q[1] for q in shots), default=0) * 100 // 65535, max((q[2] for q in shots), default=0) * 100 // 65535)); ok = bool(shots) == motor; print("played and gone" if ok else "BAD   the shots were not felt"); sys.exit(not ok)
