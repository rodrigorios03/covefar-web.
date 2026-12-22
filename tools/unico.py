"""Crea un único HTML con las fotos y los vídeos incrustados, para abrirlo o enviarlo sin las carpetas img/ y video/.

Uso: python3 tools/unico.py index.html salida.html
"""
import base64, io, mimetypes, os, re, sys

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
html = re.sub(r'data-film="(video/[^"]+)"', lambda m: f'data-film="{data(m.group(1))}"', html)
# Las fotos de más de las fichas van en el JSON de las fichas, más pequeñas para que el archivo no pese tanto
def chica(path):
    if path not in cache:
        from PIL import Image
        im = Image.open(os.path.join(root, path))
        im.thumbnail((600, 600))
        b = io.BytesIO(); im.save(b, 'WEBP', quality=55, method=4)
        cache[path] = 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
    return cache[path]

html = re.sub(r'"(img/[a-z]+/galeria/[^"]+)"', lambda m: '"' + chica(m.group(1)) + '"', html)
html = re.sub(r'url\((img/[^)]+)\)', lambda m: f'url({data(m.group(1))})', html)
# La animación en 3D: el programa va dentro, y sus piezas en una tabla que mira antes de pedir un archivo
js = os.path.join(root, 'escena.js')
if '<script src="escena.js"></script>' in html and os.path.exists(js):
    import json
    piezas = {f'img/escena/{f}': data(f'img/escena/{f}') for f in sorted(os.listdir(os.path.join(root, 'img', 'escena'))) if f.endswith('.webp')}
    codigo = 'window.ESCENA_IMG=' + json.dumps(piezas) + ';\n' + open(js, encoding='utf-8').read()
    html = html.replace('<script src="escena.js"></script>', '<script>\n' + codigo + '\n</script>')
open(out, 'w', encoding='utf-8').write(html)
print(len(cache), 'archivos incrustados,', round(len(html) / 1024), 'KB')
