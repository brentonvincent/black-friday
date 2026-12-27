"""World version of a gun that is covered with small round things (the Dart Blaster: twelve darts, its drum, three capacitors, coils and cables).
Same export as common_world.py, but with a larger allowed error, so that it costs about as much as the other guns. Started by b_build.py after "geo" and for "world":
    blender -b <gun>.blend -P b_world.py -- <gun> <workdir> <how many times the error>"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
import common_world as cw

name, work, k = sys.argv[sys.argv.index("--") + 1:][:3]; k = float(k)
cw.LEVELS = tuple((dist, err * k, small * k, bend) for dist, err, small, bend in cw.LEVELS)
cw.export_world(json.load(open(os.path.join(work, name + ".json"))))
