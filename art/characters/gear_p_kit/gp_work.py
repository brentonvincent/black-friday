"""Where the tools of the players' clothes keep their work files: build/cache/gear_p in the project, made when it is missing. Everything in there may be deleted at any time. Import this before numba."""
import os
WORK = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "build", "cache", "gear_p")); os.makedirs(WORK, exist_ok=True)
os.environ.setdefault("NUMBA_CACHE_DIR", WORK + "/numba"); os.environ.setdefault("NUMBA_THREADING_LAYER", "workqueue")
