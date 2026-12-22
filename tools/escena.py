#!/usr/bin/env python3
"""Prepara el relieve de cada vehículo de la portada (escena.js).

Uso: python3 -I tools/escena.py <raíz del repo> <carpeta con los modelos .onnx>

Modelo: depth_anything_v2_vits.onnx. Hace falta numpy, opencv, scipy y onnxruntime. Las fotos de los sitios las hace tools/placas.py.
"""
import re
import sys
from pathlib import Path
import cv2
import numpy as np

RELIEVE = ['rzr', 'sportsman', 'u10', 'c5', 'mt450', 'talaria']


def leer(p, flags=cv2.IMREAD_COLOR):
    im = cv2.imread(str(p), flags)
    if im is None: sys.exit(f'No se puede leer {p}')
    return im


def guarda(p, im, q=80):
    cv2.imwrite(str(p), im, [cv2.IMWRITE_WEBP_QUALITY, q])
    print(p.name, im.shape[1], 'x', im.shape[0], round(p.stat().st_size / 1024), 'KB')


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
    relieve(Path(sys.argv[1]) / 'img' / 'escena', Path(sys.argv[2]))
