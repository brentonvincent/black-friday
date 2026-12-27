"""Image -> high-poly 3D sculpt with TripoSG (MIT licensed weights, read from the user's existing install; nothing is written there).
Usage: img2mesh.py <image> <out.glb> [seed] [x0,y0,x1,y1 crop fractions] [steps]"""
import sys, os, time
import numpy as np, torch, trimesh
from PIL import Image
ROOT = os.path.expanduser("~/gen3d")
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "TripoSG"))
from triposg.pipelines.pipeline_triposg import TripoSGPipeline
from rembg import remove, new_session
src, dst = sys.argv[1], sys.argv[2]
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 42
img = Image.open(src).convert("RGB")
if len(sys.argv) > 4 and sys.argv[4] != "-":
    f = [float(x) for x in sys.argv[4].split(",")]; W, H = img.size
    img = img.crop((int(f[0]*W), int(f[1]*H), int(f[2]*W), int(f[3]*H)))
steps = int(sys.argv[5]) if len(sys.argv) > 5 else 50
cut = remove(img, session=new_session("u2net"))
a = np.array(cut)[..., 3] > 128
ys, xs = np.where(a); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
side = int(max(x1-x0, y1-y0) * 1.15)
canvas = Image.new("RGB", (side, side), (255, 255, 255))
crop = cut.crop((x0, y0, x1+1, y1+1)); canvas.paste(crop, ((side-crop.width)//2, (side-crop.height)//2), crop)
canvas = canvas.resize((1024, 1024), Image.LANCZOS); canvas.save(os.path.splitext(dst)[0] + "_input.png")
pipe = TripoSGPipeline.from_pretrained(os.path.join(ROOT, "TripoSG", "pretrained_weights", "TripoSG")).to("cuda", torch.float16)
t = time.time()
out = pipe(image=canvas, generator=torch.Generator(device="cuda").manual_seed(seed), num_inference_steps=steps, guidance_scale=7.0,
           use_flash_decoder=False, dense_octree_depth=8, hierarchical_octree_depth=9).samples[0]
mesh = trimesh.Trimesh(out[0].astype(np.float32), np.ascontiguousarray(out[1]))
print("seconds", round(time.time()-t, 1), "verts", len(mesh.vertices), "faces", len(mesh.faces), "watertight", mesh.is_watertight, "peak vram GB", round(torch.cuda.max_memory_allocated()/1e9, 2), flush=True)
mesh.export(dst)
