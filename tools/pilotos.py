#!/usr/bin/env python3
"""Sienta a un motorista de verdad en la 450MT, en la Talaria y al volante del RZR de la portada en 3D.

Cada piloto sale de una foto de alguien que va en moto con la misma postura y casi el mismo ángulo que la nuestra, así que las
manos caen en el manillar, la cadera en el asiento y la bota en la estribera. Se recorta por partes (PARTES, puntos sobre la
foto ya volteada y a tamaño de trabajo), se afina el borde con pymatting y se coloca cada parte con su propio tamaño.
La capa `a` va por detrás de la foto de la moto y la `b` por delante.

Salen img/escena/piloto-<moto>-a.webp y -b.webp, y se imprime la caja que hay que poner en COCHES (`pil`) de escena.js.
Las fotos son de la colección gratuita de Adobe Stock, no se guardan en el repo y se llaman <número>.jpg.

Uso: python3 -I tools/pilotos.py <raíz del repo> <carpeta con las fotos> [carpeta para ver cada uno sobre su moto]
Hace falta numpy, opencv, Pillow y pymatting.
"""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from pymatting import estimate_alpha_cf, estimate_foreground_ml

RAIZ, ORIGEN = Path(sys.argv[1]), Path(sys.argv[2])
VER = Path(sys.argv[3]) if len(sys.argv) > 3 else None

