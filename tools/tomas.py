"""Tomas filmadas de la animación: un vídeo real por sitio, que se reproduce mientras su modelo está en pantalla.

Uso: python3 -I tools/tomas.py <raíz del repo> <carpeta con los vídeos de origen> [sitio ...]

Los vídeos de origen son de Adobe Stock (colección gratuita) y no se guardan en el repo; el número de cada uno está en TOMAS.
De cada uno salen img/intro/toma-<sitio>.mp4 (H.264, 1280×720, sin sonido), toma-<sitio>-hd.mp4 (1920×1080) y su primer
fotograma, toma-<sitio>.webp, que se ve mientras el vídeo carga. Hay que partir de los originales a 1080 o más.
"""
import subprocess, sys
from pathlib import Path

# sitio: (vídeo, número en Adobe Stock, desde el segundo, cuántos segundos, a qué velocidad)
TOMAS = {
    'desierto': ('dunas1', 150929674, 0, 14, 2),      # está rodado a cámara muy lenta
    'pista': ('quadrio1', 390004756, 0, 9.5, 1),
    'ganado': ('buggy1', 535461390, 1.3, 6, 1),
    'bosque': ('quadbosque2', 1746387425, 0, 8, 1),
    'puerto': ('moto1', 187868207, 2, 9, 1),
    # el de Talaria no es de stock: es el vídeo de la propia marca, de la portada de talariaiberia.eu (moto real, en estudio)
    'senda': ('talaria1', 'talariaiberia.eu', 11.5, 7.5, 1, 'eq=gamma=1.35:contrast=1.05,'),
}


def main(raiz, origen):
    dest = Path(raiz) / 'img' / 'intro'
    for sitio, (video, _, t0, dur, vel, *mas) in TOMAS.items():
        if len(sys.argv) > 3 and sitio not in sys.argv[3:]:
            continue
        pre = mas[0] if mas else ''
        src = str(Path(origen) / (video + '.mov'))
        # la de 720 es para pantallas estrechas y la de 1080 (-hd) para el resto
        for cola, w, h, crf, tope, ritmo in (('', 1280, 720, 25, 3500, 'slow'), ('-hd', 1920, 1080, 22, 7000, 'medium')):
            vf = f'{pre}setpts=PTS/{vel},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}'
            sale = dest / f'toma-{sitio}{cola}.mp4'
            subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', str(t0), '-t', str(dur), '-i', src, '-vf', vf, '-an', '-r', '30',
                                   '-c:v', 'libx264', '-preset', ritmo, '-crf', str(crf), '-maxrate', f'{tope}k', '-bufsize', f'{2 * tope}k',
                                   '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(sale)])
            print(sitio + cola, sale.stat().st_size // 1024, 'KB')
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', str(t0 + 2), '-i', src, '-vf',
                               f'{pre}setpts=PTS/{vel},scale=1600:900:force_original_aspect_ratio=increase:flags=lanczos,crop=1600:900',
                               '-frames:v', '1', '-quality', '74', str(dest / f'toma-{sitio}.webp')])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
