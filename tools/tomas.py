"""Tomas filmadas de la animación: un vídeo real por sitio, que se reproduce mientras su modelo está en pantalla.

Uso: python3 -I tools/tomas.py <raíz del repo> <carpeta con los vídeos de origen> [sitio ...]

Los vídeos de origen son de Adobe Stock (colección gratuita) y no se guardan en el repo; el número de cada uno está en TOMAS.
De cada uno salen img/intro/toma-<sitio>.mp4 (H.264, 1280×720, sin sonido), toma-<sitio>-hd.mp4 (1920×1080) y su primer
fotograma, toma-<sitio>.webp, que se ve mientras el vídeo carga. Hay que partir de los originales a 1080 o más, y a 4K los
de SEGUIR: en esos el encuadre se recorta alrededor del vehículo y va con él, para que se vea grande y no se pierda a lo lejos.
"""
import os, subprocess, sys
from pathlib import Path

import cv2
import numpy as np

# sitio: (vídeo, número en Adobe Stock, desde el segundo, cuántos segundos, a qué velocidad)
TOMAS = {
    'desierto': ('dunas1', 150929674, 0, 14, 2),      # está rodado a cámara muy lenta
    'pista': ('quadrio1', 390004756, 2, 7.5, 1),
    'ganado': ('buggy4k', 535461390, 2.15, 3, 0.65),
    'bosque': ('quadbosque2', 1746387425, 0, 8, 1),
    'puerto': ('moto1', 187868207, 0.2, 6.4, 1, 'eq=contrast=1.12:saturation=1.2:gamma=1.12,'),
    # el de Talaria no es de stock: es el vídeo de la propia marca, de la portada de talariaiberia.eu (moto real, en estudio).
    # talaria1 es la primera toma que se sacó de él: git show a7e7ee8:img/intro/toma-senda-hd.mp4 > talaria1.mov
    'senda': ('talaria1', 'talariaiberia.eu', 0, 0, 1),
}

# el recorrido del vehículo en el original, sobre un fotograma de 640 de ancho: (segundo, x, y, ancho del encuadre)
SEGUIR = {
    'pista': [(0, 381, 190, 290), (1.9, 364, 205, 290), (3.4, 366, 206, 290), (4.8, 386, 213, 295), (5.8, 386, 217, 300), (6.7, 362, 224, 305),
              (7.7, 357, 222, 310), (8.6, 355, 220, 315), (9.6, 341, 218, 320)],
    'bosque': [(0, 316, 172, 275), (1.6, 322, 174, 275), (2.8, 318, 177, 275), (4, 312, 180, 275), (5.2, 304, 181, 275), (6, 304, 178, 275),
               (6.4, 312, 167, 275), (6.9, 318, 157, 275), (7.6, 319, 169, 275), (8.4, 320, 184, 275)],
    'puerto': [(0, 531, 123, 410), (0.5, 540, 138, 410), (1, 503, 157, 410), (1.5, 477, 168, 410), (2, 463, 171, 405), (2.5, 417, 173, 400),
               (2.75, 394, 175, 400), (3, 364, 180, 400), (3.25, 326, 186, 400), (3.5, 289, 193, 400), (3.75, 259, 196, 400), (4, 236, 199, 400),
               (4.5, 204, 199, 400), (5, 198, 201, 400), (5.25, 216, 205, 400), (5.5, 241, 206, 400), (5.75, 284, 205, 400), (6, 328, 201, 400),
               (6.25, 379, 197, 400), (6.5, 446, 192, 400), (6.75, 505, 188, 400)],
    'ganado': [(1.5, 340, 205, 610), (2.2, 300, 205, 600), (2.67, 272, 205, 560), (3.08, 262, 195, 500), (3.5, 262, 178, 430), (3.92, 275, 157, 365),
               (4.33, 294, 139, 310), (4.75, 320, 126, 270), (5.17, 348, 122, 245)],
}
SITIO_X, SITIO_Y = 0.55, 0.47         # dónde queda el vehículo dentro del encuadre: el rótulo ocupa la parte baja, a la izquierda

# tomas montadas con varios trozos del mismo vídeo: (desde el segundo, cuántos segundos, a qué velocidad); y su retoque de luz
TROZOS = {'senda': [(0.86, 1.18, 0.36), (5.4, 2.1, 0.8)]}
LUZ = {'senda': "crop=iw*0.9:ih*0.9,hqdn3d=3:2:6:6,curves=all='0/0 0.04/0.02 0.12/0.17 0.25/0.42 0.5/0.76 1/1',noise=alls=3:allf=t,"}


def montar(src, sitio, sale):
    """Guarda en `sale` los trozos de TROZOS, uno detrás de otro, con la luz de LUZ."""
    partes, orden = [], ''
    for k, (t0, dur, vel) in enumerate(TROZOS[sitio]):
        partes.append(f"[0:v]trim={t0}:{t0 + dur},setpts=(PTS-STARTPTS)/{vel},{LUZ[sitio]}scale=1920:1080:flags=lanczos,"
                      f"minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1[p{k}]")
        orden += f'[p{k}]'
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', src, '-filter_complex', ';'.join(partes) + f';{orden}concat=n={len(partes)}[v]',
                           '-map', '[v]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', '-pix_fmt', 'yuv420p', sale])


