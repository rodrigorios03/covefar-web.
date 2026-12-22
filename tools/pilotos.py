#!/usr/bin/env python3
"""Sienta a un piloto de verdad en la 450MT, la Talaria y los dos quads, y al volante del RZR y del U10 de la portada en 3D.

Cada piloto sale de una foto de alguien que va en moto con la misma postura y casi el mismo ángulo que la nuestra, así que las
manos caen en el manillar, la cadera en el asiento y la bota en la estribera. Se recorta por partes (PARTES, puntos sobre la
foto ya volteada, si toca, y a tamaño de trabajo), se afina el borde con pymatting y se coloca cada parte con su propio tamaño.
La capa `a` va por detrás de la foto de la moto y la `b` por delante.

Salen img/escena/piloto-<moto>-a.webp y -b.webp, y se imprime la caja que hay que poner en COCHES (`pil`) de escena.js.
Las fotos de motos son de la colección gratuita de Adobe Stock y se llaman <número>.jpg. Las de los quads son oficiales de
CFMOTO (cfmoto.es), recortadas y ampliadas ×4 con tools/ampliar.py: `cforce-1000.png` es «CFORCE 1000 Touring Features_01»,
caja 400,180,800,740; `cforce-625.png`, de la que solo se usa el casco, «CFORCE 625 Touring», caja 380,240,740,760. No van en el repo.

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

# foto: (número, recorte en tanto por uno x0 y0 x1 y1, ancho de trabajo[, se voltea para que mire hacia donde va la moto, por cuánto
# se multiplican los puntos de PARTES[, cuánto se corren después]])
FOTOS = {
    'cuero': (306191727, (.28, 0, .8, .9), 1700),
    'giro': (306191715, (.3, .18, .75, .82), 1500),
    'campo': (504309920, (.15, 0, .65, 1), 1650),
    'arena': (427461730, (.38, 0, .94, 1), 2375, False, 1.25),
    'duna': ('cforce-1000', (0, 0, 1, 1), 1600, False, 1.6, (0, -120)),
    'roca': ('cforce-625', (0, 0, 1, 1), 1440, False, 1.04),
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
    'ka-tronco': ('arena', [(808, 330), (805, 250), (825, 195), (855, 172), (900, 150), (960, 140), (1020, 148), (1075, 180), (1140, 225), (1200, 270), (1228, 302), (1130, 288), (1118, 330), (1085, 395), (1118, 392),
        (1128, 430), (1112, 470), (1085, 515), (1050, 505), (1000, 470), (985, 480), (994, 520), (1000, 560), (995, 660), (965, 780), (945, 800), (940, 860), (660, 860), (655, 800), (668, 730), (668, 650), (674, 600), (682, 520), (695, 460), (715, 420),
        (745, 395), (800, 385), (850, 378), (855, 360), (820, 345)], [[(675, 560), (820, 530), (900, 555), (1005, 565), (1005, 655), (960, 657), (800, 642), (675, 628)]]),
    'ka-hombro': ('arena', [(735, 430), (770, 400), (820, 390), (870, 410), (888, 450), (880, 500), (845, 545), (800, 580), (760, 625), (710, 620), (690, 585), (692, 530), (705, 480)], []),
    'ka-brazo': ('arena', [(692, 560), (715, 525), (760, 508), (800, 520), (850, 545), (940, 565), (1000, 570), (1022, 572), (1020, 636), (990, 655), (900, 650), (800, 640), (720, 625), (693, 600)], []),
    'ka-mano': ('arena', [(1000, 575), (1030, 560), (1070, 550), (1105, 560), (1130, 600), (1137, 640), (1125, 668), (1080, 660), (1040, 652), (1010, 638)], []),
    'ka-lejos': ('arena', [(960, 680), (1005, 640), (1030, 690), (1055, 750), (1130, 805), (1220, 865), (1250, 880), (1240, 925), (1190, 895), (1090, 890), (1010, 835), (950, 800)], []),
    'ka-pierna': ('arena', [(660, 830), (720, 800), (830, 805), (940, 850), (1040, 910), (1100, 960), (1132, 1030), (1135, 1080), (1110, 1108), (1060, 1130), (990, 1165), (940, 1185), (900, 1215), (850, 1245), (800, 1275), (770, 1290), (755, 1320),
        (745, 1360), (752, 1440), (745, 1475), (700, 1475), (640, 1430), (600, 1385), (580, 1340), (568, 1300), (590, 1265), (640, 1230), (660, 1210), (700, 1195), (735, 1140), (790, 1085), (805, 1060), (760, 1035), (715, 1010), (680, 970), (660, 900)], []),
    'du-tronco': ('duna', [(515, 239), (529, 237), (545, 216), (550, 195), (562, 170), (584, 142), (601, 131), (640, 130), (680, 142), (711, 162), (734, 187), (759, 217), (791, 253), (790, 264), (783, 261), (773, 249), (749, 246), (749, 267), (738, 285), (726, 310), (718, 320), (710, 350), (698, 380),
        (691, 394), (699, 420), (702, 440), (698, 470), (690, 505), (678, 530), (674, 560), (682, 590), (695, 611), (718, 646), (753, 681), (757, 697), (757, 711), (735, 726), (700, 710), (650, 683), (611, 653), (596, 635), (587, 605), (585, 590), (593, 580),
        (592, 545), (594, 520), (569, 554), (544, 589), (535, 611), (538, 650), (546, 682), (620, 780), (600, 815), (510, 815), (460, 850), (395, 808), (300, 900), (200, 850), (232, 740), (238, 690), (234, 670), (233, 610), (233, 560), (233, 546), (242, 516), (253, 500), (282, 471), (302, 436),
        (322, 411), (347, 381), (372, 353), (401, 327), (431, 307), (466, 299), (511, 294), (511, 284), (496, 265), (499, 256)],
        [[(368, 480), (420, 480), (480, 520), (482, 585), (530, 660), (505, 665), (440, 592), (385, 565)], [(462, 650), (545, 650), (605, 715), (630, 790), (565, 805), (520, 725), (466, 725)]]),
    'du-cuerpo': ('duna', [(691, 394), (699, 420), (702, 440), (698, 470), (690, 505), (678, 530), (674, 560), (682, 590), (695, 611), (718, 646), (753, 681), (757, 697), (757, 711), (735, 726), (700, 710), (650, 683), (611, 653), (596, 635), (587, 605), (585, 590), (593, 580),
        (592, 545), (594, 520), (569, 554), (544, 589), (535, 611), (538, 650), (546, 682), (620, 780), (600, 815), (510, 815), (460, 850), (395, 808), (300, 900), (200, 850), (232, 740), (238, 690), (234, 670), (233, 610), (233, 560), (233, 546), (242, 516), (253, 500), (282, 471), (302, 436),
        (322, 411), (347, 381), (372, 353), (401, 327), (431, 307), (466, 299), (511, 294), (540, 300), (600, 380)],      # el mismo, sin casco
        [[(368, 480), (420, 480), (480, 520), (482, 585), (530, 660), (505, 665), (440, 592), (385, 565)], [(462, 650), (545, 650), (605, 715), (630, 790), (565, 805), (520, 725), (466, 725)]]),
    'du-pierna': ('duna', [(232, 700), (330, 700), (375, 760), (385, 840), (330, 875), (295, 900), (290, 950), (262, 1000), (250, 1060), (235, 1120), (230, 1190), (218, 1250), (212, 1310), (190, 1330), (135, 1312), (130, 1290), (160, 1240),
        (165, 1180), (148, 1130), (155, 1050), (170, 1000), (168, 930), (180, 870), (200, 810), (225, 780)], []),
    'du-mano': ('duna', [(355, 660), (385, 645), (430, 660), (462, 680), (464, 725), (430, 738), (385, 735), (352, 695)], []),
    'ro-tronco': ('roca', [(450, 420), (500, 440), (715, 470), (760, 480), (820, 525), (880, 580), (890, 640), (850, 690), (800, 705), (760, 700), (720, 740), (690, 810), (665, 850), (640, 900), (560, 960), (450, 1010), (330, 1040), (200, 1045), (210, 900),
        (200, 870), (150, 780), (140, 700), (165, 650), (230, 580), (300, 490), (380, 440)], [[(195, 885), (285, 850), (360, 840), (440, 800), (570, 810), (590, 900), (470, 1020), (330, 1045), (195, 1050)]]),
    'ro-casco': ('roca', [(445, 330), (443, 280), (465, 200), (500, 150), (560, 132), (630, 135), (690, 165), (730, 220), (750, 300), (748, 360), (735, 430), (715, 480), (660, 545), (590, 565), (540, 540), (480, 460), (455, 400)], []),
}
# dónde va cada parte en la foto de la moto: (parte, capa, punto de la foto, punto de la moto, escala x, escala y, giro en grados, color)
# color: ((matiz nuevo, cuánto queda de su saturación, saturación de base) o None, saturación, claridad)
MONTAJE = {
    'mt450': [
        ('mt-tronco', 'a', (660, 630), (199, 73), .235, .235, 0, (None, .8, 1.06)),
        ('mt-pierna', 'b', (400, 870), (134, 128), .235, .215, 0, (None, .8, 1.12)),
    ],
    'talaria': [
        ('ka-lejos', 'a', (1245, 900), (302, 66), .36, .36, 3, (None, 1, 1.1)),
        ('ka-tronco', 'a', (700, 1000), (145, 125), .25, .3, 0, (None, 1, 1.05)),
        ('ka-pierna', 'b', (700, 1000), (145, 125), .2, .3, 0, (None, 1, 1.05)),
        ('ka-hombro', 'b', (800, 440), (170, -43), .3, .3, 26, (None, 1, 1.05)),
        ('ka-brazo', 'b', (1040, 610), (172, 58), .3, .3, 60, (None, 1, 1.05)),
        ('ka-mano', 'b', (1070, 610), (178, 60), .3, .3, 20, (None, .25, 1)),
        ('ka-mano', 'b', (1070, 610), (306, 64), -.26, .26, 0, (None, .25, .9)),
    ],
    'c5': [
        ('du-tronco', 'a', (410, 690), (320, 34), .6, .59, -3.7, (None, 1, 1)),
        ('du-pierna', 'b', (410, 690), (320, 34), .6, .59, -3.7, (None, 1, 1)),
        ('du-mano', 'b', (410, 690), (320, 34), .6, .6, -3.7, (None, 1, 1)),
    ],
    'sportsman': [
        ('du-cuerpo', 'a', (410, 690), (388, 64), .54, .54, -2, (None, .12, .9)),
        ('ro-casco', 'a', (590, 520), (482, -112), .45, .405, 4, (None, 1, 1)),
        ('du-pierna', 'b', (410, 690), (388, 64), .54, .54, -2, (None, .12, .9)),
        ('du-mano', 'b', (410, 690), (388, 64), .54, .54, -2, (None, .1, .55)),
    ],
    'u10': [
        ('du-tronco', 'b', (645, 210), (437, 134), .27, .27, 0, (None, .12, .78)),
    ],
    'rzr': [
        ('ta-tronco', 'b', (650, 465), (382, 179), .37, .37, 0, ((214, .2, .05), 1, 1.0)),
        ('ta-casco', 'b', (745, 420), (352, 129), .216, .216, 2, (None, .8, 1.0)),
        ('ta-mano', 'b', (650, 463), (406, 153), .33, .33, -20, (None, .6, .95)),
    ],
}


# lo que se ve del conductor por el hueco de la puerta (puntos sobre la foto): lo demás queda detrás de la chapa y de los tubos
HUECO = {
    'u10': [(331, 48), (448, 44), (493, 149), (457, 150), (451, 157), (451, 219), (455, 251), (384, 170), (325, 95)],      # detrás del volante: entre la red de la puerta, el espejo y el montante
    'rzr': [(258, 145), (262, 100), (285, 60), (325, 42), (372, 34), (395, 52), (420, 90), (438, 122), (452, 146), (462, 156), (420, 160), (393, 166), (377, 180), (363, 190), (340, 184), (300, 172), (272, 158)],
}


def foto(k):
    """La foto a tamaño de trabajo, y cuánto se multiplican y se corren los puntos de PARTES para caer en ella."""
    n, (x0, y0, x1, y1), w, espejo, k, corre = (FOTOS[k] + (True, 1, (0, 0))[len(FOTOS[k]) - 3:])
    im = cv2.imread(str(next(ORIGEN.glob(f'{n}.*'))))
    H, W = im.shape[:2]
    im = im[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)]
    if espejo:
        im = im[:, ::-1]
    return cv2.resize(im, (w, round(im.shape[0] * w / im.shape[1])), interpolation=cv2.INTER_AREA), k, np.array(corre)


def rellena(c, zona):
    """Lo que tapaba un brazo se rellena de arriba abajo, columna a columna, y se le deja el grano de la foto: con inpaint salía una mancha."""
    v = c.astype(np.float32)
    lisa = cv2.GaussianBlur(v, (0, 0), 2.5)
    azar = np.random.default_rng(1)
    for x in np.where(zona.any(0))[0]:
        ys = np.where(zona[:, x])[0]
        a, b = max(ys[0] - 3, 0), min(ys[-1] + 3, len(c) - 1)
        t = np.clip((np.arange(a, b) - a) / (b - a) * 2.2, 0, 1)[:, None]
        t = t * t * (3 - 2 * t)
        v[a:b, x] = lisa[a, x] * (1 - t) + lisa[b, x] * t + azar.normal(0, 2.5, (b - a, 1))
    return v.clip(0, 255).astype(np.uint8)


def limpia_borde(fg, a, ancho):
    """El filo del recorte guarda la luz naranja de la arena: se le pone el color de lo que tiene justo dentro."""
    dentro = cv2.erode((a > .95).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * ancho + 1,) * 2))
    _, cual = cv2.distanceTransformWithLabels(1 - dentro, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.where(dentro > 0)
    n = np.zeros((cual.max() + 1, 3), fg.dtype)
    n[cual[ys, xs]] = fg[ys, xs]
    b = cv2.GaussianBlur((dentro == 0).astype(np.float32), (0, 0), 1.5)[:, :, None]
    q = cv2.GaussianBlur(n[cual], (0, 0), 1.2)
    return fg * (1 - b) + q * b


def recorta(foto, puntos, tapado, letras=(), columnas=False, filo=0):
    """El trozo de la foto dentro del contorno, con el borde afinado y sin el color del fondo. Devuelve (BGRA, esquina)."""
    im, k, corre = foto
    en = lambda z: np.int32(np.array(z) * k + corre)
    p = en(puntos)
    x0, y0 = p.min(0) - 24
    x1, y1 = np.minimum(p.max(0) + 24, im.shape[1::-1])
    x0, y0 = max(x0, 0), max(y0, 0)
    c = im[y0:y1, x0:x1].copy()
    m = np.zeros(c.shape[:2], np.uint8)
    cv2.fillPoly(m, [p - (x0, y0)], 255)
    if tapado:
        t = np.zeros_like(m)
        for z in tapado:
            cv2.fillPoly(t, [en(z) - (x0, y0)], 255)
        c = rellena(c, t) if columnas else cv2.inpaint(c, t, 9, cv2.INPAINT_TELEA)
    for z in letras:                             # rótulos blancos de la ropa: fuera
        t2 = np.zeros_like(m)
        cv2.fillPoly(t2, [en(z) - (x0, y0)], 255)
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
    if filo:
        fg = limpia_borde(fg, a, filo)
    return np.dstack([fg, a]).astype(np.float32), (x0, y0), k, corre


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
piezas = {k: recorta(fotos[f], *p, columnas=k == 'ka-tronco', filo=14 if f == 'arena' else 0) for k, (f, *p) in PARTES.items()}
for moto, partes in MONTAJE.items():
    base = Image.open(RAIZ / f'img/intro/{moto}-r.webp').convert('RGBA')
    N = 4 if base.width < 600 else 2             # píxeles de la pieza por cada píxel de la foto del vehículo
    M = 420                                      # sitio alrededor de la foto de la moto
    w, h = (base.width + 2 * M) * N, (base.height + 2 * M) * N
    capas = {k: np.zeros((h, w, 4), np.float32) for k in 'ab'}        # color ya multiplicado por su opacidad
    for nombre, capa, de, a, ex, ey, giro, color in partes:
        q, (ox, oy), k, corre = piezas[nombre]
        de, ex, ey = np.array(de) * k + corre, ex / k, ey / k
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
        if q[:, :, 3].max() > .01:                # las capas vacías no se guardan
            im.crop((x0, y0, x1, y1)).save(RAIZ / f'img/escena/piloto-{moto}-{capa}.webp', quality=88, method=6)
        vista.alpha_composite(im)
        if capa == 'a':
            u = RAIZ / f'img/intro/{moto}-r-u.webp'
            u = u if u.exists() else RAIZ / f'img/intro/{moto}-r.webp'
            vista.alpha_composite(Image.open(u).convert('RGBA').resize((base.width * N, base.height * N), Image.LANCZOS), (M * N, M * N))
    if VER:
        vista.convert('RGB').save(VER / f'pil-{moto}.jpg', quality=90)
