#!/usr/bin/env python3
"""Prepara la carpeta que se publica: dist/ con index.html, img/, video/ y el editor de la tienda (editar/).

Es lo que ejecuta el alojamiento cada vez que la tienda guarda un cambio en el editor
(orden de compilación: `python3 tools/publicar.py`, carpeta de salida: `dist`).

1. Aligera las fotos nuevas del catálogo (las que sube la tienda desde el móvil pesan varios megas).
2. Monta index.html con tools/montar.py a partir de data/.
3. Copia a dist/ solo lo que usa la web, y apunta en version.txt el commit publicado.
4. Prepara lo de los buscadores: robots.txt, los datos de la tienda para Google (JSON-LD) y, si se conoce la dirección
   pública de la web (variable URL_WEB, por ejemplo https://motor.covefar.es), el sitemap, la dirección canónica y la
   imagen que sale al compartir el enlace. Con la variable GOOGLE_VERIFICACION (el código que da Google Search Console
   en «Etiqueta HTML») añade la etiqueta que demuestra a Google que la web es de la tienda.
5. Pone la página de «no encontrada» (404.html) y las cabeceras de caché y de seguridad (_headers).

Uso: python3 tools/publicar.py [RAIZ] [SALIDA]
"""
import html, json, os, re, shutil, subprocess, sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DIST = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'dist'))

try:
    from PIL import Image, ImageOps
except ImportError:      # en el alojamiento Pillow no viene puesto: se instala al vuelo
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--quiet', '-r', os.path.join(ROOT, 'requirements.txt')])
    from PIL import Image, ImageOps

LADO = 1400              # lado mayor, en píxeles, de una foto del catálogo
PESO = 450 * 1024        # por encima de este peso se vuelve a guardar aunque no sea grande
CARPETAS = ['polaris', 'cfmoto', 'talaria', 'remolques']    # las carpetas de fotos que toca el editor

def aligerar(path):
    """Reduce una foto demasiado grande y la deja derecha, en su mismo archivo y formato."""
    try:
        with Image.open(path) as im:
            fmt = im.format
            girada = im.getexif().get(0x0112, 1) not in (1, None)      # el móvil guarda la foto tumbada y apunta el giro
            if fmt not in ('JPEG', 'PNG', 'WEBP') or (max(im.size) <= LADO and os.path.getsize(path) <= PESO and not girada):
                return False
            im = ImageOps.exif_transpose(im)
            im.thumbnail((LADO, LADO), Image.LANCZOS)
            if fmt == 'JPEG':
                im.convert('RGB').save(path, 'JPEG', quality=82, optimize=True, progressive=True)
            elif fmt == 'WEBP':
                im.save(path, 'WEBP', quality=82, method=6)
            else:
                im.save(path, 'PNG', optimize=True)
            return True
    except Exception as e:      # una foto rara no puede dejar la web sin publicar
        print(f'AVISO: no se puede aligerar {os.path.relpath(path, ROOT)} ({e.__class__.__name__})', file=sys.stderr)
        return False

n = 0
for c in CARPETAS:
    for base, _, files in os.walk(os.path.join(ROOT, 'img', c)):
        for f in files:
            n += aligerar(os.path.join(base, f))
print('fotos aligeradas:', n)

subprocess.check_call([sys.executable, os.path.join(ROOT, 'tools', 'montar.py'), ROOT])

if os.path.isdir(DIST): shutil.rmtree(DIST)
os.makedirs(DIST)
shutil.copy2(os.path.join(ROOT, 'index.html'), DIST)
for d in ('img', 'video', 'editar'):
    if os.path.isdir(os.path.join(ROOT, d)): shutil.copytree(os.path.join(ROOT, d), os.path.join(DIST, d))      # video/ no existe mientras ningún vehículo lleve vídeo