# foto: (número, recorte en tanto por uno x0 y0 x1 y1, ancho de trabajo); se voltean para que miren hacia donde va la moto
FOTOS = {
    'cuero': (306191727, (.28, 0, .8, .9), 1700),
    'giro': (306191715, (.3, .18, .75, .82), 1500),
    'campo': (504309920, (.15, 0, .65, 1), 1650),
    'cross': (281281447, (.33, .36, .58, .94), 1419),
}
# parte: (foto, contorno, zonas de dentro que tapaba la otra moto y se rellenan)
PARTES = {
    'mt-tronco': ('cuero', [(492, 215), (505, 165), (530, 125), (575, 95), (620, 80), (665, 85), (705, 105), (735, 135), (747, 158), (752, 190), (755, 218), (754, 300), (746, 330), (730, 347),
        (702, 361), (704, 372), (722, 385), (727, 405), (760, 408), (800, 425), (830, 450), (872, 495), (876, 530), (900, 537), (925, 560), (942, 580), (972, 590), (980, 602), (1015, 605), (1060, 613),
        (1100, 616), (1135, 613), (1150, 640), (1130, 660), (1000, 690), (905, 700), (850, 682), (800, 660), (745, 690), (735, 705), (733, 740), (732, 790), (722, 830), (702, 855), (690, 930), (560, 950),
        (450, 900), (352, 885), (355, 835), (372, 800), (395, 770), (410, 740), (405, 710), (385, 690), (402, 660), (386, 630), (384, 580), (390, 545), (370, 520), (367, 480), (375, 420), (400, 390),
        (430, 372), (480, 367), (505, 378), (515, 350), (524, 342), (508, 320), (497, 270)], []),
    'mt-pierna': ('cuero', [(350, 885), (370, 870), (430, 860), (520, 857), (560, 880), (585, 915), (590, 960), (588, 1030), (572, 1060), (560, 1120), (550, 1200), (540, 1290), (538, 1350),
        (532, 1430), (528, 1470), (535, 1500), (550, 1528), (552, 1540), (540, 1546), (480, 1545), (425, 1535), (420, 1525), (425, 1500), (445, 1480), (452, 1440), (448, 1420), (437, 1410),
        (440, 1330), (432, 1270), (430, 1220), (437, 1150), (430, 1100), (436, 1050), (400, 1018), (370, 980), (350, 950), (342, 910)], []),
    'ta-tronco': ('giro', [(530, 285), (480, 280), (440, 282), (410, 300), (392, 330), (388, 380), (395, 410), (400, 440), (402, 480), (390, 500), (400, 525), (380, 560), (373, 600), (372, 640),
        (470, 660), (560, 690), (610, 650), (607, 610), (622, 580), (618, 540), (620, 510), (650, 490), (700, 470), (735, 420), (720, 385), (700, 355), (685, 325), (660, 308), (630, 298), (590, 330)],
        [[(560, 450), (720, 440), (720, 510), (590, 512), (575, 490)], [(488, 270), (600, 270), (640, 300), (600, 345), (560, 350), (520, 332), (498, 315)]]),
    'ta-mano': ('giro', [(597, 441), (610, 431), (640, 423), (675, 427), (690, 445), (699, 460), (698, 478), (688, 487), (672, 497), (655, 503), (637, 500), (622, 482), (615, 466), (600, 456)], []),
    'ta-casco': ('campo', [(625, 172), (640, 162), (700, 140), (760, 130), (830, 130), (940, 127), (965, 126), (980, 135), (983, 150), (960, 165), (895, 197), (898, 215), (897, 228), (904, 235), (904, 310),
        (918, 318), (940, 335), (963, 368), (958, 385), (945, 400), (930, 440), (915, 450), (900, 445), (842, 428), (826, 475), (700, 475), (670, 440), (672, 384), (658, 384), (600, 355), (592, 320), (595, 290), (610, 230), (635, 195)], []),
    'mx-tronco': ('cross', [(345, 305), (395, 300), (420, 318), (480, 330), (545, 325), (565, 352), (600, 372), (640, 420), (655, 470), (650, 540), (600, 560), (592, 640), (590, 690), (520, 730), (440, 700),
        (360, 680), (303, 688), (312, 655), (290, 570), (290, 500), (262, 498), (215, 492), (180, 480), (165, 425), (165, 385), (200, 350), (255, 308), (300, 303)],
        [[(330, 505), (350, 500), (385, 462), (420, 462), (555, 520), (600, 500), (640, 520), (660, 575), (600, 590), (560, 590), (430, 592), (375, 575), (372, 522), (335, 525)]],
        [[(415, 392), (565, 392), (565, 482), (415, 482)], [(425, 560), (600, 560), (600, 690), (425, 690)]]),
    'mx-brazo': ('cross', [(545, 350), (600, 366), (640, 410), (670, 445), (720, 490), (760, 500), (800, 520), (838, 548), (850, 580), (840, 612), (800, 598), (760, 570), (715, 545), (640, 530), (585, 500), (560, 430)], []),
    'mx-mano': ('cross', [(262, 452), (290, 438), (330, 440), (372, 447), (392, 462), (384, 480), (383, 505), (350, 512), (325, 518), (300, 505), (290, 500), (262, 498), (248, 475)], []),
    'mx-pierna': ('cross', [(325, 668), (400, 690), (470, 705), (540, 700), (520, 730), (490, 780), (478, 850), (455, 905), (415, 955), (408, 990), (380, 1040), (345, 1085), (320, 1180), (318, 1260), (306, 1330),
        (285, 1346), (235, 1335), (208, 1290), (203, 1230), (215, 1170), (232, 1090), (258, 1010), (275, 950), (290, 915), (318, 880), (330, 830), (308, 790), (308, 730)], []),
    'mx-casco': ('cross', [(315, 95), (350, 70), (400, 72), (470, 78), (520, 105), (545, 135), (558, 150), (558, 182), (556, 215), (545, 262), (520, 275), (497, 275), (497, 325), (440, 320), (400, 300), (375, 296), (350, 270),
        (343, 235), (350, 205), (348, 175), (352, 140), (335, 125)], []),
}
# dónde va cada parte en la foto de la moto: (parte, capa, punto de la foto, punto de la moto, escala x, escala y, giro en grados, color)
# color: ((matiz nuevo, cuánto queda de su saturación, saturación de base) o None, saturación, claridad)
MONTAJE = {
    'mt450': [
        ('mt-tronco', 'a', (660, 630), (199, 73), .235, .235, 0, (None, .8, 1.06)),
        ('mt-pierna', 'b', (400, 870), (134, 128), .235, .215, 0, (None, .8, 1.12)),
    ],
    'talaria': [
        ('mx-brazo', 'a', (620, 400), (250, 38), .235, .235, -17, (None, 1, 1.1)),
        ('mx-tronco', 'a', (340, 480), (172, 61), .28, .28, 0, (None, 1, 1.1)),
        ('mx-casco', 'a', (455, 290), (202, 12), -.29, .29, 4, (None, 1, 1.05)),
        ('mx-pierna', 'b', (340, 480), (172, 61), .28, .28, 0, (None, 1, 1.15)),
        ('mx-mano', 'b', (340, 480), (172, 61), .28, .28, 0, (None, 1, 1.1)),
    ],
    'rzr': [
        ('ta-tronco', 'b', (650, 465), (382, 179), .37, .37, 0, ((214, .2, .05), 1, 1.0)),
        ('ta-casco', 'b', (745, 420), (352, 129), .216, .216, 2, (None, .8, 1.0)),
        ('ta-mano', 'b', (650, 463), (406, 153), .33, .33, -20, (None, .6, .95)),
    ],
}


