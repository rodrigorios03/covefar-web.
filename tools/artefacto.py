#!/usr/bin/env python3
"""Prepara la vista de prueba de la web para publicarla como artefacto de Claude: la carpeta artefacto/.

Un artefacto no tiene servidor, así que el editor de la tienda va en modo de prueba: pide la contraseña
de verdad (solo viaja su huella, no la contraseña), enseña los datos de data/ y deja tocarlo todo, pero
«Guardar» no guarda ni cambia la web. Nada de esto está en la web que se publica: se añade solo aquí.

Uso: CLAVE_EDITOR=... python3 tools/artefacto.py [RAIZ] [SALIDA]
"""
import hashlib, json, os, re, shutil, subprocess, sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'artefacto'))
clave = re.sub(r'[^A-Z0-9]', '', os.environ.get('CLAVE_EDITOR', '').upper())
if len(clave) < 12:
    sys.exit('Falta CLAVE_EDITOR (la contraseña del editor) en el entorno.')
HUELLA = hashlib.sha256(clave.encode()).hexdigest()

subprocess.check_call([sys.executable, os.path.join(ROOT, 'tools', 'publicar.py'), ROOT])
if os.path.isdir(OUT): shutil.rmtree(OUT)
shutil.copytree(os.path.join(ROOT, 'dist'), OUT)
for f in ('_headers', 'version.txt'):
    os.remove(os.path.join(OUT, f))

# --- los datos que enseña el editor de prueba
J = lambda *p: json.load(open(os.path.join(ROOT, 'data', *p), encoding='utf-8'))
def modelos(marca):
    d = os.path.join(ROOT, 'data', marca)
    return {f[:-5]: J(marca, f) for f in sorted(os.listdir(d)) if f.endswith('.json')}
datos = {'base': 'prueba', 'polaris': modelos('polaris'), 'cfmoto': modelos('cfmoto'), 'talaria': modelos('talaria'), 'remolques': J('remolques.json'),
         'tienda': J('tienda.json'), 'textos': J('textos.json'), 'estructura': J('estructura.json')}