# el editor mira este archivo para saber cuándo se ha publicado lo que acaba de guardar
commit = os.environ.get('CF_PAGES_COMMIT_SHA', '')
if not commit:
    try: commit = subprocess.check_output(['git', '-C', ROOT, 'rev-parse', 'HEAD'], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception: commit = ''
open(os.path.join(DIST, 'version.txt'), 'w').write(commit + '\n')
# --- buscadores y enlaces compartidos
URL = os.environ.get('URL_WEB', '').strip().rstrip('/')      # la dirección pública, sin barra final; vacía mientras no haya dominio
DIAS = {'lunes': 'Mo', 'martes': 'Tu', 'miércoles': 'We', 'miercoles': 'We', 'jueves': 'Th', 'viernes': 'Fr', 'sábado': 'Sa', 'sabado': 'Sa', 'domingo': 'Su'}
ORDEN = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']

def horario(filas):
    """El horario de data/tienda.json en el formato de schema.org. Lo que no se entiende se salta."""
    out = []
    for f in filas or []:
        dias = [DIAS[w] for w in re.findall(r'[a-záéíóú]+', str(f.get('dias', '')).lower()) if w in DIAS]
        if not dias: continue
        if len(dias) == 2 and re.search(r'\ba\b', str(f.get('dias', '')).lower()):
            dias = ORDEN[ORDEN.index(dias[0]):ORDEN.index(dias[1]) + 1]
        for abre, cierra in re.findall(r'(\d{1,2}:\d{2})\s*(?:a|-|–)\s*(\d{1,2}:\d{2})', str(f.get('horas', ''))):
            out.append({'@type': 'OpeningHoursSpecification', 'dayOfWeek': ['https://schema.org/' + {'Mo': 'Monday', 'Tu': 'Tuesday', 'We': 'Wednesday', 'Th': 'Thursday', 'Fr': 'Friday', 'Sa': 'Saturday', 'Su': 'Sunday'}[d] for d in dias],
                        'opens': abre.zfill(5), 'closes': cierra.zfill(5)})
    return out

try:
    tienda = json.load(open(os.path.join(ROOT, 'data', 'tienda.json'), encoding='utf-8'))
except Exception:
    tienda = {}
tel = re.sub(r'\D', '', str(tienda.get('telefono', '')))
negocio = {'@context': 'https://schema.org', '@type': 'MotorcycleDealer', 'name': 'Covefar',
           'description': 'Quads y buggys Polaris y CFMOTO, motos CFMOTO, motos eléctricas Talaria y remolques en Teruel.',
           'address': {'@type': 'PostalAddress', 'streetAddress': 'Ctra. Alcañiz 65', 'postalCode': '44003', 'addressLocality': 'Teruel', 'addressRegion': 'Teruel', 'addressCountry': 'ES'},
           'brand': [{'@type': 'Brand', 'name': n} for n in ('Polaris', 'CFMOTO', 'Talaria')],
           'sameAs': ['https://www.instagram.com/covefar.teruel/', 'https://www.facebook.com/CovefarTeruel/']}
if len(tel) == 9: negocio['telephone'] = '+34' + tel
if tienda.get('correo'): negocio['email'] = tienda['correo']
if horario(tienda.get('horario')): negocio['openingHoursSpecification'] = horario(tienda.get('horario'))
if URL: negocio.update({'url': URL + '/', 'image': URL + '/img/compartir.jpg', 'logo': URL + '/img/icono-180.png'})
cabeza = '<script type="application/ld+json">' + json.dumps(negocio, ensure_ascii=False).replace('</', '<\\/') + '</script>\n'
if URL:
    u = html.escape(URL, quote=True)
    cabeza += (f'<link rel="canonical" href="{u}/">\n<meta property="og:url" content="{u}/">\n'
               f'<meta property="og:image" content="{u}/img/compartir.jpg">\n<meta property="og:image:width" content="1200">\n'
               f'<meta property="og:image:height" content="630">\n<meta name="twitter:card" content="summary_large_image">\n')
google = os.environ.get('GOOGLE_VERIFICACION', '').strip()
m = re.search(r'content="([^"]+)"', google)      # vale pegar la etiqueta entera o solo el código
if m: google = m.group(1)
if re.fullmatch(r'[A-Za-z0-9_-]{20,100}', google):
    cabeza += f'<meta name="google-site-verification" content="{google}">\n'
elif google:
    print('AVISO: GOOGLE_VERIFICACION no parece un código de Google y no se pone', file=sys.stderr)
pagina = open(os.path.join(DIST, 'index.html'), encoding='utf-8').read()
if '</head>' in pagina:
    open(os.path.join(DIST, 'index.html'), 'w', encoding='utf-8').write(pagina.replace('</head>', cabeza + '</head>', 1))
robots = 'User-agent: *\nDisallow: /editar/\nDisallow: /api/\n'
if URL:
    robots += f'\nSitemap: {URL}/sitemap.xml\n'
    open(os.path.join(DIST, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{html.escape(URL)}/</loc></url>\n</urlset>\n')
open(os.path.join(DIST, 'robots.txt'), 'w', encoding='utf-8').write(robots)

# una dirección que no existe enseña esta página, con el camino de vuelta, en vez de la portada
if os.path.isfile(os.path.join(ROOT, '404.html')): shutil.copy2(os.path.join(ROOT, '404.html'), DIST)

# el editor no se indexa ni se guarda en caché; la versión, tampoco
# las piezas de la animación no las cambia el editor: el navegador las guarda una semana. El resto de fotos se comprueba en cada visita
open(os.path.join(DIST, '_headers'), 'w').write('/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n/img/intro/*\n  Cache-Control: public, max-age=604800\n/editar/*\n  X-Robots-Tag: noindex\n  Cache-Control: no-cache\n/version.txt\n  Cache-Control: no-store\n/img/letra/*\n  Cache-Control: public, max-age=31536000, immutable\n')
peso = sum(os.path.getsize(os.path.join(b, f)) for b, _, fs in os.walk(DIST) for f in fs)
print(f'listo: {os.path.relpath(DIST, ROOT)}/ ({peso / 1e6:.1f} MB)')
