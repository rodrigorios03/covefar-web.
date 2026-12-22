"""Fondos fotográficos de la animación: una foto entera por sitio, con su propio suelo, sobre la que pasa el vehículo.

Uso: python3 -I tools/fondos.py <raíz del repo> <carpeta con las fotos de origen>

Las fotos de origen son de Adobe Stock (colección gratuita) y no se guardan en el repo; el número de cada una está en FOTOS.
De cada una sale img/intro/escena-<sitio>.webp: la banda de la foto en la que el suelo empieza hacia la mitad de la altura,
que es donde pisan las ruedas. En la página se ancla por abajo y cubre toda la escena.
"""
import sys
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance

# sitio: (foto, número en Adobe Stock, banda de la foto (y0, y1)[, cuánto suelo se le añade por abajo, reflejando el suyo])
FOTOS = {
    'desierto': ('desierto1', 572552209, (0.00, 1.00)),
    'pista': ('pista1', 527341148, (0.12, 1.00)),
    'ganado': ('ganado3', 705022398, (0.00, 1.00), 0.3),
    'bosque': ('senda4', 270096998, (0.38, 1.00)),
    'puerto': ('puerto2', 681362013, (0.30, 1.00)),
    'senda': ('senda3', 650642764, (0.00, 1.00)),
}
ANCHO = 2400


def main(raiz, origen):
    dest = Path(raiz) / 'img' / 'intro'
    for sitio, (foto, _, (y0, y1), *mas) in FOTOS.items():
        im = Image.open(Path(origen) / (foto + '.jpg')).convert('RGB')
        w, h = im.size
        im = im.crop((0, int(y0 * h), w, int(y1 * h)))
        if mas:      # el ganado queda así por detrás de donde pisa el vehículo, no debajo
            tira = im.crop((0, int(0.9 * im.height), im.width, im.height))          # la última franja, que es solo suelo
            ext = Image.new('RGB', (im.width, im.height + int(mas[0] * im.height)))
            ext.paste(im, (0, 0))
            y, vuelta = im.height, True
            while y < ext.height:
                ext.paste(tira.transpose(Image.FLIP_TOP_BOTTOM) if vuelta else tira, (0, y)); y += tira.height; vuelta = not vuelta
            im = ext
        if im.width > ANCHO:
            im = im.resize((ANCHO, round(ANCHO * im.height / im.width)), Image.LANCZOS)
        im.save(dest / f'escena-{sitio}.webp', quality=76, method=6)
        # la franja de suelo más cercana a la cámara, desenfocada, que pasa por delante del vehículo
        c = im.crop((0, int(0.86 * im.height), im.width, im.height)).resize((1200, 160), Image.LANCZOS)
        c = ImageEnhance.Brightness(c.filter(ImageFilter.GaussianBlur(5))).enhance(0.78).convert('RGBA')
        c.putalpha(Image.linear_gradient('L').resize((1200, 160)).point(lambda v: min(255, int(v * 2.1))))
        c.save(dest / f'escena-{sitio}-cerca.webp', quality=70, method=6)
        print(sitio, im.size)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
