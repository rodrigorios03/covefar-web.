#!/usr/bin/env python3
"""Pone el conductor de cada vehículo de la portada: una persona de verdad, recortada de una foto.

Los recortes están en tools/pilotos/ (moto.webp, un piloto de campo visto de lado; quad.webp, un conductor de quad visto de
tres cuartos). Salen de fotos de la colección gratuita de Adobe Stock (427461730 y 471683238). tools/pilotos.json dice, para
cada vehículo, qué recorte lleva, a qué tamaño y dónde. Un conductor puede ir en varias partes (el tronco y las piernas), cada
una girada lo suyo alrededor de la cadera para que se siente en ese vehículo, y cada una por detrás (a) o por delante (b) de
la foto del vehículo: lo que va por detrás queda tapado por el manillar y el depósito, como en la realidad.

Salen img/intro/piloto-<vehículo>-a.webp y -b.webp (solo las capas que haya), en las medidas de la foto del vehículo, y su
caja se apunta en data/intro.json (`piloto`) para que tools/montar.py los coloque.

Uso: python3 -I tools/pilotos.py "$PWD"          (con --ver <carpeta> deja además una vista de cada uno sobre su vehículo)
"""
import json, os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = sys.argv[1]
VER = sys.argv[sys.argv.index('--ver') + 1] if '--ver' in sys.argv else None
OUT = os.path.join(ROOT, 'img', 'intro')
CONF = json.load(open(os.path.join(ROOT, 'tools', 'pilotos.json'), encoding='utf-8'))
ruta = os.path.join(ROOT, 'data', 'intro.json')
datos = json.load(open(ruta, encoding='utf-8'))
B = 400          # borde que se le añade al recorte
M = 700          # margen del lienzo de trabajo alrededor de la foto del vehículo, en píxeles de su archivo


def capas(nombre, P):
    """Las capas del conductor sobre un lienzo que rodea la foto del vehículo: {'a': imagen, 'b': imagen}, y la nitidez."""
    veh = Image.open(os.path.join(OUT, nombre + '-r.webp'))
    src = Image.open(os.path.join(ROOT, 'tools', 'pilotos', P['de'] + '.webp')).convert('RGBA')
    n, e = P.get('nitidez', 1), P['escala']
    px, py = P['punto'][0] + B, P['punto'][1] + B
    src.putalpha(src.getchannel('A').point(lambda v: 0 if v < 50 else v))
    limpio = Image.new('L', src.size, 0); limpio.paste(src.getchannel('A').crop((8, 8, src.width - 8, src.height - 8)), (8, 8)); src.putalpha(limpio)     # sin la raya del borde del recorte
    lienzo = ((veh.width + 2 * M) * n, (veh.height + 2 * M) * n)
    res = {}
    for parte in P.get('partes', [{'capa': P.get('capa', 'b')}]):
        r = Image.new('RGBA', (src.width + 2 * B, src.height + 2 * B), (0, 0, 0, 0))     # con sitio alrededor para girarlo sin que se corte
        r.paste(src, (B, B))
        if parte.get('zona'):       # solo un trozo del recorte, con el borde fundido para que la costura no se note
            m = Image.new('L', r.size, 0)
            ImageDraw.Draw(m).polygon([(q[0] + B, q[1] + B) for q in CONF['_zonas'][P['de']][parte['zona']]], fill=255)
            m = m.filter(ImageFilter.GaussianBlur(3))
            r.putalpha(ImageChops.multiply(r.getchannel('A'), m))
        x = px
        if P.get('espejo'):
            r = r.transpose(Image.FLIP_LEFT_RIGHT); x = r.width - px
        giro = parte.get('giro', P.get('giro', 0))
        if giro:
            r = r.rotate(giro, resample=Image.BICUBIC, center=(x, py))
        r = r.resize((round(r.width * e * n), round(r.height * e * n)), Image.LANCZOS)
        dx, dy = parte.get('mueve', (0, 0))
        capa = res.setdefault(parte['capa'], Image.new('RGBA', lienzo, (0, 0, 0, 0)))
        capa.alpha_composite(r, (round((M + P['ancla'][0] + dx - x * e) * n), round((M + P['ancla'][1] + dy - py * e) * n)))
    if P.get('recorte'):
        m = Image.new('L', lienzo, 0)
        ImageDraw.Draw(m).polygon([((x + M) * n, (y + M) * n) for x, y in P['recorte']], fill=255)
        for c in res.values():
            c.putalpha(ImageChops.multiply(c.getchannel('A'), m))
    return veh, res, n


for nombre, P in CONF.items():
    if nombre.startswith('_'): continue
    foto = datos[nombre + '-r']
    veh, res, n = capas(nombre, P)
    cajas = [c.getbbox() for c in res.values()]
    caja = (min(c[0] for c in cajas), min(c[1] for c in cajas), max(c[2] for c in cajas), max(c[3] for c in cajas))
    for letra in 'ab':
        f = os.path.join(OUT, f'piloto-{nombre}-{letra}.webp')
        if letra in res: res[letra].crop(caja).save(f, quality=86, method=6)
        elif os.path.exists(f): os.remove(f)
    l, t, w = caja[0] / n - M, caja[1] / n - M, (caja[2] - caja[0]) / n
    foto['piloto'] = {'l': round(l / veh.width * 100, 2), 't': round(t / veh.height * 100, 2), 'w': round(w / veh.width * 100, 2), 'capas': ''.join(sorted(res))}
    print(nombre, foto['piloto'])
    if VER:
        v = Image.new('RGBA', res[next(iter(res))].size, (120, 150, 110, 255))
        if 'a' in res: v.alpha_composite(res['a'])
        v.alpha_composite(veh.convert('RGBA').resize((veh.width * n, veh.height * n)) if n != 1 else veh.convert('RGBA'), (M * n, M * n)) if isinstance(n, int) else v.alpha_composite(veh.convert('RGBA').resize((round(veh.width * n), round(veh.height * n))), (round(M * n), round(M * n)))
        if 'b' in res: v.alpha_composite(res['b'])
        v = v.crop((round((M - 120) * n), round((M - 330) * n), round((M + veh.width + 120) * n), round((M + veh.height + 20) * n))).convert('RGB')
        v.thumbnail((900, 900)); v.save(os.path.join(VER, nombre + '.jpg'), quality=88)
json.dump(datos, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