# lo que se ve del conductor por el hueco de la puerta (puntos sobre la foto): lo demás queda detrás de la chapa y de los tubos
HUECO = {
    'rzr': [(258, 145), (262, 100), (285, 60), (325, 42), (372, 34), (395, 52), (420, 90), (438, 122), (452, 146), (462, 156), (420, 160), (393, 166), (377, 180), (363, 190), (340, 184), (300, 172), (272, 158)],
}


def foto(k):
    n, (x0, y0, x1, y1), w = FOTOS[k]
    im = cv2.imread(str(ORIGEN / f'{n}.jpg'))
    H, W = im.shape[:2]
    im = im[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)][:, ::-1]
    return cv2.resize(im, (w, round(im.shape[0] * w / im.shape[1])), interpolation=cv2.INTER_AREA)


def recorta(im, puntos, tapado, letras=()):
    """El trozo de la foto dentro del contorno, con el borde afinado y sin el color del fondo. Devuelve (BGRA, esquina)."""
    p = np.array(puntos, np.int32)
    x0, y0 = p.min(0) - 24
    x1, y1 = p.max(0) + 24
    x0, y0 = max(x0, 0), max(y0, 0)
    c = im[y0:y1, x0:x1].copy()
    m = np.zeros(c.shape[:2], np.uint8)
    cv2.fillPoly(m, [p - (x0, y0)], 255)
    if tapado:
        t = np.zeros_like(m)
        for z in tapado:
            cv2.fillPoly(t, [np.array(z, np.int32) - (x0, y0)], 255)
        c = cv2.inpaint(c, t, 9, cv2.INPAINT_TELEA)
    for z in letras:                             # rótulos blancos de la ropa: fuera
        t2 = np.zeros_like(m)
        cv2.fillPoly(t2, [np.array(z, np.int32) - (x0, y0)], 255)
        hsv = cv2.cvtColor(c, cv2.COLOR_BGR2HSV)
        t2[(hsv[:, :, 1] > 110) | (hsv[:, :, 2] < 90)] = 0
        c = cv2.inpaint(c, cv2.dilate(t2, np.ones((7, 7), np.uint8)), 5, cv2.INPAINT_TELEA)
    nucleo = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    tri = np.full(m.shape, .5)
    tri[cv2.erode(m, nucleo) > 0] = 1
    tri[cv2.dilate(m, nucleo) == 0] = 0
    f = c[:, :, ::-1] / 255.
    a = estimate_alpha_cf(f, tri)
    if tapado:                                   # en lo rellenado no hay borde que buscar
        a = np.where(cv2.dilate(t, nucleo) > 0, cv2.GaussianBlur(m, (0, 0), 1.5) / 255., a)
    a = np.clip((a - .3) / .62, 0, 1)
    fg = estimate_foreground_ml(f, a)
    return np.dstack([fg, a]).astype(np.float32), (x0, y0)


