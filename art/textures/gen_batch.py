"""Batch photo generator (SDXL base, offline) used for every picture in the shared textures.
  tools/gpu.sh heavy env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 ~/gen3d/.venv/bin/python art/textures/gen_batch.py jobs.json outdir [max_minutes]
jobs.json: list of {"name", "prompt", "neg", "w", "h", "seeds": [..], "tile": bool, "steps", "cfg", "init": png, "strength": 0..1}
  tile = true   every convolution wraps around, so the picture repeats without a seam
  init          image to image; pictures larger than 1024 are refined in 1024 windows whose position changes every step, so no window edge shows
Finished pictures are skipped, so an interrupted run can simply be repeated. Order of work: all prompts, then all denoising, then all decoding (keeps memory low)."""
import sys, os, json, time, math, gc, zlib
import numpy as np, torch, torch.nn.functional as F
from PIL import Image
os.environ.setdefault("HF_HUB_OFFLINE", "1"); os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
from diffusers import UNet2DConditionModel, AutoencoderKL
from transformers import CLIPTextModel, CLIPTextModelWithProjection, CLIPTokenizer
R = "stabilityai/stable-diffusion-xl-base-1.0"; DEV = "cuda"; HALF = torch.float16
NEG = "text, letters, watermark, logo, signature, frame, border, blurry, low quality, jpeg artifacts, cartoon, drawing, illustration"

def encode(prompts):
    tk = [CLIPTokenizer.from_pretrained(R, subfolder=s) for s in ("tokenizer", "tokenizer_2")]
    te = [CLIPTextModel.from_pretrained(R, subfolder="text_encoder", variant="fp16", torch_dtype=HALF).to(DEV), CLIPTextModelWithProjection.from_pretrained(R, subfolder="text_encoder_2", variant="fp16", torch_dtype=HALF).to(DEV)]
    out = {}
    with torch.inference_mode():
        for p in prompts:
            hs = []
            for t, m in zip(tk, te):
                ids = t(p, padding="max_length", max_length=77, truncation=True, return_tensors="pt").input_ids.to(DEV); r = m(ids, output_hidden_states=True); hs.append(r.hidden_states[-2]); pooled = r[0]
            out[p] = (torch.cat(hs, -1).cpu(), pooled.cpu())
    del te; gc.collect(); torch.cuda.empty_cache(); return out

def set_wrap(m, on):
    for c in m.modules():
        if isinstance(c, torch.nn.Conv2d): c.padding_mode = "circular" if on else "zeros"

class Sampler:
    def __init__(s, unet):
        s.u = unet; b = torch.linspace(.00085 ** .5, .012 ** .5, 1000, dtype=torch.float64) ** 2; ac = torch.cumprod(1 - b, 0); s.tab = ((1 - ac) / ac).sqrt()
    def sigmas(s, n, strength=1.0):
        lo, hi = float(s.tab[0]), float(s.tab[-1]); r = torch.linspace(0, 1, n, dtype=torch.float64); k = (hi ** (1 / 7) + r * (lo ** (1 / 7) - hi ** (1 / 7))) ** 7
        k = torch.cat([k, k.new_zeros(1)]); return k[int(round(n * (1 - strength))):]
    def eps(s, x, sig, cond, cfg, size):
        ls = math.log(sig); t = float(np.interp(ls, np.log(s.tab.numpy()), np.arange(1000))); inp = torch.cat([x, x]) / math.sqrt(sig * sig + 1)
        (pe, pp), (ne, np_) = cond; h, w = size; ids = torch.tensor([[h, w, 0, 0, h, w]] * 2, device=DEV, dtype=HALF)
        o = s.u(inp.to(HALF), t, encoder_hidden_states=torch.cat([ne, pe]).to(DEV), added_cond_kwargs=dict(text_embeds=torch.cat([np_, pp]).to(DEV), time_ids=ids)).sample.float(); un, co = o.chunk(2); return un + cfg * (co - un)
    def run(s, x, sg, cond, cfg, windows, rng):
        """DPM++ 2M. x is in noise-scaled space."""
        old = None; H, W = x.shape[2:]
        for i in range(len(sg) - 1):
            a, b = float(sg[i]), float(sg[i + 1])
            if windows and (H > 128 or W > 128):
                dy, dx = int(rng.integers(0, H)), int(rng.integers(0, W)); xr = torch.roll(x, (dy, dx), (2, 3)); e = torch.zeros_like(x)
                for wy in range(0, H, 128):
                    for wx in range(0, W, 128): e[:, :, wy:wy + 128, wx:wx + 128] = s.eps(xr[:, :, wy:wy + 128, wx:wx + 128], a, cond, cfg, (1024, 1024))
                e = torch.roll(e, (-dy, -dx), (2, 3))
            else: e = s.eps(x, a, cond, cfg, (H * 8, W * 8))
            den = x - a * e
            if b == 0: return den
            t, tn = -math.log(a), -math.log(b); h = tn - t
            d = den if old is None else (1 + 1 / (2 * (h_old / h))) * den - (1 / (2 * (h_old / h))) * old
            x = (b / a) * x - math.expm1(-h) * d; old, h_old = den, h
        return x

