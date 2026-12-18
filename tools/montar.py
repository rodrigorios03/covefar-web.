#!/usr/bin/env python3
"""Rellena en index.html los bloques marcados con <!-- gen:NOMBRE --> ... <!-- /gen:NOMBRE -->
a partir de data/*.json (lo que escriben fotos.py y rodar.py).

Uso: python3 -I tools/montar.py "$PWD"
"""
import json, os, re, sys

ROOT = sys.argv[1]
J = lambda n: json.load(open(os.path.join(ROOT, 'data', n + '.json'), encoding='utf-8'))
intro = J('intro')

# --- portada: los cinco vehículos que pasan rodando (ancho en móvil, ancho máximo en ordenador)
PARADE = [('rzr', 104, 820), ('sportsman', 92, 700), ('z10', 108, 860), ('c5', 90, 700), ('mt1000', 76, 560)]
DUST = '<span class="dust" data-dust><i></i><i></i><i></i><i></i><i></i></span>'

films = J('films')          # los vídeos de cada vehículo rodando (video/<nombre>.mp4): ancho y alto de la imagen
def veh(i, name, w, wmax):
    d = intro[name + '-r']
    f = films.get(name)
    # el vídeo ocupa la caja de la foto ampliada un 10 % por lado; se pinta en un canvas porque su transparencia va en la mitad de abajo
    film = f'<canvas class="veh__film" data-film="video/{name}.mp4" width="{f["w"]}" height="{f["h"]}" aria-hidden="true"></canvas>' if f else ''
    wheels = ''.join(
        f'<span class="wh" style="left:{k["l"]}%;top:{k["t"]}%;width:{k["w"]}%;transform:scaleX({k["sx"]})">'
        f'<img data-wh src="img/intro/{name}-w{n}.webp" alt="" decoding="async"><img data-whs src="img/intro/{name}-w{n}s.webp" alt="" decoding="async"></span>'
        for n, k in enumerate(d['wheels'], 1))
    r = d['wheels'][0]['r'] if d['wheels'] else 0
    prio = ' fetchpriority="high"' if i == 0 else ''
    return (f'        <div class="veh" data-veh="{i}" data-r="{r}" style="--w:{w}vw;--wmax:{wmax}px;--wh:{round(60 * d["w"] / d["h"])}svh">'
            f'<img class="veh__ghost" data-ghost src="img/intro/{name}-r-b.webp" alt="" decoding="async">'
            f'<div class="veh__body" data-body><div class="veh__idle"><img class="veh__pic" src="img/intro/{name}-r.webp" width="{d["w"]}" height="{d["h"]}" alt="" decoding="async"{prio}>{wheels}{film}</div></div>'
            f'{DUST}</div>')

# --- el remolque: la plataforma de Covefar y los cinco vehículos que se suben
# (ancho en % del ancho del remolque, sitio a lo largo del piso: 0 atrás, 1 delante)
LOAD = [('rzr', 27, 0.80), ('sportsman', 20, 0.60), ('z10', 27, 0.41), ('c5', 20, 0.21), ('mt1000', 15.5, 0.05)]

def rig():
    p = intro['plataforma']
    out = [f'        <div class="rig" data-rig data-deck="{",".join(str(v) for v in p["deck"])}">'
           f'<img class="rig__t" src="img/intro/plataforma.webp" width="{p["w"]}" height="{p["h"]}" alt="" decoding="async">']
    for i, (name, w, s) in enumerate(LOAD):
        d = intro[name + '-r']
        out.append(f'<img class="mini" data-mini data-w="{w}" data-s="{s}" data-ar="{round(d["h"] / d["w"], 4)}" style="width:{w}%;z-index:{9 - i}" src="img/intro/{name}-r.webp" alt="" decoding="async">')
    return ''.join(out) + '</div>'


# --- el reparto: el nombre de cada uno, enorme en el horizonte, y su rótulo debajo (número y modelo)
CAST = [('RZR XP', 'Polaris RZR XP'), ('Sportsman', 'Polaris Sportsman 600'), ('Z10', 'CFMOTO Z10'), ('C5', 'CFMOTO C5'), ('1000MT-X', 'CFMOTO 1000MT-X')]
CAST_RIG = ('Remolques', 'Remolques y enganches')

