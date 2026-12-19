"""Prepara las fotos de la web a partir de las descargas originales.

HISTÓRICO. Sirvió para la primera carga del catálogo. Desde que la tienda edita la web con el editor
(/editar/), los modelos viven en data/polaris/ y data/cfmoto/, un archivo por modelo, y este script
ya no los escribe: deja data/cfmoto.json y data/polaris.json, que tools/montar.py no lee, y pisa
data/remolques.json. No lo ejecutes sobre el repositorio sin adaptar antes esa parte.

Uso: python3 tools/fotos.py <carpeta de descargas> <carpeta del repo>

Orígenes (diciembre de 2026):
  - CFMOTO: cfmoto.es (recortes oficiales con fondo transparente).
  - Polaris: polaristeruel.es (web oficial del concesionario Polaris de Covefar).
  - Remolques, logo y fachada: covefar.es (fotos propias de la tienda).
Escribe img/ (WebP) y data/*.json con los modelos, precios y nombres de archivo.
"""
import json, os, re, sys, unicodedata
from PIL import Image

SRC, REPO = sys.argv[1], sys.argv[2]
IMG = os.path.join(REPO, 'img')

def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def save(im, path, q=80):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, 'WEBP', quality=q, method=6)
    return os.path.getsize(path)

def trim(im, pad=0):
    box = im.getchannel('A').point(lambda a: 255 if a > 6 else 0).getbbox()
    return im.crop(box)

def fit(im, w):
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    return im

