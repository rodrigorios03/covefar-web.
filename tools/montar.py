#!/usr/bin/env python3
"""Rellena en index.html los bloques marcados con <!-- gen:NOMBRE --> ... <!-- /gen:NOMBRE -->
a partir de data/*.json (lo que escriben fotos.py y rodar.py).

Uso: python3 -I tools/montar.py "$PWD"
"""
import json, os, re, sys

ROOT = sys.argv[1]
J = lambda n: json.load(open(os.path.join(ROOT, 'data', n + '.json'), encoding='utf-8'))
intro = J('intro')

# --- portada: los cinco vehículos que pasan rodando (ancho en móvil, ancho máximo en ordenador)
PARADE = [('rzr', 104, 820), ('sportsman', 92, 700), ('zforce', 106, 840), ('cforce', 88, 680), ('moto', 76, 560)]
DUST = '<span class="dust" data-dust><i></i><i></i><i></i><i></i><i></i></span>'

def veh(i, name, w, wmax):
    d = intro[name + '-r']
    wheels = ''.join(
        f'<span class="wh" style="left:{k["l"]}%;top:{k["t"]}%;width:{k["w"]}%;transform:scaleX({k["sx"]})">'
        f'<img data-wh src="img/intro/{name}-w{n}.webp" alt="" decoding="async"><img data-whs src="img/intro/{name}-w{n}s.webp" alt="" decoding="async"></span>'
        for n, k in enumerate(d['wheels'], 1))
    r = d['wheels'][0]['r'] if d['wheels'] else 0
    prio = ' fetchpriority="high"' if i == 0 else ''
    return (f'        <div class="veh" data-veh="{i}" data-r="{r}" style="--w:{w}vw;--wmax:{wmax}px">'
            f'<img class="veh__ghost" data-ghost src="img/intro/{name}-r-b.webp" alt="" decoding="async">'
            f'<div class="veh__body" data-body><div class="veh__idle"><img class="veh__pic" src="img/intro/{name}-r.webp" width="{d["w"]}" height="{d["h"]}" alt="" decoding="async"{prio}>{wheels}</div></div>'
            f'{DUST}</div>')

# --- el remolque: la plataforma de Covefar y los cinco vehículos que se suben
# (ancho en % del ancho del remolque, sitio a lo largo del piso: 0 atrás, 1 delante)
LOAD = [('rzr', 27, 0.80), ('sportsman', 20, 0.60), ('zforce', 27, 0.41), ('cforce', 19, 0.21), ('moto', 15.5, 0.05)]

def rig():
    p = intro['plataforma']
    out = [f'        <div class="rig" data-rig data-deck="{",".join(str(v) for v in p["deck"])}">'
           f'<img class="rig__t" src="img/intro/plataforma.webp" width="{p["w"]}" height="{p["h"]}" alt="" decoding="async">']
    for i, (name, w, s) in enumerate(LOAD):
        d = intro[name + '-r']
        out.append(f'<img class="mini" data-mini data-w="{w}" data-s="{s}" data-ar="{round(d["h"] / d["w"], 4)}" style="width:{w}%;z-index:{9 - i}" src="img/intro/{name}-r.webp" alt="" decoding="async">')
    return ''.join(out) + '</div>'

BLOCKS = {
    'veh': '\n'.join(veh(i, *v) for i, v in enumerate(PARADE)),
    'rig': rig(),
}

path = os.path.join(ROOT, 'index.html')
html = open(path, encoding='utf-8').read()
for name, body in BLOCKS.items():
    pat = re.compile(r'(<!-- gen:%s -->\n).*?(\n\s*<!-- /gen:%s -->)' % (name, name), re.S)
    if not pat.search(html):
        sys.exit('falta el bloque gen:' + name)
    html = pat.sub(lambda m: m.group(1) + body + m.group(2), html)
open(path, 'w', encoding='utf-8').write(html)
print('ok', ', '.join(BLOCKS))