def cast():
    rows = [f'<p class="name" data-name style="--n:{max(len(big), 3)}"><span>{big}</span></p>' for big, _ in CAST]
    rows.append(f'<p class="name" data-name-rig style="--n:{len(CAST_RIG[0])}"><span>{CAST_RIG[0]}</span></p>')
    return '        <div class="cast">' + ''.join(rows) + '</div>'

def slate():
    rows = [f'<p data-cap><b>{i:02d}</b>{small}</p>' for i, (_, small) in enumerate(CAST, 1)]
    rows.append(f'<p data-cap-rig><b>{len(CAST) + 1:02d}</b>{CAST_RIG[1]}</p>')
    return '        <div class="slate">' + ''.join(rows) + '</div>'


# =====================================================================================
# Los tres catálogos. El contenido es el de sus webs: covefar.es, polaristeruel.es (la web
# oficial de Polaris de la tienda) y cfmoto.es. Aquí solo se decide cómo se ve.
# =====================================================================================
from html import escape as E
from PIL import Image

TEL = '<a class="btn btn--primary" href="tel:+34978221367">Llamar al 978 22 13 67</a>'
MAPS = 'https://www.google.com/maps/dir/?api=1&amp;destination=Covefar%2C+Ctra.+Alca%C3%B1iz+65%2C+44003+Teruel'
BACK = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M13 8H3M7 4 3 8l4 4"/></svg>'

def eur(n): return f'{int(n):,}'.replace(',', '.') + '&nbsp;€'
def size(src):
    with Image.open(os.path.join(ROOT, 'img', src)) as im: return im.size
def pic(src, alt='', cls=''):
    w, h = size(src)
    c = f' class="{cls}"' if cls else ''
    return f'<img{c} src="img/{src}" width="{w}" height="{h}" alt="{E(alt)}" loading="lazy" decoding="async">'

specs = J('specs')          # las especificaciones de cada modelo, de tools/specs.py
GO = '<span class="model__go" aria-hidden="true"><svg viewBox="0 0 12 12"><path d="M6 1.5v9M1.5 6h9"/></svg></span>'
def brief2(spec):
    """Las dos cifras que se leen solas en la tarjeta (cilindrada, potencia o peso), de las mismas especificaciones de la ficha."""
    fig = dict(map(tuple, specs[spec]['fig'])) if spec in specs else {}
    return [fig[k] for k in ('Cilindrada', 'Potencia', 'Peso') if k in fig and len(fig[k]) < 12][:2]
def model(name, price_html, src, desc='', tag='', say='', spec='', off=''):
    """Una ficha del catálogo: al tocarla se abre grande, con la descripción, las especificaciones y los botones de contacto."""
    t = f'<span class="model__tag">{E(tag)}</span>' if tag else ''
    if off: t += f'<span class="model__off">{off}</span>'
    d = f' data-desc="{E(desc)}"' if desc else ''
    if spec in specs: d += f' data-spec="{E(spec)}"'
    two = ' · '.join(brief2(spec))
    k = f'<span class="model__keys">{E(two)}</span>' if two else ''
    return (f'<li><button class="model" type="button" data-model data-name="{E(say or name)}"{d}>'
            f'<span class="model__pic">{pic(src)}{t}{GO}</span>'
            f'<span class="model__name">{E(name)}</span>{k}<span class="model__price">{price_html}</span></button></li>')

def group(title, text, items):
    # en ordenador los grupos cortos comparten fila: cada uno ocupa tantas columnas como modelos tiene (hasta 4)
    n = min(len(items), 4)
    if not title:
        return f'          <div class="grp grp--bare"><ul class="models">{"".join(items)}</ul></div>'
    return (f'          <div class="grp" style="--n:{n}"><h4 class="grp__h">{E(title)}</h4><p class="grp__p">{E(text)}</p>'
            f'<ul class="models">{"".join(items)}</ul></div>')

