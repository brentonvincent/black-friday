"""Attack dog - where things sit on the body: collar, vest outline, regions. Shared by the unwrap, the gear and the fur painter. Right side = +X, meters."""
import numpy as np
COLLAR_C, COLLAR_N = np.array([0, .290, .596]), np.array([0, .566, .825])                 # plane of the collar around the neck
VEST = np.array([(-.108, .478), (-.060, .448), (.000, .428), (.050, .418), (.078, .428), (.100, .470), (.122, .530), (.136, .600), (.136, .700), (-.118, .700), (-.118, .600)])       # outline in the side view (y, z)
GIRTH = (-.052, .062)                                      # y of the two belts under the belly


def inside(poly, y, z, grow=0.0):
    """Signed distance-like test: True inside the polygon grown by `grow` meters."""
    y, z = np.asarray(y, float), np.asarray(z, float); c = np.zeros(y.shape, bool); d = np.full(y.shape, 1e9); n = len(poly)
    for i in range(n):
        (a, b), (e, f) = poly[i], poly[(i + 1) % n]; cross = ((b > z) != (f > z)) & (y < (e - a) * (z - b) / (f - b + 1e-15) + a); c ^= cross
        t = np.clip(((y - a) * (e - a) + (z - b) * (f - b)) / ((e - a)**2 + (f - b)**2), 0, 1); d = np.minimum(d, np.hypot(y - a - t * (e - a), z - b - t * (f - b)))
    return np.where(c, -d, d) < grow


def hidden(P): return inside(VEST, P[..., 1], P[..., 2], -.016) & (P[..., 2] > .30)        # skin fully covered by the vest
