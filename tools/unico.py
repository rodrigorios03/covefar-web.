"""Crea un único HTML con las fotos incrustadas, para abrirlo o enviarlo sin la carpeta img/.

Uso: python3 tools/unico.py index.html salida.html
"""
import base64, mimetypes, os, re, sys

src, out = sys.argv[1], sys.argv[2]
root = os.path.dirname(os.path.abspath(src))
html = open(src, encoding='utf-8').read()
cache = {}

def data(path):
    if path not in cache:
        mime = mimetypes.guess_type(path)[0] or 'image/webp'
        cache[path] = f'data:{mime};base64,' + base64.b64encode(open(os.path.join(root, path), 'rb').read()).decode()
    return cache[path]

html = re.sub(r'(src|href)="(img/[^"]+)"', lambda m: f'{m.group(1)}="{data(m.group(2))}"', html)
html = re.sub(r'url\((img/[^)]+)\)', lambda m: f'url({data(m.group(1))})', html)
open(out, 'w', encoding='utf-8').write(html)
print(len(cache), 'imágenes incrustadas,', round(len(html) / 1024), 'KB')