def family(fid, title, kind, text, body, photo=''):
    ph = f'<div class="fam__photo">{photo}</div>' if photo else ''
    cls = 'fam__head fam__head--photo' if photo else 'fam__head'
    n = body.count('data-model')
    return (f'        <section class="fam" id="{fid}" aria-labelledby="{fid}-h">\n'
            f'          <div class="{cls}" data-rv><div><h3 id="{fid}-h"><span>{E(title)}</span></h3><p class="fam__kind">{E(kind)} <span class="fam__n">{n} modelo{"s" if n != 1 else ""}</span></p><p class="fam__txt">{E(text)}</p></div>{ph}</div>\n'
            f'          <div class="grps">\n{body}\n          </div>\n        </section>')

def site(sid, mark, title, lead, more, art, chips, fams, note, others, title_html=None):
    ch = ''.join(f'<a class="chip" data-jump href="#{i}">{E(t)}</a>' for i, t in chips)
    ot = ''.join(f'<a class="next" href="#{i}">{t}{NEXT}</a>' for i, t in others)
    mo = f'\n        <p class="site__more">{E(more)}</p>' if more else ''
    return f"""  <article class="site" id="{sid}" data-site-view data-brand="{E(mark)}" hidden aria-labelledby="{sid}-h">
    <header class="site__top">
      <div class="wrap">
        <a class="site__back" href="#elige" aria-label="Volver a Covefar">{BACK}<img class="logo__mark" src="img/logo.png" width="235" height="256" alt="">Covefar</a>
        <span class="site__mark" aria-hidden="true">{E(mark)}</span>
      </div>
    </header>
    <div class="site__hero" style="--em:{EM[title]}">
      <div class="scene__sky"><span class="scene__sun"></span><div class="wrap"><h2 class="site__title" id="{sid}-h"><span>{E(title)}</span></h2></div></div>
      <div class="scene__ground"><div class="scene__floor"><div class="scene__plane"></div></div><div class="wrap">{art}</div></div>
      <div class="wrap site__intro">
        <p class="site__lead">{E(lead)}</p>{mo}
      </div>
    </div>
    <div class="site__nav"><div class="wrap"><nav class="chips" aria-label="Gamas de {E(mark)}">{ch}</nav></div></div>
    <div class="wrap">
      <div class="fams">
{chr(10).join(fams)}
      </div>
      <p class="site__note">{note}</p>
    </div>
    <div class="site__end">
      <div class="wrap">
        <h3>Pide presupuesto en la tienda</h3>
        <p>Ctra. Alcañiz 65, 44003 Teruel. Lunes a viernes de 9:00 a 14:00 y de 16:00 a 19:00, sábado de 10:00 a 14:00.</p>
        <div class="site__acts">{TEL}<a class="btn" href="{MAPS}" target="_blank" rel="noopener">Cómo llegar</a><a class="btn" href="mailto:contacta@covefar.com?subject=Presupuesto%20{E(mark)}">Escribir un correo</a></div>
      </div>
    </div>
    <div class="wrap">
      <nav class="site__others" aria-label="Los otros catálogos"><p class="label">Los otros catálogos</p>{ot}</nav>
    </div>
  </article>"""

NEXT = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16M13 5l7 7-7 7"/></svg>'
# el ancho de cada título en la letra estrecha, en em: con él el nombre ocupa justo el ancho de la pantalla
EM = {'Polaris': 2.84, 'CFMOTO': 2.89, 'Remolques': 4.15}

def hero(name, alt):
    """La portada del catálogo: el vehículo llega rodando desde el fondo y frena en su sitio, sobre el suelo de la animación.
    Es la foto original (mira a la izquierda y sus letras se leen bien); las ruedas son las de la animación, que se
    recortaron de la foto dada la vuelta: aquí van en el lado contrario y otra vez dadas la vuelta, y giran solas al llegar."""
    d, r = intro[name], intro.get(name + '-r', {})
    wheels, dust = '', ''
    if r.get('wheels'):
        big = r['wheels'][0]['w']
        wheels = ''.join(
            f'<span class="wh" style="left:{round(100 - k["l"] - k["w"], 2)}%;top:{k["t"]}%;width:{k["w"]}%;transform:scaleX(-{k["sx"]});--turn:{round(-2.2 * 360 * big / k["w"])}deg">'
            f'<img src="img/intro/{name}-w{n}.webp" alt="" decoding="async"><img src="img/intro/{name}-w{n}s.webp" alt="" decoding="async"></span>'
            for n, k in enumerate(r['wheels'], 1))
        dust = '<span class="dust"><i></i><i></i><i></i><i></i></span>'
    return (f'<div class="scene__veh" style="--r:{round(d["h"] / d["w"], 4)}"><span class="scene__body">'
            f'<img class="site__art" src="img/intro/{name}.webp" width="{d["w"]}" height="{d["h"]}" alt="{E(alt)}" decoding="async">{wheels}</span>{dust}</div>')

