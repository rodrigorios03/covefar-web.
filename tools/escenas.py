#!/usr/bin/env python3
"""Dibuja los fondos de la animación de la portada, uno por vehículo: el desierto (RZR), la pista que se rastrilla
(Sportsman), el ganado al que se le echa de comer (U10 XL PRO), el bosque (C5), el puerto de montaña (450MT) y las sendas de
monte (Talaria). Son dibujos planos en SVG, en img/intro/:

  escena-<nombre>-lejos.svg   lo que hay en el horizonte, por detrás del nombre del modelo
  escena-<nombre>-cerca.svg   lo que pisa el suelo delante del horizonte (matas, valla, vacas)
  escena-<nombre>-suelo.svg   la tesela del suelo, que se repite y corre con el scroll
  rastra.svg                  la rastra que arrastra el quad y la franja peinada que deja

Uso: python3 -I tools/escenas.py "$PWD"
"""
import json, math, os, random, sys

ROOT = sys.argv[1]
OUT = os.path.join(ROOT, 'img', 'intro')
W = 2400            # ancho de cada tira: se repite sin costura
HF = 180            # alto de la tira de lejos; su borde de abajo es el horizonte
HC, HOR = 200, 140  # alto de la tira de cerca y a qué altura le cae el horizonte
T = 180             # lado de la tesela del suelo


def svg(w, h, body, vb=None):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{vb or f"0 0 {w} {h}"}">' + body + '</svg>')


