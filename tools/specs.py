#!/usr/bin/env python3
"""Saca las especificaciones técnicas de las fichas oficiales ya descargadas y las deja en data/specs.json.

HISTÓRICO. Sirvió para la primera carga. Ahora las especificaciones están dentro del archivo de cada modelo
(data/polaris/*.json y data/cfmoto/*.json, campos «cifras» y «especificaciones») y las cambia la tienda desde
el editor. tools/montar.py ya no lee data/specs.json, y este script necesita data/cfmoto.json y data/polaris.json,
que ya no existen.

- CFMOTO: cada ficha de cfmoto.es trae un bloque `const specs = ...` con grupos (# MOTOR, # DIMENSIONES...).
- Polaris: cada ficha de polaristeruel.es trae una tabla por acabado, en el mismo orden que los acabados.

Uso: python3 -I tools/specs.py DIR_CFMOTO DIR_POLARIS "$PWD"
  DIR_CFMOTO   carpeta con las fichas de cfmoto.es, guardadas como moto_450mt.html, atv_z10.html...
  DIR_POLARIS  carpeta con las fichas de polaristeruel.es, guardadas como rzr_rzr-xp.html...
"""
import html, json, os, re, sys

CF, PO, ROOT = sys.argv[1:4]
J = lambda n: json.load(open(os.path.join(ROOT, 'data', n + '.json'), encoding='utf-8'))

GROUPS = {'CIC': 'Parte ciclo', 'ELECTRONICA': 'Electrónica', 'DATOS': 'Homologación y garantía'}
KEYS = {'Torque máximo': 'Par máximo', 'Rines': 'Llantas', 'Clutch': 'Embrague', 'Altura al piso': 'Altura libre al suelo',
        'Drive': 'Tracción', 'Diámetro por carretera': 'Diámetro x carrera', 'Largo x Ancho x Altura': 'Largo x Ancho x Alto',
        'Longitud / Ancho / Alto': 'Largo x Ancho x Alto', 'Altura de asiento': 'Altura del asiento',
        'Electronic Power Steering': 'Dirección asistida eléctrica'}
DROP = {'Importador'}
EMPTY = {'', '-', 'NA', 'N/A', 'N.A.'}
UNIT = r'(mm|cm|kg|cc|L|l|Nm|kW|kWh|HP|hp|CV|rpm|km/h)'

def tidy(v):
    v = html.unescape(v).replace('\u200d', '').strip()
    v = re.sub(r'\s*-{3,}\s*$', '', v)                       # restos del separador de grupos
    v = re.sub(r'\s+', ' ', v)
    v = re.sub(r'(\d)\s*@\s*(\d)', r'\1 a \2', v)            # 39HP@7500rpm -> 39HP a 7500rpm
    v = re.sub(r'(\d)%s\b' % UNIT, r'\1 \2', v)              # 177kg -> 177 kg
    v = re.sub(r'(\d) CC\b', r'\1 cc', v)
    v = re.sub(r'(\d) l\b', r'\1 L', v)
    v = re.sub(r'(\d)CC\b', r'\1 cc', v)
    return v.strip()

def clean(groups):
    out = []
    for title, rows in groups:
        title = title.strip().rstrip(':').strip()
        title = GROUPS.get(title.upper(), title[:1].upper() + title[1:].lower())
        keep = []
        for k, v in rows:
            k, v = KEYS.get(k.strip(), k.strip()), tidy(v)
            if k in DROP or v in EMPTY: continue
            if keep and (len(k) <= 2 and k or (not k and v[:1].islower())):
                # una línea partida en dos en su web: sigue a la anterior
                keep[-1][1] += (' ' + k + ': ' if k else ' ') + v
                continue
            keep.append([k, v])
        if keep: out.append([title, keep])
    return out