def seguir(src, sitio, t0, dur, vel, sale):
    """Guarda en `sale`, a 1920×1080 y casi sin pérdida, la toma con el encuadre puesto en el vehículo."""
    puntos = np.array(SEGUIR[sitio], float)
    cap = cv2.VideoCapture(src)
    fps, ancho, alto = (cap.get(k) for k in (cv2.CAP_PROP_FPS, cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT))
    e = ancho / 640
    t = np.arange(int(cap.get(cv2.CAP_PROP_FRAME_COUNT))) / fps
    # el recorrido se suaviza para que la cámara acompañe sin tirones
    n = int(fps * 0.3)
    peso = np.hanning(2 * n + 3)[1:-1]
    cx, cy, w = (np.convolve(np.pad(np.interp(t, puntos[:, 0], puntos[:, k]), n, 'edge'), peso / peso.sum(), 'valid') * e for k in (1, 2, 3))
    out = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1920x1080', '-r', str(fps), '-i', '-',
                            '-vf', f'setpts=PTS/{vel}' + (',minterpolate=fps=30:mi_mode=blend' if vel < 1 else ''), '-r', '30',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', '-pix_fmt', 'yuv420p', sale], stdin=subprocess.PIPE)
    for i in range(len(t)):
        if t[i] >= t0 + dur:
            break
        if not cap.grab():
            break
        if t[i] < t0:
            continue
        foto = cap.retrieve()[1]
        x = min(max(cx[i] - w[i] * SITIO_X, 0), ancho - w[i])
        h = w[i] * 9 / 16
        y = min(max(cy[i] - h * SITIO_Y, 0), alto - h)
        k = 2 if w[i] > 2500 else 1   # si hay que reducir mucho, primero al doble y luego a la mitad, para no perder detalle
        z = 1920 * k / w[i]
        foto = cv2.warpAffine(foto, np.float32([[z, 0, -x * z], [0, z, -y * z]]), (1920 * k, 1080 * k), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        out.stdin.write((cv2.resize(foto, (1920, 1080), interpolation=cv2.INTER_AREA) if k > 1 else foto).tobytes())
    out.stdin.close()
    if out.wait():
        raise SystemExit(f'{sitio}: ffmpeg no ha podido guardar la toma')


def tratamiento(sale):
    """Escribe en `sale` la tabla de color (.cube) de todas las tomas: más contraste y color y un tinte cálido.

    Va dentro del vídeo y no en la página: así el navegador no tiene que calcularlo en cada fotograma mientras se mueven las cartas.
    """
    n = 33
    e = np.linspace(0, 1, n)
    b, g, r = np.meshgrid(e, e, e, indexing='ij')                 # en un .cube el rojo es el que cambia más deprisa
    c = np.clip((np.stack([r, g, b], -1) - 0.5) * 1.1 + 0.5, 0, 1)
    gris = c @ np.array([0.213, 0.715, 0.072])
    c = np.clip(np.clip(gris[..., None] + (c - gris[..., None]) * 1.1, 0, 1) * 0.97, 0, 1)
    tinte = np.array([0xc4, 0x78, 0x3c]) / 255                    # mezclado en luz suave, al 22 %
    claro = np.where(c <= 0.25, ((16 * c - 12) * c + 4) * c, np.sqrt(c))
    suave = np.where(tinte <= 0.5, c - (1 - 2 * tinte) * c * (1 - c), c + (2 * tinte - 1) * (claro - c))
    c = c + (suave - c) * 0.22
    Path(sale).write_text(f'LUT_3D_SIZE {n}\n' + '\n'.join('%.5f %.5f %.5f' % tuple(v) for v in c.reshape(-1, 3)) + '\n')


def main(raiz, origen):
    dest = Path(raiz) / 'img' / 'intro'
    lut = Path(origen) / f'tomas-{os.getpid()}.cube'
    tratamiento(lut)
    color = f",format=gbrp,lut3d=file='{lut}':interp=tetrahedral,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
    for sitio, (video, _, t0, dur, vel, *mas) in TOMAS.items():
        if len(sys.argv) > 3 and sitio not in sys.argv[3:]:
            continue
        pre = mas[0] if mas else ''
        src = str(Path(origen) / (video + '.mov'))
        if sitio in SEGUIR:
            cerca = str(Path(origen) / f'cerca-{sitio}.mp4')
            if not Path(cerca).exists():       # si ya está hecha de otra vez, vale
                seguir(src, sitio, t0, dur, vel, cerca)
            src, t0, dur, vel = cerca, 0, dur / vel, 1
        elif sitio in TROZOS:
            cerca = str(Path(origen) / f'montada-{sitio}.mp4')
            if not Path(cerca).exists():
                montar(src, sitio, cerca)
            src, t0, dur, vel = cerca, 0, sum(d / v for _, d, v in TROZOS[sitio]), 1
        # la de 720 es para pantallas estrechas y la de 1080 (-hd) para el resto
        for cola, w, h, crf, tope, ritmo in (('', 1280, 720, 25, 3500, 'slow'), ('-hd', 1920, 1080, 22, 7000, 'medium')):
            vf = f'{pre}setpts=PTS/{vel},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}{color}'
            sale = dest / f'toma-{sitio}{cola}.mp4'
            subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', str(t0), '-t', str(dur), '-i', src, '-vf', vf, '-an', '-r', '30',
                                   '-c:v', 'libx264', '-preset', ritmo, '-crf', str(crf), '-maxrate', f'{tope}k', '-bufsize', f'{2 * tope}k',
                                   '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', str(sale)])
            print(sitio + cola, sale.stat().st_size // 1024, 'KB')
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', str(t0 + (0 if sitio in SEGUIR or sitio in TROZOS else 2)), '-i', src, '-vf',
                               f'{pre}setpts=PTS/{vel},scale=1600:900:force_original_aspect_ratio=increase:flags=lanczos,crop=1600:900' + color.split(',scale=')[0],
                               '-frames:v', '1', '-quality', '74', str(dest / f'toma-{sitio}.webp')])
    lut.unlink()


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
