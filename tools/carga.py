"""El vídeo del remolque: los seis modelos se suben solos y se quedan cargados.

Uso: python3 tools/carga.py CARPETA_DEL_SITIO CARPETA_DEL_MATERIAL

En la carpeta del material hacen falta:
  S0, S2, S4 y S6.png   la misma foto (2048x1152) con el remolque vacío y con dos, cuatro y seis vehículos
  c1, c2 y c3.mp4       tres tomas de 4 s con la cámara fija: cada una va de una foto a la siguiente
  V.jpg                 la foto del remolque vacío, ampliada por arriba y por abajo (1152x2048), para el móvil

Las tomas vienen a 768 líneas. De ellas solo se usa lo que se mueve (los vehículos, su sombra y el polvo); todo lo que está
quieto sale de las fotos, que son más nítidas. En cada toma suben dos: aquí se separan y cada uno lleva su propio tiempo, para
que entren de uno en uno, seguidos y a compás (CADA). Las dos motos acaban en paralelo, dentro del piso (paralelo()).
Saca img/intro/toma-remolque.mp4 (720), -hd.mp4 (1080), -alto.mp4 (vertical), los carteles .webp y -alto.webp (vacío) y
-fin.webp y -alto-fin.webp (cargado), que se ven si el navegador no deja reproducir el vídeo.
"""
import os
import subprocess
import sys

import cv2
import numpy as np

SITIO, MAT = sys.argv[1], sys.argv[2]
SAL = os.path.join(SITIO, 'img/intro')
W, H, FPS = 1920, 1080, 27          # a 27 imágenes por segundo van un poco más vivos que en la toma (24)
AW, AH = 720, 1280
CADA = 23                           # imágenes entre la entrada de uno y la del siguiente
# en qué imagen de su toma aparece cada uno, por orden de subida
ENTRADA = (2, 24, 3, 37, 6, 46)
# por dónde se parten los dos vehículos de cada toma: imagen y posición (en 640 de ancho)
CORTE = (((23, 0), (24, 50), (32, 97), (40, 157), (48, 210), (56, 261), (64, 311), (72, 350), (80, 378), (90, 397)),
         ((35, 0), (36, 60), (40, 70), (48, 96), (56, 135), (64, 164), (72, 187), (80, 202), (90, 211)),
         ((44, 0), (45, 45), (48, 50), (56, 68), (64, 83), (72, 98), (80, 108), (88, 113), (96, 117)))
FUNDE = 12                          # imágenes en que lo recién aparcado pasa de la toma a la foto
QUIETO = 30                         # imágenes finales con todo cargado


def foto(n, tam=(W, H)):
    return cv2.resize(cv2.imread(os.path.join(MAT, n)), tam, interpolation=cv2.INTER_AREA)


def rotulo(f):
    """Borra las letras sin sentido que la foto trae en el frente del remolque."""
    x, y, w, h = 1418, 646, 66, 60
    z = f[y:y + h, x:x + w]
    liso = cv2.GaussianBlur(cv2.morphologyEx(z, cv2.MORPH_CLOSE, np.ones((21, 13), 'u1')), (0, 0), 3)
    m = np.zeros((h, w), 'f4')
    m[5:-5, 6:-6] = 1
    f[y:y + h, x:x + w] = mezcla(z, liso, cv2.GaussianBlur(m, (0, 0), 2))
    return f


def limpia(f):
    """Los bordes, que la toma no llega a cubrir, fuera."""
    return cv2.resize(f[9:H - 9, 16:W - 16], (W, H), interpolation=cv2.INTER_CUBIC)


