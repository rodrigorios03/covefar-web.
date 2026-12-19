"""Prepara la foto de una moto de radios para la animación: la Talaria Komodo en tres cuartos.

Uso: python3 -I tools/moto.py <foto recortada.png> <carpeta del repo>
La foto recortada sale de tools/recortar.py sobre la foto oficial (talariaiberia.eu, «komodo_l3e_4.png», 2666 × 1774).

En un coche o un quad la rueda es un disco opaco que se pinta encima de la foto y se gira (tools/rodar.py). En una moto
no vale: la rueda es de radios, se ve a través de ella, y la tapan la horquilla o el basculante. Aquí se hace al revés:
  - de la foto se quita lo que gira (los radios y el disco de freno, lo que queda dentro de la llanta) y se deja lo que
    está quieto y lo tapa, que es todo lo grueso: la horquilla, el buje, el basculante, la cadena y su guía;
  - la rueda que gira va DEBAJO de la foto («under» en data/intro.json). Donde algo quieto la tapaba se rellena con lo
    que hay en ese mismo radio a otros ángulos, para que al girar no aparezca la horquilla dando vueltas.
La llanta y el neumático se quedan quietos: son negros y redondos, no se nota, y así nada baila si la elipse no es exacta.

La foto oficial ya mira a la derecha, así que la de la animación (-r) es la foto tal cual. La que mira a la izquierda
(«Elige catálogo» y la portada del catálogo) es su espejo, con los dos rótulos que se leen vueltos a girar.
"""
import json, os, sys
import cv2, numpy as np
from PIL import Image

CUT, REPO = sys.argv[1], sys.argv[2]
NAME, ALT, ANCHO = 'talaria', 'Talaria Komodo L3e', 820
MINI, ELIGE = 420, 640        # la foto entera solo se usa pequeña: subida al remolque (-r) y en «Elige catálogo» (la que mira a la izquierda)
D = os.path.join(REPO, 'img/intro')
# Sobre la foto recortada, de 1643 px de ancho. Cada rueda: centro y semiejes de la elipse del borde interior de la llanta
# (lo que gira queda dentro); dark: qué es «oscuro» para contar como quieto (None: todo lo grueso, del color que sea);
# k: el grosor a partir del cual algo es quieto (los radios, plateados, no cuentan como oscuros: ahí basta 7 y entra el latiguillo);
# R: el radio del neumático, con el que rueda.
BASE = 1643
RUEDAS = [dict(c=(1322, 1181), rx=224, ry=284, dark=95, k=7, R=354),        # delantera: el disco de freno, plateado, gira con los radios
          dict(c=(282, 1096), rx=156, ry=201, dark=None, k=13, R=291)]       # trasera: casi todo lo tapan el basculante, la corona y la cadena
# rótulos que se leen (TL, TR, BR, BL sobre la foto sin voltear): TALARIA del chasis y KOMODO del cubrecárter
ROTULOS = [[(654, 606), (709, 580), (711, 594), (656, 621)], [(875, 880), (947.5, 876), (946, 895), (874, 897.5)]]

el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
def save(a, name, q=84): Image.fromarray(a).save(os.path.join(D, name), 'WEBP', quality=q, method=6)

def quieto(a, w, f):
    """Lo que tapa la rueda o está quieto detrás de ella: lo que aguanta una apertura mayor que el grosor de un radio."""
    H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    (cx, cy), rx, ry = (w['c'][0] * f, w['c'][1] * f), w['rx'] * f, w['ry'] * f
    dentro = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1.06 ** 2
    solido = a[..., 3] > 127
    if w['dark']: solido &= a[..., :3].max(-1) < w['dark']
    m = cv2.morphologyEx(solido.astype(np.uint8), cv2.MORPH_OPEN, el(int(w['k'] * f) | 1))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 500 * f * f: m[lab == i] = 0
    return cv2.dilate(m, el(int(9 * f) | 1)).astype(bool) & dentro, dentro

def disco(a, fijo, w, f, S):
    """La rueda de frente (un disco de S px) y su versión borrosa. Devuelve también la caja que ocupa en la foto."""
    (cx, cy), q, ra = (w['c'][0] * f, w['c'][1] * f), w['rx'] / w['ry'], w['ry'] * f * 1.07
    k = 2 * ra / S
    M = np.float32([[k * q, 0, cx - S / 2 * k * q], [0, k, cy - S / 2 * k]])            # del disco a la foto
    warp = lambda src, inter: cv2.warpAffine(src, M, (S, S), flags=inter | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT)
    pre = a.astype(np.float32); pre[..., :3] *= pre[..., 3:] / 255                        # color premultiplicado, para girar y mezclar sin halos
    d = warp(pre, cv2.INTER_AREA if k > 1 else cv2.INTER_CUBIC); o = warp(fijo.astype(np.float32), cv2.INTER_LINEAR)
    out, falta = d.copy(), o > 0.3
    giro = lambda img, t: cv2.warpAffine(img, cv2.getRotationMatrix2D((S / 2 - 0.5, S / 2 - 0.5), t, 1), (S, S), flags=cv2.INTER_LINEAR)
    for t in [s * g for g in range(180, 0, -15) for s in (1, -1)]:           # lo más parecido es lo de enfrente; luego, cada 15 grados
        if not falta.any(): break
        dr, orr = giro(d, t), giro(o, t)
        ok = falta & (orr < 0.05)
        out[ok] = dr[ok]; falta &= ~ok
    yy, xx = np.mgrid[0:S, 0:S]; r = np.hypot(xx - S / 2 + 0.5, yy - S / 2 + 0.5) / (S / 2)
    out *= np.clip((1 - r) * S / 2 / 1.5, 0, 1)[..., None]
    acc = np.zeros_like(out)
    for t in range(0, 360, 4): acc += giro(out, t)
    def fin(p):
        p = p.copy(); p[..., :3] /= np.maximum(p[..., 3:] / 255, 1e-3)
        return p.clip(0, 255).astype(np.uint8)
    return fin(out), fin(acc / 90), (cx, cy, ra, q)

