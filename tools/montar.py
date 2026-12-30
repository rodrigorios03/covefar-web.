#!/usr/bin/env python3
"""Rellena en index.html los bloques marcados con <!-- gen:NOMBRE --> ... <!-- /gen:NOMBRE -->
a partir de data/ (el catálogo que edita la tienda y los datos de la portada).

Uso: python3 -I tools/montar.py "$PWD"
"""
import json, os, re, sys

ROOT = sys.argv[1]
J = lambda n: json.load(open(os.path.join(ROOT, 'data', n + '.json'), encoding='utf-8'))
intro = J('intro')

# --- portada: los vehículos que pasan rodando (ancho en móvil, ancho máximo en ordenador)
PARADE = [('rzr', 104, 820), ('sportsman', 92, 700), ('u10', 112, 940), ('c5', 90, 700), ('mt450', 76, 560)]
PARADE += [('talaria', 60, 450)]        # la moto eléctrica de Talaria cierra el desfile, detrás de la moto de CFMOTO
DUST = '<span class="dust" data-dust><i></i><i></i><i></i><i></i><i></i></span>'
# Lo que hace cada uno al pasar, además de rodar. Lo que levanta o suelta (arena, polvo de la rastra, heno, barro): de dónde sale,
# en % del ancho y del alto de su caja, y cuántas motas. Y cuánto levanta el morro al acelerar: grados y el punto de la rueda
# trasera sobre el que gira, en % de su foto.
FX = {'rzr': [('arena', 12, 27, 14), ('arena', 40, 6, 8)], 'sportsman': [('polvo', -12, 24, 8), ('polvo', 8, 20, 8)], 'u10': [('heno', 5, 52, 12)],
      'c5': [('barro', 46, 3, 10), ('barro', 11, 19, 8), ('barro', 85, 10, 6)], 'mt450': [('polvo', 16, 16, 8)], 'talaria': [('arena', 18, 13, 10)]}
LIFT = {'rzr': (4, 12.5, 74), 'c5': (3, 11, 82), 'mt450': (5, 16, 84.4), 'talaria': (8, 18, 87)}
def fx(name):
    return ''.join(f'<span class="fx fx--{k}" data-fx style="left:{l}%;bottom:{b}%">' + '<i></i>' * q + '</span>' for k, l, b, q in FX.get(name, []))

def suelo(name):
    """Lo que le sobra a la foto por debajo de las ruedas (sombra), como parte de su alto: con eso todos pisan la misma línea."""
    d = intro[name + '-r']
    return max(0.0, 1 - max((t['t'] + t['h']) for t in d['treads']) / 100) if d.get('treads') else 0.0

films = J('films')          # los vídeos de cada vehículo rodando (video/<nombre>.mp4): ancho y alto de la imagen
def ruedas(name, estela=True):
    """Las ruedas de un vehículo: la banda de rodadura (una tira de fotogramas) debajo del disco de cada rueda.
    Con estela, cada una lleva encima su versión movida, que aparece con la velocidad."""
    d = intro[name + '-r']
    under = ' wh--under' if d.get('under') else ''
    return ''.join(
        f'<span class="tr" style="left:{t["l"]}%;top:{t["t"]}%;width:{t["w"]}%;height:{t["h"]}%;--k:{t["k"]}">'
        f'<i data-tr data-k="{t["k"]}" data-tau="{t["tau"]}" style="background-image:url(img/intro/{name}-t{n}.webp)"></i>'
        + (f'<img data-trs src="img/intro/{name}-t{n}s.webp" alt="" decoding="async">' if estela else '') + '</span>'
        for n, t in enumerate(d.get('treads', []), 1)) + ''.join(
        f'<span class="wh{under}" style="left:{k["l"]}%;top:{k["t"]}%;width:{k["w"]}%;transform:scaleX({k["sx"]})">'
        f'<img data-wh src="img/intro/{name}-w{n}.webp" alt="" decoding="async">'
        + (f'<img data-whs src="img/intro/{name}-w{n}s.webp" alt="" decoding="async">' if estela else '') + '</span>'
        for n, k in enumerate(d['wheels'], 1))