def tine(q, color):
    matiz, sat, claro = color
    hls = cv2.cvtColor(q[:, :, :3].astype(np.float32), cv2.COLOR_RGB2HLS)
    if matiz:                                    # cambia la ropa de color sin tocar sus luces
        hls[:, :, 0] = matiz[0]
        hls[:, :, 2] = np.clip(hls[:, :, 2] * matiz[1] + matiz[2], 0, 1)
    hls[:, :, 2] *= sat
    hls[:, :, 1] = np.clip(1 - (1 - hls[:, :, 1]) ** claro, 0, 1)
    return np.dstack([np.clip(cv2.cvtColor(hls, cv2.COLOR_HLS2RGB), 0, 1), q[:, :, 3]])


fotos = {k: foto(k) for k in FOTOS}
piezas = {k: recorta(fotos[f], *p) for k, (f, *p) in PARTES.items()}
for moto, partes in MONTAJE.items():
    base = Image.open(RAIZ / f'img/intro/{moto}-r.webp').convert('RGBA')
    N = 2 if base.width < 600 else 1             # píxeles de la pieza por cada píxel de la foto del vehículo
    M = 220                                      # sitio alrededor de la foto de la moto
    w, h = (base.width + 2 * M) * N, (base.height + 2 * M) * N
    capas = {k: np.zeros((h, w, 4), np.float32) for k in 'ab'}        # color ya multiplicado por su opacidad
    for nombre, capa, de, a, ex, ey, giro, color in partes:
        q, (ox, oy) = piezas[nombre]
        q = tine(q, color)
        q = np.dstack([q[:, :, :3] * q[:, :, 3:], q[:, :, 3]])
        s = max(abs(ex), abs(ey)) * N
        if s < .7:                               # se reduce antes con media de área para que no salgan dientes
            q = cv2.resize(q, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        else:
            s = 1
        t = np.radians(giro)
        A = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) @ np.diag([ex * N / s, ey * N / s])
        o = np.array([(a[0] + M) * N, (a[1] + M) * N]) - A @ np.array([(de[0] - ox) * s, (de[1] - oy) * s])
        q = cv2.warpAffine(q, np.column_stack([A, o]), (w, h), flags=cv2.INTER_LINEAR)
        capas[capa] = q + capas[capa] * (1 - q[:, :, 3:])
    if moto in HUECO:
        t = np.zeros((h * 4, w * 4), np.uint8)
        cv2.fillPoly(t, [np.int32((np.array(HUECO[moto]) + M) * N * 4)], 255)
        t = cv2.resize(t, (w, h), interpolation=cv2.INTER_AREA)[:, :, None] / 255
        capas = {k: (v * t).astype(np.float32) for k, v in capas.items()}
    ys, xs = np.where(np.maximum(capas['a'][:, :, 3], capas['b'][:, :, 3]) > .01)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    pil = [round(100 * (x0 / N - M) / base.width, 2), round(100 * (y0 / N - M) / base.height, 2), round(100 * (x1 - x0) / N / base.width, 2)]
    print(moto, 'pil:', [float(v) for v in pil], 'tamaño', (x1 - x0, y1 - y0))
    vista = Image.new('RGBA', (w, h), (150, 170, 185, 255))
    for capa in 'ab':
        q = capas[capa]
        rgb = np.where(q[:, :, 3:] > .004, q[:, :, :3] / np.maximum(q[:, :, 3:], .004), 0)
        im = Image.fromarray((np.dstack([np.clip(rgb, 0, 1), q[:, :, 3]]) * 255).round().astype(np.uint8), 'RGBA')
        im.crop((x0, y0, x1, y1)).save(RAIZ / f'img/escena/piloto-{moto}-{capa}.webp', quality=88, method=6)
        vista.alpha_composite(im)
        if capa == 'a':
            u = RAIZ / f'img/intro/{moto}-r-u.webp'
            u = u if u.exists() else RAIZ / f'img/intro/{moto}-r.webp'
            vista.alpha_composite(Image.open(u).convert('RGBA').resize((base.width * N, base.height * N), Image.LANCZOS), (M * N, M * N))
    if VER:
        vista.convert('RGB').crop((M, M, w - M, h - M)).save(VER / f'pil-{moto}.jpg', quality=90)
