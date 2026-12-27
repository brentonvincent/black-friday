"""Writes data/materials/creatures.json: every material of the dog, the robot dog, the drone, the helicopter and the rope in one table.   python3 art/creatures/set_materials.py
Entries only point at textures that exist in art/out/tex, so the file is valid at every stage of the work."""
import json, os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex")
RED, TEAL = [1, 0.045, 0.018], [0.03, 0.85, 0.72]


def tex(name, **k):
    d = {}
    for key, s in (("albedo", "a"), ("normal", "n"), ("orm", "orm"), ("emissive", "e")):
        if os.path.exists(os.path.join(TEX, f"{name}_{s}.png")): d[key] = f"tex/{name}_{s}"
    return d | k


M = {
    # attack dog
    "dog_fur": tex("dog", tint=[1, 1, 1] if os.path.exists(f"{TEX}/dog_a.png") else [.2, .13, .075], rough=1.0, metal=0, sheen=.12, surface="flesh"),
    "dog_cards": tex("dog_cards", tint=[1, 1, 1], rough=1.0, metal=0, mode="mask", two_sided=True, sheen=.12, surface="flesh"),
    "dog_mouth": tex("dog_mouth", tint=[1, 1, 1], rough=1.0, metal=0, clearcoat=.6, surface="flesh"),
    "dog_eye": tex("dog_mouth", tint=[1, 1, 1], rough=.35, metal=0, clearcoat=1.0, surface="flesh"),
    "dog_gear": tex("dog_gear", tint=[1, 1, 1], rough=1.0, metal=1.0, surface="cloth"),
    # machines: one texture set each, the ally version only changes the lamp color
    "robodog": tex("robodog", tint=[1, 1, 1], rough=1.0, metal=1.0, emissive_color=RED, emissive_scale=14, surface="metal"),
    "robodog_ally": tex("robodog", tint=[1, 1, 1], rough=1.0, metal=1.0, emissive_color=TEAL, emissive_scale=11, surface="metal"),
    "drone": tex("drone", tint=[1, 1, 1] if os.path.exists(f"{TEX}/drone_a.png") else [.05, .05, .055], rough=1.0, metal=1.0, emissive_color=RED, emissive_scale=14, surface="plastic"),
    "drone_ally": tex("drone", tint=[1, 1, 1] if os.path.exists(f"{TEX}/drone_a.png") else [.05, .05, .055], rough=1.0, metal=1.0, emissive_color=TEAL, emissive_scale=11, surface="plastic"),
    "rotor_blur": tex("rotor_blur", tint=[1, 1, 1], rough=.6, metal=0, mode="blend", two_sided=True, surface="plastic"),
    "heli": tex("heli", tint=[1, 1, 1] if os.path.exists(f"{TEX}/heli_a.png") else [.03, .032, .035], rough=1.0, metal=1.0, emissive_color=[1, 1, 1], emissive_scale=9, surface="metal"),        # the colors of lamps, screens and the lit cabin are in the texture
    "heli_glass": {"tint": [.16, .19, .20], "rough": .05, "metal": 0, "mode": "glass", "surface": "glass"},
    "rope": tex("rope", tint=[1, 1, 1] if os.path.exists(f"{TEX}/rope_a.png") else [.05, .05, .045], rough=1.0, metal=0, surface="cloth"),
}
OLD = {     # flat stand-ins that the first simple meshes use; dropped as soon as no mesh asks for them
    "robodog_eye_red": {"tint": [.05, .01, .01], "rough": .3, "metal": 0, "emissive_color": RED, "emissive_scale": 9, "surface": "glass"}, "robodog_eye_teal": {"tint": [.01, .05, .05], "rough": .3, "metal": 0, "emissive_color": TEAL, "emissive_scale": 9, "surface": "glass"},
    "drone_light_red": {"tint": [.1, .01, .01], "rough": .3, "metal": 0, "emissive_color": RED, "emissive_scale": 10, "surface": "glass"}, "drone_light_teal": {"tint": [.01, .1, .1], "rough": .3, "metal": 0, "emissive_color": TEAL, "emissive_scale": 10, "surface": "glass"}}


def used():
    out = set()
    for n in ("chr_dog", "chr_robodog", "chr_robodog_ally", "drone", "drone_ally", "drone_rotor", "drone_rotor_blur", "heli", "heli_rotor", "heli_rotor_blur", "heli_tailrotor", "heli_tailrotor_blur", "rope", "rope_coil"):
        p = os.path.join(ROOT, "data", "mesh", n + ".bfm")
        if os.path.exists(p): b = open(p, "rb").read(200000); out |= {k for k in list(M) + list(OLD) if k.encode() + b"\0" in b}
    return out


if __name__ == "__main__":
    u = used(); d = {k: v for k, v in M.items() if k in u} | {k: v for k, v in OLD.items() if k in u}
    p = os.path.join(ROOT, "data", "materials", "creatures.json"); body = ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in d.items()); tmp = p + ".tmp"; open(tmp, "w").write("{\n" + body + "\n}\n"); json.load(open(tmp)); os.replace(tmp, p); print("creatures.json:", ", ".join(d))