# las cuatro cifras que se ven sin abrir la tabla
FIG = [
    ('Cilindrada', r'cilindrada', r'[\d.,]+ ?cc'),
    ('Potencia',   r'^potencia', r'[\d.,]+ ?(?:CV|cv|HP|hp|kW)\b'),
    ('Peso',       r'^peso', r'(?:\d{1,3}(?: \d{3})+|[\d.,]+) ?kg'),
    ('Depósito',   r'capacidad.*(combustible|dep[oó]sito)|^dep[oó]sito de (combustible|gasolina)', r'[\d.,]+ ?(?:[Ll]|litros)\b'),
    ('Asiento',    r'altura del asiento', r'[\d.,]+(?: ?/ ?[\d.,]+)? ?mm'),
    ('Altura libre', r'libre al suelo', r'[\d.,]+ ?(?:mm|cm)'),
    ('Remolque',   r'remolque', r'[\d.,]+ ?kg'),
    ('Plazas',     r'capacidad de pasajeros', r'\d+'),
]
def figures(groups):
    rows = [r for _, rs in groups for r in rs]
    out = []
    for label, key, val in FIG:
        for k, v in rows:
            if not re.search(key, k, re.I): continue
            m = re.search(val, v)
            if not m: continue
            if label == 'Peso' and ';' in v: continue      # dos pesos según homologación: mejor en la tabla que en grande
            n = m.group(0)
            # dos versiones en la misma ficha: 373 kg - 388 kg -> 373-388 kg
            two = re.match(r'^([\d.,]+) ?(\w+) ?- ?([\d.,]+) ?\2$', v)
            if two: n = f'{two.group(1)}–{two.group(3)} {two.group(2)}'
            n = re.sub(r'(\d) ?(cc|kg|mm|cm|CV|cv|HP|hp|kW|L|l|litros)$', r'\1 \2', n)
            n = re.sub(r' (l|litros)$', ' L', n).replace(' hp', ' HP').replace(' cv', ' CV')
            out.append([label, n])
            break
        if len(out) == 4: break
    return out

HEAD = [(r'^motor', 'Cilindrada'), (r'^potencia', 'Potencia'), (r'^par', 'Par motor'), (r'asiento', 'Asiento'), (r'dep[oó]sito', 'Depósito'),
        (r'^peso|^ligera', 'Peso'), (r'suelo', 'Altura libre'), (r'velocidad', 'Velocidad máx.'), (r'aceleraci', '0 a 100 km/h')]
def headline(toks):
    """Las cifras grandes que cfmoto.es pone arriba en la ficha de cada moto: número, unidad, etiqueta."""
    out = []
    for i in range(len(toks) - 2):
        n, u, lab = toks[i:i + 3]
        if not re.fullmatch(r'[≤\d.,/]+', n) or not re.fullmatch(r'cc|CV|Nm|mm|L|[Kk]g|[Kk]m/h|s', u): continue
        name = next((nice for pat, nice in HEAD if re.search(pat, lab, re.I)), '')
        if name and name not in [o[0] for o in out]:
            out.append([name, n.replace('.', ',') + ' ' + u.replace('Kg', 'kg').replace('Km/h', 'km/h')])
    return out[:4]

def text_tokens(s):
    t = re.sub(r'<script.*?</script>|<style.*?</style>', '', s, flags=re.S)
    return [x.strip() for x in html.unescape(re.sub(r'<[^>]+>', '|', t)).split('|') if x.strip()]

specs = {}

# --- CFMOTO
for m in J('cfmoto'):
    f = os.path.join(CF, m['href'].strip('/').replace('/', '_') + '.html')
    if not os.path.exists(f): continue
    s = open(f, encoding='utf-8', errors='ignore').read()
    got = re.search(r'const specs\s*=\s*`(.*?)`', s, re.S)
    if not got: continue
    groups, cur = [], None
    for line in html.unescape(got.group(1)).splitlines():
        line = line.strip()
        if not line or set(line) == {'-'}: continue
        if line.startswith('#'):
            cur = [line.lstrip('# ').strip(), []]; groups.append(cur); continue
        if cur is None:
            cur = ['', []]; groups.append(cur)
        k, v = line.split(':', 1) if ':' in line else ('', line)
        cur[1].append([k, v])
    if any(re.search(r's[ií]ncrono|el[eé]ctrico', v, re.I) for g in groups for k, v in g[1] if k.strip().lower() == 'motor'):
        # un eléctrico no tiene cilindrada: en su web se ha quedado la de otro modelo
        for g in groups: g[1] = [r for r in g[1] if r[0].strip().lower() != 'cilindrada']
    groups = clean(groups)
    if not groups: continue
    toks = text_tokens(s)
    start = max([i for i, t in enumerate(toks) if t == '#EXPERIENCEMORETOGETHER'] or [0])   # ahí acaba el menú y empieza la ficha
    pdf = re.findall(r'href="(https://cdn\.prod\.website-files\.com/[^"]+\.pdf)"', s)
    top = headline(toks[start:start + 40])
    specs['cfmoto:' + m['href']] = {'fig': top if len(top) >= 3 else figures(groups), 'groups': groups, 'pdf': pdf[0] if pdf else '',
                                    'src': 'cfmoto.es'}

