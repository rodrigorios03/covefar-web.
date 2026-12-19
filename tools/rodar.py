"""Prepara las fotos de la animación para que los vehículos rueden hacia la derecha.

Uso: python3 tools/rodar.py <carpeta de descargas> <carpeta del repo> [vehículo ...]   (después de tools/fotos.py)
Con nombres de vehículo (rzr, z10...) solo rehace esos y no toca la plataforma.

Las fotos oficiales miran a la izquierda, así que se voltean. Al voltearlas los rótulos
quedan al revés: los que están sobre un fondo liso se vuelven a girar en su sitio. De cada rueda visible se saca
la llanta "de frente" (un disco) para poder girarla en la página con una transformación.
"""
import json, os, sys
import cv2, numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFilter

SRC, REPO = sys.argv[1], sys.argv[2]
SOLO = sys.argv[3:]
D = os.path.join(REPO, 'img/intro')

def save(im, name, q=84):
    im.save(os.path.join(D, name), 'WEBP', quality=q, method=6)

def flip_quad(a, quad):
    """Gira un rótulo dentro de su cuadrilátero (TL, TR, BR, BL) para que vuelva a leerse."""
    q = np.float32(quad); w = int(max(q[1][0] - q[0][0], q[2][0] - q[3][0]) * 4); h = int(max(q[3][1] - q[0][1], q[2][1] - q[1][1]) * 4)
    rect = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    patch = cv2.warpPerspective(a, cv2.getPerspectiveTransform(q, rect), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)[:, ::-1]
    back = cv2.warpPerspective(np.ascontiguousarray(patch), cv2.getPerspectiveTransform(rect, q), (a.shape[1], a.shape[0]), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    m = np.zeros(a.shape[:2], np.uint8); cv2.fillConvexPoly(m, np.int32(np.round(q)), 255)
    m = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8)), (3, 3), 0)[..., None] / 255.0
    out = (a * (1 - m) + back * m).astype(np.uint8)
    out[..., 3] = a[..., 3]                     # el rótulo cambia; el recorte de la foto no
    return out

def flip_text(a, quad, poly, k=4, grow=0.92, keep=True):
    """Vuelve a girar un rótulo fino pintado entre franjas: mueve solo las letras, no el panel.
    quad es el rectángulo del rótulo sobre la chapa (TL, TR, BR, BL) y poly la zona que ocupan las letras.
    Las letras son lo que sobresale del fondo dentro de poly; se quitan, se giran respecto al centro del
    rectángulo (un poco más pequeñas, para que no pisen las franjas) y se vuelven a sumar."""
    q = np.float32(quad); w = int(max(q[1][0] - q[0][0], q[2][0] - q[3][0]) * k); h = int(max(q[3][1] - q[0][1], q[2][1] - q[1][1]) * k)
    rect = np.float32([[0, 0], [w, 0], [w, h], [0, h]]); M = cv2.getPerspectiveTransform(q, rect)
    patch = cv2.warpPerspective(a[..., :3], M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    pm = np.zeros(a.shape[:2], np.uint8); cv2.fillPoly(pm, [np.int32(np.round(poly))], 255)
    pm = cv2.GaussianBlur(cv2.warpPerspective(pm, M, (w, h)), (0, 0), k * 0.6).astype(np.float32)[..., None] / 255
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k * 7 + 1, k * 7 + 1))
    base = cv2.GaussianBlur(cv2.morphologyEx(patch, cv2.MORPH_OPEN, ker), (0, 0), k)
    # las franjas (amarillo vivo) no son letras: se dejan fuera, con un margen para su borde difuminado
    band = (((patch[..., 0] - patch[..., 2]) > 95) & ((patch[..., 1] - patch[..., 2]) > 55)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(band, 8)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_WIDTH] < w * 0.4: band[lab == i] = 0      # una letra amarilla no es una franja
    band = cv2.dilate(band, np.ones((k * 5, k * 5), np.uint8))
    pm = pm * (1 - cv2.GaussianBlur(band.astype(np.float32), (0, 0), k * 0.6))[..., None]
    ink = np.clip(patch - base - 6, 0, 255) * pm                   # las letras, sin el panel
    clean = patch - ink
    turned = cv2.warpAffine(ink[:, ::-1], np.float32([[grow, 0, w * (1 - grow) / 2], [0, grow, h * (1 - grow) / 2]]), (w, h), flags=cv2.INTER_AREA)
    new = np.clip(clean + turned * keep, 0, 255).astype(np.uint8)          # keep=False solo borra el rótulo
    back = cv2.warpPerspective(new, cv2.getPerspectiveTransform(rect, q), (a.shape[1], a.shape[0]), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    m = np.zeros(a.shape[:2], np.uint8); cv2.fillConvexPoly(m, np.int32(np.round(q)), 255)
    m = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8)), (3, 3), 0)[..., None] / 255.0
    out = a.copy(); out[..., :3] = (a[..., :3] * (1 - m) + back * m).astype(np.uint8)
    return out