# --- Polaris -------------------------------------------------------------------------
KEEP = {'RZR', 'EPS', 'EFI', 'XP', 'SP', 'ABS', 'ATV', 'ATVS', 'UTV', 'S', 'R'}
def nice(name):
    """SPORTSMAN 600 -> Sportsman 600, RZR PRO R -> RZR Pro R"""
    return ' '.join(w.capitalize() if (w.isupper() and w.isalpha() and w not in KEEP) else w for w in name.split())
def sentence(t):
    """Los Títulos Con Mayúsculas De Su Web -> frase normal"""
    out = []
    for i, w in enumerate(t.split()):
        core = w.strip('().,')
        out.append(w if (core.upper() in KEEP and core.isupper()) or core in ('ATVs', 'Crew') else (w.capitalize() if i == 0 else w.lower()))
    return ' '.join(out)

pol = J('polaris')
P_FAMS = [
    ('sportsman', 'Sportsman', 'Quads', 'El legendario comportamiento y manejabilidad del Sportsman te permitirán atacar las curvas más cerradas y dominar los terrenos más difíciles. La suspensión trasera independiente y el recorrido de suspensión de 9,25″, el mejor de la industria, te permitirá conducir con comodidad y confianza durante todo el día.'),
    ('rzr', 'RZR', 'Buggys deportivos', 'Domina cualquier camino off-road y no teme a ningún terreno. Los RZR establecen el punto de referencia para la supremacía todo terreno y están diseñados para ofrecer un chasis equilibrado de manera óptima y la mejor combinación de potencia, suspensión y agilidad.'),
    ('ranger', 'Ranger', 'Buggys de trabajo', 'El Ranger ofrece el mejor rendimiento de un side-by-side en su categoría, con un valor inmejorable. Este trabajador incansable está equipado con las características que necesitas para realizar el trabajo y con la comodidad que deseas para pasar un día entero en los caminos o alrededor de la propiedad.'),
    ('general', 'General', 'Buggy de ocio y trabajo', 'El Polaris General es el vehículo deportivo utilitario más potente jamás construido, con 100 HP, líderes en la industria, y la mejor aceleración en su clase. Esta máquina de aventura todoterreno ofrece toda la potencia y prestaciones que necesitas para un día dominando las pistas.'),
]
def polaris():
    fams = []
    for key, title, kind, text in P_FAMS:
        groups, cur = [], None
        for m in pol[key]['models']:
            if m['group'] or cur is None:
                cur = [sentence(m['group'][0]) if m['group'] else '', sentence(m['group'][1]) if m['group'] else '', []]
                groups.append(cur)
            n = nice(m['name'])
            price = int(''.join(ch for ch in m['price'] if ch.isdigit()))
            cur[2].append(model(n, f'Desde <b>{eur(price)}</b>', m['img'], m['desc'], say='Polaris ' + n, spec='polaris:' + m['name']))
        body = '\n'.join(group(*g) for g in groups)
        fams.append(family('p-' + key, title, kind, text, body, pic(f'polaris/gama-{key}-2027.webp', f'Polaris {title}, modelo actual')))
    return site('polaris', 'Polaris', 'Polaris',
        'Somos distribuidores oficiales de Polaris, la marca líder del sector de los vehículos todo-terreno. En nuestras instalaciones tenemos una amplia variedad de modelos para que pueda conocerlos y apreciar su calidad por sí mismo.',
        'Los Polaris son aptos para todo tipo de trabajos así como para los amantes de la conducción de aventura. Su versatilidad, potencia, calidad y resistencia los convierten en la máquina perfecta que todo amante del campo valora y aprecia.',
        hero('rzr', 'Polaris RZR XP'),
        [('p-' + k, t) for k, t, _, _ in P_FAMS], fams,
        'Precios «desde» de la web oficial de Polaris de la tienda, a diciembre de 2026. Confirma el precio final y la disponibilidad en Covefar.',
        [('cfmoto', 'CFMOTO'), ('remolques', 'Remolques')])

