"""Reference image generator (SDXL). Usage: gen_ref.py <outdir> <name> <w> <h> <seeds,comma> <prompt> [negative]"""
import sys, os, torch
from diffusers import StableDiffusionXLPipeline
out, name, w, h, seeds, prompt = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
neg = sys.argv[7] if len(sys.argv) > 7 else "cropped, cut off, text, watermark, logo, multiple people, scenery, weapon, gun, blurry, cartoon, drawing"
os.makedirs(out, exist_ok=True)
pipe = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, variant="fp16", use_safetensors=True)
pipe.enable_model_cpu_offload(); pipe.set_progress_bar_config(disable=True)
for s in seeds.split(","):
    im = pipe(prompt, negative_prompt=neg, num_inference_steps=36, guidance_scale=6.5, width=w, height=h, generator=torch.Generator("cpu").manual_seed(int(s))).images[0]
    p = f"{out}/{name}_{s}.png"; im.save(p); print("saved", p, flush=True)