json.dump(datos, open(os.path.join(OUT, 'editar', 'datos-prueba.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

def cambia(path, old, new):
    s = open(path, encoding='utf-8').read()
    if s.count(old) != 1: sys.exit(f'{os.path.relpath(path, OUT)}: no encuentro dónde poner «{old[:40]}»')
    open(path, 'w', encoding='utf-8').write(s.replace(old, new))

# --- la web: «Editar página» abre el editor encima, porque el artefacto es una sola página
WEB = '''<script>
// Vista de prueba (artefacto): «Editar página» abre el editor encima de la web.
(function () {
  var marco = null;
  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('a[href="editar/"]') : null;
    if (!a) return;
    e.preventDefault();
    if (marco) return;
    marco = document.createElement('iframe');
    marco.src = 'editar/index.html'; marco.title = 'Editar la web de Covefar';
    marco.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;border:0;z-index:2147483647;background:#f3f3f1';
    document.body.appendChild(marco); document.documentElement.style.overflow = 'hidden';
  }, true);
  window.addEventListener('message', function (e) {
    if (e.data !== 'covefar-cerrar-editor' || !marco) return;
    marco.remove(); marco = null; document.documentElement.style.overflow = '';
  });
})();
</script>
</body>'''
web = os.path.join(OUT, 'index.html')
cambia(web, '</body>', WEB)
s = open(web, encoding='utf-8').read()
s = re.sub(r'(<meta name="claude:search" content="[^"]*)(">)', lambda m: m.group(1) + ' En el pie, «Editar página» abre un editor de prueba con contraseña que no guarda nada.' + m.group(2), s, count=1)
open(web, 'w', encoding='utf-8').write(s)

# --- el editor: un servidor de mentira dentro de la propia página
EDITOR = '''<meta name="claude:search" content="Editor de prueba de la web de Covefar. Pide una contraseña y deja cambiar precios, fotos, horario y textos de los catálogos de Polaris, CFMOTO, Talaria y remolques con formularios. Es una demostración: nada se guarda.">
<style>.prueba { background: #a8663c; color: #fff; text-align: center; padding: 8px 16px; font-size: 14px; }</style>
<script>
// Vista de prueba (artefacto): no hay servidor. Estas respuestas sustituyen a /api/ y no guardan nada.
(function () {
  var HUELLA = '__HUELLA__', D = null, real = window.fetch.bind(window);
  function sha256(s) {
    function rr(v, a) { return (v >>> a) | (v << (32 - a)); }
    var mp = Math.pow, mw = mp(2, 32), i, j, out = '', w = [], bits = s.length * 8, h = [], k = [], n = 0, comp = {};
    for (var c = 2; n < 64; c++) if (!comp[c]) { for (i = 0; i < 313; i += c) comp[i] = c; h[n] = (mp(c, 0.5) * mw) | 0; k[n++] = (mp(c, 1 / 3) * mw) | 0; }
    s += '\\x80'; while (s.length % 64 - 56) s += '\\x00';
    for (i = 0; i < s.length; i++) w[i >> 2] |= s.charCodeAt(i) << ((3 - i) % 4) * 8;
    w[w.length] = (bits / mw) | 0; w[w.length] = bits;
    for (j = 0; j < w.length;) {
      var x = w.slice(j, j += 16), old = h; h = h.slice(0, 8);
      for (i = 0; i < 64; i++) {
        var a = h[0], e = h[4], p = x[i - 15], q = x[i - 2];
        var t1 = h[7] + (rr(e, 6) ^ rr(e, 11) ^ rr(e, 25)) + ((e & h[5]) ^ (~e & h[6])) + k[i] +
          (x[i] = i < 16 ? x[i] : (x[i - 16] + (rr(p, 7) ^ rr(p, 18) ^ (p >>> 3)) + x[i - 7] + (rr(q, 17) ^ rr(q, 19) ^ (q >>> 10))) | 0);
        var t2 = (rr(a, 2) ^ rr(a, 13) ^ rr(a, 22)) + ((a & h[1]) ^ (a & h[2]) ^ (h[1] & h[2]));
        h = [(t1 + t2) | 0].concat(h); h[4] = (h[4] + t1) | 0;
      }
      for (i = 0; i < 8; i++) h[i] = (h[i] + old[i]) | 0;
    }
    for (i = 0; i < 8; i++) for (j = 3; j + 1; j--) { var b = (h[i] >> (j * 8)) & 255; out += (b < 16 ? '0' : '') + b.toString(16); }
    return out;
  }
  function responde(obj, status) { return new Response(JSON.stringify(obj), { status: status || 200, headers: { 'content-type': 'application/json' } }); }
  function espera(ms) { return new Promise(function (ok) { setTimeout(ok, ms); }); }
  function datos() { return D ? Promise.resolve(D) : real('datos-prueba.json').then(function (r) { return r.json(); }).then(function (d) { D = d; return d; }); }
  window.fetch = function (url, opt) {
    url = String(url);
    if (url.indexOf('version.txt') >= 0) return Promise.resolve(new Response('', { status: 404 }));
    if (url.indexOf('../api/') !== 0) return real(url, opt);
    var ruta = url.slice(7), cuerpo = opt && opt.body ? JSON.parse(opt.body) : {};
    if (ruta === 'entrar') {
      var ok = sha256(String(cuerpo.clave || '').toUpperCase().replace(/[^A-Z0-9]/g, '')) === HUELLA;
      return espera(ok ? 300 : 1500).then(function () {
        return ok ? responde({ token: 'prueba', caduca: Math.floor(Date.now() / 1000) + 7 * 24 * 3600 }) : responde({ error: 'Contraseña incorrecta.' }, 401);
      });
    }
    if (ruta === 'datos') return datos().then(function (d) { return responde(d); });
    if (ruta === 'guardar') return datos().then(function (d) {
      (cuerpo.cambios || []).forEach(function (c) {        // el cambio se queda en esta pantalla
        var m = /^data\\/(polaris|cfmoto|talaria)\\/(.+)\\.json$/.exec(c.ruta), suelto = /^data\\/(remolques|tienda|textos)\\.json$/.exec(c.ruta);
        if (m && c.borrar) delete d[m[1]][m[2]]; else if (m) d[m[1]][m[2]] = c.json; else if (suelto) d[suelto[1]] = c.json;
      });
      return espera(500).then(function () { return responde({ ok: true, base: 'prueba' }); });
    });
    return Promise.resolve(responde({ error: 'No existe.' }, 404));
  };
  document.addEventListener('DOMContentLoaded', function () {
    var aviso = document.createElement('div'); aviso.className = 'prueba';
    aviso.textContent = 'Modo de prueba: puedes tocarlo todo. Nada se guarda ni cambia la web.';
    document.body.insertBefore(aviso, document.body.firstChild);
    new MutationObserver(function (ms) {
      ms.forEach(function (m) { [].forEach.call(m.addedNodes, function (n) {
        if (n.classList && n.classList.contains('toast') && /^Guardado/.test(n.textContent)) n.textContent = 'Modo de prueba: el cambio se queda en esta pantalla. En la web publicada se guardaría y saldría en un par de minutos.';
      }); });
    }).observe(document.body, { childList: true });
  });
  document.addEventListener('click', function (e) {          // «Volver a la web» cierra el editor
    var a = e.target.closest ? e.target.closest('a[href="../"]') : null;
    if (!a) return;
    e.preventDefault();
    if (window.parent !== window) window.parent.postMessage('covefar-cerrar-editor', '*');
  }, true);
})();
</script>
</head>'''.replace('__HUELLA__', HUELLA)
cambia(os.path.join(OUT, 'editar', 'index.html'), '</head>', EDITOR)

n = sum(len(fs) for _, _, fs in os.walk(OUT))
print(f'artefacto listo: {os.path.relpath(OUT, ROOT)}/ ({n} archivos)')
