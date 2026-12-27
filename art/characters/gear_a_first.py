"""Black Friday - plain stand-in looks for every type, so that nobody has to wait: base clothes in the right colors with a simple vest and helmet.
A look of the same name in any other gear_*.py replaces the one here (gear_fit.py loads this file first)."""
from gear_common import *


def plain(shirt, trousers, vest=None, helmet=None, hood=None, boots=None, enemy=True, accent=None):
    def build(f):
        tag = f.name.split("_")[0]; own = "gp" if tag == "player" else "gb" if tag in ("marksman", "riot", "heavy", "handler", "juggernaut") else "ga"; tag = f.name if tag == "player" else tag
        c = lambda part, tint: mat(f"{own}_{tag}_{part}_plain", "chr_" + part, tint=tint)
        f.base(shirt=c("shirt", shirt), trousers=c("trousers", trousers), **({"hood": c("balaclava", hood)} if hood else {}), **({"boot": c("boots", boots), "sole": c("boots", boots)} if boots else {}))
        if vest: f.add(shell(("shirt",), lambda x, y, z: 1.10 < z < 1.43 and abs(x) < .165 and not (z > 1.33 and abs(x) > .135), .016, .016, "vest", mat(f"{own}_{tag}_vest_plain", "chr_shirt", tint=vest), 2))
        if helmet: f.add(shell(("hood",), lambda x, y, z: z > 1.715 + .10 * max(0., y) or (z > 1.665 and y < -.005), .017, .005, "helmet", mat(f"{own}_{tag}_helmet_plain", tint=helmet, rough=.55, metal=0., surface="metal"), 1), "head")
        if enemy: f.patch("liq", (.0, .20, 1.36), .085); f.led()
        else:
            f.patch("player", (.075, .20, 1.36), .055); st = mat(f"gp_{tag}_strip", tint=tuple(.4 * x for x in accent), rough=.5, metal=0., emissive_color=accent, emissive_scale=1.2, tint_from="off", surface="cloth")
            for sx in (1, -1): c_, n, _ = f.surface().near((sx * .13, -.02, 1.52)); f.add(box(c_ + n * .003, (.09, .004, .018), frame_on(c_, n), 0, 1, "strip", st), "piece", keep=2)
            c_, n, _ = f.surface().near((-.085, .14, 1.44)); F = frame_on(c_, (0, 1, 0)); f.add(box(c_ + V3(0, .022, 0), (.028, .055, .028), None, .006, 2, "lamp", mat(f"gp_{tag}_lamp_plain", tint=(.02, .02, .022), rough=.4, metal=0., surface="plastic")), "piece"); f.add(box(c_ + V3(0, .0505, 0), (.022, .004, .022), None, .003, 1, "lens", mat("gp_plain_lens", tint=(.6, .6, .55), rough=.1, metal=0., emissive_color=(1., .93, .80), emissive_scale=20., tint_from="off", surface="glass")), "piece", keep=3); f.socket("lamp", c_ + V3(0, .054, 0))
    return build


T = [[1, 1, 1], [.82, .86, .92], [.95, .88, .80]]
LOOKS = {
    "looter_a": dict(type="looter", build=plain((.085, .090, .105), (.040, .055, .095), hood=(.05, .05, .055)), scale=[.96, 1.03], tints=T),
    "assault_a": dict(type="assault", build=plain((.080, .085, .070), (.095, .090, .070), vest=(.045, .048, .040), helmet=(.055, .058, .050)), scale=[.98, 1.03], tints=T),
    "specialist_a": dict(type="specialist", build=plain((.055, .060, .060), (.060, .062, .060), vest=(.050, .050, .040), helmet=(.03, .032, .034)), scale=[.98, 1.02], tints=T),
    "paratrooper_a": dict(type="paratrooper", build=plain((.070, .078, .088), (.070, .078, .088), vest=(.035, .037, .040), helmet=(.080, .086, .092)), scale=[.97, 1.02], tints=T),
    "marksman_a": dict(type="marksman", build=plain((.075, .085, .040), (.080, .075, .045), vest=(.060, .075, .030), hood=(.06, .07, .035)), scale=[.97, 1.02], tints=T),
    "riot_a": dict(type="riot", build=plain((.030, .034, .042), (.032, .036, .044), vest=(.025, .027, .032), helmet=(.030, .032, .036)), scale=[1., 1.04], tints=T),
    "heavy_a": dict(type="heavy", build=plain((.060, .058, .050), (.055, .053, .046), vest=(.050, .046, .038), helmet=(.070, .066, .058)), girth=1.12, scale=[1.03, 1.06], tints=T),
    "handler_a": dict(type="handler", build=plain((.105, .092, .066), (.070, .066, .054), vest=(.060, .052, .038), hood=(.045, .045, .042)), scale=[.97, 1.03], tints=T),
    "juggernaut_a": dict(type="juggernaut", build=plain((.070, .072, .058), (.070, .072, .058), vest=(.130, .125, .110), helmet=(.120, .118, .108)), girth=1.25, scale=[1.10, 1.10]),
    "player_1": dict(type="player", build=plain((.045, .043, .040), (.060, .056, .048), vest=(.014, .110, .080), enemy=False, accent=(.93, .60, .06))),
    "player_2": dict(type="player", build=plain((.040, .042, .046), (.050, .055, .070), vest=(.040, .040, .042), enemy=False, accent=(.13, .46, .91))),
    "player_3": dict(type="player", build=plain((.046, .044, .040), (.045, .055, .075), vest=(.060, .055, .045), helmet=(.10, .10, .095), enemy=False, accent=(.24, .71, .17))),
    "player_4": dict(type="player", build=plain((.050, .044, .038), (.075, .068, .050), vest=(.080, .060, .035), hood=(.10, .045, .045), enemy=False, accent=(.78, .26, .55))),
}