def girar_rotulo(a, quad):
    q = np.float32(quad); w = int(max(q[1][0] - q[0][0], q[2][0] - q[3][0]) * 4); h = int(max(q[3][1] - q[0][1], q[2][1] - q[1][1]) * 4)
    rect = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    patch = cv2.warpPerspective(a, cv2.getPerspectiveTransform(q, rect), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)[:, ::-1]
    back = cv2.warpPerspective(np.ascontiguousarray(patch), cv2.getPerspectiveTransform(rect, q), (a.shape[1], a.shape[0]), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    m = np.zeros(a.shape[:2], np.uint8); cv2.fillConvexPoly(m, np.int32(np.round(q)), 255)
    m = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8)), (3, 3), 0)[..., None] / 255.0
    out = (a * (1 - m) + back * m).astype(np.uint8); out[..., 3] = a[..., 3]
    return out

def suaviza(a):
    """La sombra del suelo viene cortada en seco por el borde de la foto: se funde hacia abajo y hacia los lados."""
    H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.clip((H - 1 - yy) / (H * 0.05), 0, 1) * np.clip(xx / (W * 0.06), 0, 1) * np.clip((W - 1 - xx) / (W * 0.06), 0, 1)
    al = a[..., 3].astype(np.float32); a = a.copy(); a[..., 3] = np.where(al < 235, al * g, al).astype(np.uint8)
    return a

a = suaviza(np.array(Image.open(CUT).convert('RGBA')))
f = a.shape[1] / BASE
H0, W0 = a.shape[:2]; alto = round(H0 * ANCHO / W0)
chico = lambda img, ancho=ANCHO: np.array(Image.fromarray(img).resize((ancho, round(H0 * ancho / W0)), Image.LANCZOS))

hueco, ruedas = np.zeros((H0, W0), np.float32), []
for i, w in enumerate(RUEDAS, 1):
    fijo, dentro = quieto(a, w, f)
    S = int(min(300, max(160, w['ry'] * f * 1.07 * 2 * ANCHO / W0))) // 2 * 2
    d, borroso, (cx, cy, ra, q) = disco(a, fijo, w, f, S)
    save(d, f'{NAME}-w{i}.webp', 80); save(borroso, f'{NAME}-w{i}s.webp', 60)
    hueco = np.maximum(hueco, (dentro & ~fijo).astype(np.float32))
    ruedas.append({'l': round((cx - ra) / W0 * 100, 2), 't': round((cy - ra) / H0 * 100, 2), 'w': round(2 * ra / W0 * 100, 2), 'sx': round(q, 3), 'r': round(w['R'] * f / W0, 4)})
sin = a.copy(); sin[..., 3] = (sin[..., 3] * (1 - cv2.GaussianBlur(hueco, (0, 0), 1.0 * f))).astype(np.uint8)       # la foto sin lo que gira

save(chico(a, MINI), f'{NAME}-r.webp', 80); save(chico(sin), f'{NAME}-r-u.webp', 78)
g = Image.fromarray(a).resize((320, round(H0 * 320 / W0)), Image.LANCZOS); gw, gh = g.size
g.resize((max(8, gw // 14), gh), Image.BILINEAR).resize((round(gw * 1.25), gh), Image.BILINEAR).save(os.path.join(D, f'{NAME}-r-b.webp'), 'WEBP', quality=40, method=6)
def espejo(img):
    m = np.ascontiguousarray(img[:, ::-1])
    for (tl, tr, br, bl) in ROTULOS:
        m = girar_rotulo(m, [(W0 - 1 - x * f, y * f) for x, y in (tr, tl, bl, br)])
    return m
save(chico(espejo(a), ELIGE), f'{NAME}.webp', 80); save(chico(espejo(sin)), f'{NAME}-u.webp', 78)

meta = json.load(open(os.path.join(REPO, 'data/intro.json'), encoding='utf-8'))
meta[NAME] = {'w': ANCHO, 'h': alto, 'alt': ALT}
meta[NAME + '-r'] = {'w': ANCHO, 'h': alto, 'alt': ALT, 'wheels': ruedas, 'under': True}
json.dump(meta, open(os.path.join(REPO, 'data/intro.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', ANCHO, alto, ruedas)
