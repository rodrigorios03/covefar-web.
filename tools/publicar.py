#!/usr/bin/env python3
"""Prepara la carpeta que se publica: dist/ con index.html, img/, video/ y el editor de la tienda (editar/).

Es lo que ejecuta el alojamiento cada vez que la tienda guarda un cambio en el editor
(orden de compilación: `python3 tools/publicar.py`, carpeta de salida: `dist`).

1. Aligera las fotos nuevas del catálogo (las que sube la tienda desde el móvil pesan varios megas).
2. Monta index.html con tools/montar.py a partir de data/.
3. Copia a dist/ solo lo que usa la web, y apunta en version.txt el commit publicado.

Uso: python3 tools/publicar.py [RAIZ] [SALIDA]
"""
import os, shutil, subprocess, sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DIST = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'dist'))

try:
    from PIL import Image, ImageOps
except ImportError:      # en el alojamiento Pillow no viene puesto: se instala al vuelo
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--quiet', '-r', os.path.join(ROOT, 'requirements.txt')])
    from PIL import Image, ImageOps

LADO = 1400              # lado mayor, en píxeles, de una foto del catálogo
PESO = 450 * 1024        # por encima de este peso se vuelve a guardar aunque no sea grande
CARPETAS = ['polaris', 'cfmoto', 'talaria', 'remolques']    # las carpetas de fotos que toca el editor

def aligerar(path):
    """Reduce una foto demasiado grande y la deja derecha, en su mismo archivo y formato."""
    try:
        with Image.open(path) as im:
            fmt = im.format
            girada = im.getexif().get(0x0112, 1) not in (1, None)      # el móvil guarda la foto tumbada y apunta el giro
            if fmt not in ('JPEG', 'PNG', 'WEBP') or (max(im.size) <= LADO and os.path.getsize(path) <= PESO and not girada):
                return False
            im = ImageOps.exif_transpose(im)
            im.thumbnail((LADO, LADO), Image.LANCZOS)
            if fmt == 'JPEG':
                im.convert('RGB').save(path, 'JPEG', quality=82, optimize=True, progressive=True)
            elif fmt == 'WEBP':
                im.save(path, 'WEBP', quality=82, method=6)
            else:
                im.save(path, 'PNG', optimize=True)
            return True
    except Exception as e:      # una foto rara no puede dejar la web sin publicar
        print(f'AVISO: no se puede aligerar {os.path.relpath(path, ROOT)} ({e.__class__.__name__})', file=sys.stderr)
        return False

n = 0
for c in CARPETAS:
    for base, _, files in os.walk(os.path.join(ROOT, 'img', c)):
        for f in files:
            n += aligerar(os.path.join(base, f))
print('fotos aligeradas:', n)

subprocess.check_call([sys.executable, os.path.join(ROOT, 'tools', 'montar.py'), ROOT])

if os.path.isdir(DIST): shutil.rmtree(DIST)
os.makedirs(DIST)
shutil.copy2(os.path.join(ROOT, 'index.html'), DIST)
for d in ('img', 'video', 'editar'):
    if os.path.isdir(os.path.join(ROOT, d)): shutil.copytree(os.path.join(ROOT, d), os.path.join(DIST, d))      # video/ no existe mientras ningún vehículo lleve vídeo
# el editor mira este archivo para saber cuándo se ha publicado lo que acaba de guardar
commit = os.environ.get('CF_PAGES_COMMIT_SHA', '')
if not commit:
    try: commit = subprocess.check_output(['git', '-C', ROOT, 'rev-parse', 'HEAD'], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception: commit = ''
open(os.path.join(DIST, 'version.txt'), 'w').write(commit + '\n')
# el editor no se indexa ni se guarda en caché; la versión, tampoco
open(os.path.join(DIST, '_headers'), 'w').write('/editar/*\n  X-Robots-Tag: noindex\n  Cache-Control: no-cache\n/version.txt\n  Cache-Control: no-store\n')
peso = sum(os.path.getsize(os.path.join(b, f)) for b, _, fs in os.walk(DIST) for f in fs)
print(f'listo: {os.path.relpath(DIST, ROOT)}/ ({peso / 1e6:.1f} MB)')