def veh(i, name, w, wmax):
    d = intro[name + '-r']
    f = films.get(name)
    # una moto de radios (tools/moto.py): la rueda gira por debajo de la foto, que lleva hueco donde van los radios
    pic = name + ('-r-u' if d.get('under') else '-r')
    # el vídeo ocupa la caja de la foto ampliada un 10 % por lado; se pinta en un canvas porque su transparencia va en la mitad de abajo
    film = f'<canvas class="veh__film" data-film="video/{name}.mp4" width="{f["w"]}" height="{f["h"]}" aria-hidden="true"></canvas>' if f else ''
    wheels = ruedas(name)
    r = d['wheels'][0]['r'] if d['wheels'] else 0
    prio = ' fetchpriority="high"' if i == 0 else ''
    # lo que arrastra (la rastra del quad en la pista): un dibujo en las medidas de la foto, por detrás de ella (tools/escenas.py)
    t = d.get('tira')
    tow = (f'<img class="veh__tow" data-tow="{i}" src="img/intro/{t["img"]}" style="left:{t["l"]}%;top:{t["t"]}%;width:{t["w"]}%" alt="" decoding="async">' if t else '')
    # el conductor (tools/pilotos.py): una persona recortada de una foto, por detrás de la foto del vehículo (a) o por delante (b)
    c = d.get('piloto')
    pil = lambda letra: (f'<img class="veh__rider veh__rider--{letra}" src="img/intro/piloto-{name}-{letra}.webp" style="left:{c["l"]}%;top:{c["t"]}%;width:{c["w"]}%" alt="" decoding="async">' if c and letra in c.get('capas', '') else '')
    # el ancho que le cabe por el alto de la pantalla: la foto hasta el 60 % del alto, o el 64 % contando al conductor si sobresale por arriba
    sobra = max(0, -c['t'] / 100) if c else 0
    alto = round((64 / (1 + sobra) if sobra else 60) * d['w'] / d['h'])
    lift = ' data-lift="%s,%s,%s"' % LIFT[name] if name in LIFT else ''
    return (f'        <div class="veh" data-veh="{i}" data-r="{r}"{lift} style="--w:{w}vw;--wmax:{wmax}px;--wh:{alto}svh;--gk:{round(suelo(name) * d["h"] / d["w"], 4)}">'
            f'<img class="veh__ghost" data-ghost src="img/intro/{name}-r-b.webp" alt="" decoding="async">'
            f'<div class="veh__body" data-body><div class="veh__idle">{tow}{pil("a")}<img class="veh__pic" src="img/intro/{pic}.webp" width="{d["w"]}" height="{d["h"]}" alt="" decoding="async"{prio}>{wheels}{film}{pil("b")}</div></div>'
            f'{DUST}{fx(name)}</div>')

# --- el reparto: el nombre de cada uno, enorme en el horizonte, y su rótulo debajo (número y modelo)
CAST = [('Pro R Boost', 'Polaris RZR Pro R Boost'), ('Sportsman', 'Polaris Sportsman XP 1000 S'), ('U10 XL PRO', 'CFMOTO U10 XL PRO'), ('C5', 'CFMOTO C5'), ('450MT', 'CFMOTO 450MT')]
CAST += [('Talaria', 'Talaria eléctricas')]       # de Talaria se anuncia la marca, no el modelo

def cast():
    rows = [f'<p class="name" data-name style="--n:{max(len(big), 3)}"><span>{big}</span></p>' for big, _ in CAST]
    return '        <div class="cast">' + ''.join(rows) + '</div>'

def slate():
    rows = [f'<p data-cap><b>{i:02d}</b>{small}</p>' for i, (_, small) in enumerate(CAST, 1)]
    return '        <div class="slate">' + ''.join(rows) + '</div>'


# =====================================================================================
# Los tres catálogos. Lo que cambia la tienda desde el editor (/editar/)
# está en data/: un archivo por modelo en data/polaris/ y data/cfmoto/, las fotos de los
# remolques en data/remolques.json, los textos en data/textos.json y el teléfono, el correo
# y el horario en data/tienda.json. Aquí solo se decide cómo se ve.
#
# Quien edita no ve este script: un dato raro o vacío no debe tumbar la web. Lo que no se
# puede pintar se salta y se avisa por la salida de errores.
# =====================================================================================
from html import escape as E
from PIL import Image

def aviso(t): print('AVISO:', t, file=sys.stderr)

def num(v):
    """Un precio escrito de cualquier manera (8990, 8990.0, «8.990 €») -> 8990. Vacío -> 0."""
    if v is None or isinstance(v, bool): return 0
    if isinstance(v, (int, float)): return int(v)
    d = ''.join(c for c in str(v).split(',')[0] if c.isdigit())
    return int(d) if d else 0

def txt(v): return v.strip() if isinstance(v, str) else ''

def modelos(marca):
    """Los modelos de una marca que se enseñan: un archivo por modelo en data/<marca>/."""
    out, d = [], os.path.join(ROOT, 'data', marca)
    for f in sorted(os.listdir(d)):
        if not f.endswith('.json'): continue
        try:
            m = json.load(open(os.path.join(d, f), encoding='utf-8'))
        except ValueError as e:
            aviso(f'data/{marca}/{f} no se puede leer: {e}'); continue
        if not isinstance(m, dict) or m.get('visible') is False: continue
        if not txt(m.get('nombre')):
            aviso(f'data/{marca}/{f} no tiene nombre: no se enseña'); continue
        m['_id'] = marca + '/' + f[:-5]
        out.append(m)
    return out