# --- Polaris: página guardada -> nombres del catálogo, en el orden de los acabados de la página
PAGES = {
    'sportsman_sportsman-600.html': ['SPORTSMAN 600', 'Sportsman 600 EPS', 'Sportsman 600 EPS 2 Up', 'Sportsman 600 EPS Deluxe',
                                     'Sportsman 600 EPS Agri Pro', 'Sportsman 600 EPS Black Edition', 'Sportsman 600 EPS 2 Up Black Edition',
                                     'Sportsman 600 EPS Hunter Edition', 'Sportsman 600 EPS SP'],
    'rzr_rzr-xp.html': ['RZR XP', 'RZR XP 4'],
}
for page, names in PAGES.items():
    f = os.path.join(PO, page)
    if not os.path.exists(f): continue
    s = open(f, encoding='utf-8', errors='ignore').read()
    sections = re.findall(r'<section class="container model-trim-specs-full.*?</section>', s, re.S)
    if len(sections) != len(names):
        sys.exit(f'{page}: {len(sections)} tablas para {len(names)} acabados')
    for name, sec in zip(names, sections):
        tabs = [html.unescape(t) for t in re.findall(r'specs-tab">(.*?)</div>', sec)]
        lists = re.findall(r'<dl>(.*?)</dl>', sec, re.S)
        groups = [[t.replace(' & ', ' y '), [[html.unescape(k), re.sub(r'<[^>]+>', ' ', v)] for k, v in re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', l, re.S)]]
                  for t, l in zip(tabs, lists)]
        groups = clean(groups)
        specs['polaris:' + name] = {'fig': figures(groups), 'groups': groups, 'pdf': '', 'src': 'polaristeruel.es'}

# --- Polaris, resto de la gama: tablas copiadas de polaris-spain.com (web oficial de Polaris España) el 16 de diciembre de 2026,
#     porque polaristeruel.es rechazaba las descargas. Están en data/specs-polaris-es.json, con la ficha y el acabado de cada una.
extra = os.path.join(ROOT, 'data', 'specs-polaris-es.json')
if os.path.exists(extra):
    for name, v in json.load(open(extra, encoding='utf-8')).items():
        if 'polaris:' + name in specs: continue
        groups = []
        for title, rows in v['grupos']:
            keep = []
            for k, val in rows:
                val = re.sub(r'(\d)[«»]', r'\1"', val.replace('\n', ' ')).strip()
                val = re.sub(r'^\((?=[^)]*$)', '', val)                       # un paréntesis que se abre y no se cierra
                if re.search(r'de la caja', k) and not re.search(r'\d\s*x\s*\d', val): continue   # en su web esa fila trae el dato de otra
                if name == 'RZR PRO R' and k == 'Tipo Motor':
                    val = val.replace(' turboalimentado', '')      # el Pro R es atmosférico (lo dice su propia ficha); el turbo es el Boost
                keep.append([k, val])
            groups.append([title.replace(' & ', ' y '), keep])
        groups = clean(groups)
        specs['polaris:' + name] = {'fig': figures(groups), 'groups': groups, 'pdf': '', 'src': 'polaris-spain.com'}

json.dump(specs, open(os.path.join(ROOT, 'data', 'specs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(specs), 'fichas con especificaciones;', sum(len(r) for v in specs.values() for _, r in v['groups']), 'datos')
