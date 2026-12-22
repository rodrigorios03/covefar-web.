#!/usr/bin/env python3
"""El sitio de cada vehículo de la portada: una fotografía entera, con su propio suelo.

    python3 -I tools/placas.py <carpeta con las fotos de Adobe Stock, AdobeStock_<id>.jpg> <isnet-general-use.onnx>

Salen dos por sitio: img/escena/hd/placa-<sitio>.webp, la foto entera para pantallas anchas, y img/escena/placa-<sitio>.webp, la
franja vertical que se ve en un móvil. La fila del horizonte (hz), que escena.js necesita para que el vehículo pise bien, se da
aquí en tanto por uno de la foto ya recortada y se copia a SITIOS. Y delante-ganado.webp, en blanco sobre negro: la vaca que está más
cerca que el vehículo, para que pase por detrás de ella.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None
SALIDA = Path(__file__).resolve().parent.parent / 'img/escena'
ANCHO, ALTO_MOVIL, ASPECTO_MOVIL = 3600, 1800, 0.72
# sitio: foto, del revés, saturación, exposición, cuánto se recogen las luces, centro de la franja del móvil
PLACAS = {
    'desierto': (130220200, False, .92, .96, .12, .47),
    'pista': (527341148, False, .72, .86, .30, .42),
    'ganado': (1043253399, False, .80, .96, .08, .82),
    'bosque': (117356718, False, .88, 1.06, 0, .47),
    'puerto': (405587148, True, .88, .98, .10, .50),
    'senda': (206547117, False, .90, 1.0, .05, .45),
    'patio': (381084532, False, .78, .94, .15, .40),
}


def revela(im, sat, expo, luces):
    a = np.asarray(im, np.float32) / 255
    a *= expo
    a -= luces * np.clip(a - .62, 0, None) * a          # las luces altas bajan sin cortarse: al lado de un cielo quemado el vehículo parece pegado
    g = (a @ np.float32([.3, .59, .11]))[..., None]
    a = g + (a - g) * sat
    return Image.fromarray((a.clip(0, 1) * 255 + .5).astype(np.uint8))


def delante(im, modelo):
    import onnxruntime as ort
    from scipy.ndimage import binary_fill_holes, gaussian_filter
    c = tuple(round(v * n) for v, n in zip((.395, .55, .515, .87), im.size * 2))
    k = im.crop(c)
    ses = ort.InferenceSession(modelo)
    x = np.asarray(k.resize((1024, 1024)), np.float32) / 255 - .5
    y = ses.run(None, {ses.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0].squeeze()
    m = Image.fromarray(((y - y.min()) / (y.max() - y.min()) > .55).astype(np.uint8) * 255).resize(k.size)
    ImageDraw.Draw(m).polygon([(v * k.width, u * k.height) for v, u in ((.64, .165), (.8, .162), (.9, .182), (.91, .2), (.8, .222), (.7, .215))], fill=255)          # la oreja que la red no ve
    a = gaussian_filter(binary_fill_holes(np.asarray(m) > 127).astype(np.float32), 1.6) * 255
    out = Image.new('L', im.size)
    out.paste(Image.fromarray(a.astype(np.uint8)), c[:2])
    return out


def main():
    fotos = Path(sys.argv[1])
    (SALIDA / 'hd').mkdir(parents=True, exist_ok=True)
    for k, (n, reves, sat, expo, luces, centro) in PLACAS.items():
        im = Image.open(fotos / f'AdobeStock_{n}.jpg').convert('RGB')
        if im.width > ANCHO:
            im = im.resize((ANCHO, round(ANCHO * im.height / im.width)), Image.LANCZOS)
        if k == 'puerto':          # el mojón del kilómetro se gira aparte, para que al dar la vuelta a la foto se siga leyendo
            c = tuple(round(v * im.width) for v in (.3215, .4345, .3470, .4650))
            im.paste(im.crop(c).transpose(Image.FLIP_LEFT_RIGHT), c[:2])
        if reves:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        im = revela(im, sat, expo, luces)
        im.save(SALIDA / f'hd/placa-{k}.webp', quality=74, method=6)
        if k == 'ganado':
            d = delante(im, sys.argv[2])
            d.resize((1800, 1200), Image.LANCZOS).save(SALIDA / 'hd/delante-ganado.webp', quality=70, method=6)
        w = round(im.height * ASPECTO_MOVIL)
        x = min(max(round(centro * im.width - w / 2), 0), im.width - w)
        m = im.crop((x, 0, x + w, im.height)).resize((round(ALTO_MOVIL * ASPECTO_MOVIL), ALTO_MOVIL), Image.LANCZOS)
        m.save(SALIDA / f'placa-{k}.webp', quality=70, method=6)
        if k == 'ganado':
            d.crop((x, 0, x + w, im.height)).resize((432, 600), Image.LANCZOS).save(SALIDA / 'delante-ganado.webp', quality=70, method=6)
        print(k, im.size, *(round((SALIDA / f).stat().st_size / 1024) for f in (f'hd/placa-{k}.webp', f'placa-{k}.webp')), 'KB')


if __name__ == '__main__':
    main()
