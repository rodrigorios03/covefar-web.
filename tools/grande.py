#!/usr/bin/env python3
"""Rehace en grande, para pantallas anchas, las fotos que más se ven en la portada en 3D: vehículos, ruedas y paisajes.

Salen en img/escena/hd/ con el mismo nombre que la pequeña y al doble de ancho (los paisajes, hasta 4096 px). escena.js las pide
solo si la ventana mide 760 px o más; en el móvil usa las de siempre. La lista de las que hay en grande es `GRANDE` en escena.js.
La 450MT y la Talaria no llevan ruedas aquí: las suyas ya son grandes.

Uso: python3 -I tools/grande.py <raíz del repo> <carpeta de los fondos> <RealESRGAN_x4plus.pth> <realesr-general-x4v3.pth> [nombre]
Con [nombre] solo rehace las piezas que empiezan así (por ejemplo `c5-`). Todo tarda unos 25 minutos en 4 núcleos (ver tools/ampliar.py).
"""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

RAIZ, FOTOS, GRANDE, RAPIDA = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
SOLO = sys.argv[5] if len(sys.argv) > 5 else ''
INTRO, SALIDA = RAIZ / 'img/intro', RAIZ / 'img/escena/hd'
FILAS = {'desierto': (0, 1), 'pista': (0, .97), 'ganado': (0, .312), 'bosque': (0, .98), 'puerto': (0, 1), 'senda': (0, 1)}      # como FONDOS en tools/escena.py
Image.MAX_IMAGE_PIXELS = None
SALIDA.mkdir(parents=True, exist_ok=True)

piezas = [(INTRO / f'{n}.webp', GRANDE, 82) for n in ('rzr-r', 'sportsman-r', 'u10-r', 'c5-r', 'mt450-r-u', 'talaria-r-u')]
for v in ('rzr', 'sportsman', 'u10', 'c5'):
    piezas += [(p, GRANDE, 84) for p in sorted(INTRO.glob(f'{v}-w[0-9].webp'))]
    piezas += [(p, RAPIDA, 80) for p in sorted(INTRO.glob(f'{v}-t[0-9].webp'))]
piezas += [(FOTOS / f'fondo-{n}.webp', RAPIDA if n in ('desierto', 'pista', 'ganado') else None, 80) for n in FILAS]      # en hierba y rocas la red borra el grano: van tal cual

with tempfile.TemporaryDirectory() as tmp:
    for foto, pesos, calidad in piezas:
        n = foto.stem
        if not n.startswith(SOLO):
            continue
        im = Image.open(foto)
        ancho = im.width * 2
        if n.startswith('fondo-'):
            a, b = FILAS[n[6:]]
            im = im.convert('RGB').crop((0, int(a * im.height), im.width, int(b * im.height)))
            ancho = 4096 if pesos else im.width
        elif n[-2] == 't':                       # tira de 12 posturas: múltiplo de 12 y sin pasar de lo que admite cualquier tarjeta
            ancho = min(4092, ancho // 12 * 12)
        ent, sal = Path(tmp) / 'e.png', Path(tmp) / 's.png'
        im.save(ent)
        if not pesos:
            im.save(sal)
        else:
            subprocess.check_call([sys.executable, '-I', str(Path(__file__).with_name('ampliar.py')), pesos, str(ent), str(sal)])
        g = Image.open(sal)
        g = g.convert('RGB') if n.startswith('fondo-') else g
        g = g.resize((ancho, round(g.height * ancho / g.width)), Image.LANCZOS)
        g.save(SALIDA / f'{n}.webp', quality=calidad, method=6)
        print(n, g.size, round((SALIDA / f'{n}.webp').stat().st_size / 1024), 'KB')
