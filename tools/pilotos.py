#!/usr/bin/env python3
"""Pone el conductor de cada vehículo de la portada: una persona de verdad, recortada de una foto.

Los recortes están en tools/pilotos/ (moto.webp, un piloto de campo visto de lado; quad.webp, un conductor de quad visto de
tres cuartos). Salen de fotos de la colección gratuita de Adobe Stock (427461730 y 471683238). tools/pilotos.json dice, para
cada vehículo, qué recorte lleva, a qué tamaño y dónde: de ahí sale img/intro/piloto-<vehículo>.webp, en las medidas de la
foto del vehículo, y su caja se apunta en data/intro.json (`piloto`) para que tools/montar.py lo coloque por detrás o por
delante de la foto.

Uso: python3 -I tools/pilotos.py "$PWD"
"""
import json, os, sys
from PIL import Image, ImageDraw

ROOT = sys.argv[1]
OUT = os.path.join(ROOT, 'img', 'intro')
PILOTOS = json.load(open(os.path.join(ROOT, 'tools', 'pilotos.json'), encoding='utf-8'))
ruta = os.path.join(ROOT, 'data', 'intro.json')
datos = json.load(open(ruta, encoding='utf-8'))
for nombre, P in PILOTOS.items():
    if nombre.startswith('_'): continue
    foto = datos[nombre + '-r']
    k = foto['w'] / Image.open(os.path.join(OUT, nombre + '-r.webp')).width     # las medidas se tomaron sobre el archivo de la foto
    r = Image.open(os.path.join(ROOT, 'tools', 'pilotos', P['de'] + '.webp')).convert('RGBA')
    px, py = P['punto']
    if P.get('espejo'):
        r = r.transpose(Image.FLIP_LEFT_RIGHT); px = r.width - px
    if P.get('giro'):
        r = r.rotate(P['giro'], resample=Image.BICUBIC, center=(px, py))
    n = P.get('nitidez', 1)                 # el dibujo se guarda algo mayor que la foto, que en pantalla se amplía
    e = P['escala'] * n
    r = r.resize((round(r.width * e), round(r.height * e)), Image.LANCZOS)
    x0, y0 = P['ancla'][0] - px * P['escala'], P['ancla'][1] - py * P['escala']     # esquina, en píxeles del archivo de la foto
    if P.get('recorte'):
        m = Image.new('L', r.size, 0)
        ImageDraw.Draw(m).polygon([((x - x0) * n, (y - y0) * n) for x, y in P['recorte']], fill=255)
        r.putalpha(Image.composite(r.getchannel('A'), m, m))
    caja = r.getbbox()
    r = r.crop(caja)
    r.save(os.path.join(OUT, f'piloto-{nombre}.webp'), quality=86, method=6)
    l, t, w = x0 + caja[0] / n, y0 + caja[1] / n, r.width / n
    fw, fh = foto['w'] / k, foto['h'] / k
    foto['piloto'] = {'l': round(l / fw * 100, 2), 't': round(t / fh * 100, 2), 'w': round(w / fw * 100, 2), 'capa': P['capa']}
    print(nombre, r.size, foto['piloto'])
json.dump(datos, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
