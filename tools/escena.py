#!/usr/bin/env python3
"""Prepara las piezas de la animación en 3D de la portada (escena.js): suelos, fondos, árboles, vacas y el relieve de cada vehículo.

Uso: python3 -I tools/escena.py <raíz del repo> <carpeta con las fotos de origen> <carpeta con los modelos .onnx> [solo]

Las fotos de origen son de la colección gratuita de Adobe Stock y no se guardan en el repo: cada una se llama <número>.jpg.
Las de fondo son las que ya se eligieron para los seis sitios (fondo-<sitio>.webp, 2400 px de ancho).
Modelos: depth_anything_v2_vits.onnx (relieve) e isnet-general-use.onnx (recorte). Hace falta numpy, opencv, scipy y onnxruntime.
`solo` deja rehacer un grupo: suelos, fondos, recortes o relieve.
"""
import re
import sys
from pathlib import Path
import cv2
import numpy as np

# suelo: (foto, recorte en tanto por uno x0 y0 x1 y1, color medio al que se lleva o None, contraste)
SUELOS = {
    'arena': (431342480, (0, 0, .66, 1), None, 1.0),
    'pista': (431342480, (.3, 0, .96, 1), (178, 165, 146), .8),
    'hierba': (306298406, (0, 0, 1, 1), None, 1.15),
    'tierra': (345170772, (0, 0, .66, 1), (124, 101, 78), 1.0),
    'grava': (1885219610, (.05, 0, .61, 1), (150, 140, 126), .9),
    'asfalto': (569168483, (.1, .05, .7, .95), (92, 91, 92), .9),
    'paja': (321530571, (.18, .42, .42, .72), None, 1.0),
}
# fondo: (archivo, filas que se usan (tanto por uno), dónde queda el horizonte dentro de ese recorte)
FONDOS = {
    'desierto': ('fondo-desierto.webp', (0, 1), .86),
    'pista': ('fondo-pista.webp', (0, .97), .955),
    'ganado': ('fondo-ganado.webp', (0, .312), .97),
    'bosque': ('fondo-bosque.webp', (0, .98), .93),
    'puerto': ('fondo-puerto.webp', (0, 1), .9),
    'senda': ('fondo-senda.webp', (0, 1), .9),
}
# recorte: (foto, caja en tanto por uno, alto en píxeles, cómo se separa del fondo, se da la vuelta)
RECORTES = {
    'vaca1': (148341492, (.08, .1, .9, .97), 420, 'red', False),
    'vaca2': (282371298, (.17, .22, .83, .83), 420, 'red', False),
    'vaca3': (169775773, (.08, .05, .88, .99), 460, 'red', False),
    'vaca4': (1024531811, (.14, .36, .62, .8), 380, 'red', False),
    'abeto': (360635244, (.1, .19, .87, .955), 1000, 'blanco', False),
    'pino': (516687085, (.33, .13, .68, 1), 1000, 'blanco', False),
}
RELIEVE = ['rzr', 'sportsman', 'u10', 'c5', 'mt450', 'talaria']


def leer(p, flags=cv2.IMREAD_COLOR):
    im = cv2.imread(str(p), flags)
    if im is None: sys.exit(f'No se puede leer {p}')
    return im


def guarda(p, im, q=80):
    cv2.imwrite(str(p), im, [cv2.IMWRITE_WEBP_QUALITY, q])
    print(p.name, im.shape[1], 'x', im.shape[0], round(p.stat().st_size / 1024), 'KB')


def caja(im, c):
    h, w = im.shape[:2]
    return im[int(c[1] * h):int(c[3] * h), int(c[0] * w):int(c[2] * w)]


