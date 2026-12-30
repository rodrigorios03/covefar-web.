#!/usr/bin/env python3
"""Compara el catálogo de `data/` con las webs oficiales de las marcas y, si se le pide, lo pone al día.

    python3 -I tools/sincronizar.py "$PWD"                 solo mira y escribe el informe
    python3 -I tools/sincronizar.py "$PWD" --aplicar       además cambia precio y oferta en data/
    python3 -I tools/sincronizar.py "$PWD" --enlaces       apunta en cada modelo su página en la web de la marca («web»)

Es una PRUEBA: no está conectado a la publicación. Lee solo páginas públicas:
  - Polaris: las páginas de gama de polaristeruel.es (la web oficial de la tienda).
  - CFMOTO: el menú de modelos de cfmoto.es.

Reglas para no romper nada:
  - Si una web no responde o se leen menos de MINIMO modelos, esa marca no se toca.
  - Un precio que cambia más de SALTO (en tanto por uno) no se aplica: se apunta para que lo mire alguien.
  - Nunca borra un modelo ni lo esconde: lo que ha dejado de salir en la web de la marca se apunta.
  - Los modelos nuevos se apuntan, no se crean: les faltan foto, gama y ficha.
  - Un modelo con "sincronizar": false en su archivo no se toca.
El informe sale en `sincronizacion.json` (o donde diga --informe).
"""
import html, json, os, re, sys, unicodedata, urllib.request, datetime

UA = 'Mozilla/5.0 (compatible; covefar-web-sincronizar/0.1)'
MINIMO = {'polaris': 25, 'cfmoto': 25}
SALTO = 0.25
POLARIS = 'https://www.polaristeruel.es'
GAMAS_POLARIS = ['sportsman', 'rzr', 'ranger', 'general', 'youth']
CFMOTO = 'https://cfmoto.es'
# Nombre en la web de la marca -> archivo del catálogo, donde no coinciden solos.
ALIAS = {
    'cfmoto': {'c5': 'c5-touring', 'c6-pro': 'c6-pro-pro-touring', 'u10-pro': 'u10-pro-highland',
               'u10-pro-xl': 'u10-xl-pro', 'z10': 'z10-turbo', 'z10-4': 'z10-4-turbo',
               'zforce-950-sport': 'zforce-950', 'zforce-950-sport-4': 'zforce-950-4'},
    'polaris': {},
}


def bajar(url):
    r = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(r, timeout=40) as f:
        return f.read().decode('utf-8', 'replace')


def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def euros(s):
    n = re.sub(r'\D', '', s or '')
    return int(n) if n else None