def ghost(im):
    """Estela: la misma foto, pequeña y barrida en horizontal, para la sensación de velocidad."""
    g = fit(im, 320)
    w, h = g.size
    return g.resize((max(8, w // 14), h), Image.BILINEAR).resize((round(w * 1.25), h), Image.BILINEAR)

total = 0
# --- portada: los cinco vehículos que pasan y el remolque
# OJO: el rzr y el sportsman de la portada ya no salen de aquí sino de los renders de prensa de Polaris (ver README,
# «Vehículos de la animación»). Si se relanza este paso entero hay que volver a poner sus dos fotos y rehacerlas con rodar.py.
intro = {
    'rzr':       ('polaris/img/home_csm_cgi-emea-xp-1000-grey_add235f64b.webp', 900, 'Polaris RZR XP'),
    'sportsman': ('polaris/img/home_csm_cgi-emea-spts-570-agri_e5bda273d0.webp', 900, 'Polaris Sportsman 600'),   # el archivo se llama 570, pero es el mismo render que el Sportsman 600 de 2027
    'u10':       ('cfmoto/img/menu_u10-xl-pro.webp', 1040, 'CFMOTO U10 XL PRO'),     # el recorte del menú de cfmoto.es (el buggy de seis plazas)
    'c5':        ('cfmoto/img/atv_c5.webp', 820, 'CFMOTO C5'),
    'mt1000':    ('cfmoto/img/moto_1000mt-x.webp', 640, 'CFMOTO 1000MT-X'),
    'remolque':  ('covefar/cut/caballos_01.png', 760, 'Remolque para caballos'),
}
meta = {}
for name, (f, w, alt) in intro.items():
    im = fit(trim(Image.open(os.path.join(SRC, f)).convert('RGBA')), w)
    total += save(im, f'{IMG}/intro/{name}.webp', 84)
    meta[name] = {'w': im.width, 'h': im.height, 'alt': alt}
json.dump(meta, open(f'{REPO}/data/intro.json', 'w'), ensure_ascii=False, indent=1)

# --- logo: negro sobre transparente
lg = Image.open(os.path.join(SRC, 'covefar/logo.jpg')).convert('L')
lg = lg.resize((round(lg.width * 256 / lg.height), 256), Image.LANCZOS)
logo = Image.new('RGBA', lg.size, (10, 10, 10, 255)); logo.putalpha(lg.point(lambda v: 255 - v))
os.makedirs(IMG, exist_ok=True); logo.save(f'{IMG}/logo.png', optimize=True); total += os.path.getsize(f'{IMG}/logo.png')

# --- CFMOTO: recortes sobre un lienzo 4:3 para que todas las tarjetas midan igual
cf = json.load(open(os.path.join(SRC, 'cfmoto.json')))
out = []
for href, m in cf.items():
    s = href.strip('/').replace('/', '_')
    im = trim(Image.open(m['file']).convert('RGBA'))
    W, H = 560, 420
    im.thumbnail((W - 24, H - 24), Image.LANCZOS)
    can = Image.new('RGBA', (W, H), (0, 0, 0, 0)); can.alpha_composite(im, ((W - im.width) // 2, H - 12 - im.height))
    fn = f'cfmoto/{slug(s)}.webp'; total += save(can, f'{IMG}/{fn}', 76)
    out.append({'href': href, 'name': m['name'].strip(), 'cat': m['cat'], 'pvp': m['pvp'], 'promo': m['promo'], 'lic': m['lic'], 'img': fn})
json.dump(out, open(f'{REPO}/data/cfmoto.json', 'w'), ensure_ascii=False, indent=1)

# --- Polaris: fotos de estudio sobre blanco
po = json.load(open(os.path.join(SRC, 'polaris.json')))
res = {}
seen = set()
for fam in ['sportsman', 'rzr', 'ranger', 'youth']:
    ms = []
    for m in po[fam]['models']:
        im = Image.open(os.path.join(SRC, 'polaris/img', m['file'])).convert('RGB')
        fn = f"polaris/{slug(m['file'].split('_', 1)[1].rsplit('.', 1)[0])}.webp"
        if fn not in seen: total += save(im, f'{IMG}/{fn}', 80); seen.add(fn)
        ms.append({'name': m['name'], 'price': m['price'], 'desc': m['desc'], 'group': m['group'], 'img': fn})
    res[fam] = {'lead': po[fam]['lead'], 'models': ms}
im = Image.open(os.path.join(SRC, 'polaris/img/x_model26_trim_emea_grl_grl-abs-tr.jpg')).convert('RGB')
total += save(im, f'{IMG}/polaris/general-1000.webp', 80)
res['general'] = {'lead': [], 'models': [{'name': 'General 1000 EPS Deluxe ABS', 'price': '30 060 €', 'desc': 'Diviértete más en el camino y realiza las tareas rápidamente con una versatilidad sin igual.', 'group': None, 'img': 'polaris/general-1000.webp'}]}
json.dump(res, open(f'{REPO}/data/polaris.json', 'w'), ensure_ascii=False, indent=1)

# --- Remolques: fotos propias de Covefar, por categoría
rem = {}
d = os.path.join(SRC, 'covefar/rem')
for f in sorted(os.listdir(d)):
    cat = f.split('_')[0]
    im = Image.open(os.path.join(d, f)).convert('RGB'); im.thumbnail((800, 660), Image.LANCZOS)
    fn = f'remolques/{f.rsplit(".", 1)[0]}.webp'; total += save(im, f'{IMG}/{fn}', 68)
    rem.setdefault(cat, []).append({'img': fn, 'w': im.width, 'h': im.height})
json.dump(rem, open(f'{REPO}/data/remolques.json', 'w'), ensure_ascii=False, indent=1)

# --- la fachada de la tienda (covefar.es) y la foto actual de cada gama Polaris (polaristeruel.es, modelos 2027)
im = Image.open(os.path.join(SRC, 'covefar/rem/perros_03.jpg')).convert('RGB'); total += save(im, f'{IMG}/tienda.webp', 72)
GAMA = {'sportsman': 0.0, 'rzr': 0.46, 'ranger': 0.69, 'general': 0.56}   # dónde cae el recorte 3:2, de 0 (izquierda) a 1 (derecha)
for n, fx in GAMA.items():
    im = Image.open(os.path.join(SRC, f'polaris/img/gama_{n}.jpg')).convert('RGB')
    w, h = im.size; cw = round(h * 1.5); left = round((w - cw) * fx)
    im = im.crop((left, 0, left + cw, h)); im.thumbnail((960, 640), Image.LANCZOS)
    total += save(im, f'{IMG}/polaris/gama-{n}-2027.webp', 78)
print('total', round(total / 1024), 'KB')