def vae_tiles(fn, x, scale_in, scale_out, win, step, ch):
    """Runs an encoder or decoder in overlapping windows on a torus with smooth weights, so big and seamless pictures stay seamless."""
    H, W = x.shape[2:]; oh, ow = int(H * scale_out / scale_in), int(W * scale_out / scale_in); acc = torch.zeros(1, ch, oh, ow); wt = torch.zeros(1, 1, oh, ow); wo = int(win * scale_out / scale_in)
    r = torch.sin((torch.arange(wo) + .5) / wo * math.pi) ** 2 + 1e-3; w2 = (r[:, None] * r[None])[None, None]
    for y in range(0, H, step):
        for xx in range(0, W, step):
            iy = (torch.arange(win) + y) % H; ix = (torch.arange(win) + xx) % W; o = fn(x[:, :, iy][:, :, :, ix].to(DEV)).float().cpu()
            oy = (torch.arange(wo) + int(y * scale_out / scale_in)) % oh; ox = (torch.arange(wo) + int(xx * scale_out / scale_in)) % ow
            acc[:, :, oy[:, None], ox[None]] += o * w2; wt[:, :, oy[:, None], ox[None]] += w2
    return acc / wt

def main():
    jobs = json.load(open(sys.argv[1])); out = sys.argv[2]; limit = float(sys.argv[3]) * 60 if len(sys.argv) > 3 else 1e9; os.makedirs(out, exist_ok=True); t0 = time.time()
    todo = [(j, sd) for j in jobs for sd in j["seeds"] if not os.path.exists(f"{out}/{j['name']}_{sd}.png")]
    if not todo: print("nothing to do"); return
    emb = encode(sorted({j["prompt"] for j, _ in todo} | {j.get("neg", NEG) for j, _ in todo})); print(f"prompts done {time.time() - t0:.0f} s", flush=True)
    vae = AutoencoderKL.from_pretrained(R, subfolder="vae", variant="fp16", torch_dtype=torch.float32); sf = vae.config.scaling_factor; inits = {}
    with torch.inference_mode():
        if any("init" in j for j, _ in todo):
            vae.to(DEV)
            for j, _ in todo:
                if "init" in j and j["name"] not in inits:
                    im = Image.open(j["init"] if os.path.exists(j["init"]) else os.path.join(os.path.dirname(os.path.abspath(__file__)), j["init"])).convert("RGB").resize((j["w"], j["h"]), Image.LANCZOS); x = torch.from_numpy(np.asarray(im).copy()).float().permute(2, 0, 1)[None] / 127.5 - 1
                    if j.get("tile"): z = vae_tiles(lambda q: vae.encode(q).latent_dist.mean, x, 8, 1, 1024 if min(j["w"], j["h"]) >= 1024 else min(j["w"], j["h"]), 512, 4)
                    else: z = vae.encode(x.to(DEV)).latent_dist.mean.float().cpu()
                    inits[j["name"]] = z * sf
            vae.to("cpu"); torch.cuda.empty_cache()
        unet = UNet2DConditionModel.from_pretrained(R, subfolder="unet", variant="fp16", torch_dtype=HALF).to(DEV); sm = Sampler(unet); lat = []
        for j, sd in todo:
            if time.time() - t0 > limit: print("time limit, the rest stays for the next run", flush=True); break
            t1 = time.time(); g = torch.Generator("cpu").manual_seed(sd); lh, lw = j["h"] // 8, j["w"] // 8; n = torch.randn(1, 4, lh, lw, generator=g); big = lh > 128 or lw > 128
            set_wrap(unet, bool(j.get("tile")) and not big); sg = sm.sigmas(j.get("steps", 26), j.get("strength", 1.0) if "init" in j else 1.0); x = n * float(sg[0]) * (1 if "init" in j else math.sqrt(1 + 1 / float(sg[0]) ** 2))
            if "init" in j: x = x + inits[j["name"]]
            cond = (emb[j["prompt"]], emb[j.get("neg", NEG)]); x = sm.run(x.to(DEV), sg, cond, j.get("cfg", 6.0), big and "init" in j, np.random.default_rng(sd)); lat.append((j, sd, x.cpu())); print(f"{j['name']}_{sd} {time.time() - t1:.1f} s", flush=True)
        del unet, sm; gc.collect(); torch.cuda.empty_cache(); vae.to(DEV)
        for j, sd, x in lat:
            x = x / sf; set_wrap(vae.decoder, False)
            if j.get("tile"): px = vae_tiles(lambda q: vae.decode(q).sample, x, 1, 8, 96, 64, 3)
            elif max(x.shape[2:]) > 168: vae.enable_tiling(); px = vae.decode(x.to(DEV)).sample.float().cpu(); vae.disable_tiling()
            else: px = vae.decode(x.to(DEV)).sample.float().cpu()
            a = ((px[0].permute(1, 2, 0).numpy() * .5 + .5).clip(0, 1) * 255 + .5).astype(np.uint8); p = f"{out}/{j['name']}_{sd}.png"; Image.fromarray(a).save(p + ".tmp.png"); os.replace(p + ".tmp.png", p)
    print(f"done, {len(lat)} pictures in {time.time() - t0:.0f} s, peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB", flush=True)
if __name__ == "__main__": main()
