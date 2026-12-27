"""WORK: the folder for what the scripts here can make again (build/art_fparms in the project, so it outlives a restart of the PC). Import this before numba: its compiled functions are kept there too."""
import os
WORK = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "art_fparms")); os.makedirs(WORK, exist_ok=True)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(WORK, "numba")); os.environ.setdefault("NUMBA_THREADING_LAYER", "workqueue")
