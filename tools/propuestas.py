#!/usr/bin/env python3
"""Prepara las propuestas de diseño (propuestas/a.html, b.html y c.html) a partir de data/.

Las tres leen el mismo catálogo que la web: lo que cambie en data/ cambia en ellas.
  python3 -I tools/propuestas.py [RAIZ]            escribe propuestas/datos.js y propuestas/specs.js
  python3 -I tools/propuestas.py [RAIZ] --salida   además monta propuestas/_salida/{a,b,c}/, cada una
                                                   una carpeta suelta con su página y sus fotos, y
                                                   unico.html: lo mismo en un solo archivo, para enseñarlo
"""
import base64, json, mimetypes, os, re, shutil, sys

args = [a for a in sys.argv[1:] if not a.startswith('--')]
ROOT = os.path.abspath(args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
P = os.path.join(ROOT, 'propuestas')
J = lambda *p: json.load(open(os.path.join(ROOT, 'data', *p), encoding='utf-8'))

est, textos, tienda, rem = J('estructura.json'), J('textos.json'), J('tienda.json'), J('remolques.json')

def uso(marca, gama, grupo, nombre):
    if grupo == 'infantiles' or gama == 'junior': return 'infantil'
    if marca == 'talaria': return 'electrica'
    return {'sportsman': 'quad', 'cforce': 'quad', 'rzr': 'deportivo', 'zforce': 'deportivo',
            'ranger': 'trabajo', 'uforce': 'trabajo', 'general': 'trabajo', 'motos': 'moto'}.get(gama, 'quad')

modelos, specs = [], {}
for marca in ('polaris', 'cfmoto', 'talaria'):
    d = os.path.join(ROOT, 'data', marca)
    orden_gamas = [g['id'] for g in est[marca]['gamas']]
    lista = []
    for f in sorted(os.listdir(d)):
        if not f.endswith('.json'): continue
        m = J(marca, f)
        if not m.get('visible', True): continue
        gama, _, grupo = (m.get('gama') or '').partition('/')
        foto = m.get('foto') or ''
        if foto and not os.path.exists(os.path.join(ROOT, foto.lstrip('/'))):
            print('AVISO: falta la foto de', f); foto = ''
        mid = f'{marca}-{f[:-5]}'
        lista.append({
            'id': mid, 'marca': marca, 'nombre': m.get('nombre', ''), 'gama': gama, 'grupo': grupo,
            'uso': uso(marca, gama, grupo, m.get('nombre', '')), 'precio': m.get('precio'), 'oferta': m.get('oferta'),
            'carnet': m.get('carnet') or '', 'etiqueta': m.get('etiqueta') or '', 'foto': foto.lstrip('/'),
            'desc': m.get('descripcion') or '', 'cifras': [[c['dato'], c['valor']] for c in (m.get('cifras') or [])][:4],
            '_o': (orden_gamas.index(gama) if gama in orden_gamas else 99, m.get('orden') if m.get('orden') is not None else 999, m.get('precio') or 0),
        })
        specs[mid] = [[g['grupo'], [[r['dato'], r['valor']] for r in g['filas']]] for g in (m.get('especificaciones') or [])]
    lista.sort(key=lambda x: x['_o'])
    for x in lista: del x['_o']
    modelos += lista

gamas = {marca: [{'id': g['id'], 'titulo': g['titulo'], 'tipo': g['tipo'],
                  'texto': (textos.get(marca, {}).get('gamas', {}).get(g['id'], {}) or {}).get('texto', '')}
                 for g in est[marca]['gamas']] for marca in ('polaris', 'cfmoto', 'talaria')}
remolques = [{'id': t['id'], 'titulo': t['titulo'], 'uno': t['uno'], 'fotos': [f.lstrip('/') for f in rem.get(t['id'], [])]}
             for t in est['remolques']['tipos']]
datos = {'modelos': modelos, 'gamas': gamas, 'remolques': remolques, 'tienda': tienda,
         'textos': {k: {c: v for c, v in textos.get(k, {}).items() if isinstance(v, str)} for k in ('polaris', 'cfmoto', 'talaria', 'remolques')}}
dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
open(os.path.join(P, 'datos.js'), 'w', encoding='utf-8').write('window.COVEFAR=' + dump(datos) + ';\n')
open(os.path.join(P, 'specs.js'), 'w', encoding='utf-8').write('window.COVEFAR_SPECS=' + dump(specs) + ';\n')
print(len(modelos), 'modelos;', sum(len(r['fotos']) for r in remolques), 'fotos de remolques')

if '--salida' in sys.argv:
    OUT = os.path.join(P, '_salida')
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    fotos = {m['foto'] for m in modelos if m['foto']} | {f for r in remolques for f in r['fotos']} | {'img/logo.png', 'img/tienda.webp'}
    for v in 'abc':
        o = os.path.join(OUT, v); os.makedirs(o)
        html = open(os.path.join(P, v + '.html'), encoding='utf-8').read()
        assert html.count('data-raiz=".."') == 1
        html = html.replace('data-raiz=".."', 'data-raiz="."')
        usados = set(re.findall(r'letra/[\w.-]+\.woff2|escenas/[\w.-]+\.(?:webp|jpg)', html + open(os.path.join(P, 'comun.js'), encoding='utf-8').read()))
        open(os.path.join(o, 'index.html'), 'w', encoding='utf-8').write(html)
        for f in ['datos.js', 'specs.js', 'comun.js', 'comun.css'] + sorted(usados):
            os.makedirs(os.path.dirname(os.path.join(o, f)), exist_ok=True); shutil.copy(os.path.join(P, f), os.path.join(o, f))
        for f in sorted(fotos):
            os.makedirs(os.path.dirname(os.path.join(o, f)), exist_ok=True); shutil.copy(os.path.join(ROOT, f), os.path.join(o, f))
        n = sum(len(fs) for _, _, fs in os.walk(o)); print(v, n, 'archivos')

        # todo en un archivo: estilos, letras, guiones y fotos dentro de la página
        uri = lambda p: 'data:' + (mimetypes.guess_type(p)[0] or 'font/woff2') + ';base64,' + base64.b64encode(open(p, 'rb').read()).decode()
        lee = lambda f: open(os.path.join(P, f), encoding='utf-8').read()
        u = html.replace('<link rel="stylesheet" href="comun.css">', '<style>\n' + lee('comun.css') + '</style>')
        dentro = 'window.COVEFAR_DENTRO=' + dump({f: uri(os.path.join(ROOT, f)) for f in sorted(fotos)}) + ';'
        u = u.replace('<script src="datos.js"></script>', '<script>' + lee('datos.js') + lee('specs.js') + dentro + '</script>')
        u = u.replace('<script src="comun.js"></script>', '<script>\n' + lee('comun.js') + '</script>')
        for f in sorted(usados, key=len, reverse=True): u = u.replace(f, uri(os.path.join(P, f)))
        assert 'src="comun' not in u and 'href="comun' not in u
        open(os.path.join(o, 'unico.html'), 'w', encoding='utf-8').write(u)