def erase_light(a, rects, holes=()):
    """Borra un rótulo claro pintado sobre un panel de color, rellenando con el color de alrededor."""
    m = np.zeros(a.shape[:2], np.uint8)
    for x0, y0, x1, y1 in rects: m[y0:y1, x0:x1] = 255
    for x0, y0, x1, y1 in holes: m[y0:y1, x0:x1] = 0
    light = (a[..., :3].min(axis=2) > 105).astype(np.uint8) * 255
    m = cv2.dilate(cv2.bitwise_and(m, light), np.ones((5, 5), np.uint8))
    rgb = cv2.inpaint(np.ascontiguousarray(a[..., :3]), m, 5, cv2.INPAINT_TELEA)
    return np.dstack([rgb, a[..., 3]])

def soften(a):
    """La sombra del suelo viene cortada en seco por el borde de la foto: se funde hacia abajo y hacia los lados."""
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    f = np.clip((H - 1 - yy) / (H * 0.07), 0, 1) * np.clip(xx / (W * 0.06), 0, 1) * np.clip((W - 1 - xx) / (W * 0.06), 0, 1)
    al = a[..., 3].astype(np.float32)
    a[..., 3] = np.where(al < 235, al * f, al).astype(np.uint8)
    return a

FIX = {
    # RZR Pro R Boost Ultra: los rótulos dorados van entre franjas, así que se giran solo las letras.
    # Las medidas son sobre la foto de prensa recortada, de 1028 px de ancho; U() las lleva al tamaño real de la foto.
    'rzr':    lambda a: (lambda U: flip_text(flip_text(flip_text(a,
                  U([(251, 209), (366, 232), (366, 266), (251, 240)]), U([(251, 210), (346, 228), (367, 266), (256, 238)])),      # RZR de la puerta
                  U([(244, 266), (324, 288), (324, 320), (244, 298)]), U([(244, 266), (324, 288), (324, 320), (244, 298)]), grow=1),   # PRO R BOOST
                  U([(296, 350), (346, 353), (346, 368), (296, 365)]), U([(296, 350), (346, 353), (346, 368), (296, 365)]), keep=False))(   # POLARIS del estribo: la rueda tapa la P, así que se borra
                  lambda pts: [(x * a.shape[1] / 1028, y * a.shape[1] / 1028) for x, y in pts]),
    'sportsman': lambda a: flip_quad(a, [(454, 133.5), (510, 133.5), (510, 144.5), (454, 144.5)]),
    'z10':    lambda a: flip_quad(flip_quad(a, [(259.8, 228.9), (339.4, 294.7), (329.2, 307.1), (249.6, 241.3)]),        # ZFORCE de la puerta
                  [(158.5, 274.8), (206, 291.3), (206, 300.3), (158.5, 286.2)]),                                    # CFMOTO del estribo
    'c5':     lambda a: flip_quad(flip_quad(flip_quad(flip_quad(a,
                  [(637.5, 254), (702.5, 250), (702.5, 264.5), (637.5, 269.5)]),        # CFMOTO del frontal
                  [(329.5, 153.7), (363.5, 157.2), (363.5, 173), (329.5, 169.5)]),      # C5 del guardabarros
                  [(325, 181.5), (371, 185.6), (371, 193.5), (325, 189.6)]),            # CFORCE del lateral
                  [(514.5, 101), (561.5, 101), (561.5, 109), (514.5, 109)]),            # CFORCE del manillar
}
# llantas visibles en la foto ya volteada: centro, semieje vertical, semieje horizontal
WHEELS = {
    'rzr':       [(393, 438, 82, 39), (103, 385, 52, 14)],        # sobre 1028 px de ancho
    'sportsman': [(291, 320, 45, 27), (101, 302, 34, 16)],
    'z10':       [(437, 428, 66, 42), (42, 356, 46, 21)],
    'c5':        [(358, 467, 82, 49), (52, 393, 68, 32)],
    'mt1000':    [],
}
meta = json.load(open(os.path.join(REPO, 'data/intro.json')))
for name, wheels in WHEELS.items():
    if SOLO and name not in SOLO: continue
    im = ImageOps.mirror(Image.open(os.path.join(D, name + '.webp')).convert('RGBA'))
    if name == 'rzr': wheels = [tuple(v * im.width / 1028 for v in k) for k in wheels]
    a = np.array(im)
    if name in FIX: a = FIX[name](a)
    a = soften(a)
    im = Image.fromarray(a); W, H = im.size
    save(im, name + '-r.webp')
    g = im.resize((320, round(H * 320 / W)), Image.LANCZOS); w, h = g.size
    save(g.resize((max(8, w // 14), h), Image.BILINEAR).resize((round(w * 1.25), h), Image.BILINEAR), name + '-r-b.webp', 40)
    out = []
    for i, (cx, cy, ra, rb) in enumerate(wheels, 1):
        S = max(96, min(176, int(ra * 2.4)))                      # lado del disco, en píxeles
        k = 2 * ra / S
        # cada píxel (x, y) del disco sale del punto de la foto: centro + ((x - S/2) * k * rb/ra, (y - S/2) * k)
        disc = im.transform((S, S), Image.AFFINE, (k * rb / ra, 0, cx - S / 2 * k * rb / ra, 0, k, cy - S / 2 * k), Image.BICUBIC)
        yy, xx = np.mgrid[0:S, 0:S]; r = np.hypot(xx - S / 2 + 0.5, yy - S / 2 + 0.5) / (S / 2)
        d = np.array(disc).astype(np.float32); d[..., 3] *= np.clip((1 - r) / 0.1, 0, 1)
        disc = Image.fromarray(d.astype(np.uint8))
        acc = np.zeros((S, S, 4), np.float32)
        for t in range(0, 360, 6): acc += np.array(disc.rotate(t, Image.BICUBIC)).astype(np.float32)
        save(disc, f'{name}-w{i}.webp', 82); save(Image.fromarray((acc / 60).astype(np.uint8)), f'{name}-w{i}s.webp', 70)
        out.append({'l': round((cx - ra) / W * 100, 2), 't': round((cy - ra) / H * 100, 2), 'w': round(2 * ra / W * 100, 2), 'sx': round(rb / ra, 3), 'r': round(ra / W, 4)})
    meta[name + '-r'] = {'w': W, 'h': H, 'alt': meta[name]['alt'], 'wheels': out}

if SOLO:
    json.dump(meta, open(os.path.join(REPO, 'data/intro.json'), 'w'), ensure_ascii=False, indent=1)
    print('ok', SOLO); sys.exit()
# la plataforma de Covefar, volteada y sin lo que tenía detrás (un remolque de caballos y un apero)
p = ImageOps.mirror(Image.open(os.path.join(SRC, 'covefar/cut/plataformas_00.png')).convert('RGBA'))
a = np.array(p)
kill = Image.new('L', p.size, 0); dr = ImageDraw.Draw(kill)
dr.polygon([(0, 150), (243, 150), (243, 346), (205, 351), (60, 364), (47, 370), (47, 420), (0, 420)], fill=255)
dr.rectangle([778, 150, 960, 440], fill=255)
k = np.array(kill) > 0
orange = (a[..., 0] > 140) & (a[..., 1] < 120) & (a[..., 2] < 90); orange[:, :700] = False; orange[440:, :] = False
a[k | orange, 3] = 0
p = Image.fromarray(a); p.putalpha(p.getchannel('A').filter(ImageFilter.GaussianBlur(0.6)))
box = p.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox(); p = p.crop(box)
save(p, 'plataforma.webp', 82)
# el piso de la plataforma: la línea por donde se colocan los vehículos, en % de la foto recortada
meta['plataforma'] = {'w': p.width, 'h': p.height, 'alt': 'Plataforma portavehículos de Covefar',
                      'deck': [10, 16, 63, 33]}
# en la página solo hacen falta las fotos volteadas; las originales de estas tres eran un paso intermedio
for n in ['sportsman', 'c5', 'mt1000']:
    if os.path.exists(os.path.join(D, n + '.webp')): os.remove(os.path.join(D, n + '.webp'))
json.dump(meta, open(os.path.join(REPO, 'data/intro.json'), 'w'), ensure_ascii=False, indent=1)
print('ok', box)
