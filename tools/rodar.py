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

BLACK = lambda p: np.clip((48 - p.max(-1)) / 20, 0, 1)
RED = lambda p: np.clip((p[..., 0] - p[..., 1] - 45) / 40, 0, 1)

def flip_ink(a, quad, poly, gate, sig=2, k=4):
    """Vuelve a girar un rótulo de trazo grueso pintado sobre un panel liso: gate dice qué píxeles son tinta (BLACK, RED).
    La tinta es lo que se aparta del color del panel, que se calcula rellenando por debajo de las letras; se quita,
    se gira respecto al centro de quad (TL, TR, BR, BL) y se vuelve a sumar. Solo se toca la tinta que cae dentro de poly."""
    q = np.float32(quad); w = int(max(q[1][0] - q[0][0], q[2][0] - q[3][0]) * k); h = int(max(q[3][1] - q[0][1], q[2][1] - q[1][1]) * k)
    rect = np.float32([[0, 0], [w, 0], [w, h], [0, h]]); M = cv2.getPerspectiveTransform(q, rect)
    patch = cv2.warpPerspective(a[..., :3], M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    pm = np.zeros(a.shape[:2], np.uint8); cv2.fillPoly(pm, [np.int32(np.round(poly))], 255)
    pm = cv2.GaussianBlur(cv2.warpPerspective(pm, M, (w, h)), (0, 0), k * 0.4).astype(np.float32) / 255
    el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
    g = gate(patch).astype(np.float32) * (pm > 0.5)
    free = 1 - cv2.dilate((g > 0.05).astype(np.float32), el(k * 3 + 1))
    base = cv2.GaussianBlur(patch * free[..., None], (0, 0), k * sig) / np.maximum(cv2.GaussianBlur(free, (0, 0), k * sig), 1e-3)[..., None]      # sig: más grande cuanto más grueso el trazo
    g = cv2.GaussianBlur(cv2.dilate(g, el(k * 2 + 1)), (0, 0), k * 0.4) * pm
    ink = (patch - base) * g[..., None]
    new = np.clip(patch - ink + ink[:, ::-1], 0, 255).astype(np.uint8)
    back = cv2.warpPerspective(new, cv2.getPerspectiveTransform(rect, q), (a.shape[1], a.shape[0]), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    # solo se repinta donde ha cambiado algo: el resto del cuadrilátero se queda con los píxeles de la foto
    ch = cv2.dilate((np.abs(new.astype(np.float32) - patch).max(-1) > 3).astype(np.uint8) * 255, el(k * 2 + 1))
    m = cv2.GaussianBlur(cv2.warpPerspective(ch, cv2.getPerspectiveTransform(rect, q), (a.shape[1], a.shape[0]), flags=cv2.INTER_AREA), (3, 3), 0)[..., None] / 255.0
    out = a.copy(); out[..., :3] = (a[..., :3] * (1 - m) + back * m).astype(np.uint8)
    return out

def ground(a, floor, pad, spots):
    """La foto de perfil trae por sombra una raya fina bajo cada rueda: se quita y se pinta una sombra blanda en el suelo.
    floor es la fila donde pisan las ruedas, pad lo que se alarga la foto por abajo y spots las manchas (cx, rx, ry, fuerza)."""
    H, W = a.shape[:2]
    a = a.copy(); a[int(floor) + 1:, :, 3] = 0
    out = np.zeros((H + pad, W, 4), np.float32); out[:H] = a
    sh = np.zeros((H + pad, W), np.float32)
    for cx, rx, ry, f in spots:
        m = np.zeros_like(sh); cv2.ellipse(m, (int(cx), int(floor + 1)), (int(rx), int(ry)), 0, 0, 360, float(f), -1)
        sh = np.maximum(sh, cv2.GaussianBlur(m, (0, 0), ry * 0.9))
    al = out[..., 3] / 255
    out[..., :3] *= al[..., None]                                # la sombra va por debajo del vehículo
    out[..., 3] = (al + sh * (1 - al)) * 255
    out[..., :3] /= np.maximum(out[..., 3:] / 255, 1e-3)
    return out.clip(0, 255).astype(np.uint8)

def chain(*steps):
    def run(a):
        for f, args in steps: a = f(a, *args)
        return a
    return run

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
    'sportsman': chain(                                                                                           # Sportsman XP 1000 S, de perfil
                  (ground, (545, 30, [(781.9, 122, 11, 0.85), (226.9, 122, 11, 0.85), (505, 410, 12, 0.55)])),
                  (flip_ink, ([(551.1, 145.8), (643.3, 154.7), (643.3, 164.1), (551.1, 154.7)],) * 2 + (RED,)),               # SPORTSMAN, en rojo
                  (flip_ink, ([(550.6, 154.7), (638.9, 163.1), (638.9, 172), (550.6, 163.6)],                                   # XP: la X y la P cambian de sitio
                              [(550.6, 154.1), (637.3, 162.9), (637.3, 170.6), (597.8, 168.2), (582.2, 167.1), (550.6, 163)], BLACK, 5)),
                  (flip_ink, ([(469.4, 275.3), (547.2, 277), (547.2, 289.2), (469.4, 287)],) * 2 + (BLACK,)),                  # POLARIS del lateral
                  (flip_ink, ([(363.7, 234.8), (398.6, 234.8), (410.8, 268.6), (373.3, 268.6)], [(365.8, 234.8), (398.6, 234.8), (410.8, 268.6), (375.4, 268.6)], lambda p: np.maximum(BLACK(p), RED(p))))),   # AWD y la S

    'z10':    lambda a: flip_quad(flip_quad(a, [(259.8, 228.9), (339.4, 294.7), (329.2, 307.1), (249.6, 241.3)]),        # ZFORCE de la puerta
                  [(158.5, 274.8), (206, 291.3), (206, 300.3), (158.5, 286.2)]),                                    # CFMOTO del estribo
    'c5':     lambda a: flip_quad(flip_quad(flip_quad(flip_quad(a,
                  [(637.5, 254), (702.5, 250), (702.5, 264.5), (637.5, 269.5)]),        # CFMOTO del frontal
                  [(329.5, 153.7), (363.5, 157.2), (363.5, 173), (329.5, 169.5)]),      # C5 del guardabarros
                  [(325, 181.5), (371, 185.6), (371, 193.5), (325, 189.6)]),            # CFORCE del lateral
                  [(514.5, 101), (561.5, 101), (561.5, 109), (514.5, 109)]),            # CFORCE del manillar
}
# ruedas visibles en la foto ya volteada: centro, semieje vertical, semieje horizontal del disco que gira
# (la llanta sola, o la cara entera de la rueda cuando el vehículo tiene además NEUMATICOS)
WHEELS = {
    'rzr':       [(393, 439, 135, 64.3), (101.5, 383.5, 84, 25.2)],        # sobre 1028 px de ancho
    'sportsman': [(781.9, 415.6, 129.8, 129.8), (226.9, 415.2, 129.8, 129.8)],      # de perfil: gira la rueda entera
    'z10':       [(437, 428, 66, 42), (42, 356, 46, 21)],
    'c5':        [(358, 467, 82, 49), (52, 393, 68, 32)],
    'mt1000':    [],
}
# La banda de rodadura de una rueda vista en tres cuartos no se puede girar como un disco: es un cilindro. Se
# describe con el radio R de la huella, lo que se aplasta el círculo en la foto (q), el radio r0 del flanco (donde
# acaba el disco), el fondo ds del hombro y el ancho D que se ve, todo en píxeles de la foto; tau es el ángulo
# cada el que se repite el dibujo de los tacos. Con eso se saca una tira de K fotogramas de un paso de taco.
NEUMATICOS = {
    'rzr': [dict(R=144, q=0.476, ds=16, D=70, tau=17.5), dict(R=89.5, q=0.30, ds=8, D=52, tau=17.5)],
}
K = 12
ENTERAS = {'sportsman'}       # fotos de perfil: el disco es la rueda completa, con su neumático, y se recorta en seco

def tread(a, cx, cy, r0, T):
    """Devuelve (caja, fotogramas, borroso) de la banda de rodadura. Cada punto de la goma es (ángulo, fondo): está en
    la elipse de centro (cx + fondo, cy). Girar la rueda es mover el ángulo; como el dibujo se repite cada tau, basta
    con K pasos de 0 a tau, y cada paso funde dos copias (una adelantada y otra atrasada un taco) para que el bucle cierre."""
    R, q, ds, D, tau = T['R'], T['q'], T['ds'], T['D'], np.radians(T['tau'])
    de = 0.14 * D
    def prof(d):
        t = np.clip(d / ds, 0, 1); u = np.clip((d - (D - de)) / de, 0, 1)
        return r0 + (R - r0) * np.sqrt(1 - (1 - t) ** 2) - 0.045 * R * (1 - np.sqrt(1 - u ** 2))
    slope = lambda d: (prof(d + 0.05) - prof(d - 0.05)) / 0.1
    H, W = a.shape[:2]
    mth = np.full((H, W), np.nan, np.float32); md = np.zeros((H, W), np.float32)
    for d in np.arange(D, -0.01, -0.12):                       # de lo más lejano a lo más cercano: lo de delante tapa
        r, rp = float(prof(d)), float(slope(d))
        th = np.linspace(-np.pi, np.pi, int(2 * np.pi * r * 4), endpoint=False)
        th = th[np.cos(th) > -q * rp + 0.02]
        x = np.rint(cx + d + q * r * np.cos(th)).astype(int); y = np.rint(cy + r * np.sin(th)).astype(int)
        ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
        mth[y[ok], x[ok]] = th[ok]; md[y[ok], x[ok]] = d
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    mask = ~np.isnan(mth) & (((xx - cx) / (q * r0)) ** 2 + ((yy - cy) / r0) ** 2 >= 0.985)
    ys, xs = np.nonzero(mask); x0, x1, y0, y1 = xs.min() - 1, xs.max() + 2, ys.min() - 1, ys.max() + 2
    box = (int(x0), int(y0), int(x1), int(y1))
    sl = (slice(y0, y1), slice(x0, x1))
    th, d, m, X, Y = mth[sl], md[sl], mask[sl], xx[sl], yy[sl]
    th = np.where(m, th, 0); r = prof(d); rp = slope(d)
    ex, ey = X - (cx + d + q * r * np.cos(th)), Y - (cy + r * np.sin(th))      # lo que el píxel se aparta de su punto
    src = a.astype(np.float32)
    def look(t):
        sx = (cx + d + q * r * np.cos(t) + ex).astype(np.float32); sy = (cy + r * np.sin(t) + ey).astype(np.float32)
        px = cv2.remap(src, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        seen = np.clip((np.cos(t) + q * rp - 0.03) / 0.14, 0, 1) * np.clip((px[..., 3] - 200) / 50, 0, 1)
        return px[..., :3], seen
    here = src[sl]
    edge = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    alpha = cv2.GaussianBlur(edge, (0, 0), 0.7) * m * np.clip(here[..., 3] / 255, 0, 1)
    def paint(shifts, weights):
        acc = np.zeros(here.shape[:2] + (3,), np.float32); tot = np.zeros(here.shape[:2], np.float32)
        for sft, w in zip(shifts, weights):
            c, v = look(th - sft); acc += c * (v * w)[..., None]; tot += v * w
        keep = np.clip(tot / 0.25, 0, 1)[..., None]                       # donde no hay de dónde copiar, se queda la foto
        return np.dstack([acc / np.maximum(tot, 1e-4)[..., None] * keep + here[..., :3] * (1 - keep), alpha * 255]).clip(0, 255).astype(np.uint8)
    frames = [paint([k / K * tau, k / K * tau - tau], [1 - k / K, k / K]) if k else paint([0.0], [1.0]) for k in range(K)]
    n = 30; sh = np.linspace(-tau, tau, n)
    return box, frames, paint(sh, 1 - np.abs(sh) / tau * 0.7)

meta = json.load(open(os.path.join(REPO, 'data/intro.json')))
for name, wheels in WHEELS.items():
    if SOLO and name not in SOLO: continue
    im = ImageOps.mirror(Image.open(os.path.join(D, name + '.webp')).convert('RGBA'))
    f = im.width / 1028 if name == 'rzr' else 1
    wheels = [tuple(v * f for v in k) for k in wheels]
    tyres = NEUMATICOS.get(name)
    a = np.array(im)
    if name in FIX: a = FIX[name](a)
    a = soften(a)
    im = Image.fromarray(a); W, H = im.size
    save(im, name + '-r.webp')
    g = im.resize((320, round(H * 320 / W)), Image.LANCZOS); w, h = g.size
    save(g.resize((max(8, w // 14), h), Image.BILINEAR).resize((round(w * 1.25), h), Image.BILINEAR), name + '-r-b.webp', 40)
    out = []
    for i, (cx, cy, ra, rb) in enumerate(wheels, 1):
        whole = name in ENTERAS
        S = int(ra * 2) if whole else max(96, min(300 if tyres else 176, int(ra * (2.1 if tyres else 2.4))))                      # lado del disco, en píxeles
        k = 2 * ra / S
        # cada píxel (x, y) del disco sale del punto de la foto: centro + ((x - S/2) * k * rb/ra, (y - S/2) * k)
        disc = im.transform((S, S), Image.AFFINE, (k * rb / ra, 0, cx - S / 2 * k * rb / ra, 0, k, cy - S / 2 * k), Image.BICUBIC)
        yy, xx = np.mgrid[0:S, 0:S]; r = np.hypot(xx - S / 2 + 0.5, yy - S / 2 + 0.5) / (S / 2)
        d = np.array(disc).astype(np.float32)
        if whole:                                                # por los huecos de la llanta se vería la foto quieta de debajo: se tapan en oscuro
            al = d[..., 3:] / 255 * (r < 0.62)[..., None]; fill = (r < 0.62)[..., None]
            d[..., :3] = np.where(fill, d[..., :3] * al + np.float32([14, 15, 17]) * (1 - al), d[..., :3]); d[..., 3] = np.where(r < 0.62, 255, d[..., 3])
        d[..., 3] *= np.clip((1 - r) * S / 2 / 1.2, 0, 1) if whole else np.clip((1 - r) / (0.05 if tyres else 0.1), 0, 1)
        disc = Image.fromarray(d.astype(np.uint8))
        acc = np.zeros((S, S, 4), np.float32)
        for t in range(0, 360, 6): acc += np.array(disc.rotate(t, Image.BICUBIC)).astype(np.float32)
        save(disc, f'{name}-w{i}.webp', 82); save(Image.fromarray((acc / 60).astype(np.uint8)), f'{name}-w{i}s.webp', 70)
        out.append({'l': round((cx - ra) / W * 100, 2), 't': round((cy - ra) / H * 100, 2), 'w': round(2 * ra / W * 100, 2), 'sx': round(rb / ra, 3), 'r': round(ra / W, 4)})
        if tyres:
            T = {k_: (v * f if k_ in ('R', 'ds', 'D') else v) for k_, v in tyres[i - 1].items()}
            (x0, y0, x1, y1), frames, fast = tread(a, cx, cy, ra, T)
            strip = Image.new('RGBA', ((x1 - x0) * K, y1 - y0))
            for n, fr in enumerate(frames): strip.paste(Image.fromarray(fr), (n * (x1 - x0), 0))
            save(strip, f'{name}-t{i}.webp', 80); save(Image.fromarray(fast), f'{name}-t{i}s.webp', 70)
            out[-1]['r'] = round(T['R'] / W, 4)
            out[-1]['tread'] = {'l': round(x0 / W * 100, 2), 't': round(y0 / H * 100, 2), 'w': round((x1 - x0) / W * 100, 2), 'h': round((y1 - y0) / H * 100, 2), 'k': K, 'tau': T['tau']}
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
