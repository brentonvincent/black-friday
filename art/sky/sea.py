# Our own water for the sea far below: a tile of waves that fits to itself on all sides, made from thousands of waves with random phases (the wind blows from the west).
#   r, g = slope of the water toward x and z (.5 = level), b = gusts: where the wind has made the water rough and darker, a = low shreds of cloud that drift over it
import sys, zlib, struct, numpy as np
N = 1024; rng = np.random.default_rng(41)
def png(path, px): h, w, c = px.shape; raw = np.hstack([np.zeros((h, 1), np.uint8), px.reshape(h, -1)]).tobytes(); chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))
f = np.fft.fftfreq(N) * N; kx, kz = np.meshgrid(f, f); k = np.hypot(kx, kz); k[0, 0] = 1
def field(power, lo, hi, wind=0.):                          # random waves with lengths between N / hi and N / lo texels; wind: how much they run in one direction
    a = np.where((k >= lo) & (k <= hi), k ** power, 0.); c = (kx * .94 + kz * .34) / k; a = a * ((1 - wind) + wind * c * c); a[0, 0] = 0; return a * np.exp(2j * np.pi * rng.random((N, N)))
def back(s): v = np.fft.ifft2(s).real; return (v - v.mean()) / v.std()
h = field(-2.35, 5, 330, .8); sx, sz = np.fft.ifft2(h * 1j * kx).real, np.fft.ifft2(h * 1j * kz).real; dev = np.sqrt((sx ** 2 + sz ** 2).mean() / 2); sx, sz = sx / dev, sz / dev      # both with a spread of 1
wx, wz = back(field(-2.2, 1, 9)) * 26, back(field(-2.2, 1, 9)) * 26; yy, xx = np.mgrid[0:N, 0:N]
def warped(v): return v[((yy + wz).astype(int)) % N, ((xx + wx).astype(int)) % N]
soft = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
gust = soft(-1.4, 1.6, back(field(-1.55, 1, 60)) * .8 + warped(back(field(-1.2, 3, 90))) * .35)
shred = soft(.55, 2.3, back(field(-1.9, 1, 14)) * .9 + warped(back(field(-1.45, 2, 200))) * .62) ** 1.2
out = np.stack([np.clip(.5 + sx / 8, 0, 1), np.clip(.5 + sz / 8, 0, 1), gust, shred], -1); png(sys.argv[1], (out * 255 + .5).astype(np.uint8)); print('sea', N, 'shreds cover %.0f %%' % ((shred > .1).mean() * 100))