def texto(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def leer_polaris(leer=bajar):
    """Una tarjeta por modelo en cada página de gama: nombre, precio de catálogo y, si lo hay, precio rebajado."""
    out = {}
    for g in GAMAS_POLARIS:
        h = leer(f'{POLARIS}/{g}/')
        tarjetas = re.findall(r'<a href="([^"]+)" class="model">(.*?)</a>', h, re.S)
        if not tarjetas:  # una gama con un solo modelo (General) abre directamente su ficha
            t = re.search(r'<h1>(.*?)</h1>', h, re.S)
            p = re.search(r'model-trim-header-text-price">(.*?)</div>', h, re.S)
            if t and p:
                out.setdefault(slug(texto(t.group(1))), {
                    'nombre': texto(t.group(1)), 'precio': euros(texto(p.group(1))), 'oferta': None,
                    'enlace': f'{POLARIS}/{g}/', 'foto': None})
        for a in tarjetas:
            nombre = texto(re.search(r'<h3>(.*?)</h3>', a[1], re.S).group(1))
            viejo = re.search(r'gt2-price-old">(.*?)</span>', a[1], re.S)
            ahora = re.search(r'sales-price[^"]*">(.*?)</span>', a[1], re.S)
            suelto = re.search(r'price-wrapper">(.*?)</p>', a[1], re.S)
            if viejo and ahora:
                precio, oferta = euros(viejo.group(1)), euros(ahora.group(1))
            else:
                precio, oferta = euros(texto(suelto.group(1)) if suelto else ''), None
            foto = re.search(r'<img[^>]+src="([^"]+)"', a[1])
            out.setdefault(slug(nombre), {
                'nombre': nombre, 'precio': precio, 'oferta': oferta if oferta != precio else None,
                'enlace': POLARIS + html.unescape(a[0]), 'foto': POLARIS + foto.group(1) if foto else None})
    return out


def leer_cfmoto(leer=bajar):
    """El menú de cfmoto.es lleva todos los modelos con su precio y el de promoción."""
    h = leer(CFMOTO + '/')
    out = {}
    for it in re.split(r'<div role="listitem"', h)[1:]:
        m = re.search(r'<a href="(/(?:moto|atv)/[^"]+)"', it)
        t = re.search(r'vehicle-list-item-title[^"]*">(.*?)</div>', it, re.S)
        if not m or not t:
            continue
        # Hay dos bloques de precio y el que no toca lleva «w-condition-invisible».
        normal = re.search(r'class="vehicle-list-item-price([^"]*)".*?class="price-number[^"]*">(\d*)<', it, re.S)
        promo = re.search(r'class="vehicle-list-item-promo-price([^"]*)".*?price-discount-number[^"]*">(\d*)<'
                          r'.*?class="price-number[^"]*">(\d*)<', it, re.S)
        precio = oferta = None
        if promo and 'invisible' not in promo.group(1) and promo.group(3):
            precio, oferta = euros(promo.group(2)), euros(promo.group(3))
        elif normal:
            precio = euros(normal.group(2))
        prox = re.search(r'vehicle-list-item-availability([^"]*)"', it)
        foto = re.search(r'<img[^>]+src="([^"]+)"', it)
        clave = m.group(1).rsplit('/', 1)[1]
        out.setdefault(clave, {
            'nombre': texto(t.group(1)), 'precio': precio, 'oferta': oferta if oferta != precio else None,
            'enlace': CFMOTO + m.group(1), 'foto': html.unescape(foto.group(1)) if foto else None,
            'proximamente': bool(prox and 'invisible' not in prox.group(1))})
    return out


def comparar(raiz, marca, web):
    d = os.path.join(raiz, 'data', marca)
    alias = ALIAS[marca]
    nuestros = {f[:-5]: json.load(open(os.path.join(d, f), encoding='utf-8'))
                for f in sorted(os.listdir(d)) if f.endswith('.json')}
    vistos, cambios, dudas, nuevos, enlaces = set(), [], [], [], {}
    for clave, w in web.items():
        k = alias.get(clave, clave)
        if k not in nuestros:
            k = next((n for n, m in nuestros.items() if slug(m['nombre']) == slug(w['nombre'])), None)
        if k is None:
            nuevos.append(w)
            continue
        vistos.add(k)
        m = nuestros[k]
        enlaces[k] = w['enlace']
        if m.get('sincronizar') is False or w['precio'] is None:
            continue
        antes = (m.get('precio'), m.get('oferta'))
        despues = (w['precio'], w['oferta'])
        if antes == despues:
            continue
        c = {'archivo': f'data/{marca}/{k}.json', 'nombre': m['nombre'], 'enlace': w['enlace'],
             'precio': [antes[0], despues[0]], 'oferta': [antes[1], despues[1]]}
        salta = antes[0] and abs(despues[0] - antes[0]) / antes[0] > SALTO
        (dudas if salta else cambios).append(c)
    faltan = [{'archivo': f'data/{marca}/{k}.json', 'nombre': m['nombre']}
              for k, m in nuestros.items() if k not in vistos and m.get('visible', True)]
    if '--enlaces' in sys.argv:  # apunta en cada modelo la dirección de su página en la web de la marca
        for k, url in enlaces.items():
            if nuestros[k].get('web') != url:
                nuestros[k]['web'] = url
                with open(os.path.join(d, k + '.json'), 'w', encoding='utf-8') as f:
                    json.dump(nuestros[k], f, ensure_ascii=False, indent=2)
                    f.write('\n')
    return {'leidos': len(web), 'en_catalogo': len(nuestros), 'cambios': cambios, 'a_revisar': dudas,
            'nuevos_en_la_marca': nuevos, 'ya_no_salen_en_la_marca': faltan}


def aplicar(raiz, cambios):
    for c in cambios:
        p = os.path.join(raiz, c['archivo'])
        m = json.load(open(p, encoding='utf-8'))
        m['precio'], m['oferta'] = c['precio'][1], c['oferta'][1]
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(m, f, ensure_ascii=False, indent=2)
            f.write('\n')


def main():
    raiz = sys.argv[1]
    informe_en = sys.argv[sys.argv.index('--informe') + 1] if '--informe' in sys.argv else os.path.join(raiz, 'sincronizacion.json')
    informe = {'fecha': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'), 'marcas': {}}
    for marca, leer in (('polaris', leer_polaris), ('cfmoto', leer_cfmoto)):
        try:
            web = leer()
            if len(web) < MINIMO[marca]:
                raise RuntimeError(f'solo se han leído {len(web)} modelos; la web ha cambiado o está a medias')
        except Exception as e:  # la marca se queda como estaba
            informe['marcas'][marca] = {'error': str(e)}
            print(f'AVISO {marca}: no se toca ({e})')
            continue
        r = comparar(raiz, marca, web)
        informe['marcas'][marca] = r
        print(f"{marca}: {r['leidos']} leídos, {len(r['cambios'])} cambios, {len(r['a_revisar'])} a revisar, "
              f"{len(r['nuevos_en_la_marca'])} nuevos, {len(r['ya_no_salen_en_la_marca'])} que ya no salen")
        if '--aplicar' in sys.argv:
            aplicar(raiz, r['cambios'])
    with open(informe_en, 'w', encoding='utf-8') as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()