def ahora(m): return num(m.get('oferta')) or num(m.get('precio'))
def orden(m):
    """Primero los que tienen número de orden; el resto, del más barato al más caro."""
    o = m.get('orden')
    return (o if isinstance(o, (int, float)) and not isinstance(o, bool) else 9999, ahora(m), m['nombre'])

textos, tienda = J('textos'), J('tienda')
def T(*path):
    """Un texto de data/textos.json; si falta, cadena vacía."""
    v = textos
    for p in path:
        v = v.get(p) if isinstance(v, dict) else None
    return txt(v)

# --- la tienda: teléfono, correo y horario
TEL_TXT = txt(tienda.get('telefono')) or '978 22 13 67'
_tel = ''.join(c for c in TEL_TXT if c.isdigit() or c == '+')
TEL_HREF = _tel if _tel.startswith('+') else '+34' + _tel
MAIL = txt(tienda.get('correo')) or 'contacta@covefar.com'
HORAS = [(txt(h.get('dias')), txt(h.get('horas'))) for h in (tienda.get('horario') or []) if isinstance(h, dict) and txt(h.get('dias'))]
def horario_frase():
    """Lunes a viernes de 9:00 a 14:00 y de 16:00 a 19:00, sábado de 10:00 a 14:00."""
    ps = [f'{d} de {h.replace(" y ", " y de ")}' for d, h in HORAS if h and h.lower() != 'cerrado']
    ps = [p if i == 0 else p[0].lower() + p[1:] for i, p in enumerate(ps)]
    return ', '.join(ps) + '.' if ps else ''

TEL = f'<a class="btn btn--primary" href="tel:{TEL_HREF}">Llamar al {E(TEL_TXT)}</a>'
MAPS = 'https://www.google.com/maps/dir/?api=1&amp;destination=Covefar%2C+Ctra.+Alca%C3%B1iz+65%2C+44003+Teruel'
BACK = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M13 8H3M7 4 3 8l4 4"/></svg>'

def eur(n): return f'{int(n):,}'.replace(',', '.') + '&nbsp;€'
def precio(m, desde=''):
    """El precio de la ficha: el de oferta con el anterior tachado, o «Consultar precio» si no hay ninguno."""
    p, o = num(m.get('precio')), num(m.get('oferta'))
    if not p and not o: return '<b>Consultar precio</b>'
    if p and o and o < p: return f'{desde}<s>{eur(p)}</s> <b>{eur(o)}</b>'
    return f'{desde}<b>{eur(o or p)}</b>'

def foto(v):
    """El editor guarda /img/polaris/x.webp; aquí se usa la ruta dentro de img/."""
    if isinstance(v, dict): v = v.get('img')
    v = txt(v).lstrip('/')
    return v[4:] if v.startswith('img/') else v
def size(src):
    with Image.open(os.path.join(ROOT, 'img', src)) as im: return im.size
def pic(src, alt='', cls=''):
    if not src: return ''
    try:
        w, h = size(src)
    except Exception as e:
        aviso(f'la foto img/{src} no se puede abrir ({e.__class__.__name__}): se deja sin foto'); return ''
    c = f' class="{cls}"' if cls else ''
    return f'<img{c} src="img/{E(src)}" width="{w}" height="{h}" alt="{E(alt)}" loading="lazy" decoding="async">'

def filas(v, completas=False):
    """Las filas dato/valor de una tabla. En la tabla completa vale una fila sin nombre (un extra suelto); en las cifras, no."""
    rs = [[txt(r.get('dato')), txt(r.get('valor'))] for r in (v or []) if isinstance(r, dict)]
    return [r for r in rs if r[1] and (r[0] or not completas)]
specs = {}                  # las especificaciones de cada modelo que las tiene, por su identificador
def galeria(m):
    """Las fotos de más de la ficha: [ruta, ancho, alto, título, texto, nota, recortada]. Se salta la que no existe o no se puede abrir."""
    out = []
    for g in (m.get('galeria') or []):
        if not isinstance(g, dict): continue
        src = foto(g.get('foto'))
        try:
            with Image.open(os.path.join(ROOT, 'img', src)) as im:
                w, h = im.size
                # recortada (fondo transparente): se enseña entera sobre el fondo de la ficha; si no, llena el hueco
                cut = 1 if im.mode in ('RGBA', 'LA', 'PA') and im.getchannel('A').getextrema()[0] < 250 else 0
        except Exception:
            print('AVISO: no se puede abrir la foto de la galería', src, 'de', m.get('nombre')); continue
        out.append(['img/' + src, w, h, txt(g.get('titulo')), txt(g.get('texto')), txt(g.get('nota')), cut])
    return out

def video(v):
    """El vídeo de la ficha: el identificador de YouTube, venga como enlace o suelto. Vacío si no se reconoce."""
    v = txt(v)
    m = re.search(r'(?:youtu\.be/|youtube(?:-nocookie)?\.com/(?:watch\?(?:.*&)?v=|embed/|shorts/|live/))([\w-]{11})', v)
    if m: return m.group(1)
    return v if re.fullmatch(r'[\w-]{11}', v) else ''

