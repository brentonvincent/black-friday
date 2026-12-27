"""Do the hands still fit after a model was changed? Measures every stored hold against the meshes as they are now, changes nothing.
    python check_holds.py [words]      names of holds that contain one of the words, all without words. One line each: how deep the glove is in the thing, how many of its points are deeper than 1.2 mm, how far palm and fingertips are away from it. With words also where. A star = look at it, and solve it again with grasp.py <name> if it looks wrong"""
import sys, numpy as np, torch
import grasp as G


class Check(G.Holds):
    def measure(self, name, contact, collide):
        T, q, side = self.get(name); T = G.X4 @ T @ G.X4 if side == "l" else T; flip = np.array([-1.0, 1, 1]) if side == "l" else np.ones(3); f = lambda ms: [(P * flip, F) for P, F in ms]
        w = self.hand.points(self.hand.matrices(torch.tensor(q[None], dtype=torch.float32))[0])[0].cpu().numpy() @ T[:3, :3].T + T[:3, 3]; lo, hi = w.min(0) - 12, w.max(0) + 12
        con = G.S.Field(f(contact), lo, hi); d = (G.S.Field(f(contact) + f(collide), lo, hi) if collide else con)(torch.tensor(w, dtype=torch.float32)); c = con(torch.tensor(w, dtype=torch.float32)); near = {n: round(float(c[self.hand.pads[n]].min()), 1) for n in ("palm", "thumb3", "index3", "middle3", "ring3", "pinky3")}
        deep, many = float(d.min()), int((d < -1.2).sum()); was = self.data["grasps"][name].get("gap", 0); print(f"{'*' if deep < was - 1.5 and deep < -2 else ' '} {name:34s} deepest {deep:6.2f} mm (when it was solved {was:6.2f}), {many:3d} points deeper than 1.2 mm, away from it: {near}", flush=True)
        if many and self.only: at = w[(d < -1.2).cpu().numpy()] * flip; print(" " * 38 + f"there: x {at[:, 0].min():.0f} to {at[:, 0].max():.0f}, y {at[:, 1].min():.0f} to {at[:, 1].max():.0f}, z {at[:, 2].min():.0f} to {at[:, 2].max():.0f}; the deepest at {np.round(w[int(d.argmin())] * flip, 0).tolist()}", flush=True)
    def hold(self, name, side, contact, collide, *a, **kw):
        if self.wanted(name) and name in self.data["grasps"]: self.measure(name, contact, collide)
    def finger(self, name, base, contact, collide, *a, **kw):
        if self.wanted(name) and name in self.data["grasps"]: self.measure(name, contact, collide)
    def ride(self, *a, **kw): pass
    def picture(self, *a, **kw): pass


if __name__ == "__main__":
    h = Check()
    for part in (G.guns, G.mags, G.moving, G.launchers, G.new_guns, G.more_guns, G.gear): part(h)