# --- CFMOTO --------------------------------------------------------------------------
cf = J('cfmoto')
C_FAMS = [
    ('cforce', 'CFORCE', 'Quads', 'Ya sea como vehículo de diversión o como caballo de batalla, la gama de ATVs es rica en especificaciones, con una relación calidad-precio imbatible. Tenemos el ATV que se adapta a sus necesidades.'),
    ('uforce', 'UFORCE', 'Buggys de trabajo', 'Los UFORCE demuestran en sus trabajos más exigentes que son una fuerza a tener en cuenta. Estas máquinas preparadas para el trabajo hacen frente a las condiciones más duras con una gran potencia y cada modelo viene cargado de confort y comodidad.'),
    ('zforce', 'ZFORCE', 'Buggys deportivos', 'ZFORCE está diseñada para dominar senderos llenos de baches, dunas de arena movediza y terrenos que envían a los tímidos a casa antes de tiempo. Con un estilo renovado y un chasis totalmente nuevo, toda la gama ZFORCE está lista para tu próxima escapada a la aventura.'),
    ('motos', 'Motos', 'Trail, naked, sport y classic', 'Ya sea para explorar el mundo, hacer un viaje por carretera, ir al trabajo o incluso recorrer los circuitos europeos, CFMOTO tiene la motocicleta adecuada para ti.'),
]
def cf_family(m):
    if m['href'].startswith('/moto/'): return 'motos'
    n = m['name'].upper()
    if n.startswith('U'): return 'uforce'
    if n.startswith('Z'): return 'zforce'
    return 'cforce'
def cf_card(m):
    name = m['name'].upper().replace(' - ', '-')
    now = m['promo'] or m['pvp']
    price = (f'<s>{eur(m["pvp"])}</s> ' if m['promo'] else '') + f'<b>{eur(now)}</b>'
    off = f'−{eur(m["pvp"] - m["promo"])}' if m['promo'] and m['promo'] < m['pvp'] else ''
    return model(name, price, m['img'], tag=('Carnet ' + m['lic']) if m['lic'] else '', say='CFMOTO ' + name, spec='cfmoto:' + m['href'], off=off)
def cfmoto():
    fams = []
    for key, title, kind, text in C_FAMS:
        ms = sorted([m for m in cf if cf_family(m) == key], key=lambda m: m['promo'] or m['pvp'])
        if key == 'motos':
            body = '\n'.join(group(lab, '', [cf_card(m) for m in ms if m['cat'].lower() == lab.lower()]) for lab in ['Trail', 'Naked', 'Sport', 'Classic'])
        else:
            body = group('', '', [cf_card(m) for m in ms])
        fams.append(family('c-' + key, title, kind, text, body))
    return site('cfmoto', 'CFMOTO', 'CFMOTO',
        'Quads, buggys y motos CFMOTO en Covefar. Toda la gama, con el precio de la marca y las promociones que tiene ahora.', '',
        hero('z10', 'CFMOTO Z10'),
        [('c-cforce', 'Quads'), ('c-uforce', 'UFORCE'), ('c-zforce', 'ZFORCE'), ('c-motos', 'Motos')], fams,
        'Precios de cfmoto.es a diciembre de 2026: el de promoción cuando la hay, con el precio anterior tachado. Confirma el precio final y la disponibilidad en Covefar.',
        [('polaris', 'Polaris'), ('remolques', 'Remolques')])

# --- Remolques -----------------------------------------------------------------------
rem = J('remolques')
R_CATS = [('caballos', 'Para caballos', 'Remolque para caballos'), ('ganadero', 'Ganaderos', 'Remolque ganadero'), ('perros', 'Para perros', 'Remolque para perros'),
          ('carga', 'De carga', 'Remolque de carga'), ('plataformas', 'Plataformas', 'Plataforma'), ('motos', 'Para motos', 'Remolque para motos')]
