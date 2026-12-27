"""Reads and writes data/snd/*.bfw. The format is described in src/audio/bfw.h; keep both files in step."""
import os, struct
import numpy as np
from numba import njit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "snd")
LOOP, STREAM = 1, 2
FRAMES, GROUP = 512, 32
BLOCK = 4 + (FRAMES // GROUP) * (1 + GROUP // 2)
COEF = np.array([[0, 0], [1024, 0], [1741, 0], [2007, 0], [2150, -594], [2703, -983], [3113, -1311], [3461, -1556], [3707, -1741], [3871, -1880], [3973, -1966], [4035, -2003], [4067, -2023], [1802, -1106], [983, -1024], [-922, -512]], np.int64)
STEP = np.array([1, 2, 3, 5, 9, 15, 26, 45, 77, 132, 227, 390, 670, 1152, 1981, 3407], np.int64)


def fnv1a(b: bytes) -> int:
    return int(_fnv(np.frombuffer(b, np.uint8)))


@njit(cache=True)
def _fnv(a):
    h = np.uint64(2166136261)
    for v in a:
        h = ((h ^ np.uint64(v)) * np.uint64(16777619)) & np.uint64(0xFFFFFFFF)
    return h


@njit(cache=True)
def _group(x, h1, h2, c1, c2, st, q):
    """Quantizes one group in closed loop; returns squared error and the last two decoded samples."""
    err = 0.0
    for i in range(x.shape[0]):
        p = (c1 * h1 + c2 * h2 + 1024) >> 11
        d = x[i] - p
        n = (2 * d + st) // (2 * st)
        n = -8 if n < -8 else (7 if n > 7 else n)
        s = p + n * st
        s = -32768 if s < -32768 else (32767 if s > 32767 else s)
        e = float(x[i] - s)
        err += e * e
        q[i] = n
        h2 = h1
        h1 = s
    return err, h1, h2


@njit(cache=True)
def _encode(x, coef, step, h1, h2):
    """h1, h2: the samples before the first one; 0 for one-shots, the end of the loop for loops, so the codec does not have to jump there."""
    pages = (x.shape[0] + 511) // 512
    out = np.zeros(pages * 276, np.uint8)
    q = np.zeros(32, np.int64)
    best_q = np.zeros(32, np.int64)
    err_sum = 0.0
    seg = np.zeros(32, np.int64)
    for p in range(pages):
        o = p * 276
        for k, h in ((0, h1), (2, h2)):
            u = h & 0xFFFF
            out[o + k] = u & 255
            out[o + k + 1] = u >> 8
        o += 4
        for g in range(16):
            for i in range(32):
                j = p * 512 + g * 32 + i
                seg[i] = x[j] if j < x.shape[0] else 0
            best = 1e30
            bc = 0
            bs = 0
            b1 = 0
            b2 = 0
            for c in range(16):
                c1 = coef[c, 0]
                c2 = coef[c, 1]
                a1 = h1
                a2 = h2
                m = 0
                for i in range(32):                                   # open-loop size of the residual narrows the search for the step
                    d = abs(seg[i] - ((c1 * a1 + c2 * a2 + 1024) >> 11))
                    if d > m:
                        m = d
                    a2 = a1
                    a1 = seg[i]
                s0 = 0
                while s0 < 15 and step[s0] * 7 < m:
                    s0 += 1
                for s in range(max(0, s0 - 2), min(16, s0 + 2)):
                    e, n1, n2 = _group(seg, h1, h2, c1, c2, step[s], q)
                    if e < best:
                        best = e
                        bc = c
                        bs = s
                        b1 = n1
                        b2 = n2
                        best_q[:] = q
            err_sum += best
            out[o] = bc << 4 | bs
            o += 1
            for i in range(0, 32, 2):
                out[o] = (best_q[i] & 15) | (best_q[i + 1] & 15) << 4
                o += 1
            h1 = b1
            h2 = b2
    return out, err_sum


@njit(cache=True)
def _decode(b, coef, step):
    pages = b.shape[0] // 276
    out = np.zeros(pages * 512, np.int16)
    n = 0
    for p in range(pages):
        o = p * 276
        h1 = b[o] | b[o + 1] << 8
        h2 = b[o + 2] | b[o + 3] << 8
        h1 = h1 - 65536 if h1 > 32767 else h1
        h2 = h2 - 65536 if h2 > 32767 else h2
        o += 4
        for g in range(16):
            c1 = coef[b[o] >> 4, 0]
            c2 = coef[b[o] >> 4, 1]
            st = step[b[o] & 15]
            o += 1
            for i in range(32):
                q = (b[o] >> 4) if i & 1 else (b[o] & 15)
                if i & 1:
                    o += 1
                q = (q ^ 8) - 8
                s = ((c1 * h1 + c2 * h2 + 1024) >> 11) + q * st
                s = -32768 if s < -32768 else (32767 if s > 32767 else s)
                out[n] = s
                n += 1
                h2 = h1
                h1 = s
    return out


def halve(x, loop):
    """48 kHz -> 24 kHz. A loop is filtered in a circle so its seam stays clean."""
    from scipy.signal import resample_poly
    x = np.asarray(x, np.float64); x = x[:, None] if x.ndim == 1 else x; pad = 2048
    x = x[:len(x) // 2 * 2]; y = np.concatenate([x[-pad:], x, x[:pad]]) if loop else np.pad(x, ((pad, pad), (0, 0)))
    return resample_poly(y, 1, 2, axis=0, window=("kaiser", 9.0))[pad // 2:pad // 2 + len(x) // 2]


def write(name, x, *, gain=1.0, pitch_var=0.0, gain_var_db=0.0, priority=100, loop=None, stream=False, adpcm=False, loudness=0.0, folder=None, rate=48000):
    """x: float array (n,) or (n, 2), within -1..1, at `rate` (48000 or 24000). loop: None, True (whole file) or (start, end). Returns (bytes, codec signal-to-noise in dB)."""
    x = np.asarray(x, np.float64)
    x = x[:, None] if x.ndim == 1 else x
    assert np.isfinite(x).all(), name
    peak = float(np.abs(x).max())
    assert peak <= 1.0 + 1e-9, f"{name} clips: {peak}"
    i = np.round(x * 32767).astype(np.int64)
    n, ch = i.shape
    snr = 98.0
    if adpcm or stream:
        blocks, err, power = [], 0.0, 0.0
        for c in range(ch):
            h = i[(-1, -2), c] if loop else (0, 0)
            b, e = _encode(i[:, c], COEF, STEP, int(h[0]), int(h[1]))
            blocks.append(b.reshape(-1, BLOCK))
            err += e
            power += float((i[:, c].astype(np.float64) ** 2).sum())
        body = np.stack(blocks, 1).tobytes()
        snr = 10 * np.log10(max(power, 1) / max(err, 1e-9))
    else:
        body = i.astype("<i2").tobytes()
    flags = (LOOP if loop else 0) | (STREAM if stream else 0)
    a, b = (loop if isinstance(loop, tuple) else (0, n))
    head = struct.pack("<IBBBBIIIIfffffII12x", 0x31574642, 1 if (adpcm or stream) else 0, ch, flags, priority, rate, n, a, b, gain, pitch_var, gain_var_db, loudness, peak, len(body), fnv1a(body))
    assert len(head) == 64
    d = folder or OUT
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, f".{name}.{os.getpid()}.tmp")
    with open(tmp, "wb") as f:
        f.write(head + body)
    os.replace(tmp, os.path.join(d, name + ".bfw"))
    return len(head) + len(body), snr


def read(path):
    """Returns (float array (n, ch), info dict) exactly as the game decodes it."""
    b = open(path, "rb").read()
    v = struct.unpack("<IBBBBIIIIfffffII", b[:52])
    keys = ["magic", "codec", "channels", "flags", "priority", "rate", "frames", "loop_start", "loop_end", "gain", "pitch_var", "gain_var_db", "loudness", "peak", "data_bytes", "data_hash"]
    h = dict(zip(keys, v))
    assert h["magic"] == 0x31574642, path
    ch, n, body = h["channels"], h["frames"], np.frombuffer(b[64:], np.uint8)
    if h["codec"] == 0:
        x = np.frombuffer(b[64:], "<i2").reshape(-1, ch)
    else:
        blocks = body.reshape(-1, ch, BLOCK)
        x = np.stack([_decode(blocks[:, c].reshape(-1).astype(np.int64), COEF, STEP) for c in range(ch)], 1)[:n]
    return x.astype(np.float64) / 32768.0, h


def write_wav(path, x, sr=48000):
    x = np.asarray(x)
    x = x[:, None] if x.ndim == 1 else x
    d = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    ch = x.shape[1]
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 36 + len(d)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, ch, sr, sr * ch * 2, ch * 2, 16) + b"data" + struct.pack("<I", len(d)) + d)


def read_wav(path):
    b = open(path, "rb").read()
    assert b[:4] == b"RIFF" and b[8:12] == b"WAVE", path
    at, ch, bits, fmt = 12, 2, 16, 1
    while at + 8 <= len(b):
        cid, n = b[at:at + 4], struct.unpack("<I", b[at + 4:at + 8])[0]
        if cid == b"fmt ":
            fmt, ch, _, _, _, bits = struct.unpack("<HHIIHH", b[at + 8:at + 24])
        elif cid == b"data":
            raw = b[at + 8:at + 8 + n]
            x = np.frombuffer(raw, "<f4").astype(np.float64) if bits == 32 else np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0
            return x.reshape(-1, ch)
        at += 8 + n + (n & 1)
    raise ValueError(path)
