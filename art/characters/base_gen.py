"""Black Friday - batch front end for the picture and sculpt generators, so that one `heavy` turn on the graphics card does many jobs.
tools/gpu.sh heavy ~/gen3d/.venv/bin/python -B art/characters/base_gen.py jobs.json
jobs.json = {"images": [{"name", "prompt", "neg", "w", "h", "seeds": [..], "steps", "cfg", "init": path or null, "strength": [..]}], "sculpts": [{"image", "out", "seeds": [..], "steps", "tokens", "crop"}], "out": dir}
Images: SDXL (text to image, or image to image from a pose guide). Sculpts: TripoSG. Everything is loaded from this machine; nothing is downloaded."""
import json, os, sys, time, gc
sys.dont_write_bytecode = True
os.environ.setdefault("HF_HUB_OFFLINE", "1"); os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
import numpy as np, torch
from PIL import Image
J = json.load(open(sys.argv[1])); OUT = J["out"]; os.makedirs(OUT, exist_ok=True)
NEG = "text, letters, watermark, logo, brand, emblem, skull, armband, weapon, gun, knife, multiple people, cropped, cut off, blurry, cartoon, drawing, painting, 3d render, cgi, plastic, deformed, extra limbs"


def images(jobs):
    from diffusers import StableDiffusionXLPipeline, StableDiffusionXLImg2ImgPipeline
    pipe = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, variant="fp16", use_safetensors=True).to("cuda")
    pipe.enable_vae_tiling(); pipe.set_progress_bar_config(disable=True)
    i2i = StableDiffusionXLImg2ImgPipeline(**pipe.components); i2i.set_progress_bar_config(disable=True)
    for j in jobs:
        for seed in j["seeds"]:
            for st in (j.get("strength") or [None]):
                p = f"{OUT}/{j['name']}_{seed}" + (f"_s{int(st * 100)}" if st else "") + ".png"
                if os.path.exists(p): continue
                t = time.time(); a = dict(prompt=j["prompt"], negative_prompt=j.get("neg", NEG), num_inference_steps=j.get("steps", 36), guidance_scale=j.get("cfg", 6.5), generator=torch.Generator("cpu").manual_seed(seed))
                if j.get("init"): im = i2i(image=Image.open(j["init"]).convert("RGB").resize((j["w"], j["h"]), Image.LANCZOS), strength=st, **a).images[0]
                else: im = pipe(width=j["w"], height=j["h"], **a).images[0]
                im.save(p); print(f"image {p} {time.time() - t:.1f}s", flush=True)
    del pipe, i2i; gc.collect(); torch.cuda.empty_cache()


def cutout(path, crop):
    """Subject on white, square, 1024: what TripoSG was trained on."""
    from rembg import remove, new_session
    global _ses
    if "_ses" not in globals(): _ses = new_session("u2net", providers=["CPUExecutionProvider"])
    img = Image.open(path)
    if img.mode == "RGBA" and np.array(img)[..., 3].min() < 10: cut = img
    else:
        img = img.convert("RGB")
        if crop: W, H = img.size; img = img.crop((int(crop[0] * W), int(crop[1] * H), int(crop[2] * W), int(crop[3] * H)))
        cut = remove(img, session=_ses)
    a = np.array(cut)[..., 3] > 128; ys, xs = np.where(a); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); side = int(max(x1 - x0, y1 - y0) * 1.15)
    c = Image.new("RGB", (side, side), (255, 255, 255)); k = cut.crop((x0, y0, x1 + 1, y1 + 1)); c.paste(k, ((side - k.width) // 2, (side - k.height) // 2), k); return c.resize((1024, 1024), Image.LANCZOS)


def sculpts(jobs):
    ROOT = os.path.expanduser("~/gen3d"); sys.path.insert(0, os.path.join(ROOT, "TripoSG"))
    import trimesh
    from triposg.pipelines.pipeline_triposg import TripoSGPipeline
    pipe = TripoSGPipeline.from_pretrained(os.path.join(ROOT, "TripoSG", "pretrained_weights", "TripoSG")).to("cuda", torch.float16)
    for j in jobs:
        try: im = cutout(j["image"], j.get("crop"))
        except Exception as e: print("skip", j["image"], e, flush=True); continue
        im.save(f"{OUT}/{j['out']}_input.jpg", quality=90)
        for seed in j["seeds"]:
            p = f"{OUT}/{j['out']}_{seed}.glb"
            if os.path.exists(p): continue
            t = time.time()
            try:
                o = pipe(image=im, generator=torch.Generator(device="cuda").manual_seed(seed), num_inference_steps=j.get("steps", 50), guidance_scale=j.get("cfg", 7.0), num_tokens=j.get("tokens", 2048),
                         use_flash_decoder=False, dense_octree_depth=8, hierarchical_octree_depth=9).samples[0]
                m = trimesh.Trimesh(o[0].astype(np.float32), np.ascontiguousarray(o[1]), process=False); m.export(p)
                print(f"sculpt {p} {time.time() - t:.0f}s verts {len(m.vertices)} vram {torch.cuda.max_memory_allocated() / 1e9:.1f} GB", flush=True)
            except Exception as e: print("failed", p, repr(e)[:200], flush=True)
            torch.cuda.empty_cache()
    del pipe; gc.collect(); torch.cuda.empty_cache()


if J.get("images"): images(J["images"])
if J.get("sculpts"): sculpts(J["sculpts"])
print("done", flush=True)
