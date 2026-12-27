"""Batch text -> image (SDXL) for the creature artist: loads the model once, renders a whole job list.
Usage (GPU alone): tools/gpu.sh heavy ~/gen3d/.venv/bin/python art/creatures/gen_batch.py jobs.json outdir
jobs.json: [{"name": "dog_a", "prompt": "...", "neg": "...", "w": 1024, "h": 1024, "seeds": [1,2], "steps": 34, "cfg": 6.5,
             "init": "optional image for image-to-image", "strength": 0.6}]"""
import json, os, sys, time
os.environ.setdefault("HF_HUB_OFFLINE", "1"); os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
sys.dont_write_bytecode = True
import torch
from PIL import Image
from diffusers import StableDiffusionXLPipeline, StableDiffusionXLImg2ImgPipeline

NEG = ("cropped, cut off, text, watermark, logo, multiple animals, people, scenery, grass, blurry, cartoon, drawing, painting, toy, plush, "
       "extra legs, missing legs, deformed, collar, leash")
jobs = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
base = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, variant="fp16", use_safetensors=True)
base.enable_model_cpu_offload(); base.set_progress_bar_config(disable=True)
i2i = None
for j in jobs:
    for s in j.get("seeds", [1]):
        p = os.path.join(out, f"{j['name']}_{s}.png")
        if os.path.exists(p): continue
        t = time.time(); g = torch.Generator("cpu").manual_seed(int(s))
        kw = dict(prompt=j["prompt"], negative_prompt=j.get("neg", NEG), num_inference_steps=j.get("steps", 34), guidance_scale=j.get("cfg", 6.5), generator=g)
        if j.get("init"):
            if i2i is None: i2i = StableDiffusionXLImg2ImgPipeline(**base.components); i2i.enable_model_cpu_offload(); i2i.set_progress_bar_config(disable=True)
            im = Image.open(j["init"]).convert("RGB").resize((j.get("w", 1024), j.get("h", 1024)), Image.LANCZOS)
            r = i2i(image=im, strength=j.get("strength", 0.6), **kw).images[0]
        else:
            r = base(width=j.get("w", 1024), height=j.get("h", 1024), **kw).images[0]
        r.save(p); print("saved", p, round(time.time() - t, 1), "s", flush=True)
