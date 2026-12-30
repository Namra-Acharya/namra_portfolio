"""python render.py <scene> <out_dir> <w> <h> <spp> <t,t,..|nN> [exposure]"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import *; import models
n, out, w, h, spp, fr = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]; ex = float(sys.argv[7]) if len(sys.argv) > 7 else None
os.makedirs(out, exist_ok=True); up = getattr(models, n.split('-')[0])(**({'portrait': True} if n.endswith('-portrait') else {}))
N = int(fr[1:]) if fr[0] == 'n' else 0; loop = n in getattr(models, 'LOOPS', ())
T = [(i, i / (N if loop else N - 1)) for i in range(N)] if N else [(int(float(t) * 100), float(t)) for t in fr.split(',')]
settings(w, h, spp, ex if ex is not None else getattr(models, 'EXPOSURE', {}).get(n.split('-')[0], 0))
for i, t in T:
    p = os.path.join(out, f'{i:03d}.png')
    if N and os.path.exists(p): continue
    t0 = time.time(); up(t); bpy.context.scene.render.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', n, i, round(time.time() - t0, 1), flush=True)
