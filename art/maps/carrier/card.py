"""The card of the floating base (data/map/carrier_card.json, read by src/game/map_card.cpp): what the rules, the menu and the sky have to know about it. Field names are those of struct MapCard in docs/briefs/maps_engine.md, section 8."""
import json, os
import blocks, layout
from base import *
C = layout.C
# room: how it sounds (0 the big hall, 1 bare concrete, 2 small room, 3 open air)
AREA = {                                                    # id: short name for small places, room, open sky, haze
    "front": ("Front Desk", 0, 0, .5), "dispatch": ("Dispatch", 0, 0, .5), "sorting": ("Sorting", 0, 0, .5), "lookout": ("Lookout", 0, 0, .6), "landing": ("Landing", 3, 1, .7), "ring": ("Ring", 3, 0, .8), "west": ("West Walk", 3, 1, .8), "trays": ("East Trays", 3, 0, .8), "south": ("South Walk", 3, 0, .8), "burner": ("Burners", 2, 0, .7), "hangar": ("Hangar", 1, 0, .6)}
PANELS = ["Hangar", "Burner Room", "Sorting", "Dispatch"]   # where the switch of circuit 1 to 4 hangs: always on the other deck
# from which wave on, height of the sun and its side in degrees (10 = a little west of north, where the big window looks), color of the sky overhead and at the horizon, of the sun, stars, haze, clouds
HOURS = [                                                   # last number: how well the enemies see under the open sky (0 to 1; the store's night is .3)
    (1, 3.0, 10.4, (.115, .150, .300), (1.55, .70, .33), (9.0, 3.9, 1.35), .00, .22, .45, .90), (2, .6, 10.4, (.090, .112, .245), (1.30, .45, .20), (4.6, 1.45, .40), .00, .24, .50, .80), (3, -3.0, 10.4, (.058, .072, .175), (.78, .23, .115), (0, 0, 0), .10, .26, .55, .60),
    (4, -7.0, 10.4, (.030, .044, .110), (.200, .125, .160), (0, 0, 0), .35, .26, .50, .45), (6, -16.0, 10.4, (.0075, .0115, .027), (.022, .030, .052), (0, 0, 0), 1.00, .22, .40, .30), (8, -40.0, 10.4, (.0056, .0087, .0203), (.0133, .0189, .0336), (0, 0, 0), .85, .30, .60, .15),
    (9, 24.0, -28.0, (.0105, .0165, .038), (.030, .043, .074), (.135, .175, .255), .80, .22, .45, .30), (10, -6.0, 10.4, (.040, .055, .105), (.205, .190, .220), (0, 0, 0), .20, .26, .55, .50), (11, 2.0, 10.4, (.105, .140, .280), (1.45, .72, .40), (6.0, 2.9, 1.15), .00, .30, .45, .90)]
def card():
    areas = [dict(name=C.AREAS[a][0], brief=AREA[a][0], circuit=C.AREAS[a][2] - 1, room=AREA[a][1], open=bool(AREA[a][2]), field=False, haze=AREA[a][3], dark=[.030, .036, .050] if C.AREAS[a][1] == C.UP else [.026, .030, .040]) for a in layout.AREAS]
    areas.append(dict(name="Docks", brief="Docks", circuit=255, room=1, open=False, field=False, haze=.8, dark=[.05, .05, .055]))          # nobody's circuit: the tunnels. Its group of light is the glow of the bells
    keys = ("wave", "sun_high", "sun_side", "zenith", "horizon", "sun", "stars", "haze", "clouds", "light")
    return dict(id="carrier", number=1, name="Cloud Storage", line="A storehouse on six hot-air bells, 600 meters above an island. Mind the edges.", picture="car_menu", mode="waves", ready=True,
                sets=[dict(name="", color=[1.0, .72, .42], areas=areas, circuits=PANELS)], floors=[C.LOW, C.UP], lost_y=C.LOST, fall_most=0, hush=10, level_h=0, weather="dry", rides=[], hours=[dict(zip(keys, h)) for h in HOURS], hours_again=2, sees=[], blocks=blocks.card())
def write():
    p = os.path.join(MAP_DIR, "carrier_card.json"); old = json.load(open(p)) if os.path.exists(p) else {}; c = card(); c |= {k: old[k] for k in ("pack_bytes", "pack_sum") if k in old}          # what the packing script wrote stays
    t = json.dumps(c, indent=1); open(p + ".tmp", "w").write(t + "\n"); os.replace(p + ".tmp", p); return c
if __name__ == "__main__": print(json.dumps(write())[:300])