def guardar(nombre, texto):
    if nombre.startswith('escena-'):     # los sitios son ya fotografías (tools/fondos.py); de aquí solo salen la rastra y el heno
        return
    with open(os.path.join(OUT, nombre), 'w', encoding='utf-8') as f:
        f.write(texto)
    print(nombre, len(texto) // 1024, 'KB')


def apuntar(foto, img, caja):
    """Apunta en data/intro.json dónde va un dibujo sobre la foto de un vehículo, en % de su ancho y de su alto."""
    ruta = os.path.join(ROOT, 'data', 'intro.json')
    datos = json.load(open(ruta, encoding='utf-8'))
    f = datos[foto]
    f['tira'] = {'img': img, 'l': round(caja[0] / f['w'] * 100, 2), 't': round(caja[1] / f['h'] * 100, 2), 'w': round(caja[2] / f['w'] * 100, 2)}
    json.dump(datos, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def n(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def loma(rng, base, lo, hi, paso, suave=True, w=W):
    """Una línea de cumbres que empieza y acaba a la misma altura, cerrada por abajo."""
    k = max(3, round(w / paso))
    ys = [base - rng.uniform(lo, hi) for _ in range(k)]
    pts = [(i * w / k, ys[i % k]) for i in range(k + 1)]
    d = f'M0 {base + 60}V{n(pts[0][1])}'
    if suave:
        for i in range(k):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            ya, yb = ys[(i - 1) % k], ys[(i + 2) % k]
            c1 = (x0 + (x1 - x0) / 3, y0 + (y1 - ya) / 6)
            c2 = (x1 - (x1 - x0) / 3, y1 - (yb - y0) / 6)
            d += f'C{n(c1[0])} {n(c1[1])} {n(c2[0])} {n(c2[1])} {n(x1)} {n(y1)}'
    else:
        d += ''.join(f'L{n(x)} {n(y)}' for x, y in pts[1:])
    return d + f'V{base + 60}z'


def arbol(x, y, s, c1, c2):
    r = 16 * s
    return (f'<rect x="{n(x - 1.6 * s)}" y="{n(y - 20 * s)}" width="{n(3.2 * s)}" height="{n(20 * s)}" fill="#6b5645"/>'
            f'<circle cx="{n(x)}" cy="{n(y - 32 * s)}" r="{n(r)}" fill="{c1}"/><circle cx="{n(x - 11 * s)}" cy="{n(y - 24 * s)}" r="{n(r * .72)}" fill="{c1}"/>'
            f'<circle cx="{n(x + 12 * s)}" cy="{n(y - 25 * s)}" r="{n(r * .7)}" fill="{c1}"/><circle cx="{n(x + 5 * s)}" cy="{n(y - 37 * s)}" r="{n(r * .62)}" fill="{c2}"/>'
            f'<circle cx="{n(x - 8 * s)}" cy="{n(y - 30 * s)}" r="{n(r * .5)}" fill="{c2}"/>')


# ------------------------------------------------------------------ desierto
def desierto():
    rng = random.Random(7)
    # mesetas al fondo, de cumbre plana
    mesas = ''
    for x, w, h in [(120, 210, 62), (420, 90, 84), (560, 60, 70), (980, 260, 54), (1420, 120, 92), (1590, 70, 66), (1980, 230, 58), (2250, 80, 78)]:
        t = h * .22
        mesas += (f'<path d="M{x - t} {HF}L{x} {HF - h * .55}L{x + w * .08} {HF - h * .62}L{x + w * .1} {HF - h}L{x + w * .9} {HF - h}'
                  f'L{x + w * .93} {HF - h * .6}L{x + w} {HF - h * .52}L{x + w + t} {HF}z"/>')
    lejos = (f'<g fill="#d79f7b" fill-opacity=".5">{mesas}</g>'
             f'<path d="{loma(rng, HF, 26, 58, 300)}" fill="#ecc7a2"/>'
             f'<path d="{loma(rng, HF, 8, 34, 230)}" fill="#e3b182"/>'
             f'<path d="{loma(rng, HF, 2, 16, 170)}" fill="#dba36f"/>')
    guardar('escena-desierto-lejos.svg', svg(W, HF, lejos))

    # delante del horizonte: piedras y matas secas sobre la arena
    cerca = ''
    for i in range(22):
        x = (i + rng.uniform(.15, .85)) * W / 22
        y = HOR + rng.uniform(6, 50)
        s = .5 + (y - HOR) / 50 * .9
        if i % 3 == 0:
            cerca += (f'<path d="M{n(x - 16 * s)} {n(y)}l{n(4 * s)} {n(-9 * s)}l{n(9 * s)} {n(-5 * s)}l{n(11 * s)} {n(3 * s)}l{n(6 * s)} {n(11 * s)}z" fill="#b98562"/>'
                      f'<path d="M{n(x - 3 * s)} {n(y - 14 * s)}l{n(11 * s)} {n(3 * s)}l{n(6 * s)} {n(11 * s)}h{n(-9 * s)}z" fill="#a06f4f"/>')
        else:
            hojas = ''.join(f'M{n(x)} {n(y)}q{n(a * 7 * s)} {n(-10 * s)} {n(a * 13 * s)} {n(-(15 - abs(a) * 4) * s)}' for a in (-1.2, -.6, -.1, .5, 1.1))
            cerca += f'<path d="{hojas}" fill="none" stroke="#9c7a4d" stroke-width="{n(1.6 * s)}" stroke-linecap="round"/>'
    guardar('escena-desierto-cerca.svg', svg(W, HC, cerca))

    # el suelo: ondas de arena y alguna piedra
    ondas = ''
    for k, y in enumerate((22, 66, 110, 154)):
        a = 7 if k % 2 else -7
        ondas += f'<path d="M0 {y}q45 {a} 90 0t90 0" fill="none" stroke="#c48d5c" stroke-opacity=".4" stroke-width="3"/>'
    ondas += '<g fill="#b77f52" fill-opacity=".45"><circle cx="38" cy="44" r="1.8"/><circle cx="131" cy="88" r="1.5"/><circle cx="76" cy="134" r="1.3"/><circle cx="160" cy="170" r="1.6"/></g>'
    guardar('escena-desierto-suelo.svg', svg(T, T, ondas))


# ------------------------------------------------------------------ pista
def pista():
    rng = random.Random(11)
    arboles = ''
    for i in range(34):
        x = (i + rng.uniform(.2, .8)) * W / 34
        s = rng.uniform(.9, 1.7)
        arboles += arbol(x, HF, s, rng.choice(['#8fa07c', '#869873', '#9aab86']), '#a9b896')
    # las cuadras, de tejado a dos aguas, entre los árboles
    cuadra = ''
    for x in (760, 1900):
        cuadra += (f'<path d="M{x} {HF}v-34l70-22l70 22v34z" fill="#efe6d8"/><path d="M{x - 8} {HF - 32}l78-25l78 25v-7l-78-25l-78 25z" fill="#b0705a"/>'
                   + ''.join(f'<rect x="{x + 14 + k * 32}" y="{HF - 24}" width="16" height="24" fill="#8a6a55"/>' for k in range(4)))
    lejos = (f'<path d="{loma(rng, HF, 40, 86, 380)}" fill="#dcdccb"/><path d="{loma(rng, HF, 18, 52, 300)}" fill="#cdd2bb"/>' + cuadra + arboles)
    guardar('escena-pista-lejos.svg', svg(W, HF, lejos))

    # la valla blanca de la pista y, dentro, un par de saltos
    y0 = HOR + 4
    def salto(x, y, s, c):
        p = ''
        for dx in (0, 78 * s):
            p += f'<rect x="{n(x + dx)}" y="{n(y - 42 * s)}" width="{n(6 * s)}" height="{n(42 * s)}" fill="#fff" stroke="#b9a78e" stroke-width=".8"/>'
            p += f'<rect x="{n(x + dx - 5 * s)}" y="{n(y - 3 * s)}" width="{n(16 * s)}" height="{n(3 * s)}" fill="#b9a78e"/>'
        for k, yy in enumerate((30, 19)):
            p += f'<rect x="{n(x + 4 * s)}" y="{n(y - yy * s)}" width="{n(76 * s)}" height="{n(4.6 * s)}" fill="#fff"/>'
            p += ''.join(f'<rect x="{n(x + (4 + 9.5 * j) * s)}" y="{n(y - yy * s)}" width="{n(9.5 * s)}" height="{n(4.6 * s)}" fill="{c}"/>' for j in range(k, 8, 2))
        return p
    saltos = salto(250, y0 + 24, 1, '#c8553d') + salto(1010, y0 + 34, 1.25, '#3f6f9c') + salto(1730, y0 + 22, .95, '#c8553d') + salto(2180, y0 + 30, 1.1, '#4d8a5b')
    valla = ''
    for i in range(W // 80):
        valla += f'<rect x="{i * 80 + 37}" y="{y0 - 30}" width="6" height="32" fill="#fff" stroke="#b9a78e" stroke-width=".8"/>'
    valla += ''.join(f'<rect x="0" y="{y0 - yy}" width="{W}" height="4.5" fill="#fff" stroke="#b9a78e" stroke-width=".7"/>' for yy in (26, 14))
    guardar('escena-pista-cerca.svg', svg(W, HC, valla + saltos))

    # el suelo sin rastrillar: arena pisada, con huellas de herradura y rodadas sueltas
    marcas = ''
    r2 = random.Random(5)
    for i in range(14):
        x, y, a = r2.uniform(14, T - 14), r2.uniform(14, T - 14), r2.uniform(0, 360)
        marcas += f'<path transform="translate({n(x)} {n(y)}) rotate({n(a)})" d="M-3 2.5a3 3.6 0 1 1 6 0" fill="none" stroke="#b79a73" stroke-opacity=".6" stroke-width="1.8" stroke-linecap="round"/>'
    for i in range(7):
        x, y = r2.uniform(10, T - 30), r2.uniform(10, T - 10)
        marcas += f'<path d="M{n(x)} {n(y)}q7 {n(r2.uniform(-3, 3))} 15 {n(r2.uniform(-2, 2))}" fill="none" stroke="#c4a983" stroke-opacity=".55" stroke-width="2.4" stroke-linecap="round"/>'
    guardar('escena-pista-suelo.svg', svg(T, T, marcas))


def rastra():
    """La rastra detrás del Sportsman, en las medidas de su foto (1011 x 594, mirando a la derecha), y la franja peinada.
    L es por dónde avanza el quad en la foto (de la rueda trasera a la delantera) y A, de un lado a otro del eje."""
    L, A = (275, 42), (385, -26)
    eje = (362, 517)                          # centro del eje trasero, en el suelo
    def p(l, a, dy=0):
        return (eje[0] + L[0] * l + A[0] * a, eje[1] + L[1] * l + A[1] * a + dy)
    def pt(q):
        return f'{n(q[0])} {n(q[1])}'
    largo = 6.2                                # lo que mide la franja peinada, en largos del quad
    a0, a1 = -.62, .62
    franja = f'M{pt(p(-1.22, a0))}L{pt(p(-1.22, a1))}L{pt(p(-largo, a1))}L{pt(p(-largo, a0))}z'
    surcos = ''.join(f'M{pt(p(-1.22, a0 + (a1 - a0) * k / 30))}L{pt(p(-largo, a0 + (a1 - a0) * k / 30))}' for k in range(31))
    x0, x1 = p(-largo, 0)[0], p(-1.22, 0)[0]
    body = (f'<defs><linearGradient id="f" gradientUnits="userSpaceOnUse" x1="{n(x0)}" y1="0" x2="{n(x1)}" y2="0">'
            '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".45" stop-color="#fff" stop-opacity=".8"/><stop offset="1" stop-color="#fff"/></linearGradient>'
            f'<mask id="m" maskUnits="userSpaceOnUse" x="{n(x0 - 300)}" y="-400" width="{n(x1 - x0 + 900)}" height="1100"><rect x="{n(x0 - 300)}" y="-400" width="{n(x1 - x0 + 900)}" height="1100" fill="url(#f)"/></mask></defs>'
            f'<g mask="url(#m)"><path d="{franja}" fill="#eadcc4"/><path d="{surcos}" fill="none" stroke="#b89a70" stroke-width="2.2"/></g>')
    # el bastidor: dos barras con sus púas y los tirantes que van al enganche
    acero, luz = '#34322f', '#8d8a84'
    def barra(l, grosor):
        a, b = p(l, a0, -9), p(l, a1, -9)
        puas = ''.join(f'M{pt(p(l, a0 + (a1 - a0) * k / 30, -9))}L{pt(p(l - .05, a0 + (a1 - a0) * k / 30, 3))}' for k in range(31))
        return (f'<path d="{puas}" fill="none" stroke="{acero}" stroke-width="2.6" stroke-linecap="round"/>'
                f'<path d="M{pt(a)}L{pt(b)}" stroke="{acero}" stroke-width="{grosor}" stroke-linecap="round"/>'
                f'<path d="M{n(a[0])} {n(a[1] - grosor * .22)}L{n(b[0])} {n(b[1] - grosor * .22)}" stroke="{luz}" stroke-width="{n(grosor * .22)}" stroke-linecap="round"/>')
    largueros = ''.join(f'M{pt(p(-1.2, a, -9))}L{pt(p(-.86, a, -9))}' for a in (a0, -.2, .2, a1))
    tiro = f'M{pt(p(-.86, -.42, -9))}L{pt(p(-.38, 0, -34))}L{pt(p(-.86, .42, -9))}'
    body += (f'<path d="{tiro}" fill="none" stroke="{acero}" stroke-width="6" stroke-linejoin="round"/>'
             f'<path d="{largueros}" fill="none" stroke="{acero}" stroke-width="7" stroke-linecap="round"/>' + barra(-1.2, 10) + barra(-.86, 10))
    xa, xb = p(-largo, a0)[0] - 10, p(-.3, a1)[0] + 10
    ya, yb = p(-largo, a1)[1] - 30, p(-.8, a0)[1] + 20
    caja = (math.floor(xa), math.floor(ya), math.ceil(xb - xa), math.ceil(yb - ya))
    guardar('rastra.svg', svg(caja[2], caja[3], body, f'{caja[0]} {caja[1]} {caja[2]} {caja[3]}'))
    apuntar('sportsman-r', 'rastra.svg', caja)


# ------------------------------------------------------------------ ganado
def vaca(x, y, s, pelo, sombra, come=False, mira=1):
    """Una vaca de carne vista de lado, con las pezuñas en (x, y). Mira a la izquierda; con mira=-1, a la derecha."""
    cuerpo = 'M26 24C28 19 34 17 40 18C52 20 66 19 78 17C88 16 96 20 97 30L96 44C90 48 86 47 83 46C70 52 50 52 40 47C34 48 28 45 26 40z'
    patas = 'M29 40h9l-1.5 12l.5 12h-6l-.5-12zM82 40l10 1l-2 11l1 12h-6l-1-11l-3-8z'
    patas2 = 'M41 44h7l-1 9l.5 11h-5l-.5-11zM72 44h8l-1.5 9l.5 11h-5l-.5-11z'
    cola = 'M96 22c4 4 5 14 4 24l-2 7c-1-2-2-5-1-9c1-8 0-14-3-18z'
    if come:
        cabeza = 'M36 20C30 20 25 24 21 32L11 50C9 54 7 57 6 60C5 63 8 65 12 64C16 63 19 61 20 57L24 49C28 46 31 44 33 42z'
        extra = f'<path d="M18 43l-9-3l5 7z" fill="{sombra}"/><ellipse cx="9.5" cy="61" rx="3.6" ry="3" fill="#f1e2cf" fill-opacity=".55"/>'
    else:
        cabeza = 'M34 20C28 16 22 13 17 13L13 12C10 12 8 14 7 18L3 30C2 34 4 37 8 37L15 35C19 39 24 42 30 42z'
        extra = (f'<path d="M15 13l7-6l1 8z" fill="{sombra}"/><path d="M12 12q-4-3-2-8" fill="none" stroke="#efe6d4" stroke-width="2.2" stroke-linecap="round"/>'
                 '<ellipse cx="5.5" cy="33" rx="3.8" ry="3.4" fill="#f1e2cf" fill-opacity=".55"/>')
    return (f'<g transform="translate({n(x)} {n(y)}) scale({n(s * mira)} {n(s)}) translate(-50 -64)">'
            f'<path d="{patas2}" fill="{sombra}"/><path d="{cola}" fill="{sombra}"/><path d="{cuerpo}{patas}" fill="{pelo}"/>'
            f'<path d="M40 47C52 52 70 52 83 46C70 48 54 48 40 44z" fill="{sombra}" fill-opacity=".6"/>'
            f'<path d="{cabeza}" fill="{pelo}"/>{extra}</g>')


def paca(x, y, s):
    return (f'<ellipse cx="{n(x)}" cy="{n(y - 15 * s)}" rx="{n(18 * s)}" ry="{n(15 * s)}" fill="#d9b55e"/>'
            f'<ellipse cx="{n(x)}" cy="{n(y - 15 * s)}" rx="{n(11 * s)}" ry="{n(9 * s)}" fill="none" stroke="#bb9440" stroke-width="{n(1.6 * s)}"/>'
            f'<ellipse cx="{n(x)}" cy="{n(y - 15 * s)}" rx="{n(4.5 * s)}" ry="{n(3.6 * s)}" fill="#bb9440"/>')


def ganado():
    rng = random.Random(23)
    arboles = ''
    for x in (90, 150, 610, 700, 760, 1240, 1650, 1705, 2130, 2330):
        arboles += arbol(x, HF, rng.uniform(1, 1.6), rng.choice(['#7f9c70', '#8aa67a']), '#9bb58a')
    # la nave del ganado y el silo
    nave = ''
    for x in (330, 1380):
        nave += (f'<rect x="{x + 132}" y="{HF - 64}" width="24" height="64" rx="3" fill="#cfd4d2"/><path d="M{x + 132} {HF - 62}a12 9 0 0 1 24 0z" fill="#b3bab8"/>'
                 f'<path d="M{x} {HF}v-30l60-20l60 20v30z" fill="#b8644d"/><path d="M{x - 7} {HF - 28}l67-23l67 23v-7l-67-23l-67 23z" fill="#7a4a3c"/>'
                 f'<rect x="{x + 44}" y="{HF - 26}" width="32" height="26" fill="#f1e6d6"/><path d="M{x + 44} {HF - 26}l32 26m0-26l-32 26" stroke="#b8644d" stroke-width="2"/>')
    lejos = (f'<path d="{loma(rng, HF, 44, 92, 420)}" fill="#d3e2c8"/><path d="{loma(rng, HF, 20, 56, 330)}" fill="#bdd3ae"/>'
             + nave + arboles + f'<path d="{loma(rng, HF, 2, 14, 260)}" fill="#a9c596"/>')
    guardar('escena-ganado-lejos.svg', svg(W, HF, lejos))

    # la cerca de postes y alambre, las pacas, el reguero de heno y las vacas que comen de él
    y0 = HOR + 2
    cerca = ''.join(f'<rect x="{i * 96 + 45}" y="{y0 - 26}" width="5" height="28" fill="#8a6a4c"/>' for i in range(W // 96))
    cerca += ''.join(f'<path d="M0 {y0 - yy}H{W}" stroke="#8a6a4c" stroke-opacity=".75" stroke-width="1.2"/>' for yy in (22, 14, 6))
    capas = [('#8a5a3c', '#6d4530'), ('#c79a62', '#a87c49'), ('#5f4333', '#49332a'), ('#a9683f', '#86502f'), ('#e2cfae', '#c4ad86')]
    # el heno echado en el suelo: un reguero fino a lo largo de la cerca y un montón delante del morro de cada vaca que come
    yh = y0 + 26
    heno = ''.join(f'<ellipse cx="{n(i * W / 60 + rng.uniform(-6, 6))}" cy="{n(yh + rng.uniform(-1.5, 1.5))}" rx="{n(rng.uniform(18, 26))}" ry="{n(rng.uniform(1.6, 2.6))}" fill="#dcbb66"/>' for i in range(60))
    def monton(x, y, s):
        return (f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(24 * s)}" ry="{n(6 * s)}" fill="#d9b55e"/><ellipse cx="{n(x - 3 * s)}" cy="{n(y - 3 * s)}" rx="{n(15 * s)}" ry="{n(4.5 * s)}" fill="#e6c877"/>'
                f'<path d="M{n(x - 16 * s)} {n(y - 4 * s)}l-6 -5M{n(x + 2 * s)} {n(y - 7 * s)}l3 -6M{n(x + 14 * s)} {n(y - 4 * s)}l7 -4" stroke="#d9b55e" stroke-width="{n(1.6 * s)}" stroke-linecap="round"/>')
    vacas, montones = [], ''
    for i in range(13):
        x = (i + rng.uniform(.3, .7)) * W / 13
        come = i % 4 != 2
        mira = 1 if rng.random() < .6 else -1
        pelo, sombra = capas[(i * 2) % len(capas)]
        if come:
            s = rng.uniform(.84, 1)
            vacas.append(vaca(x, yh, s, pelo, sombra, True, mira))
            montones += monton(x - mira * 46 * s, yh + 1, s)
        else:
            vacas.insert(0, vaca(x, y0 + rng.uniform(6, 12), rng.uniform(.62, .72), pelo, sombra, False, mira))
    pacas = paca(520, y0 + 14, .9) + paca(556, y0 + 16, 1) + paca(1490, y0 + 15, .95) + paca(2260, y0 + 14, .9) + paca(2294, y0 + 17, 1)
    guardar('escena-ganado-cerca.svg', svg(W, HC, cerca + pacas + heno + montones + ''.join(vacas)))

    # el suelo: prado, con matas de hierba
    r2 = random.Random(3)
    matas = ''
    for i in range(22):
        x, y = r2.uniform(12, T - 12), r2.uniform(14, T - 8)
        c = r2.choice(['#86a86c', '#7c9f63', '#94b47a'])
        matas += f'<path d="M{n(x)} {n(y)}l-3-6M{n(x)} {n(y)}l0-8M{n(x)} {n(y)}l3-5.5" fill="none" stroke="{c}" stroke-opacity=".7" stroke-width="1.7" stroke-linecap="round"/>'
    matas += '<g fill="#9dba82" fill-opacity=".35"><ellipse cx="50" cy="60" rx="34" ry="12"/><ellipse cx="135" cy="140" rx="38" ry="13"/></g>'
    guardar('escena-ganado-suelo.svg', svg(T, T, matas))


def reguero():
    """El heno que va cayendo de la caja del U10, en las medidas de su foto (1040 x 692): montones sueltos por donde ha pasado."""
    rng = random.Random(41)
    L, A, eje = (520, 90), (325, -65), (252, 553)
    ang = math.degrees(math.atan2(L[1], L[0]))
    largo, body = 4.2, ''
    for i in range(46):
        l = -(.42 + (largo - .42) * (i + rng.random()) / 46)
        a = rng.uniform(-.2, .2)
        x, y = eje[0] + L[0] * l + A[0] * a, eje[1] + L[1] * l + A[1] * a
        o = min(1, (largo + l) / 1.6)
        body += (f'<ellipse transform="translate({n(x)} {n(y)}) rotate({n(ang + rng.uniform(-14, 14))})" rx="{n(rng.uniform(26, 52))}" ry="{n(rng.uniform(7, 13))}" '
                 f'fill="{rng.choice(["#dcb95f", "#e6c877", "#d2ad52"])}" fill-opacity="{n(o)}"/>')
    x0, y0 = eje[0] - L[0] * largo - 80, eje[1] - L[1] * largo - 80
    caja = (math.floor(x0), math.floor(y0), math.ceil(eje[0] - L[0] * .3 + 80 - x0), math.ceil(eje[1] + 60 - y0))
    guardar('heno.svg', svg(caja[2], caja[3], body, f'{caja[0]} {caja[1]} {caja[2]} {caja[3]}'))
    apuntar('u10-r', 'heno.svg', caja)


def pino(x, y, s, c1, c2):
    p = f'<rect x="{n(x - 2 * s)}" y="{n(y - 12 * s)}" width="{n(4 * s)}" height="{n(12 * s)}" fill="#6b5645"/>'
    for k, (w, y0, h) in enumerate(((17, 8, 24), (13.5, 22, 22), (10, 36, 20), (6.5, 49, 17))):
        p += f'<path d="M{n(x - w * s)} {n(y - y0 * s)}L{n(x)} {n(y - (y0 + h) * s)}L{n(x + w * s)} {n(y - y0 * s)}z" fill="{c1}"/>'
        p += f'<path d="M{n(x)} {n(y - (y0 + h) * s)}L{n(x + w * s)} {n(y - y0 * s)}H{n(x + w * s * .25)}z" fill="{c2}"/>'
    return p


# ------------------------------------------------------------------ bosque (C5)
def bosque():
    rng = random.Random(31)
    fondo = ''.join(pino((i + rng.uniform(.1, .9)) * W / 70, HF + 2, rng.uniform(.9, 1.5), '#8fa690', '#9fb39f') for i in range(70))
    medio = ''.join(pino((i + rng.uniform(.15, .85)) * W / 38, HF + 3, rng.uniform(1.5, 2.3), rng.choice(['#5f7f66', '#577860', '#688a6c']), '#7b9a7e') for i in range(38))
    lejos = (f'<path d="{loma(rng, HF, 70, 130, 330, False)}" fill="#c9d6d2"/><path d="{loma(rng, HF, 40, 86, 300)}" fill="#b3c6bb"/>' + fondo + medio)
    guardar('escena-bosque-lejos.svg', svg(W, HF, lejos))
    cerca = ''
    for i in range(20):
        x = (i + rng.uniform(.15, .85)) * W / 20
        y = HOR + rng.uniform(8, 44)
        k = i % 4
        if k == 0:      # un tronco caído
            cerca += (f'<rect x="{n(x - 34)}" y="{n(y - 11)}" width="68" height="11" rx="5" fill="#8a6a4c"/><ellipse cx="{n(x + 34)}" cy="{n(y - 5.5)}" rx="4" ry="5.5" fill="#c9a77c"/>'
                      f'<path d="M{n(x - 20)} {n(y - 11)}l-5 -9" stroke="#8a6a4c" stroke-width="3" stroke-linecap="round"/>')
        elif k == 1:    # una piedra con musgo
            cerca += (f'<path d="M{n(x - 20)} {n(y)}l5 -12l12 -7l14 4l8 15z" fill="#9a9c93"/><path d="M{n(x - 15)} {n(y - 12)}l12 -7l14 4l3 6c-10 -4 -20 -3 -29 -3z" fill="#7f9a6a"/>')
        elif k == 2:    # un pino cercano
            cerca += pino(x, y, rng.uniform(2.2, 2.9), '#4f7359', '#63876a')
        else:           # helechos
            hojas = ''.join(f'M{n(x)} {n(y)}q{n(a * 9)} {n(-12)} {n(a * 18)} {n(-(15 - abs(a) * 5))}' for a in (-1.3, -.7, -.1, .6, 1.2))
            cerca += f'<path d="{hojas}" fill="none" stroke="#5f8a5a" stroke-width="2.6" stroke-linecap="round"/>'
    guardar('escena-bosque-cerca.svg', svg(W, HC, cerca))
    r2 = random.Random(8)
    suelo = ''.join(f'<ellipse cx="{n(r2.uniform(30, T - 30))}" cy="{n(r2.uniform(20, T - 20))}" rx="{n(r2.uniform(16, 28))}" ry="{n(r2.uniform(5, 9))}" fill="#8c7352" fill-opacity=".4"/>' for _ in range(4))
    suelo += ''.join(f'<circle cx="{n(r2.uniform(5, T - 5))}" cy="{n(r2.uniform(5, T - 5))}" r="{n(r2.uniform(1, 2))}" fill="#7d6a4c" fill-opacity=".5"/>' for _ in range(14))
    suelo += ''.join(f'<path d="M{n(x)} {n(y)}l-3-6M{n(x)} {n(y)}l0-8M{n(x)} {n(y)}l3-5.5" fill="none" stroke="#7c9963" stroke-opacity=".7" stroke-width="1.7" stroke-linecap="round"/>'
                     for x, y in ((r2.uniform(10, T - 10), r2.uniform(12, T - 6)) for _ in range(8)))
    guardar('escena-bosque-suelo.svg', svg(T, T, suelo))


# ------------------------------------------------------------------ puerto de montaña (450MT)
def puerto():
    rng = random.Random(17)
    picos = ''
    for i in range(9):
        x = (i + rng.uniform(.2, .8)) * W / 9
        h, w = rng.uniform(100, 165), rng.uniform(170, 250)
        picos += f'<path d="M{n(x - w)} {HF}L{n(x - w * .3)} {n(HF - h * .7)}L{n(x)} {n(HF - h)}L{n(x + w * .35)} {n(HF - h * .62)}L{n(x + w)} {HF}z" fill="#aab6c2"/>'
        picos += f'<path d="M{n(x)} {n(HF - h)}L{n(x + w * .35)} {n(HF - h * .62)}L{n(x + w)} {HF}H{n(x + w * .2)}z" fill="#97a5b3"/>'
        picos += (f'<path d="M{n(x - w * .3)} {n(HF - h * .7)}L{n(x)} {n(HF - h)}L{n(x + w * .35)} {n(HF - h * .62)}l{n(-w * .12)} {n(h * .1)}l{n(-w * .1)} {n(-h * .08)}l{n(-w * .12)} {n(h * .12)}'
                  f'l{n(-w * .1)} {n(-h * .1)}l{n(-w * .1)} {n(h * .1)}z" fill="#fff"/>')
    pinos = ''.join(pino((i + rng.uniform(.1, .9)) * W / 30, HF + 2, rng.uniform(.9, 1.5), '#7f9c86', '#90aa96') for i in range(30) if i % 5)
    lejos = picos + f'<path d="{loma(rng, HF, 26, 60, 320)}" fill="#b9cbb4"/>' + pinos + f'<path d="{loma(rng, HF, 4, 20, 260)}" fill="#a3ba9d"/>'
    guardar('escena-puerto-lejos.svg', svg(W, HF, lejos))
    # el quitamiedos, los hitos y las señales de curva
    y0 = HOR + 4
    cerca = ''.join(f'<rect x="{i * 60 + 27}" y="{y0 - 17}" width="5" height="19" fill="#8b9197"/>' for i in range(W // 60))
    cerca += f'<rect x="0" y="{y0 - 20}" width="{W}" height="9" fill="#c9ced3"/><rect x="0" y="{y0 - 17}" width="{W}" height="2.5" fill="#f1f3f5"/><rect x="0" y="{y0 - 12.5}" width="{W}" height="1.5" fill="#9aa1a8"/>'
    for x in (300, 345, 390, 1500, 1545, 1590):
        cerca += (f'<rect x="{x + 13}" y="{y0 - 52}" width="4" height="52" fill="#8b9197"/><rect x="{x}" y="{y0 - 62}" width="30" height="30" rx="2" fill="#1d2a3a"/>'
                  f'<path d="M{x + 9} {y0 - 56}l9 9l-9 9h6l9 -9l-9 -9z" fill="#fff"/>')
    for x in (950, 2100):
        cerca += (f'<rect x="{x + 14}" y="{y0 - 60}" width="4" height="60" fill="#8b9197"/><path d="M{x + 16} {y0 - 84}l19 32h-38z" fill="#fff" stroke="#c8402f" stroke-width="4" stroke-linejoin="round"/>'
                  f'<path d="M{x + 12} {y0 - 58}q8 -4 4 -9t4 -9" fill="none" stroke="#222" stroke-width="2.4"/>')
    guardar('escena-puerto-cerca.svg', svg(W, HC, cerca))
    r2 = random.Random(2)
    suelo = ''.join(f'<circle cx="{n(r2.uniform(3, T - 3))}" cy="{n(r2.uniform(3, T - 3))}" r="{n(r2.uniform(.8, 1.8))}" fill="{r2.choice(["#8d9093", "#c9cbcc", "#7e8184"])}" fill-opacity=".55"/>' for _ in range(40))
    guardar('escena-puerto-suelo.svg', svg(T, T, suelo))


# ------------------------------------------------------------------ sendas de monte (Talaria)
def mata(x, y, s, c1, c2):
    return (f'<ellipse cx="{n(x)}" cy="{n(y - 7 * s)}" rx="{n(15 * s)}" ry="{n(9 * s)}" fill="{c1}"/><ellipse cx="{n(x - 9 * s)}" cy="{n(y - 4 * s)}" rx="{n(9 * s)}" ry="{n(6 * s)}" fill="{c1}"/>'
            f'<ellipse cx="{n(x + 5 * s)}" cy="{n(y - 10 * s)}" rx="{n(8 * s)}" ry="{n(5 * s)}" fill="{c2}"/>')


def senda():
    rng = random.Random(37)
    # monte abierto: lomas una detrás de otra, con la senda que sube por una de ellas, sabinas sueltas y roquedos
    rocas = ''
    for x, w, h in ((260, 150, 52), (1120, 190, 64), (1930, 140, 46)):
        rocas += (f'<path d="M{x} {HF}l{w * .1} {-h * .7}l{w * .2} {-h * .3}l{w * .3} {h * .1}l{w * .2} {h * .3}l{w * .2} {h * .6}z" fill="#c9b9a2"/>'
                  f'<path d="M{x + w * .6} {HF - h * .9}l{w * .2} {h * .3}l{w * .2} {h * .6}h{-w * .3}z" fill="#b3a189"/>')
    sabinas = ''
    for i in range(26):
        x = (i + rng.uniform(.1, .9)) * W / 26
        sabinas += pino(x, HF + 2, rng.uniform(.8, 1.4), '#7f957a', '#93a78d') if i % 3 else mata(x, HF + 2, rng.uniform(1.2, 1.9), '#93a57f', '#a8b894')
    # la senda, clara, que serpentea loma arriba
    sendas = ''
    for x in (620, 1560, 2240):
        sendas += (f'<path d="M{x} {HF}c20 -14 -30 -22 -6 -36s34 -16 14 -30s-24 -14 -8 -24" fill="none" stroke="#efe3cf" stroke-width="7" stroke-linecap="round"/>')
    lejos = (f'<path d="{loma(rng, HF, 76, 132, 420)}" fill="#dfe3d3"/><path d="{loma(rng, HF, 46, 92, 340)}" fill="#cfd8be"/>' + rocas
             + f'<path d="{loma(rng, HF, 22, 58, 300)}" fill="#bccaa6"/>' + sendas + sabinas + f'<path d="{loma(rng, HF, 2, 14, 240)}" fill="#aebf95"/>')
    guardar('escena-senda-lejos.svg', svg(W, HF, lejos))
    # junto a la senda: matas de monte, piedras, hitos de piedras apiladas y los postes que la marcan
    y0 = HOR + 4
    cerca = ''
    for i in range(24):
        x = (i + rng.uniform(.15, .85)) * W / 24
        y = HOR + rng.uniform(8, 46)
        k = i % 6
        if k in (0, 3):
            cerca += mata(x, y, rng.uniform(1.1, 1.8), rng.choice(['#7f9a6a', '#8aa373', '#72905f']), '#a3b88c')
        elif k == 1:
            cerca += f'<path d="M{n(x - 18)} {n(y)}l4 -10l11 -6l13 3l8 13z" fill="#b3a590"/><path d="M{n(x - 3)} {n(y - 16)}l13 3l8 13h-11z" fill="#9c8d77"/>'
        elif k == 2:     # un hito: piedras apiladas
            cerca += ''.join(f'<ellipse cx="{n(x + dx)}" cy="{n(y - dy)}" rx="{rx}" ry="{ry}" fill="{c}"/>' for dx, dy, rx, ry, c in
                             ((0, 4, 13, 5, '#a89a86'), (1, 12, 10, 4.5, '#b8ab97'), (-1, 19, 7.5, 4, '#a89a86'), (0, 25.5, 5, 3.2, '#c4b8a5')))
        elif k == 4:     # el poste de la senda, con su marca blanca y roja y la flecha
            cerca += (f'<rect x="{n(x - 3)}" y="{n(y - 44)}" width="6" height="44" fill="#8a6a4c"/><rect x="{n(x - 3)}" y="{n(y - 40)}" width="6" height="4" fill="#fff"/>'
                      f'<rect x="{n(x - 3)}" y="{n(y - 36)}" width="6" height="4" fill="#c8402f"/><path d="M{n(x - 2)} {n(y - 30)}h26l7 5l-7 5h-26z" fill="#a8845c"/>')
        else:
            hojas = ''.join(f'M{n(x)} {n(y)}q{n(a * 7)} {n(-11)} {n(a * 14)} {n(-(16 - abs(a) * 4))}' for a in (-1.2, -.6, -.1, .5, 1.1))
            cerca += f'<path d="{hojas}" fill="none" stroke="#9c8a4d" stroke-width="2" stroke-linecap="round"/>'
    guardar('escena-senda-cerca.svg', svg(W, HC, cerca))
    # el suelo: tierra clara de senda, con piedras sueltas y hierba a los lados
    r2 = random.Random(6)
    suelo = ''
    for k, y in enumerate((45, 135)):
        a = 6 if k % 2 else -6
        suelo += f'<path d="M0 {y}q45 {a} 90 0t90 0" fill="none" stroke="#b89468" stroke-opacity=".35" stroke-width="2.4" stroke-dasharray="30 9"/>'
    suelo += ''.join(f'<ellipse cx="{n(r2.uniform(5, T - 5))}" cy="{n(r2.uniform(5, T - 5))}" rx="{n(r2.uniform(1.6, 3.6))}" ry="{n(r2.uniform(1.2, 2.4))}" fill="{r2.choice(["#9c8d77", "#b3a590", "#8c7d68"])}" fill-opacity=".6"/>' for _ in range(18))
    suelo += ''.join(f'<path d="M{n(x)} {n(y)}l-3-6M{n(x)} {n(y)}l0-8M{n(x)} {n(y)}l3-5.5" fill="none" stroke="#8aa36c" stroke-opacity=".7" stroke-width="1.7" stroke-linecap="round"/>'
                     for x, y in ((r2.uniform(10, T - 10), r2.uniform(12, T - 6)) for _ in range(7)))
    guardar('escena-senda-suelo.svg', svg(T, T, suelo))


desierto()
pista()
rastra()
ganado()
reguero()
bosque()
puerto()
senda()