def sin_costura(im, lado):
    """La foto pasa a ser una baldosa: se le quita la luz desigual y los bordes se funden con el lado contrario."""
    m = lado // 6
    im = cv2.resize(im, (lado + m, lado + m), interpolation=cv2.INTER_AREA).astype(np.float32)
    im += im.mean((0, 1)) - cv2.GaussianBlur(im, (0, 0), lado / 7)
    r = np.linspace(0, 1, m, dtype=np.float32)[:, None, None]
    r = r * r * (3 - 2 * r)
    a, b = np.sqrt(r), np.sqrt(1 - r)      # suma de energías, para que la franja fundida no quede más lisa que el resto
    med = im.mean((0, 1))
    im -= med
    im[:m] = im[:m] * a + im[lado:lado + m] * b
    im = im[:lado]
    a, b = a.transpose(1, 0, 2), b.transpose(1, 0, 2)
    im[:, :m] = im[:, :m] * a + im[:, lado:lado + m] * b
    return im[:, :lado], med


def suelos(raiz, src):
    for n, (foto, c, color, k) in SUELOS.items():
        im, med = sin_costura(caja(leer(src / f'{foto}.jpg'), c), 1024 if n != 'paja' else 512)
        if color:      # de la foto se queda el grano, y el color lo pone el sitio
            g = im.mean(2, keepdims=True) / med.mean()
            im = np.array(color[::-1], np.float32) * (1 + g * k)
        else:
            im = med + im * k
        guarda(raiz / f'suelo-{n}.webp', im.clip(0, 255).astype(np.uint8), 78)