def ficha(m):
    fig = filas(m.get('cifras'), completas=True)
    groups = [[txt(g.get('grupo')), filas(g.get('filas'))] for g in (m.get('especificaciones') or []) if isinstance(g, dict)]
    groups = [g for g in groups if g[1]]
    gal, vid = galeria(m), video(m.get('video'))
    if fig or groups or gal or vid:
        specs[m['_id']] = {'f': fig, 'g': groups, 'p': txt(m.get('ficha_pdf')) if txt(m.get('ficha_pdf')).lower().startswith(('http://', 'https://')) else '', 's': txt(m.get('fuente')) or 'el fabricante'}
        if gal: specs[m['_id']]['m'] = gal
        if vid: specs[m['_id']]['v'] = vid
        return m['_id']
    return ''

GO = '<span class="model__go" aria-hidden="true"><svg viewBox="0 0 12 12"><path d="M6 1.5v9M1.5 6h9"/></svg></span>'
def brief2(spec, keys=('Cilindrada', 'Potencia', 'Peso')):
    """Las dos cifras que se leen solas en la tarjeta (cilindrada, potencia o peso), de las mismas especificaciones de la ficha."""
    fig = dict(map(tuple, specs[spec]['f'])) if spec in specs else {}
    return [fig[k] for k in keys if k in fig and len(fig[k]) < 12][:2]
OUT = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M4 2h6v6M10 2 2 10"/></svg>'
WEBS = {'www.polaristeruel.es': 'Polaris Teruel', 'cfmoto.es': 'CFMOTO'}
def web_de(m):
    """La página del modelo en la web oficial de su marca, si está apuntada y es de una web conocida: (dirección, nombre)."""
    u = txt(m.get('web'))
    h = re.match(r'https://([^/]+)/', u)
    return (u, WEBS[h.group(1)]) if h and h.group(1) in WEBS else ('', '')
def model(name, price_html, src, desc='', tag='', say='', spec='', off='', keys=None, web=('', '')):
    """Una ficha del catálogo: al tocarla se abre grande, con la descripción, las especificaciones y los botones de contacto."""
    t = f'<span class="model__tag">{E(tag)}</span>' if tag else ''
    if off: t += f'<span class="model__off">{off}</span>'
    d = f' data-desc="{E(desc)}"' if desc else ''
    if spec: d += f' data-spec="{E(spec)}"'
    out = ''
    if web[0]:
        d += f' data-web="{E(web[0])}" data-webname="{E(web[1])}"'
        out = f'<span class="model__out">Ver en {E(web[1])}{OUT}</span>'
    two = ' · '.join(brief2(spec, keys) if keys else brief2(spec))
    k = f'<span class="model__keys">{E(two)}</span>' if two else ''
    return (f'<li><button class="model" type="button" data-model data-name="{E(say or name)}"{d}>'
            f'<span class="model__pic">{pic(src) or pic("logo.png")}{t}{GO}</span>'      # sin foto, el emblema de Covefar: la ficha necesita una imagen
            f'<span class="model__name">{E(name)}</span>{k}<span class="model__price">{price_html}</span>{out}</button></li>')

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

