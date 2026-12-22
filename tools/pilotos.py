#!/usr/bin/env python3
"""Dibuja el conductor de cada vehículo de la portada, en las medidas de su foto (las de data/intro.json).

Cada conductor son dos dibujos en img/intro/: piloto-<vehículo>-a.svg va por detrás de la foto (el cuerpo, que el vehículo
tapa por donde toca) y piloto-<vehículo>-b.svg por delante (el brazo y la pierna del lado de acá). Los dos ocupan la misma
caja, que se apunta en data/intro.json (`piloto`) para que tools/montar.py los coloque.

Uso: python3 -I tools/pilotos.py "$PWD"
"""
import json, math, os, sys

ROOT = sys.argv[1]
OUT = os.path.join(ROOT, 'img', 'intro')


def n(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def capsula(p, q, r1, r2, fill):
    """Un miembro: de p a q, con un radio en cada punta."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    d = math.hypot(dx, dy) or 1
    nx, ny = -dy / d, dx / d
    a = (p[0] + nx * r1, p[1] + ny * r1); b = (q[0] + nx * r2, q[1] + ny * r2)
    c = (q[0] - nx * r2, q[1] - ny * r2); e = (p[0] - nx * r1, p[1] - ny * r1)
    return (f'<path d="M{n(a[0])} {n(a[1])}L{n(b[0])} {n(b[1])}A{n(r2)} {n(r2)} 0 0 0 {n(c[0])} {n(c[1])}L{n(e[0])} {n(e[1])}A{n(r1)} {n(r1)} 0 0 0 {n(a[0])} {n(a[1])}z" fill="{fill}"/>')


def luz(p, q, r, op=.16):
    """El brillo de un miembro: una raya clara por el lado de arriba."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    d = math.hypot(dx, dy) or 1
    nx, ny = -dy / d, dx / d
    if ny > 0: nx, ny = -nx, -ny
    k = r * .42
    return (f'<path d="M{n(p[0] + nx * k)} {n(p[1] + ny * k)}L{n(q[0] + nx * k)} {n(q[1] + ny * k)}" stroke="#fff" stroke-opacity="{op}" stroke-width="{n(r * .5)}" stroke-linecap="round"/>')


def miembro(a, b, c, r, tela, punta=None, rp=None):
    """Brazo o pierna: de a (hombro, cadera) a b (codo, rodilla) y a c (mano, pie). La punta es el guante o la bota."""
    s = capsula(a, b, r * 1.12, r * .98, '#000').replace('/>', ' fill-opacity=".22"/>') + capsula(b, c, r * .98, r * .8, '#000').replace('/>', ' fill-opacity=".22"/>')
    s += capsula(a, b, r, r * .86, tela) + capsula(b, c, r * .86, r * .68, tela) + luz(a, b, r) + luz(b, c, r * .8)
    if punta:
        dx, dy = c[0] - b[0], c[1] - b[1]
        d = math.hypot(dx, dy) or 1
        e = (c[0] + dx / d * rp * .7, c[1] + dy / d * rp * .7)
        s += capsula(c, e, rp, rp * .92, punta) + luz(c, e, rp, .12)
    return s


def tronco(hi, hd, ci, cd, tela, sombra, peto=None):
    """El cuerpo, entre los hombros (hi, hd) y las caderas (ci, cd): espalda curva, hombros redondos y cintura más estrecha."""
    w = math.hypot(hd[0] - hi[0], hd[1] - hi[1])
    cx, cy = (hi[0] + hd[0]) / 2, (hi[1] + hd[1]) / 2
    bx, by = (ci[0] + cd[0]) / 2, (ci[1] + cd[1]) / 2
    f = lambda u, v: (hi[0] + (hd[0] - hi[0]) * u + (bx - cx) * v + ((ci[0] - hi[0]) - (bx - cx)) * (1 - 2 * u) * v * 1.0,
                      hi[1] + (hd[1] - hi[1]) * u + (by - cy) * v + ((ci[1] - hi[1]) - (by - cy)) * (1 - 2 * u) * v * 1.0)
    P = lambda u, v: '%s %s' % tuple(n(q) for q in f(u, v))
    d = (f'M{P(.5, -.1)}C{P(.2, -.12)} {P(-.08, -.06)} {P(-.08, .12)}C{P(-.1, .45)} {P(.02, .8)} {P(0, 1.02)}'
         f'L{P(1, 1.02)}C{P(.98, .8)} {P(1.1, .45)} {P(1.08, .12)}C{P(1.08, -.06)} {P(.8, -.12)} {P(.5, -.1)}z')
    s = f'<path d="{d}" fill="{tela}"/>'
    # el lado que no da la luz
    s += (f'<path d="M{P(.62, -.1)}C{P(.84, -.11)} {P(1.08, -.06)} {P(1.08, .12)}C{P(1.1, .45)} {P(.98, .8)} {P(1, 1.02)}L{P(.6, 1.02)}C{P(.66, .6)} {P(.7, .3)} {P(.62, -.1)}z" fill="{sombra}" fill-opacity=".55"/>')
    if peto:
        s += f'<path d="M{P(.16, .2)}C{P(.4, .14)} {P(.6, .14)} {P(.84, .2)}L{P(.8, .5)}C{P(.6, .56)} {P(.4, .56)} {P(.2, .5)}z" fill="{peto}"/>'
        s += f'<path d="M{P(.2, .62)}L{P(.8, .62)}" stroke="{peto}" stroke-width="{n(w * .035)}" stroke-linecap="round"/>'
    return s


def casco(c, r, mira, color, uid):
    """Un casco de campo, con su visera, sus gafas y su mentonera. mira: de -1 (mira a la izquierda) a 1 (a la derecha)."""
    x, y = c
    m = mira
    X = lambda u: n(x + u * r)
    Y = lambda v: n(y + v * r)
    s = (f'<defs><radialGradient id="c{uid}" cx=".34" cy=".26" r=".95"><stop offset="0" stop-color="#fff" stop-opacity=".6"/><stop offset=".4" stop-color="#fff" stop-opacity="0"/>'
         f'<stop offset="1" stop-color="#000" stop-opacity=".42"/></radialGradient></defs>')
    s += f'<path d="M{X(-.4)} {Y(.6)}L{X(.4)} {Y(.6)}L{X(.5)} {Y(1.45)}L{X(-.5)} {Y(1.45)}z" fill="#1b1c1e"/>'
    # la visera sale hacia donde mira
    s += (f'<path d="M{X(-.55 + m * .2)} {Y(-.86)}L{X(m * 1.5 - .1)} {Y(-.98)}L{X(m * 1.62)} {Y(-.74)}L{X(m * .9 + .3)} {Y(-.52)}L{X(-.3 + m * .3)} {Y(-.56)}z" '
          f'fill="#202124" stroke="#202124" stroke-width="{n(r * .1)}" stroke-linejoin="round"/>')
    # la calota, y la mentonera que sale hacia delante
    s += f'<ellipse cx="{X(0)}" cy="{Y(0)}" rx="{n(r)}" ry="{n(r * 1.05)}" fill="{color}"/>'
    s += (f'<path d="M{X(-.5 + m * .5)} {Y(.1)}C{X(-.5 + m * .5)} {Y(1.2)} {X(.2 + m * .95)} {Y(1.3)} {X(.45 + m * .95)} {Y(.72)}C{X(.6 + m * .9)} {Y(.4)} {X(.5 + m * .7)} {Y(.1)} {X(.4 + m * .5)} {Y(0)}z" fill="{color}"/>')
    s += f'<ellipse cx="{X(0)}" cy="{Y(0)}" rx="{n(r)}" ry="{n(r * 1.05)}" fill="url(#c{uid})"/>'
    s += (f'<path d="M{X(-.5 + m * .5)} {Y(.1)}C{X(-.5 + m * .5)} {Y(1.2)} {X(.2 + m * .95)} {Y(1.3)} {X(.45 + m * .95)} {Y(.72)}C{X(.3 + m * .9)} {Y(1.0)} {X(-.2 + m * .6)} {Y(1.0)} {X(-.5 + m * .5)} {Y(.1)}z" fill="#000" fill-opacity=".18"/>')
    # las gafas: la correa hacia atrás, el marco y el cristal
    g = m * .52
    s += f'<path d="M{X(g - .5)} {Y(-.3)}L{X(-m * 1.0 - .02)} {Y(-.12)}L{X(-m * 1.0 - .02)} {Y(.14)}L{X(g - .5)} {Y(.12)}z" fill="#202124"/>'
    s += f'<rect x="{X(g - .6)}" y="{Y(-.44)}" width="{n(r * 1.2)}" height="{n(r * .68)}" rx="{n(r * .24)}" fill="#202124"/>'
    s += f'<rect x="{X(g - .48)}" y="{Y(-.35)}" width="{n(r * .96)}" height="{n(r * .5)}" rx="{n(r * .18)}" fill="#b9682a"/>'
    s += f'<path d="M{X(g - .34)} {Y(-.28)}h{n(r * .34)}l{n(-r * .22)} {n(r * .34)}h{n(-r * .2)}z" fill="#fff" fill-opacity=".45"/>'
    # las rejillas de la mentonera
    s += f'<rect x="{X(m * .78 - .16)}" y="{Y(.56)}" width="{n(r * .5)}" height="{n(r * .16)}" rx="{n(r * .08)}" fill="#202124"/>'
    return s


PILOTOS = json.load(open(os.path.join(ROOT, 'tools', 'pilotos.json'), encoding='utf-8'))
ruta = os.path.join(ROOT, 'data', 'intro.json')
datos = json.load(open(ruta, encoding='utf-8'))
TELA, SOMBRA, BOTA = '#3b3f45', '#23262a', '#141414'
PANTALON = '#4d4a44'
solo = sys.argv[2:]
for nombre, P in PILOTOS.items():
    if solo and nombre not in solo: continue
    foto = datos[nombre + '-r']
    k = foto['w'] / P.get('ancho', foto['w'])        # las medidas se tomaron sobre una foto de este ancho
    J = {a: (v[0] * k, v[1] * k) for a, v in P['puntos'].items()}
    r = P['r'] * k
    atras, delante = '', ''
    def pieza(nombre_pieza):
        t = P['piezas'][nombre_pieza]
        if nombre_pieza == 'tronco':
            return tronco(J['hombro_i'], J['hombro_d'], J['cadera_i'], J['cadera_d'], TELA, SOMBRA, P.get('peto'))
        if nombre_pieza == 'casco':
            return casco(J['cabeza'], P['casco'] * k, P.get('mira', .5), P.get('color', '#f1efe9'), nombre)
        a, b, c = (J[q] for q in t['por'])
        pierna = nombre_pieza.startswith('pierna')
        tela = PANTALON if pierna else (SOMBRA if t.get('lejos') else P.get('manga', '#5a6068'))
        return miembro(a, b, c, r * (1.3 if pierna else 1), tela, BOTA, r * (1.1 if pierna else .82))
    for q in P['atras']: atras += pieza(q)
    for q in P['delante']: delante += pieza(q)
    xs = [p[0] for p in J.values()]; ys = [p[1] for p in J.values()]
    m = P['casco'] * k * 1.4 + r * 2
    caja = (math.floor(min(xs) - m), math.floor(min(ys) - m), math.ceil(max(xs) - min(xs) + 2 * m), math.ceil(max(ys) - min(ys) + 2 * m))
    vb = f'{caja[0]} {caja[1]} {caja[2]} {caja[3]}'
    recorte = ''
    if P.get('recorte'):     # por dónde se ve lo de delante: lo demás lo tapa el vehículo (una rueda, una aleta)
        pts = ' '.join(f'{n(x * k)},{n(y * k)}' for x, y in P['recorte'])
        recorte = f'<clipPath id="r"><polygon points="{pts}"/></clipPath>'
        delante = f'<g clip-path="url(#r)">{delante}</g>'
    for letra, cuerpo in (('a', atras), ('b', recorte + delante)):
        with open(os.path.join(OUT, f'piloto-{nombre}-{letra}.svg'), 'w', encoding='utf-8') as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{caja[2]}" height="{caja[3]}" viewBox="{vb}">{cuerpo}</svg>')
    foto['piloto'] = {'l': round(caja[0] / foto['w'] * 100, 2), 't': round(caja[1] / foto['h'] * 100, 2), 'w': round(caja[2] / foto['w'] * 100, 2)}
    print(nombre, caja)
json.dump(datos, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