def fondos(raiz, src):
    for n, (foto, (y0, y1), hz) in FONDOS.items():
        im = caja(leer(src / foto), (0, y0, 1, y1))
        im = cv2.resize(im, (2048, round(2048 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
        guarda(raiz / f'fondo-{n}.webp', im, 80)


def silueta(ses, im):
    x = cv2.resize(im, (1024, 1024))[..., ::-1].astype(np.float32) / 255 - .5
    y = ses.run(None, {ses.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0].squeeze()
    y = (y - y.min()) / (y.max() - y.min())
    return cv2.resize(y, im.shape[1::-1], interpolation=cv2.INTER_CUBIC).clip(0, 1)


def recortes(raiz, src, mod):
    import onnxruntime as ort
    from scipy.ndimage import binary_fill_holes
    ses = ort.InferenceSession(str(mod / 'isnet-general-use.onnx'))
    for n, (foto, c, alto, modo, vuelta) in RECORTES.items():
        im = caja(leer(src / f'{foto}.jpg'), c)
        if modo == 'red':
            a = ((silueta(ses, im) - .25) / .55).clip(0, 1)
            if n != 'vaca4':      # fotos de estudio: lo que no es blanco también es vaca
                a = np.maximum(a, ((232 - im.min(2).astype(np.float32)) / 60).clip(0, 1))
                a = np.where(binary_fill_holes(a > .5), 1, a)
            else:                 # detrás asoma otra vaca
                a[:int(.47 * a.shape[0]), int(.86 * a.shape[1]):] = 0
        else:
            a = ((244 - im.min(2).astype(np.float32)) / 70).clip(0, 1)
        if n == 'abeto':          # trae un césped debajo: verde vivo, que el árbol no tiene
            b, g, r = [im[..., k].astype(np.float32) for k in range(3)]
            cesped = (g > b * 1.75) & (g > 90)
            cesped[:int(.93 * im.shape[0])] = False
            a[cv2.dilate(cesped.astype(np.uint8), np.ones((5, 5))) > 0] = 0
        rgb = im.astype(np.float32)
        # el borde pierde el blanco del estudio: toma el color de dentro
        dentro = (a > .95).astype(np.float32)
        s = 5
        ext = cv2.GaussianBlur(rgb * dentro[..., None], (0, 0), s) / (cv2.GaussianBlur(dentro, (0, 0), s)[..., None] + 1e-4)
        rgb = np.where(a[..., None] > .95, rgb, np.minimum(ext, 255))
        k = alto / im.shape[0]
        tam = (round(im.shape[1] * k), alto)
        out = np.dstack([cv2.resize(rgb, tam, interpolation=cv2.INTER_AREA), cv2.resize(a, tam, interpolation=cv2.INTER_AREA) * 255])
        if vuelta: out = out[:, ::-1]
        guarda(raiz / f'{n}.webp', out.clip(0, 255).astype(np.uint8), 80)


def montado(raiz, n):
    """El vehículo con su conductor puesto, en el mismo lienzo que usa escena.js (lo que sobresale por arriba incluido)."""
    izq, arr, ancho, capas = re.search(rf"k: '{n}'.*?pil: \[([-.\d]+), ([-.\d]+), ([-.\d]+), '(\w+)'\]", (raiz.parents[1] / 'escena.js').read_text(encoding='utf-8')).groups()
    izq, arr, ancho = float(izq) / 100, float(arr) / 100, float(ancho) / 100
    im = leer(raiz.parent / 'intro' / f'{n}-r.webp', cv2.IMREAD_UNCHANGED)
    h, w = im.shape[:2]
    mas = round(h * (max(0, -arr) + (.02 if arr < 0 else 0)))
    piezas = {c: leer(raiz / f'piloto-{n}-{c}.webp', cv2.IMREAD_UNCHANGED) for c in capas}
    out = np.zeros((h + mas, w, 4), np.float32)

    def pon(q, x, y):
        y0, x0 = max(y, 0), max(x, 0)
        q = q[y0 - y:, x0 - x:].astype(np.float32)[:out.shape[0] - y0, :w - x0]
        d, al = out[y0:y0 + q.shape[0], x0:x0 + q.shape[1]], q[..., 3:] / 255
        d[:] = np.dstack([q[..., :3] * al + d[..., :3] * (1 - al), q[..., 3:] + d[..., 3:] * (1 - al)])

    def piloto(c):
        if c in piezas:
            q = piezas[c]
            pon(cv2.resize(q, (round(ancho * w), round(ancho * w * q.shape[0] / q.shape[1])), interpolation=cv2.INTER_AREA), round(izq * w), round(arr * h) + mas)
    piloto('a'); pon(im, 0, mas); piloto('b')
    out[..., :3] /= np.maximum(out[..., 3:] / 255, 1e-3)
    return out.clip(0, 255).astype(np.uint8)


def relieve(raiz, mod):
    """Profundidad de cada vehículo con su conductor (blanco, cerca), a partir de las mismas fotos de la animación."""
    import onnxruntime as ort
    from scipy.ndimage import distance_transform_edt
    ses = ort.InferenceSession(str(mod / 'depth_anything_v2_vits.onnx'))
    for n in RELIEVE:
        im = montado(raiz, n)
        a = im[..., 3:] / 255.
        h, w = im.shape[:2]
        x = cv2.resize((im[..., :3] * a + 150 * (1 - a)).astype(np.uint8), (518, 518), interpolation=cv2.INTER_AREA)[..., ::-1] / 255.
        x = ((x - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
        d = np.squeeze(ses.run(None, {ses.get_inputs()[0].name: x})[0])
        m = cv2.resize(a[..., 0], (518, 518)) > .9
        lo, hi = np.percentile(d[m], [1, 99.5])
        d = np.clip((d - lo) / (hi - lo), 0, 1)
        ix = distance_transform_edt(~m, return_distances=False, return_indices=True)      # fuera de la silueta sigue la del borde
        d = cv2.GaussianBlur(d[ix[0], ix[1]].astype(np.float32), (0, 0), 1.6)
        guarda(raiz / f'relieve-{n}.webp', (cv2.resize(d, (w // 2, h // 2), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8), 88)


if __name__ == '__main__':
    raiz, src, mod = Path(sys.argv[1]) / 'img' / 'escena', Path(sys.argv[2]), Path(sys.argv[3])
    solo = sys.argv[4] if len(sys.argv) > 4 else ''
    raiz.mkdir(parents=True, exist_ok=True)
    if solo in ('', 'suelos'): suelos(raiz, src)
    if solo in ('', 'fondos'): fondos(raiz, src)
    if solo in ('', 'recortes'): recortes(raiz, src, mod)
    if solo in ('', 'relieve'): relieve(raiz, mod)