def site(sid, mark, title, lead, more, art, chips, fams, note, nav=''):
    others = [(i, t) for i, t in CATALOGOS if i != sid]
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
    {nav or f'<div class="site__nav"><div class="wrap"><nav class="chips" aria-label="Gamas de {E(mark)}">{ch}</nav></div></div>'}
    <div class="wrap">
      <div class="fams">
{chr(10).join(fams)}
      </div>
      <p class="site__note">{E(note)}</p>
    </div>
    <div class="site__end">
      <div class="wrap">
        <h3>Pide presupuesto en la tienda</h3>
        <p>Ctra. Alcañiz 65, 44003 Teruel. {E(horario_frase())}</p>
        <div class="site__acts">{TEL}<a class="btn" href="{MAPS}" target="_blank" rel="noopener">Cómo llegar</a><a class="btn" href="mailto:{E(MAIL)}?subject=Presupuesto%20{E(mark)}">Escribir un correo</a></div>
      </div>
    </div>
    <div class="wrap">
      <nav class="site__others" aria-label="Los otros catálogos"><p class="label">Los otros catálogos</p>{ot}</nav>
    </div>
  </article>"""

NEXT = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16M13 5l7 7-7 7"/></svg>'
# los cuatro catálogos, en el orden en que se eligen: cada uno enlaza a los otros tres
CATALOGOS = [('polaris', 'Polaris'), ('cfmoto', 'CFMOTO'), ('talaria', 'Talaria'), ('remolques', 'Remolques')]
# el ancho de cada título en la letra estrecha, en em: con él el nombre ocupa justo el ancho de la pantalla
EM = {'Polaris': 2.84, 'CFMOTO': 2.89, 'Talaria eléctricas': 6.81, 'Remolques': 4.15}

def hero(name, alt):
    """La portada del catálogo: el vehículo llega rodando desde el fondo y frena en su sitio, sobre el suelo de la animación.
    Es la foto original (mira a la izquierda y sus letras se leen bien); las ruedas son las de la animación, que se
    recortaron de la foto dada la vuelta: aquí van en el lado contrario y otra vez dadas la vuelta. Las gira el script de la
    página mientras el vehículo llega, con el mismo giro que en la animación (todas las ruedas lo mismo y sin pasar del tope)."""
    d, r = intro[name], intro.get(name + '-r', {})
    wheels, dust = '', ''
    under, src = (' wh--under', name + '-u') if r.get('under') else ('', name)      # moto de radios: las ruedas giran por debajo de la foto con hueco
    if r.get('wheels'):
        wheels = ''.join(
            f'<span class="tr" style="left:{round(100 - t["l"] - t["w"], 2)}%;top:{t["t"]}%;width:{t["w"]}%;height:{t["h"]}%;transform:scaleX(-1);--k:{t["k"]}">'
            f'<i data-ctr data-k="{t["k"]}" data-tau="{t["tau"]}" style="background-image:url(img/intro/{name}-t{n}.webp)"></i>'
            f'<img data-ctrs src="img/intro/{name}-t{n}s.webp" alt="" decoding="async"></span>'
            for n, t in enumerate(r.get('treads', []), 1)) + ''.join(
            f'<span class="wh{under}" style="left:{round(100 - k["l"] - k["w"], 2)}%;top:{k["t"]}%;width:{k["w"]}%;transform:scaleX(-{k["sx"]})">'
            f'<img data-cwh src="img/intro/{name}-w{n}.webp" alt="" decoding="async"><img data-cwhs src="img/intro/{name}-w{n}s.webp" alt="" decoding="async"></span>'
            for n, k in enumerate(r['wheels'], 1))
        dust = '<span class="dust"><i></i><i></i><i></i><i></i></span>'
    return (f'<div class="scene__veh" style="--r:{round(d["h"] / d["w"], 4)}"><span class="scene__body">'
            f'<img class="site__art" src="img/intro/{src}.webp" width="{d["w"]}" height="{d["h"]}" alt="{E(alt)}" decoding="async">{wheels}</span>{dust}</div>')

def reparto(marca, fams):
    """Reparte los modelos de una marca en sus gamas y grupos. El campo «gama» de cada modelo es
    «gama» o «gama/grupo» (sportsman/touring, motos/trail). Devuelve {gama: {grupo: [modelos]}}."""
    out = {k: {g: [] for g in gs} for k, _, _, gs in fams}
    for m in modelos(marca):
        k, _, g = txt(m.get('gama')).partition('/')
        if k not in out:
            aviso(f'data/{m["_id"]}.json: la gama «{m.get("gama")}» no existe: no se enseña'); continue
        out[k].setdefault(g, []).append(m)      # un grupo que no está en la lista va al final, sin título
    return {k: {g: sorted(ms, key=orden) for g, ms in gs.items()} for k, gs in out.items()}

# --- Polaris -------------------------------------------------------------------------
# Las gamas y sus grupos, en el orden en que salen, están en data/estructura.json (lo lee también el editor).
# Los textos están en data/textos.json.
estructura = J('estructura')
def fams_de(marca):
    """(gama, título, qué es, grupos) de una marca. Una gama sin grupos lleva uno solo, sin título."""
    return [(g['id'], g['titulo'], g['tipo'], g.get('grupos') or ['']) for g in estructura[marca]['gamas']]
def grupo_titulo(marca, gama, g):
    return T(marca, 'gamas', gama, 'grupos', g, 'titulo') or g.replace('_', ' ').capitalize()
P_FAMS = fams_de('polaris')
def polaris():
    fams, por = [], reparto('polaris', P_FAMS)
    for key, title, kind, _ in P_FAMS:
        body = []
        for g, ms in por[key].items():
            if not ms: continue
            cards = [model(m['nombre'], precio(m, 'Desde '), foto(m.get('foto')), txt(m.get('descripcion')), say='Polaris ' + m['nombre'], spec=ficha(m), web=web_de(m)) for m in ms]
            body.append(group(grupo_titulo('polaris', key, g) if g else '', T('polaris', 'gamas', key, 'grupos', g, 'texto'), cards))
        fams.append(family('p-' + key, title, kind, T('polaris', 'gamas', key, 'texto'), '\n'.join(body), pic(f'polaris/gama-{key}-2027.webp', f'Polaris {title}, modelo actual')))
    return site('polaris', 'Polaris', 'Polaris', T('polaris', 'entrada'), T('polaris', 'mas'),
        hero('rzr', 'Polaris RZR Pro R Boost'),
        [('p-' + k, t) for k, t, _, _ in P_FAMS], fams, T('polaris', 'nota'))

# --- CFMOTO --------------------------------------------------------------------------
C_FAMS = fams_de('cfmoto')
def cf_card(m):
    lic = txt(m.get('carnet'))
    p, o = num(m.get('precio')), num(m.get('oferta'))
    off = f'−{eur(p - o)}' if o and o < p else ''
    return model(m['nombre'], precio(m), foto(m.get('foto')), txt(m.get('descripcion')), tag=('Carnet ' + lic) if lic else '', say='CFMOTO ' + m['nombre'], spec=ficha(m), off=off, web=web_de(m))
def cfmoto():
    fams, por = [], reparto('cfmoto', C_FAMS)
    for key, title, kind, _ in C_FAMS:
        body = '\n'.join(group(grupo_titulo('cfmoto', key, g) if g else '', T('cfmoto', 'gamas', key, 'grupos', g, 'texto'), [cf_card(m) for m in ms]) for g, ms in por[key].items() if ms)
        fams.append(family('c-' + key, title, kind, T('cfmoto', 'gamas', key, 'texto'), body))
    return site('cfmoto', 'CFMOTO', 'CFMOTO', T('cfmoto', 'entrada'), T('cfmoto', 'mas'),
        hero('u10', 'CFMOTO U10 XL PRO'),
        [('c-' + k, 'Quads' if k == 'cforce' else t) for k, t, _, _ in C_FAMS], fams, T('cfmoto', 'nota'))

# --- Talaria -------------------------------------------------------------------------
# Motos eléctricas. Cada versión de un modelo (matriculable o de circuito) es una ficha con su precio.
T_FAMS = fams_de('talaria')
def tal_card(m):
    lic = txt(m.get('carnet'))
    p, o = num(m.get('precio')), num(m.get('oferta'))
    off = f'−{eur(p - o)}' if o and o < p else ''
    return model(m['nombre'], precio(m), foto(m.get('foto')), txt(m.get('descripcion')), tag=('Carnet ' + lic) if lic else txt(m.get('etiqueta')), say='Talaria ' + m['nombre'], spec=ficha(m), off=off,
                 keys=('Potencia', 'Autonomía', 'Velocidad', 'Peso'))
def talaria():
    fams, chips, por = [], [], reparto('talaria', T_FAMS)
    for key, title, kind, _ in T_FAMS:
        body = '\n'.join(group(grupo_titulo('talaria', key, g) if g else '', T('talaria', 'gamas', key, 'grupos', g, 'texto'), [tal_card(m) for m in ms]) for g, ms in por[key].items() if ms)
        if not body: continue       # una gama sin modelos no sale
        chips.append(('t-' + key, title))
        fams.append(family('t-' + key, title, kind, T('talaria', 'gamas', key, 'texto'), body))
    return site('talaria', 'Talaria', 'Talaria eléctricas', T('talaria', 'entrada'), T('talaria', 'mas'),
        hero('talaria', 'Moto eléctrica Talaria'), chips, fams, T('talaria', 'nota'))

# --- Remolques -----------------------------------------------------------------------
# «Elige tu remolque»: el cliente dice qué va a llevar y ve solo lo suyo. Las fotos de cada tipo están en
# data/remolques.json (las cambia la tienda desde el editor); los usos, sus consejos y los modelos de
# caballos de Ifor Williams y Cheval Liberté, en data/elige-remolque.json.
rem = J('remolques')
elige = J('elige-remolque')
R_CATS = [(t['id'], t['titulo'], t['uno']) for t in estructura['remolques']['tipos']]
def plazas_txt(n): return '1 caballo' if n == 1 else f'{n} caballos'
def caballo(marca, m):
    """La tarjeta de un modelo de caballos: se abre como las de los demás catálogos, con sus cifras y su tabla."""
    m = dict(m, _id='remolques/' + txt(m.get('id')), fuente=txt(marca.get('fuente')))
    n = num(m.get('plazas'))
    fig = dict(filas(m.get('cifras')))
    mma = fig.get('MMA') or fig.get('MMA máxima') or ''
    two = ' · '.join(x for x in (plazas_txt(n) if n else '', ('MMA ' + mma) if mma else '') if x)
    tag = f'<span class="model__tag">{E(txt(m.get("etiqueta")))}</span>' if txt(m.get('etiqueta')) else ''
    say = f'{txt(marca.get("nombre"))} {m["nombre"]}'
    spec = ficha(m)
    d = f' data-spec="{E(spec)}"' if spec else ''
    src = foto(m.get('foto'))
    return (f'<li data-plazas="{n}"><button class="model" type="button" data-model data-name="{E(say)}" data-price="Precio a medida" data-desc="{E(txt(m.get("descripcion")))}"{d}>'
            f'<span class="model__pic{(" model__pic--mult" if m.get("fondo_blanco") else "") if src else " model__pic--logo"}">{pic(src, say) or pic("logo.png")}{tag}{GO}</span>'
            f'<span class="model__name">{E(m["nombre"])}</span><span class="model__keys">{E(two)}</span></button></li>')
def caballos():
    """Los modelos de caballos, por marca, con el filtro por número de caballos. La web de la marca es un enlace discreto."""
    out, ns = [], set()
    for marca in elige.get('marcas') or []:
        ms = [m for m in marca.get('modelos') or [] if txt(m.get('nombre')) and m.get('mostrar') is not False]
        if not ms: continue
        ns.update(num(m.get('plazas')) for m in ms)
        web = txt(marca.get('web'))
        link = f'<a class="brand__web" href="{E(web)}" target="_blank" rel="noopener">Web de {E(marca["nombre"])}{OUT}</a>' if web.startswith('https://') else ''
        out.append(f'          <div class="grp grp--brand" data-marca><div class="brand"><div><h4 class="grp__h">{E(marca["nombre"])}</h4>'
                   f'<p class="grp__p">{E(txt(marca.get("texto")))}</p></div>{link}</div>'
                   f'<ul class="models">{"".join(caballo(marca, m) for m in ms)}</ul></div>')
    if not out: return ''
    opts = [('', 'Todos')] + [(str(n), plazas_txt(n)) for n in sorted(ns) if 0 < n < 3] + ([('3', '3 o 4 caballos')] if any(n >= 3 for n in ns) else [])
    filt = ''.join(f'<button class="chip chip--s" type="button" data-plazas-pick="{v}" aria-pressed="{"true" if not v else "false"}">{E(t)}</button>' for v, t in opts)
    return (f'          <div class="plazas" data-rv-h><p class="label" id="r-plazas">¿Cuántos caballos llevas?</p><div class="plazas__row" role="group" aria-labelledby="r-plazas">{filt}</div></div>\n'
            + '\n'.join(out) + '\n')
def remolques():
    fams, uses, chips = [], [], []
    usos = elige.get('usos') or {}
    for key, title, one in R_CATS:
        u = usos.get(key) or {}
        fotos = [p for p in (pic(foto(s), f'{one}, foto {n}') for n, s in enumerate(rem.get(key) or [], 1)) if p]
        marcas = caballos() if key == 'caballos' else ''
        if not fotos and not marcas: continue      # un tipo de remolque sin fotos no sale
        name = txt(u.get('uso')) or title
        more = txt(u.get('detalle'))
        first = pic(foto((rem.get(key) or [''])[0])) or pic('logo.png')
        uses.append(f'<button class="use" type="button" data-use="{key}" aria-pressed="false"><span class="use__pic">{first}</span>'
                    f'<span class="use__txt"><span class="use__name">{E(name)}</span><span class="use__more">{E(more)}</span></span></button>')
        chips.append(f'<button class="chip" type="button" data-use="{key}" aria-pressed="false">{E(name)}</button>')
        tips = ''.join(f'<li>{E(txt(t))}</li>' for t in u.get('mirar') or [] if txt(t))
        tips = f'<div class="mirar"><p class="label">En qué fijarte</p><ul>{tips}</ul></div>' if tips else ''
        kind = f'<p class="fam__kind">{E(more)}</p>' if more else ''
        shots = ''.join(
            f'<li><button class="shot" type="button" data-model data-name="{E(one)}" data-price="Precio a medida" data-desc="Dinos qué necesitas llevar y te preparamos el presupuesto de este remolque o de uno parecido.">'
            f'{p}</button></li>' for p in fotos)
        tienda = (f'          <div class="grp grp--shots"><h4 class="grp__h">En la tienda</h4><p class="grp__p">Fotos hechas en Covefar. Toca una y pídenos presupuesto de ese remolque o de uno parecido.</p>'
                  f'<ul class="shots">{shots}</ul></div>\n') if shots else ''
        fams.append(f'        <section class="fam fam--use" id="r-{key}" data-use-panel="{key}" aria-labelledby="r-{key}-h">\n'
                    f'          <div class="fam__head fam__head--tips" data-rv><div><h3 id="r-{key}-h"><span>{E(name)}</span></h3>{kind}<p class="fam__txt">{E(txt(u.get("texto")))}</p></div>{tips}</div>\n'
                    f'{marcas}{tienda}        </section>')
    if txt(elige.get('carnet')):
        fams.append('        <aside class="carnet" data-rv-h><p class="label">Carnet y coche</p>'
                    f'<p>{E(txt(elige.get("carnet")))}</p></aside>')
    fams.append('        <section class="fam" id="r-enganches" aria-labelledby="r-enganches-h">\n'
                '          <div class="fam__head" data-rv><div><h3 id="r-enganches-h"><span>Enganches</span></h3><p class="fam__kind">Y portabicicletas y portaesquís</p>'
                f'<p class="fam__txt">{E(T("remolques", "enganches"))}</p></div></div>\n        </section>')
    todos = '<button class="chip" type="button" data-use="" aria-pressed="true">Todos</button>'
    nav = (f'<section class="pick" id="r-elige" aria-labelledby="r-elige-h"><div class="wrap">\n'
           f'      <p class="pick__k">Elige tu remolque</p>\n'
           f'      <h3 class="pick__h" id="r-elige-h">{E(txt(elige.get("titulo")) or "¿Qué vas a llevar?")}</h3>\n'
           f'      <p class="pick__p">{E(txt(elige.get("entrada")))}</p>\n'
           f'      <div class="uses">{"".join(uses)}</div>\n'
           f'    </div></section>\n'
           f'    <div class="site__nav site__nav--use"><div class="wrap"><nav class="chips" aria-label="Elige tu remolque">{todos}{"".join(chips)}</nav></div></div>')
    return site('remolques', 'Remolques', 'Remolques', T('remolques', 'entrada'), T('remolques', 'mas'),
        hero('remolque', 'Remolque para caballos'),
        [], fams, T('remolques', 'nota'), nav=nav)

# --- «Elige catálogo»: el último plano de la animación, con un vehículo por catálogo
# el último dato es la escala de la foto dentro de su hueco: una moto llena el hueco a lo alto y, sin reducir, sale más grande que un buggy
CHOOSE = [('polaris', 'Polaris', 'Buggys y quads', 'rzr', 1), ('cfmoto', 'CFMOTO', 'Buggys, quads y motos', 'u10', 1),
          ('talaria', 'Talaria', 'Motos eléctricas', 'talaria', 0.7), ('remolques', 'Remolques', 'Elige el tuyo', 'remolque', 0.92)]
def hueco(pic_):
    """Lo que sobra por debajo en una foto sin ruedas medidas (el remolque): las filas de abajo casi vacías, como parte del alto."""
    al = Image.open(os.path.join(ROOT, 'img/intro', pic_ + '.webp')).convert('RGBA').getchannel('A').point(lambda v: 255 if v > 128 else 0)
    box = al.getbbox()
    return 1 - box[3] / al.height if box else 0.0

def choose():
    rows = []
    for sid, name, line, pic_, k in CHOOSE:
        d = intro[pic_]
        g = suelo(pic_) if pic_ + '-r' in intro else hueco(pic_)
        st = f'--ar:{round(d["w"] / d["h"], 3)};--g:{round(g, 4)}' + (f';--k:{k}' if k != 1 else '')
        rows.append(f'          <a class="opt" href="#{sid}" data-opt><span class="opt__car" data-opt-car><img class="opt__img" style="{st}" src="img/intro/{pic_}.webp" width="{d["w"]}" height="{d["h"]}" alt="" decoding="async"></span>'
                    f'<span class="opt__txt"><span class="opt__name">{name}</span><span class="opt__line">{line}</span></span></a>')
    return '\n'.join(rows)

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

SITES = '\n'.join([polaris(), cfmoto(), talaria(), remolques()])      # antes que spec_data: al pintar cada ficha se apuntan sus especificaciones
def spec_data():
    """Las especificaciones van una sola vez, como datos; la ficha las pinta al abrirse."""
    return '<script type="application/json" id="specs">' + json.dumps(specs, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>'

BLOCKS = {
    'veh': '\n'.join(veh(i, *v) for i, v in enumerate(PARADE)),
    'choose': choose(),
    'sites': SITES,
    'cast': cast(),
    'slate': slate(),
    'specs': spec_data(),
}
# Los datos de la tienda que están escritos en el propio index.html van entre <!--t:CLAVE--> y <!--/t-->
INLINE = {
    'tel': E(TEL_TXT),
    'correo': E(MAIL),
    'horario': ''.join(f'<dt>{E(d)}</dt><dd>{E(h)}</dd>' for d, h in HORAS),
    'tienda-titulo': E(txt(tienda.get('titulo'))),
    'tienda-texto': E(txt(tienda.get('texto'))),
}
path = os.path.join(ROOT, 'index.html')
html = open(path, encoding='utf-8').read()
for name, body in BLOCKS.items():
    pat = re.compile(r'(<!-- gen:%s -->\n).*?(\n\s*<!-- /gen:%s -->)' % (name, name), re.S)
    if not pat.search(html):
        sys.exit('falta el bloque gen:' + name)
    html = pat.sub(lambda m: m.group(1) + body + m.group(2), html)
html = re.sub(r'(<!--t:([a-z-]+)-->).*?(<!--/t-->)',
              lambda m: m.group(1) + INLINE[m.group(2)] + m.group(3) if INLINE.get(m.group(2)) else m.group(0), html, flags=re.S)
html = re.sub(r'href="tel:[^"]*"', lambda m: f'href="tel:{TEL_HREF}"', html)
html = re.sub(r'mailto:[^?"\'&<>\s]+', lambda m: 'mailto:' + MAIL, html)
open(path, 'w', encoding='utf-8').write(html)
print('ok', ', '.join(BLOCKS))
