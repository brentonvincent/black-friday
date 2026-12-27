"""Batch image -> high-detail sculpt with TripoSG (MIT weights, read from the user's existing install; nothing is written there). Loads the model once.
Usage (GPU alone): tools/gpu.sh heavy ~/gen3d/.venv/bin/python art/creatures/mesh_batch.py jobs.json
jobs.json: [{"image": "a.png", "out": "a_mesh", "seeds": [1,2], "steps": 50, "tokens": 2048, "crop": [x0,y0,x1,y1] or null, "pad": 1.12, "depth": 9, "flip": false}]
Writes <out>_<seed>.npz with v (float32) and t (int32) and the cut-out picture that was used."""
import json, os, sys, time
os.environ.setdefault("HF_HUB_OFFLINE", "1"); os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
sys.dont_write_bytecode = True
import numpy as np, torch, trimesh
from PIL import Image, ImageOps
ROOT = os.path.expanduser("~/gen3d"); sys.path.insert(0, os.path.join(ROOT, "TripoSG"))
from triposg.pipelines.pipeline_triposg import TripoSGPipeline
from rembg import remove, new_session
jobs = json.load(open(sys.argv[1])); ses = new_session("u2net")
pipe = TripoSGPipeline.from_pretrained(os.path.join(ROOT, "TripoSG", "pretrained_weights", "TripoSG")).to("cuda", torch.float16)
for j in jobs:
    todo = [s for s in j.get("seeds", [1]) if not os.path.exists(f"{j['out']}_{s}.npz")]
    if not todo: continue
    img = Image.open(j["image"])
    if j.get("flip"): img = ImageOps.mirror(img)
    if j.get("crop"): f = j["crop"]; W, H = img.size; img = img.crop((int(f[0] * W), int(f[1] * H), int(f[2] * W), int(f[3] * H)))
    cut = img if (img.mode == "RGBA" and np.array(img)[..., 3].min() < 10) else remove(img.convert("RGB"), session=ses)
    a = np.array(cut)[..., 3] > 128; ys, xs = np.where(a); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); side = int(max(x1 - x0, y1 - y0) * j.get("pad", 1.12))
    cv = Image.new("RGB", (side, side), (255, 255, 255)); c = cut.crop((x0, y0, x1 + 1, y1 + 1)); cv.paste(c, ((side - c.width) // 2, (side - c.height) // 2), c); cv = cv.resize((1024, 1024), Image.LANCZOS); cv.save(j["out"] + "_input.png")
    for s in todo:
        t = time.time(); o = pipe(image=cv, generator=torch.Generator(device="cuda").manual_seed(int(s)), num_inference_steps=j.get("steps", 50), num_tokens=j.get("tokens", 2048), guidance_scale=j.get("cfg", 7.0), use_flash_decoder=False, dense_octree_depth=8, hierarchical_octree_depth=j.get("depth", 9)).samples[0]
        if o[0] is None: print("empty result", j["out"], s, flush=True); continue
        m = trimesh.Trimesh(o[0].astype(np.float32), np.ascontiguousarray(o[1]), process=True); parts = m.split(only_watertight=False)
        if len(parts) > 1: big = max(len(p.faces) for p in parts); m = trimesh.util.concatenate([p for p in parts if len(p.faces) > big * .004])
        np.savez(f"{j['out']}_{s}.npz", v=m.vertices.astype(np.float32), t=m.faces.astype(np.int32)); print("saved", j["out"], s, len(m.faces), "faces", round(time.time() - t, 1), "s", "vram", round(torch.cuda.max_memory_allocated() / 1e9, 1), flush=True)
