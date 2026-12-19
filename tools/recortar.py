"""Recorta un render oficial que viene sobre fondo blanco: deja el vehículo con transparencia y la sombra del suelo,
como las demás fotos de la portada.

Uso: python3 -I tools/recortar.py <render.jpg> <salida.png> <escala>
Necesita rembg y opencv. La escala amplía la foto antes de recortar (1.5 para los renders de 620 px de polaristeruel.es).
"""
import sys, numpy as np, cv2
from PIL import Image
from rembg import new_session, remove
src, out, scale = sys.argv[1], sys.argv[2], float(sys.argv[3])
im = Image.open(src).convert('RGB')
if scale != 1:
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
f = np.array(im); H, W = f.shape[:2]
m = np.array(remove(im, session=new_session('isnet-general-use'), only_mask=True)).astype(np.float32) / 255
mn = f.min(axis=2).astype(np.float32); lum = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY).astype(np.float32)
# huecos blancos dentro del recorte (entre las barras, bajo el chasis): solo si tocan fondo de verdad
white = (mn >= 243).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(white, 8)
bgc = lab[0, 0]
hole = np.zeros((H, W), np.float32)
for i in range(1, n):
    if i == bgc or st[i, cv2.CC_STAT_AREA] < 40 * scale * scale: continue
    comp = lab == i
    if m[comp].mean() > 0.5: hole[comp] = 1; print('hueco', st[i])
hole = cv2.GaussianBlur(cv2.dilate(hole, np.ones((3, 3), np.uint8)), (0, 0), 0.8)
a = np.clip(m * (1 - hole), 0, 1)
a3 = np.clip(a, 0.08, 1)[..., None]
col = np.clip((f.astype(np.float32) - (1 - a3) * 255) / a3, 0, 255)
col = np.where(a[..., None] > 0.08, col, 0)
# en el borde el color sale mezclado con el blanco del fondo: se toma el del interior más cercano
core = (a > 0.97).astype(np.float32)
near = cv2.GaussianBlur(col * core[..., None], (0, 0), 2 * scale) / np.clip(cv2.GaussianBlur(core, (0, 0), 2 * scale), 1e-3, 1)[..., None]
edge = ((a > 0.02) & (a <= 0.97))[..., None]
col = np.where(edge & (cv2.GaussianBlur(core, (0, 0), 2 * scale) > 0.02)[..., None], np.minimum(col, near), col)
# sombra: lo más oscuro que el blanco fuera del vehículo, solo en la mitad de abajo
sh = np.clip((250 - lum) / 250, 0, 1) * (1 - a)
ys, xs = np.where(a > 0.5)
zone = np.zeros((H, W), np.float32); zone[int(ys.min() + (ys.max() - ys.min()) * 0.5):, :] = 1
sh = sh * cv2.GaussianBlur(zone, (0, 0), 6 * scale); sh[sh < 0.02] = 0
oa = a + sh * (1 - a)
rgb = np.where(oa[..., None] > 0, col * a[..., None] / np.clip(oa, 1e-3, 1)[..., None], 0)
rgba = np.dstack([rgb, oa * 255]).clip(0, 255).astype(np.uint8)
res = Image.fromarray(rgba)
box = res.getchannel('A').point(lambda v: 255 if v > 6 else 0).getbbox()
res = res.crop(box); res.save(out); print('ok', res.size, box)
