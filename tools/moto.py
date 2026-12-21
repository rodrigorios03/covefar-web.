"""Prepara la foto de una moto de radios para la animación: la Talaria Komodo y la CFMOTO 450MT, en tres cuartos.

Uso: python3 -I tools/moto.py <talaria|mt450> <foto recortada> <carpeta del repo>
La foto recortada de la Talaria sale de tools/recortar.py sobre la foto oficial (talariaiberia.eu, «komodo_l3e_4.png»,
2666 × 1774); la de la 450MT es el recorte del menú de cfmoto.es («IMAGEN_MENÚ_450MT.webp», 405 px de ancho), recortado a
la moto y ampliado al doble (808 × 734).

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

QUE, CUT, REPO = sys.argv[1], sys.argv[2], sys.argv[3]
D = os.path.join(REPO, 'img/intro')
K = 12                        # fotogramas de cada neumático, como en tools/rodar.py
# De cada moto, sobre su foto recortada de «base» px de ancho:
#   ruedas: centro y semiejes de la elipse del borde interior de la llanta (lo que gira queda dentro); dark: qué es «oscuro»
#     para contar como quieto (None: todo lo grueso, del color que sea); k: el grosor a partir del cual algo es quieto (los
#     radios, finos, no llegan); R: el radio del neumático, con el que rueda. En una foto pequeña eso no distingue un radio de
#     lo demás, y lo quieto se da a mano: fijo, los polígonos de lo que tapa la rueda, y quita, los de lo quieto que se ve
#     por detrás entre los radios (se borra de la foto y la rueda lo rellena). quieta: de esa rueda solo gira el neumático.
#   gomas: el neumático de cada rueda, que gira aparte (ver banda): «dentro» y «fuera» son dos elipses (cx, cy, rx, ry), el
#     borde de la goma con la llanta y su silueta; tau, cada cuántos grados se repite el dibujo de los tacos; hide, los
#     polígonos de lo que tapa la goma por delante (horquilla, basculante, chasis).
#     ventana: al revés que fijo, los polígonos por los que se ven los radios (todo lo demás de dentro de la llanta está quieto);
#     media: el disco se saca solo de la mitad de abajo de la rueda, que está despejada, y la de arriba es la de abajo girada
#     media vuelta (arriba, entre los radios, se ven la otra barra de la horquilla y la pinza, que girarían con la rueda).
#     como: esa rueda no tiene radios suficientes a la vista para sacar su disco y usa el de la rueda que se diga.
#   rotulos: los que se leen (TL, TR, BR, BL sobre la foto sin voltear), para girarlos en la foto que mira a la izquierda.
#   espejo: la foto recortada mira a la izquierda: se voltea al empezar, los rótulos (medidos ya volteada) se giran en la de
#     la animación y no se saca foto para «Elige catálogo» ni para la portada.
#   hecha: la foto ya es la de la animación (-r): solo se sacan las ruedas, no se rehace ni se voltea.
MOTOS = {
    'talaria': dict(alt='Talaria Komodo L3e', ancho=820, base=1643, mini=420, elige=640,      # la foto entera solo se usa pequeña: en el remolque y en «Elige catálogo»
        ruedas=[dict(c=(1322, 1181), rx=224, ry=284, dark=95, k=7, R=354,         # delantera: el disco de freno, plateado, gira con los radios
                     radios=dict(n=36, buje=0.17, llanta=0.955, freno=dict(tipo='ondas', r0=0.26, r1=0.42, n=12, brazos=6))),
                dict(c=(282, 1096), rx=156, ry=201, dark=None, k=13, R=291,        # trasera: casi todo lo tapan el basculante, la corona y la cadena
                     radios=dict(n=36, buje=0.3, llanta=0.955, cruce=40))],
        gomas=[dict(dentro=(1321, 1173, 256, 308), fuera=(1327, 1163.5, 300, 363.5), tau=13.6,
                    hide=[[(1086, 826), (1100, 818), (1140, 818), (1162, 845), (1180, 890), (1192, 940), (1212, 1000), (1235, 1060), (1150, 1060), (1138, 1000), (1118, 958), (1100, 905), (1086, 870)],
                          [(1150, 760), (1262, 760), (1262, 803), (1240, 810), (1215, 818), (1192, 829), (1172, 842), (1150, 842)]]),
               dict(dentro=(275.5, 1081, 172, 234), fuera=(295, 1080.5, 235, 302.5), tau=16,
                    hide=[[(446, 770), (620, 770), (620, 1106), (520, 1106), (498, 1100), (482, 1100), (478, 1132), (448, 1132), (445, 1100), (430, 1104), (380, 1104), (380, 925), (425, 925), (440, 905), (450, 840)],
                          [(104, 950), (200, 932), (200, 975), (150, 975), (104, 956)]])],
        rotulos=[[(654, 606), (709, 580), (711, 594), (656, 621)], [(875, 880), (947.5, 876), (946, 895), (874, 897.5)]]),      # TALARIA del chasis y KOMODO del cubrecárter
    # CFMOTO 450MT: el recorte del menú de cfmoto.es (405 px, mira a la izquierda), ampliado al doble para medir y girar más fino
    'mt450': dict(alt='CFMOTO 450MT', ancho=820, base=808, mini=420, espejo=True,
        ruedas=[dict(c=(652, 544), rx=100, ry=128, R=165,                      # delantera: quieta la barra de la horquilla de este lado; lo demás gira
                     radios=dict(n=36, buje=0.16, llanta=0.955, freno=dict(tipo='anillo', r0=0.4, r1=0.53, n=30, brazos=5, color=(176, 178, 181))),
                     fijo=[[(530, 384.5), (603.8, 384.5), (609, 422.4), (612, 453.4), (623, 463.8), (628, 488), (634, 512), (640, 532.8), (640, 553.4), (628, 560.3),
                            (603.8, 558.6), (590, 550), (588.3, 532.8), (572.8, 522.4), (559, 501.7), (548.6, 463.8), (530, 455)]]),
                # trasera: el basculante, la corona y la cadena la tapan casi entera; los radios se ven por dos ventanas (abajo y arriba)
                dict(c=(113, 490), rx=62, ry=95.6, R=130.7, radios=dict(n=36, buje=0.22, llanta=0.955),
                     ventana=[[(71.5, 531.2), (93.5, 543), (117, 537), (137.6, 528.2), (173, 522.4), (180.3, 531.2), (173, 551.8), (158.2, 572.4), (137.6, 584.1), (108.2, 585.6), (83.2, 572.4), (70, 551.8)],
                              [(98, 406), (117, 400.3), (143.5, 403.2), (145, 418), (131.8, 422.4), (108.2, 421)]])],
        gomas=[dict(dentro=(652.5, 543.5, 107.5, 136.5), fuera=(654.5, 544, 147.5, 164.6), tau=14,
                    hide=[[(503.8, 360.3), (697, 363.8), (695, 375.9), (676, 384.5), (652, 386.2), (628, 388.6), (607, 393), (605.5, 420.7), (503.8, 424)],
                          [(529, 405), (606, 405), (612, 440), (640, 470), (640, 520), (566, 520), (564.5, 510), (556.5, 473), (537.5, 443), (531, 410)]]),      # el guardabarros y la funda de la horquilla, con su catadióptrico
               dict(dentro=(113, 490, 68, 103), fuera=(131, 488.7, 101, 130.7), tau=14,
                    hide=[[(139, 356), (146.5, 393), (151, 437), (158, 478), (179, 516.5), (208, 518), (234.7, 528), (270, 528), (270, 356)]])],
        rotulos=[[(479.3, 225.4), (515, 233.6), (514, 240.3), (478.6, 231.7)], [(424.3, 255), (470, 268.6), (468.6, 275.7), (423.6, 262.9)]]),      # CFMOTO y 450MT del depósito
}
M = MOTOS[QUE]
NAME, ALT, ANCHO, BASE, RUEDAS = QUE, M['alt'], M['ancho'], M['base'], M['ruedas']

el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
def save(a, name, q=84): Image.fromarray(a).save(os.path.join(D, name), 'WEBP', quality=q, method=6)

def quieto(a, w, f):
    """Lo que tapa la rueda o está quieto detrás de ella: lo que aguanta una apertura mayor que el grosor de un radio."""
    H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    (cx, cy), rx, ry = (w['c'][0] * f, w['c'][1] * f), w['rx'] * f, w['ry'] * f
    dentro = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1.06 ** 2
    if 'fijo' in w or 'ventana' in w:                 # foto pequeña: lo quieto se da a mano, y «quita» es lo quieto de detrás, que se borra
        poli = lambda ps: cv2.fillPoly(np.zeros((H, W), np.uint8), [np.int32(np.round(np.float32(p) * f)) for p in ps], 1).astype(bool) if ps else np.zeros((H, W), bool)
        if 'ventana' in w: return dentro & ~poli(w['ventana']), dentro, np.zeros((H, W), bool)
        return poli(w['fijo']) & dentro, dentro, poli(w.get('quita', [])) & dentro
    solido = a[..., 3] > 127
    if w['dark']: solido &= a[..., :3].max(-1) < w['dark']
    m = cv2.morphologyEx(solido.astype(np.uint8), cv2.MORPH_OPEN, el(int(w['k'] * f) | 1))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 500 * f * f: m[lab == i] = 0
    return cv2.dilate(m, el(int(9 * f) | 1)).astype(bool) & dentro, dentro, np.zeros((H, W), bool)

def disco(a, fijo, w, f, S, dibujada=None):
    """La rueda de frente (un disco de S px) y su versión borrosa. Devuelve también la caja que ocupa en la foto.
    Con «dibujada» (lo que da sintetica) no se saca de la foto: solo se le funde el borde y se hace la borrosa."""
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
    if dibujada is not None: out = dibujada.copy()
    yy, xx = np.mgrid[0:S, 0:S]; r = np.hypot(xx - S / 2 + 0.5, yy - S / 2 + 0.5) / (S / 2)
    out *= np.clip((1 - r) * S / 2 / 1.5, 0, 1)[..., None]
    acc = np.zeros_like(out)
    for t in range(0, 360, 4): acc += giro(out, t)
    def fin(p):
        p = p.copy(); p[..., :3] /= np.maximum(p[..., 3:] / 255, 1e-3)
        return p.clip(0, 255).astype(np.uint8)
    return fin(out), fin(acc / 90), (cx, cy, ra, q)

def sintetica(S, sp, ss=4):
    """La rueda que gira, dibujada de frente en vez de sacada de la foto: un disco de S px con el color premultiplicado.
    De la foto no sale una rueda limpia: la horquilla, la pinza o el basculante tapan parte, y lo que se rellena copiando
    de otros ángulos deja el disco de freno partido y restos entre los radios, que al girar dan vueltas. Dibujada, es
    idéntica a cada paso de radio. sp: n radios, que van del ala del buje (radio «buje») a la llanta (radio «llanta»),
    cruzados («cruce»: los grados entre su agujero del buje y el de la llanta), la mitad en cada ala y la de detrás más
    oscura; freno: el disco de freno, de pétalos («ondas») o un anillo taladrado, con su araña. Radios en partes del disco."""
    N = S * ss; c = N / 2 - 0.5; R = N / 2
    img = np.zeros((N, N, 4), np.float32)
    def over(col, mask):                                  # pinta col (rgb) con cobertura mask (0-1) encima
        a = mask[..., None]; img[..., :3] = img[..., :3] * (1 - a) + np.float32(col) * a; img[..., 3:] = img[..., 3:] * (1 - a) + 255 * a
    def lienzo(): return np.zeros((N, N), np.uint8)
    def P(r, deg): t = np.radians(deg); return (c + R * r * np.cos(t), c + R * r * np.sin(t))
    def pt(p): return (int(round(p[0] * 16)), int(round(p[1] * 16)))
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); rr = np.hypot(xx - c, yy - c) / R; th = np.degrees(np.arctan2(yy - c, xx - c))
    fr = sp.get('freno')
    if fr:
        m = lienzo(); r0, r1 = fr['r0'], fr['r1']
        if fr['tipo'] == 'ondas':                          # disco de pétalos: el borde de fuera ondula
            n = fr.get('n', 12); edge = r1 - fr.get('onda', 0.035) * (1 + np.cos(np.radians(th * n))) / 2
            ring = ((rr < edge) & (rr > r0 + 0.02 * (1 + np.cos(np.radians(th * n + 180))) / 2)).astype(np.uint8) * 255
            m = ring
            for k in range(n):                             # ventanas ovaladas
                p = P((r0 + r1) / 2 - 0.01, k * 360 / n + 180 / n)
                cv2.ellipse(m, pt(p), (int(R * (r1 - r0) * 0.18 * 16), int(R * (r1 - r0) * 0.085 * 16)), k * 360 / n + 180 / n + 90 + 35, 0, 360, 0, -1, cv2.LINE_AA, 4)
        else:                                              # anillo taladrado
            m = ((rr < r1) & (rr > r0)).astype(np.uint8) * 255
            n = fr.get('n', 36)
            for k in range(n):
                for j, (q, off) in enumerate(((0.3, 0), (0.7, 0.5))):
                    cv2.circle(m, pt(P(r0 + (r1 - r0) * q, (k + off) * 360 / n)), int(R * (r1 - r0) * 0.085 * 16), 0, -1, cv2.LINE_AA, 4)
        m = cv2.GaussianBlur(m, (0, 0), ss * 0.35).astype(np.float32) / 255
        shade = 0.86 + 0.14 * np.cos(np.radians(th - fr.get('luz', -60)))       # el acero brilla más de un lado; al girar se nota poco
        col = np.float32(fr.get('color', (158, 160, 163)))
        img[..., :3] = img[..., :3] * (1 - m[..., None]) + (col[None, None] * shade[..., None]) * m[..., None]; img[..., 3] = img[..., 3] * (1 - m) + 255 * m
        # la araña que lo une al buje
        m = lienzo(); na = fr.get('brazos', 6)
        for k in range(na):
            a0 = k * 360 / na + fr.get('giro', 0)
            cv2.fillPoly(m, [np.int32([pt(P(sp['buje'] * 0.9, a0 - 22)), pt(P(r0 + 0.012, a0 + 8)), pt(P(r0 + 0.012, a0 + 20)), pt(P(sp['buje'] * 0.9, a0 + 12))])], 255, cv2.LINE_AA, 4)
        over(fr.get('arana', (34, 35, 37)), cv2.GaussianBlur(m, (0, 0), ss * 0.35).astype(np.float32) / 255)
    # el buje
    hb = sp['buje']
    over((26, 27, 29), np.clip((hb * 1.12 - rr) * R / ss, 0, 1))
    over((58, 60, 63), np.clip((0.012 - np.abs(rr - hb * 1.0)) * R / ss, 0, 1) * 0.9)
    over((12, 12, 13), np.clip((hb * 0.55 - rr) * R / ss, 0, 1))
    # los radios: los del ala de detrás primero, más oscuros
    n, x, rim = sp['n'], sp.get('cruce', 60), sp['llanta']
    wl = sp.get('grosor', 0.011)
    for lado in (1, 0):
        base = lienzo(); luz = lienzo(); nip = lienzo()
        for i in range(n):
            if i % 2 != lado: continue
            s = 1 if (i // 2) % 2 == 0 else -1
            a, b = P(hb, i * 360 / n + s * x), P(rim, i * 360 / n)
            cv2.line(base, pt(a), pt(b), 255, max(1, int(round(R * wl))), cv2.LINE_AA, 4)
            cv2.line(luz, pt(a), pt(b), 255, max(1, int(round(R * wl * 0.45))), cv2.LINE_AA, 4)
            cv2.line(nip, pt((b[0] + (a[0] - b[0]) * 0.085, b[1] + (a[1] - b[1]) * 0.085)), pt(b), 255, max(1, int(round(R * wl * 1.9))), cv2.LINE_AA, 4)
        k = 0.78 if lado else 1.0
        over(np.float32(sp.get('sombra', (96, 99, 104))) * k, base.astype(np.float32) / 255)
        over(np.float32(sp.get('color', (224, 226, 230))) * k, luz.astype(np.float32) / 255)
        over(np.float32((150, 152, 156)) * k, nip.astype(np.float32) / 255)
        over(np.float32((205, 207, 210)) * k, cv2.erode(nip, np.ones((ss, ss), np.uint8)).astype(np.float32) / 255 * 0.7)
    pre = img.copy(); pre[..., :3] *= pre[..., 3:] / 255
    out = cv2.resize(pre, (S, S), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(out, (0, 0), sp.get('suave', 0.45))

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

def banda(a, g, f):
    """El neumático de una moto: la franja entre dos elipses. Cada punto de la goma es (ángulo, sitio entre las dos elipses);
    girar la rueda es correr el ángulo, y como los tacos se repiten cada tau bastan K pasos, cada uno fundiendo dos copias
    (una adelantada y otra atrasada un taco) para que el bucle cierre. Devuelve (caja, fotogramas, borroso)."""
    H, W = a.shape[:2]
    e1, e2 = np.float32(g['dentro']) * f, np.float32(g['fuera']) * f; tau = np.radians(g['tau'])
    x0, x1 = max(0, int(e2[0] - e2[2]) - 2), min(W, int(e2[0] + e2[2]) + 3); y0, y1 = max(0, int(e2[1] - e2[3]) - 2), min(H, int(e2[1] + e2[3]) + 3)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    elipse = lambda s: [e1[i] + (e2[i] - e1[i]) * s for i in range(4)]
    def fuera(s): cx, cy, rx, ry = elipse(s); return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 > 1
    lo, hi = np.zeros_like(xx), np.ones_like(xx)
    for _ in range(16):                                    # entre qué dos elipses cae cada píxel
        mid = (lo + hi) / 2; o = fuera(mid); lo, hi = np.where(o, mid, lo), np.where(o, hi, mid)
    s = (lo + hi) / 2; m = fuera(0.0) & ~fuera(1.0)
    cx, cy, rx, ry = elipse(s); th = np.arctan2((yy - cy) / ry, (xx - cx) / rx)
    free = np.ones((H, W), np.float32)                     # lo que tapa la rueda por delante ni se pinta ni se copia
    for poly in g.get('hide', []): cv2.fillPoly(free, [np.int32(np.round(np.float32(poly) * f))], 0)
    free = cv2.GaussianBlur(cv2.erode(free, np.ones((3, 3), np.uint8)), (0, 0), 1.0)
    src = a.astype(np.float32); here = src[y0:y1, x0:x1]; libre = free[y0:y1, x0:x1]
    solida = lambda al: np.clip((al - 150) / 80, 0, 1)      # la sombra del suelo no es goma
    def look(t):
        sx, sy = (cx + rx * np.cos(t)).astype(np.float32), (cy + ry * np.sin(t)).astype(np.float32)
        px = cv2.remap(src, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        return px[..., :3], solida(px[..., 3]) * cv2.remap(free, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    borde = cv2.GaussianBlur(cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 0.7)
    alpha = borde * m * solida(here[..., 3]) * libre
    def paint(shifts, weights):
        acc = np.zeros(here.shape[:2] + (3,), np.float32); tot = np.zeros(here.shape[:2], np.float32)
        for sft, w in zip(shifts, weights):
            c, v = look(th - sft); acc += c * (v * w)[..., None]; tot += v * w
        keep = np.clip(tot / 0.25, 0, 1)[..., None]                       # donde no hay de dónde copiar, se queda la foto
        return np.dstack([acc / np.maximum(tot, 1e-4)[..., None] * keep + here[..., :3] * (1 - keep), alpha * 255]).clip(0, 255).astype(np.uint8)
    frames = [paint([k / K * tau, k / K * tau - tau], [1 - k / K, k / K]) if k else paint([0.0], [1.0]) for k in range(K)]
    sh = np.linspace(-tau, tau, 30)
    ys, xs = np.nonzero(alpha > 0.02); bx = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)        # se recorta a lo que se pinta
    corta = lambda im: im[bx[1]:bx[3], bx[0]:bx[2]]
    return (x0 + bx[0], y0 + bx[1], x0 + bx[2], y0 + bx[3]), [corta(fr) for fr in frames], corta(paint(sh, 1 - np.abs(sh) / tau * 0.7))

a = np.array(Image.open(CUT).convert('RGBA'))
f = a.shape[1] / BASE
if M.get('espejo'):
    a = np.ascontiguousarray(a[:, ::-1])
    for quad in M.get('rotulos', []): a = girar_rotulo(a, [(x * f, y * f) for x, y in quad])
if not M.get('hecha'): a = suaviza(a)
H0, W0 = a.shape[:2]; alto = round(H0 * ANCHO / W0)
chico = lambda img, ancho=ANCHO: img if ancho == W0 else np.array(Image.fromarray(img).resize((ancho, round(H0 * ancho / W0)), Image.LANCZOS))

hueco, ruedas, discos = np.zeros((H0, W0), np.float32), [], []
for w in RUEDAS:
    if w.get('quieta'): continue
    i = len(ruedas) + 1
    fijo, dentro, quita = quieto(a, w, f)
    S = 440 if 'radios' in w else int(min(300, max(160, w['ry'] * f * 1.07 * 2 * ANCHO / W0))) // 2 * 2
    arriba = dentro & (np.mgrid[0:H0, 0:W0][0] < w['c'][1] * f) if w.get('media') else False
    d, borroso, (cx, cy, ra, q) = disco(a, fijo | quita | arriba, w, f, S, sintetica(S, w['radios']) if 'radios' in w else None)
    if 'como' in w: d, borroso = discos[w['como']]
    discos.append((d, borroso))
    save(d, f'{NAME}-w{i}.webp', 80); save(borroso, f'{NAME}-w{i}s.webp', 60)
    hueco = np.maximum(hueco, (dentro & ~fijo).astype(np.float32))
    ruedas.append({'l': round((cx - ra) / W0 * 100, 2), 't': round((cy - ra) / H0 * 100, 2), 'w': round(2 * ra / W0 * 100, 2), 'sx': round(q, 3), 'r': round(w['R'] * f / W0, 4)})
sin = a.copy(); sin[..., 3] = (sin[..., 3] * (1 - cv2.GaussianBlur(hueco, (0, 0), 1.0 * f))).astype(np.uint8)       # la foto sin lo que gira

# los neumáticos, sobre la foto al tamaño de la animación: una tira de K fotogramas por rueda, que va encima de la foto
gomas, ch = [], chico(a)
for i, (g, w) in enumerate(zip(M.get('gomas', []), RUEDAS), 1):
    (x0, y0, x1, y1), frames, fast = banda(ch, g, ANCHO / BASE)
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    strip = np.zeros((y1 - y0, (x1 - x0) * K, 4), np.uint8)
    for n, fr in enumerate(frames): strip[:, n * (x1 - x0):(n + 1) * (x1 - x0)] = fr
    save(strip, f'{NAME}-t{i}.webp', 80); save(fast, f'{NAME}-t{i}s.webp', 70)
    gomas.append({'l': round(x0 / ANCHO * 100, 2), 't': round(y0 / alto * 100, 2), 'w': round((x1 - x0) / ANCHO * 100, 2), 'h': round((y1 - y0) / alto * 100, 2),
                  'k': K, 'tau': g['tau'], 'r': round(w['R'] / BASE, 4)})

save(chico(sin), f'{NAME}-r-u.webp', 78)
meta = json.load(open(os.path.join(REPO, 'data/intro.json'), encoding='utf-8'))
if not M.get('hecha'):
    save(chico(a, M['mini']), f'{NAME}-r.webp', 80)
    g = Image.fromarray(a).resize((320, round(H0 * 320 / W0)), Image.LANCZOS); gw, gh = g.size
    g.resize((max(8, gw // 14), gh), Image.BILINEAR).resize((round(gw * 1.25), gh), Image.BILINEAR).save(os.path.join(D, f'{NAME}-r-b.webp'), 'WEBP', quality=40, method=6)
if not M.get('hecha') and not M.get('espejo'):
    def espejo(img):
        m = np.ascontiguousarray(img[:, ::-1])
        for (tl, tr, br, bl) in M.get('rotulos', []):
            m = girar_rotulo(m, [(W0 - 1 - x * f, y * f) for x, y in (tr, tl, bl, br)])
        return m
    save(chico(espejo(a), M['elige']), f'{NAME}.webp', 80); save(chico(espejo(sin)), f'{NAME}-u.webp', 78)
    meta[NAME] = {'w': ANCHO, 'h': alto, 'alt': ALT}
meta[NAME + '-r'] = {'w': ANCHO, 'h': alto, 'alt': ALT, 'wheels': ruedas, **({'treads': gomas} if gomas else {}), 'under': True}
json.dump(meta, open(os.path.join(REPO, 'data/intro.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', NAME, ANCHO, alto, ruedas, gomas)