def suave(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def toma(k, base):
    """Las imágenes de una toma, encajadas y con el color de las fotos."""
    v = cv2.VideoCapture(os.path.join(MAT, 'c%d.mp4' % k))
    x = []
    while True:
        ok, f = v.read()
        if not ok:
            break
        x.append(f)
    # el vídeo es la foto a 768 de alto, recortada por los lados
    esc = H / 768.0
    m = np.float32([[esc, 0, (W - 1344 * esc) / 2 + 0.6 * esc], [0, esc, 0]])
    ref = cv2.warpAffine(x[0], m, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    dif = (base.reshape(-1, 3).mean(0) - ref.reshape(-1, 3).mean(0))
    return x, m, dif


def movido(f, ref):
    """Cuánto hay de vídeo en cada punto, a un cuarto del tamaño: lo que ha cambiado desde que empezó la toma."""
    d = cv2.absdiff(f, ref).max(2).astype('f4')
    d = cv2.GaussianBlur(d, (0, 0), 1.6)
    a = np.clip((d - 5) / 9, 0, 1)
    a = cv2.dilate(a, np.ones((7, 7), 'u1'))
    return cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 1.6)


def mezcla(a, b, m):
    m = cv2.merge([m] * 3)
    return cv2.convertScaleAbs(a.astype('f4') * (1 - m) + b.astype('f4') * m)


def silueta(a, b, lo=9, hi=24):
    """Lo que cambia de una imagen a otra, recortado justo, sin el margen de alrededor."""
    d = cv2.GaussianBlur(cv2.absdiff(a, b).max(2).astype('f4'), (0, 0), 0.7)
    m = cv2.morphologyEx(np.clip((d - lo) / (hi - lo), 0, 1), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), 'u1'))


