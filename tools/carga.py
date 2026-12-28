"""El vídeo del remolque: los seis modelos se suben solos y se quedan cargados.

Uso: python3 tools/carga.py CARPETA_DEL_SITIO CARPETA_DEL_MATERIAL

En la carpeta del material hacen falta:
  S0, S2, S4 y S6.png   la misma foto (2048x1152) con el remolque vacío y con dos, cuatro y seis vehículos
  c1, c2 y c3.mp4       tres tomas de 4 s con la cámara fija: cada una va de una foto a la siguiente
  V.jpg                 la foto del remolque vacío, ampliada por arriba y por abajo (1152x2048), para el móvil

Las tomas vienen a 768 líneas. De ellas solo se usa lo que se mueve (los vehículos, su sombra y el polvo); todo lo que está
quieto sale de las fotos, que son más nítidas. Las tomas se pisan un poco para que uno entre mientras el anterior frena.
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
ENTRA = (6, 5, 5)                   # primera imagen que se usa de cada toma
PISA = 12                           # imágenes que comparte con la siguiente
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
    ini = [0]
    for k in (1, 2):
        ini.append(ini[-1] + n - ENTRA[k - 1] - PISA)
    total = ini[2] + n - ENTRA[2] + QUIETO
    refs = [cv2.GaussianBlur(t[0][2], (0, 0), 0.6) for t in T]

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
    antes = [None] * 3
    for i in range(total):
        base = S[0]
        for k in range(3):
            j = i - ini[k]
            if j < 0:
                break
            fin = n - ENTRA[k]
            if j >= fin:
                base = S[k + 1]
                continue
            f = T[k][0][ENTRA[k] + j]
            a = movido(f, refs[k])
            antes[k] = a if antes[k] is None else antes[k] * 0.45 + a * 0.55
            a = np.maximum(a, antes[k])
            # al empezar, la toma entra poco a poco; al acabar, lo aparcado pasa a ser foto
            a = a * suave(j / 5.0) if k == 0 else a
            g = cv2.warpAffine(f, T[k][1], (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
            g = cv2.addWeighted(g, 1.45, cv2.GaussianBlur(g, (0, 0), 1.7), -0.45, 0)
            g = rotulo(cv2.add(g, np.append(T[k][2], 0)))
            q = suave((j - (fin - FUNDE)) / float(FUNDE - 1))
            sig = S[k + 1] if q else None
            base = mezcla(base, g, cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR))
            if q:
                base = cv2.addWeighted(base, 1 - q, sig, q, 0)
        ancha = limpia(base)
        manda(hd, ancha)
        manda(sd, cv2.resize(ancha, (1280, 720), interpolation=cv2.INTER_AREA))
        # vertical: qué hay encima del remolque vacío
        d = cv2.resize(cv2.absdiff(base, s0).max(2), (W // 2, H // 2), interpolation=cv2.INTER_AREA).astype('f4')
        d = np.clip((cv2.GaussianBlur(d, (0, 0), 1.2) - 9) / 12, 0, 1) * zona
        d = cv2.GaussianBlur(cv2.dilate(d, np.ones((3, 3), 'u1')), (0, 0), 1)
        lado = mezcla(vS, np.clip(base.astype('f4') * luz, 0, 255), cv2.resize(d, (W, H)))
        # la cámara empieza cerca de la rampa y se abre hasta que cabe todo
        z = suave((i - 10) / 78.0)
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
