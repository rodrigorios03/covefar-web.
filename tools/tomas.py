"""Tomas filmadas de la animación: un vídeo real por sitio, que avanza con el scroll.

Uso: python3 -I tools/tomas.py <raíz del repo> <carpeta con los vídeos de origen>

Los vídeos de origen son de Adobe Stock (colección gratuita) y no se guardan en el repo; el número de cada uno está en TOMAS.
De cada uno salen 48 fotogramas de 640×360, repartidos por igual entre el primero y el último que se indican, en cuatro
hojas img/intro/escena-<sitio>-toma0..3.webp de 4×3 fotogramas. La página los pinta en un <canvas data-film>.
"""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

# sitio: (vídeo, número en Adobe Stock, primer fotograma, último fotograma)
TOMAS = {
    'desierto': ('dunas1', 150929674, 0, 329),
    'pista': ('quadrio1', 390004756, 0, 239),
    'ganado': ('buggy1', 535461390, 0, 200),
    'bosque': ('quadbosque2', 1746387425, 0, 365),
    'puerto': ('moto1', 187868207, 0, 300),
    'senda': ('cross1', 270165828, 0, 150),
}
N, W, H = 48, 640, 360


def main(raiz, origen):
    dest = Path(raiz) / 'img' / 'intro'
    for sitio, (video, _, a, b) in TOMAS.items():
        with tempfile.TemporaryDirectory() as tmp:
            cuales = '+'.join(f'eq(n\\,{round(a + (b - a) * i / (N - 1))})' for i in range(N))
            subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', str(Path(origen) / (video + '.mov')), '-vf',
                                   f"select='{cuales}',scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                                   '-vsync', '0', '-q:v', '3', tmp + '/%03d.jpg'])
            fotos = sorted(Path(tmp).glob('*.jpg'))
            assert len(fotos) == N, (sitio, len(fotos))
            for k in range(4):
                hoja = Image.new('RGB', (4 * W, 3 * H))
                for j, f in enumerate(fotos[k * 12:(k + 1) * 12]):
                    hoja.paste(Image.open(f), ((j % 4) * W, (j // 4) * H))
                hoja.save(dest / f'escena-{sitio}-toma{k}.webp', quality=40, method=5)
        print(sitio)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