def bulto(m, hasta=W, abajo=H):
    """De una silueta, solo el vehículo: la mancha más grande a la izquierda de `hasta` y por encima de `abajo`, con lo que la toca y sin agujeros."""
    u = (m > 0.4).astype('u1')
    u[:, hasta:] = 0
    u[abajo:] = u[:150] = 0             # por arriba, solo copas de pino
    j = cv2.morphologyEx(u, cv2.MORPH_CLOSE, np.ones((11, 11), 'u1'))
    c, et, da, _ = cv2.connectedComponentsWithStats(j)
    if c < 2:
        return None, 0
    b = 1 + int(np.argmax(da[1:, 4]))
    if da[b, 4] < 400:
        return None, 0
    j = (et == b).astype('u1')
    x, y, w, _, _ = da[b]
    for q in range(1, c):                           # los espejos y lo que haya suelto justo encima
        if q != b and da[q, 0] >= x - 8 and da[q, 0] + da[q, 2] <= x + w + 8 and y - 48 < da[q, 1] < y + 40 and da[q, 4] < 400:
            j[et == q] = 1
    co, _ = cv2.findContours(j, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    lleno = cv2.drawContours(np.zeros((H, W), 'u1'), co, -1, 1, -1)
    dentro = cv2.erode(lleno, np.ones((7, 7), 'u1'))
    return np.maximum(m * cv2.dilate(j, np.ones((5, 5), 'u1')), cv2.GaussianBlur(dentro.astype('f4'), (0, 0), 1)), int(da[b, 0] + da[b, 2])


# lo que se corre cada moto respecto a la foto, y cuánto crece al quedar más cerca
MT, TAL = (16.0, -0.5, 1.0), (13.6, 10.5, 1.03)


def corre(img, dx, dy, z, borde=cv2.BORDER_REPLICATE):
    if not (dx or dy):
        return img
    return cv2.warpAffine(img, np.float32([[z, 0, 274 * (1 - z) + dx], [0, z, 395 * (1 - z) + dy]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=borde)


def paralelo(s2, s4, s6):
    """La foto con todo cargado, con las dos motos una al lado de la otra y las dos bien dentro del piso."""
    x, y = (np.arange(W, dtype='f4')[None] - 130) * 2.2, (np.arange(H, dtype='f4')[:, None] - 170) * 2.2
    m = silueta(s6, s4)
    m[:, :200] = m[:, 480:] = 0
    m[:170] = m[420:] = 0
    parte = np.where(y < 202, 537, np.where(y < 286, 499, 488))
    izq = np.clip((parte - x) / 2.2 + 0.5, 0, 1).astype('f4')

    def ruedas(y0, *es):        # por debajo del motor solo cuentan las ruedas, no el piso que se ve entre ellas
        u = np.zeros((H, W), 'f4')
        for cx, cy, a, b in es:
            u = np.maximum(u, np.clip((1 - np.sqrt(((x - cx) / a) ** 2 + ((y - cy) / b) ** 2)) * a / 2.2 + 0.5, 0, 1))
        return np.maximum(np.clip((y0 - y) / 8, 0, 1), u).astype('f4')

    def hueco(x0, x1, y0):
        return 1 - (np.clip((x - x0) / 4, 0, 1) * np.clip((x1 - x) / 4, 0, 1) * np.clip((y - y0) / 4, 0, 1)).astype('f4')

    tal = m * izq * hueco(352, 408, 424) * ruedas(455, (310, 414, 43, 86), (450, 424, 46, 92))
    mt = m * (1 - izq) * hueco(586, 648, 468) * ruedas(462, (541, 438, 46, 84), (682, 452, 35, 93))
    c5 = silueta(s4, s2)
    c5[:, 520:] = 0

    def sombra(f, *ps):
        u = np.zeros((H, W), 'f4')
        for px, py in ps:
            cv2.ellipse(u, (int(140 + px / 2.2), int(170 + py / 2.2)), (24, 4), 7, 0, 360, 1, -1)
        return cv2.convertScaleAbs(f * (1 - 0.62 * cv2.GaussianBlur(u, (0, 0), 4)[..., None]))

    f = mezcla(sombra(s4, (575, 519), (717, 543)), corre(s6, *MT), corre(mt, *MT, cv2.BORDER_CONSTANT))
    f = mezcla(sombra(f, (346, 520), (482, 537)), corre(s6, *TAL), np.clip(corre(tal, *TAL, cv2.BORDER_CONSTANT), 0, 1))
    return mezcla(f, s4, c5), c5


def salida(nombre, w, h, crf):
    orden = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', str(FPS), '-i', '-',
             '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', os.path.join(SAL, nombre)]
    return subprocess.Popen(orden, stdin=subprocess.PIPE)


def manda(p, f):
    p.stdin.write(cv2.cvtColor(f, cv2.COLOR_BGR2RGB).tobytes())


def vertical():
    """La foto alta encajada con la apaisada: dónde cae, y el paso de color de una a otra."""
    v = cv2.imread(os.path.join(MAT, 'V.jpg'))
    s = foto('S0.png', (1152, 648))
    g = lambda x: cv2.GaussianBlur(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (0, 0), 1)
    m = np.float32([[1, 0, 0], [0, 1, 690], [0, 0, 1]])
    p = cv2.matchTemplate(g(v), g(s)[240:560, 60:1090], cv2.TM_CCOEFF_NORMED)
    _, val, _, q = cv2.minMaxLoc(p)
    m[0, 2], m[1, 2] = q[0] - 60, q[1] - 240
    zona = np.zeros(v.shape[:2], 'u1')
    zona[int(m[1, 2]) + 180:int(m[1, 2]) + 600] = 255
    c, m = cv2.findTransformECC(g(s), g(v), m, cv2.MOTION_HOMOGRAPHY, (3, 200, 1e-6), zona, 5)
    print('vertical: parecido %.3f, encaje %.4f' % (val, c), m.round(4).tolist())
    return v, m


def main():
    S = [rotulo(foto(n + '.png')) for n in ('S0', 'S2', 'S4', 'S6')]
    T = [toma(k + 1, S[k]) for k in range(3)]
    n = len(T[0][0])
    S[3], c5 = paralelo(S[1], S[2], S[3])
    refs = [cv2.GaussianBlur(t[0][2], (0, 0), 0.6) for t in T]
    nitidas = [cv2.warpAffine(t[0][2], t[1], (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) for t in T]
    # en qué imagen del montaje cae la primera de la toma de cada uno
    sale = [8 + CADA * i - e for i, e in enumerate(ENTRADA)]
    total = max(sale) + n + QUIETO
    # lo que cada foto añade a la anterior, para cuando los dos están ya quietos
    quieto = [cv2.resize(movido(S[k + 1], S[k]), (W, H)) for k in range(3)]
    xs = np.arange(W, dtype='f4')[None]
    suaves = {}

    TOPE = ((W, 700), (950, 560), (480, 424))       # hasta dónde pueden llegar los de cada toma: más allá está lo ya aparcado o el remolque

    def capa(i, f):
        """El vehículo i en la imagen f de su toma: la imagen, el recorte con su sombra y su polvo, y el recorte justo."""
        k, segundo = i // 2, i % 2
        t = T[k]
        if (k, f) not in suaves:
            a = np.max([movido(t[0][q], refs[k]) for q in range(max(3, f - 1), min(n, f + 2))], axis=0)
            g = cv2.warpAffine(t[0][f], t[1], (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
            fina = silueta(g, nitidas[k], *((14, 30) if k == 2 else (26, 46)))      # el polvo de un coche no es coche
            dif = cv2.GaussianBlur(cv2.absdiff(g, nitidas[k]).max(2).astype('f4'), (0, 0), 2)
            g = cv2.addWeighted(g, 1.45, cv2.GaussianBlur(g, (0, 0), 1.7), -0.45, 0)
            suaves[k, f] = rotulo(cv2.add(g, np.append(t[2], 0))), cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR), fina, dif
        g, a, fina, dif = suaves[k, f]
        c = np.interp(f, *zip(*CORTE[k])) * 3
        parte = np.clip((c - xs) / 6 + 0.5, 0, 1) if c else np.zeros_like(xs)
        parte = parte if segundo else 1 - parte
        ancho = np.clip((c - xs) / 70 + 0.5, 0, 1) if c else np.zeros_like(xs)
        ancho = ancho if segundo else 1 - ancho       # para el polvo y la sombra, un corte que no se note
        fina, dcha = bulto((fina * parte).astype('f4'), *TOPE[k])
        if fina is None:
            return None
        a = (a * ancho * np.clip((dcha + 45 - xs) / 30, 0, 1)).astype('f4')
        if k == 2:                                  # las motos: se van corriendo a su sitio mientras ruedan por el piso
            ini, fin, sitio = (62, 100, TAL) if segundo else (30, 82, MT)
            q = suave((f - ini) / float(fin - ini))
            a = a * (1 - min(1, q * 4))
            if f > (80 if segundo else 58):         # ya en el piso, nada por debajo de las ruedas: se movería el borde del remolque
                x0, y0, x1, y1 = (274.5, 396.8, 334.5, 404.4) if segundo else (375.5, 407.7, 443.6, 417.7)
                fina = fina * np.clip(y0 + (xs - x0) * (y1 - y0) / (x1 - x0) - np.arange(H, dtype='f4')[:, None] + 0.5, 0, 1)
            m = (sitio[0] * q, sitio[1] * q, 1 + (sitio[2] - 1) * q)
            dif = corre(dif, *m)
            g, fina = corre(g, *m), np.clip(corre(fina, *m, cv2.BORDER_CONSTANT), 0, 1)
        return g, a, fina, dif

    # la vertical: todo es la foto alta; encima, los vehículos, llevados a su sitio y a su luz
    v, m = vertical()
    mv = np.diag([AW / 1152.0, AH / 2048.0, 1]).astype('f4')
    s0 = S[0]
    aS = m @ np.diag([1152.0 / W, 648.0 / H, 1]).astype('f4')           # de la apaisada a la alta
    vS = cv2.warpPerspective(v, np.linalg.inv(aS), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    luz = cv2.GaussianBlur(cv2.resize(vS, (240, 135)).astype('f4') + 4, (0, 0), 7) / cv2.GaussianBlur(cv2.resize(s0, (240, 135)).astype('f4') + 4, (0, 0), 7)
    luz = cv2.resize(np.clip(luz, 0.6, 1.6), (W, H))

    hd, sd, al = salida('toma-remolque-hd.mp4', W, H, 23), salida('toma-remolque.mp4', 1280, 720, 22), salida('toma-remolque-alto.mp4', AW, AH, 22)
    # en la vertical el fondo no es el mismo píxel a píxel: solo cuenta la franja por donde pasan los vehículos
    yy = np.arange(H // 2, dtype='f4')[:, None] * 2
    zona = np.clip((yy - 166) / 18, 0, 1) * np.clip((660 - yy) / 40, 0, 1)
    aparcado = [silueta(S[k + 1], S[k]) for k in range(3)]
    for k in range(3):
        aparcado[k] = np.maximum(aparcado[k], bulto(aparcado[k])[0])
    for i in range(total):
        base = S[0]
        vivos = {}
        q = [suave((i - max(sale[2 * k:2 * k + 2]) - (n - 1 - FUNDE)) / float(FUNDE)) for k in range(3)]
        for v2 in range(6):
            f = i - sale[v2]
            if f >= 3 and q[v2 // 2] < 1:
                vivos[v2] = capa(v2, min(n - 1, f))
        # primero, sombras y polvo; encima, los vehículos, del que está más lejos al que está más cerca, que tapa a los demás
        for v2 in range(6):
            if vivos.get(v2):
                base = mezcla(base, vivos[v2][0], vivos[v2][1])
            if v2 % 2 and q[v2 // 2]:
                base = mezcla(base, S[v2 // 2 + 1], quieto[v2 // 2] * q[v2 // 2])
        for v2 in (4, 5, 3, 2, 1, 0):
            if vivos.get(v2):
                g, _, fina, dif = vivos[v2]
                if v2 < 5 and vivos.get(v2 + 1):    # donde se cruza con el de detrás manda el que se distingue más del fondo
                    fina = fina * (1 - np.clip((vivos[v2 + 1][3] * vivos[v2 + 1][2] - dif - 8) / 20, 0, 1))
                base = mezcla(base, g, fina)
            if v2 in (5, 2, 0) and q[v2 // 2]:
                base = mezcla(base, S[v2 // 2 + 1], aparcado[v2 // 2] * q[v2 // 2])
        for clave in [c for c in suaves if c[1] < i - max(sale[2 * c[0]:2 * c[0] + 2]) - 1 and c[1] < n - 1]:
            del suaves[clave]
        ancha = limpia(base)
        manda(hd, ancha)
        manda(sd, cv2.resize(ancha, (1280, 720), interpolation=cv2.INTER_AREA))
        # vertical: qué hay encima del remolque vacío
        d = cv2.resize(cv2.absdiff(base, s0).max(2), (W // 2, H // 2), interpolation=cv2.INTER_AREA).astype('f4')
        d = np.clip((cv2.GaussianBlur(d, (0, 0), 1.2) - 9) / 12, 0, 1) * zona
        d = cv2.GaussianBlur(cv2.dilate(d, np.ones((3, 3), 'u1')), (0, 0), 1)
        lado = mezcla(vS, np.clip(base.astype('f4') * luz, 0, 255), cv2.resize(d, (W, H)))
        # la cámara empieza cerca de la rampa y se abre hasta que cabe todo
        z = suave((i - 10) / 72.0)
        an = 0.64 + 0.348 * z                                           # parte del ancho que se ve
        cx, cy = 0.011 + an / 2, 0.462 + (0.5 - 0.462) * z
        cam = np.float32([[AW / (1152 * an), 0, AW * (0.5 - cx / an)], [0, AH / (2048 * an), AH * (0.5 - cy / an)], [0, 0, 1]])
        alto = cv2.warpPerspective(v, cam, (AW, AH), flags=cv2.INTER_AREA if an > .99 else cv2.INTER_CUBIC)
        borde = np.zeros((H, W), 'f4')
        borde[8:-8, :] = 1
        t2 = cam @ aS
        enc = cv2.warpPerspective(lado, t2, (AW, AH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        mk = cv2.warpPerspective(cv2.resize(d, (W, H)) * borde, t2, (AW, AH), flags=cv2.INTER_LINEAR)
        alto = mezcla(alto, enc, mk)
        manda(al, alto)
        if i in (0, total - 1):
            q = '' if i == 0 else '-fin'
            cv2.imwrite(os.path.join(SAL, 'toma-remolque%s.webp' % q), ancha, [cv2.IMWRITE_WEBP_QUALITY, 80])
            cv2.imwrite(os.path.join(SAL, 'toma-remolque-alto%s.webp' % q), alto, [cv2.IMWRITE_WEBP_QUALITY, 80])
    for p in (hd, sd, al):
        p.stdin.close()
        p.wait()
    print(total, 'imágenes,', round(total / FPS, 1), 's')


main()
