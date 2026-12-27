"""Where does the tip of the index finger of a pose end up, and where has the wrist to be for the tip to touch a point?  python fingertip.py x y z yaw pitch roll  [px py pz]   (cm and degrees in the axes of the gun, as in data/viewmodel; the last three: the point to touch)"""
import sys, numpy as np
import grasp as G
v = [float(a) for a in sys.argv[1:]]; h = G.Holds(); T, q, side = h.get("pose/point_l"); P = h.hand.mesh(q, np.eye(4)) * [-1, 1, 1]
y, p, r = np.radians(v[3:6]); c, s = np.cos, np.sin
Ry = np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]]); Rx = np.array([[1, 0, 0], [0, c(p), -s(p)], [0, s(p), c(p)]]); Rz = np.array([[c(r), -s(r), 0], [s(r), c(r), 0], [0, 0, 1]]); R = Ry @ Rx @ Rz
w = P @ R.T / 10 + v[:3]; tip = w[h.hand.ch == 2]; ahead = R @ [0, 0, -1.0]; k = tip[np.argsort(tip @ ahead)[-12:]].mean(0)
print("tip of the index finger at", k.round(2), "cm, points along", ahead.round(2))
if len(v) > 6: print("wrist for a tip at", v[6:9], ":", (np.array(v[:3]) + np.array(v[6:9]) - k).round(2))