def remolques():
    fams = []
    for key, title, one in R_CATS:
        shots = ''.join(
            f'<li><button class="shot" type="button" data-model data-name="{E(one)}" data-price="Precio a medida" data-desc="Dinos qué necesitas llevar y te preparamos el presupuesto de este remolque o de uno parecido.">'
            f'{pic(s["img"], f"{one}, foto {n}")}</button></li>' for n, s in enumerate(rem[key], 1))
        fams.append(f'        <section class="fam fam--shots" id="r-{key}" aria-labelledby="r-{key}-h">\n'
                    f'          <div class="fam__head" data-rv><div><h3 id="r-{key}-h"><span>{E(title)}</span></h3></div></div>\n'
                    f'          <ul class="shots">{shots}</ul>\n        </section>')
    fams.append('        <section class="fam" id="r-enganches" aria-labelledby="r-enganches-h">\n'
                '          <div class="fam__head" data-rv><div><h3 id="r-enganches-h"><span>Enganches</span></h3><p class="fam__kind">Y portabicicletas y portaesquís</p>'
                '<p class="fam__txt">También tenemos la distribución de enganches para automóviles, portabicicletas y portaesquís. Pregunta en la tienda por el de tu coche.</p></div></div>\n        </section>')
    return site('remolques', 'Remolques', 'Remolques',
        'Siempre dispuestos a cubrir las necesidades y demandas de nuestros clientes también poseemos la distribución de enganches y remolques para automóviles. Desde remolques para caballos a portabicicletas o portaesquís.',
        'No dude en contactarnos o pasar por nuestras instalaciones para conocer nuestro completo catálogo y recibir toda la información. Le atenderemos siempre con el compromiso de calidad y servicio al cliente que nos caracteriza.',
        hero('remolque', 'Remolque para caballos'),
        [('r-' + k, t) for k, t, _ in R_CATS] + [('r-enganches', 'Enganches')], fams,
        'Los remolques van con precio a medida: pídelo en la tienda o por teléfono. Las fotos están hechas en la tienda.',
        [('polaris', 'Polaris'), ('cfmoto', 'CFMOTO')])

# --- el icono de la pestaña y del móvil: el emblema de Covefar sobre blanco
def icons():
    logo = Image.open(os.path.join(ROOT, 'img/logo.png')).convert('RGBA')
    for name, side, pad, round_ in [('favicon.png', 64, 7, True), ('icono-180.png', 180, 30, False)]:
        im = Image.new('RGBA', (side * 4, side * 4), (255, 255, 255, 0 if round_ else 255))
        if round_:
            from PIL import ImageDraw
            ImageDraw.Draw(im).ellipse([0, 0, side * 4 - 1, side * 4 - 1], fill=(255, 255, 255, 255))
        g = logo.copy(); g.thumbnail(((side - 2 * pad) * 4, (side - 2 * pad) * 4), Image.LANCZOS)
        im.alpha_composite(g, ((im.width - g.width) // 2, (im.height - g.height) // 2))
        im.resize((side, side), Image.LANCZOS).save(os.path.join(ROOT, 'img', name), optimize=True)
icons()

def spec_data():
    """Las especificaciones van una sola vez, como datos; la ficha las pinta al abrirse."""
    out = {k: {'f': v['fig'], 'g': v['groups'], 'p': v['pdf'], 's': v['src']} for k, v in specs.items()}
    return '<script type="application/json" id="specs">' + json.dumps(out, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>'

BLOCKS = {
    'veh': '\n'.join(veh(i, *v) for i, v in enumerate(PARADE)),
    'rig': rig(),
    'sites': '\n'.join([polaris(), cfmoto(), remolques()]),
    'cast': cast(),
    'slate': slate(),
    'specs': spec_data(),
}
path = os.path.join(ROOT, 'index.html')
html = open(path, encoding='utf-8').read()
for name, body in BLOCKS.items():
    pat = re.compile(r'(<!-- gen:%s -->\n).*?(\n\s*<!-- /gen:%s -->)' % (name, name), re.S)
    if not pat.search(html):
        sys.exit('falta el bloque gen:' + name)
    html = pat.sub(lambda m: m.group(1) + body + m.group(2), html)
open(path, 'w', encoding='utf-8').write(html)
print('ok', ', '.join(BLOCKS))
