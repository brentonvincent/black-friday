"""icon_radio: the walkie-talkie as a square icon (96 x 96 grid, white = ink, same rules as art/ui/icons.py). `python c_icon_radio.py` writes art/out/tex/ui/icon_radio.png;
the line RADIO is meant for SQ["icon_radio"] in art/ui/icons.py, which belongs to role ui. The shape is eq_radio seen from the front: antenna right, talk button left."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "ui"))
from icons import R, P, K, raster
RADIO = R(60, 4, 9, 34, 4) + R(34, 23, 14, 10, 2) + P("M32 29h34a7 7 0 0 1 7 7v48a8 8 0 0 1-8 8H33a8 8 0 0 1-8-8V36a7 7 0 0 1 7-7z") + R(17, 44, 6, 21, 2.5) + R(33, 38, 32, 16, 2.5, K) + "".join(R(37.5 + 7 * j, 49 - 3 * j, 4, 2 + 3 * j) for j in range(4)) + "".join(R(33, y, 32, 4, 2, K) for y in (62, 71, 80))
if __name__ == "__main__":
    import cv2, numpy as np
    m = cv2.resize(raster(RADIO, 96, 96, 960), (192, 192), interpolation=cv2.INTER_AREA); a = np.dstack([np.full_like(m, 255)] * 3 + [m]); cv2.imwrite(os.path.join(HERE, "..", "out", "tex", "ui", "icon_radio.png"), a); print("wrote icon_radio.png")
