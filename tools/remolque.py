"""Las ruedas del remolque: recorta de la foto de la plataforma el aro de cada llanta, para que gire cuando el remolque arranca.

Uso: python3 tools/remolque.py <repo>

De cada llanta sale un disco (img/intro/plataforma-w1.webp, -w2.webp) que solo lleva la corona donde están las ventanas de
la llanta: el buje y el neumático se quedan quietos en la foto, que es lisa en esas zonas, y así el giro no cabecea aunque
la llanta sea honda. La página lo coloca inclinado y aplastado como en la foto (data/intro.json, plataforma.wheels).
Hay que pasarlo después de tools/rodar.py si se rehace la plataforma.
"""
import json, math, os, sys
import numpy as np
from PIL import Image

REPO = sys.argv[1]
D = os.path.join(REPO, 'img/intro')
# centro, semieje corto (a lo ancho), semieje largo y giro del óvalo de cada llanta en la foto de 2200 px; rt: radio del neumático
LLANTAS = [dict(c=(371.5, 281.5), a=38.5, b=64, giro=-4, rt=93), dict(c=(543.5, 313.5), a=45, b=70.5, giro=-6.5, rt=102)]
DENTRO, FUERA = 0.5, 0.95        # la corona que gira, en partes del radio de la llanta

meta = json.load(open(os.path.join(REPO, 'data/intro.json')))
im = Image.open(os.path.join(D, 'plataforma.webp')).convert('RGBA')
W, H = im.size
f = W / 2200
out = []
for i, L in enumerate(LLANTAS, 1):
    cx, cy, a, b = L['c'][0] * f, L['c'][1] * f, L['a'] * f, L['b'] * f
    t = math.radians(L['giro'])
    S = 160; k = 2 * b / S
    # cada píxel (x, y) del disco sale del punto de la foto: centro + R(giro) · ((x - S/2) * k * a/b, (y - S/2) * k)
    m = [math.cos(t) * k * a / b, -math.sin(t) * k, 0, math.sin(t) * k * a / b, math.cos(t) * k, 0]
    m[2] = cx - (m[0] + m[1]) * S / 2; m[5] = cy - (m[3] + m[4]) * S / 2
    d = np.array(im.transform((S, S), Image.AFFINE, m, Image.BICUBIC)).astype(np.float32)
    yy, xx = np.mgrid[0:S, 0:S]; r = np.hypot(xx - S / 2 + 0.5, yy - S / 2 + 0.5) / (S / 2)
    d[..., 3] *= np.clip((r - DENTRO) / 0.06, 0, 1) * np.clip((FUERA - r) / 0.05, 0, 1)
    Image.fromarray(d.clip(0, 255).astype(np.uint8)).save(os.path.join(D, f'plataforma-w{i}.webp'), quality=84, method=6)
    out.append({'l': round((cx - b) / W * 100, 2), 't': round((cy - b) / H * 100, 2), 'w': round(2 * b / W * 100, 2),
                'sx': round(a / b, 3), 'giro': L['giro'], 'r': round(L['rt'] * f / W, 4)})
meta['plataforma']['wheels'] = out
json.dump(meta, open(os.path.join(REPO, 'data/intro.json'), 'w'), ensure_ascii=False, indent=1)
print('ok', out)
