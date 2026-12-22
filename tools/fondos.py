"""Fondos fotográficos de la animación: recorta las fotos de origen y saca el suelo de cada sitio.

Uso: python3 -I tools/fondos.py <raíz del repo> <carpeta con las fotos de origen>

Las fotos de origen son de Adobe Stock (colección gratuita) y no se guardan en el repo; el número de cada una está en FOTOS.
De cada foto salen dos piezas en img/intro/:
  escena-<sitio>-lejos.webp  el cielo y lo que queda lejos, cortado por abajo en la línea del horizonte
  escena-<sitio>-suelo.webp  una loseta del suelo que se repite sin costuras
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

# sitio: (foto, número en Adobe Stock, banda de la foto que hace de fondo (y0, y1),
#         foto de la que sale el suelo, esquina del trozo (x, y) y su lado, en fracciones del alto de esa foto, color que se le da)
FOTOS = {
    'desierto': ('desierto1', 572552209, (0.00, 0.62), ('pista1', 0.08, 0.62, 0.36), '#c98445'),
    'pista': ('pista1', 527341148, (0.10, 0.535), ('pista1', 0.90, 0.62, 0.36), '#d9cbbb'),
    'ganado': ('ganado2', 270447946, (0.00, 0.80), ('ganado3', 1.30, 0.72, 0.27), '#4f6e27'),
    'bosque': ('bosque1', 1114384343, (0.00, 0.72), ('bosque1', 0.17, 0.84, 0.15), '#857659'),
    'puerto': ('puerto1', 1549595529, (0.02, 0.60), ('puerto1', 0.78, 0.86, 0.13), '#7f7c78'),
    'senda': ('senda1', 371156613, (0.10, 0.72), ('bosque1', 0.36, 0.84, 0.15), '#97805c'),
}
ANCHO, LOSETA, SOLAPE = 2400, 256, 64


def suelo(im, x, y, lado, color):
    """Una loseta que se repite sin costuras: del trozo queda solo el grano, sobre el color pedido, y los bordes se funden con el lado contrario."""
    h = im.height
    n = LOSETA + SOLAPE
    t = im.crop((int(x * h), int(y * h), int((x + lado) * h), int((y + lado) * h))).convert('L').resize((n, n), Image.LANCZOS)
    g = np.asarray(t, dtype=np.float32) - np.asarray(t.filter(ImageFilter.GaussianBlur(28)), dtype=np.float32)
    f = np.linspace(0, 1, SOLAPE, dtype=np.float32)
    g[:, :SOLAPE] = g[:, :SOLAPE] * f + g[:, LOSETA:] * (1 - f)
    g = g[:, :LOSETA]
    g[:SOLAPE] = g[:SOLAPE] * f[:, None] + g[LOSETA:] * (1 - f[:, None])
    g = g[:LOSETA] * 1.3
    rgb = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.float32)
    return Image.fromarray(np.clip(rgb[None, None, :] + g[:, :, None], 0, 255).astype(np.uint8))


def main(raiz, origen):
    dest = Path(raiz) / 'img' / 'intro'
    for sitio, (foto, _, (y0, y1), (de, x, y, lado), color) in FOTOS.items():
        im = Image.open(Path(origen) / (foto + '.jpg')).convert('RGB')
        w, h = im.size
        lejos = im.crop((0, int(y0 * h), w, int(y1 * h)))
        lejos = lejos.resize((ANCHO, round(ANCHO * lejos.height / lejos.width)), Image.LANCZOS)
        lejos.save(dest / f'escena-{sitio}-lejos.webp', quality=78, method=6)
        suelo(Image.open(Path(origen) / (de + '.jpg')), x, y, lado, color).save(dest / f'escena-{sitio}-suelo.webp', quality=82, method=6)
        print(sitio, lejos.size)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
