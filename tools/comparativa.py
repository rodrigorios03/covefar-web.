#!/usr/bin/env python3
"""Vista de prueba para elegir cómo se llega desde un modelo a la web de su marca: la carpeta artefacto/.

Es la web tal cual (tools/publicar.py) más un selector flotante con las tres versiones, que cambia
`data-marcas` en <html>: «salir», «boton» o «dentro». Nada de esto va en la web que se publica.

Uso: python3 tools/comparativa.py [RAIZ] [SALIDA]
"""
import os, shutil, subprocess, sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'artefacto'))
subprocess.check_call([sys.executable, os.path.join(ROOT, 'tools', 'publicar.py'), ROOT])
if os.path.isdir(OUT): shutil.rmtree(OUT)
shutil.copytree(os.path.join(ROOT, 'dist'), OUT)
for f in ('_headers', 'version.txt', 'robots.txt'):
    if os.path.exists(os.path.join(OUT, f)): os.remove(os.path.join(OUT, f))
shutil.rmtree(os.path.join(OUT, 'editar'))
for m in ('polaris', 'cfmoto'):
    shutil.copy(os.path.join(ROOT, 'tools', 'comparativa', f'captura-{m}.jpg'), os.path.join(OUT, 'img', f'captura-{m}.jpg'))

EXTRA = '''<style>
.cmp { position: fixed; left: 50%; bottom: 14px; z-index: 2147483000; transform: translateX(-50%); display: flex; align-items: center; gap: 4px; max-width: calc(100% - 16px); padding: 5px; border-radius: 14px; background: #0f172a; color: #fff; font: 500 13px/1.2 var(--font, system-ui, sans-serif); box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35); }
.cmp b { padding: 0 8px 0 10px; font-weight: 600; white-space: nowrap; opacity: 0.7; }
.cmp button { min-height: 40px; padding: 4px 12px; border: 0; border-radius: 10px; background: none; color: inherit; font: inherit; text-align: left; cursor: pointer; }
.cmp button { white-space: nowrap; }
body.is-intro .cmp, body.is-intro .cmp__say { display: none; }
.cmp button small { display: block; font-size: 11px; font-weight: 400; opacity: 0.7; }
.cmp button[aria-pressed="true"] { background: #fff; color: #0f172a; }
.cmp__say { position: fixed; left: 50%; bottom: 76px; z-index: 2147483000; transform: translateX(-50%); width: max-content; max-width: calc(100% - 24px); padding: 10px 14px; border-radius: 10px; background: #fff; color: #0f172a; font: 14px/1.35 var(--font, system-ui, sans-serif); box-shadow: 0 6px 24px rgba(0, 0, 0, 0.3); }
@media (max-width: 720px) { .cmp { bottom: 84px; } .cmp b { display: none; } .cmp button { flex: 1; padding: 4px 9px; } .cmp__say { bottom: 146px; } }
@media print { .cmp, .cmp__say { display: none; } }
</style>
<script>
// Vista de prueba: selector de las tres versiones. No está en la web que se publica.
window.CAPTURA_WEB = { 'Polaris Teruel': 'img/captura-polaris.jpg', 'CFMOTO': 'img/captura-cfmoto.jpg' };
(function () {
  var V = [['salir', 'Versión 1', 'Sale a la marca', 'Versión 1: al tocar un modelo de Polaris o CFMOTO se abre la web de la marca en otra pestaña. No hay ficha.'],
           ['boton', 'Versión 2', 'Ficha con botón', 'Versión 2: el modelo abre nuestra ficha, con un botón «Ver y configurar» que abre la web de la marca en otra pestaña.'],
           ['dentro', 'Versión 3', 'Marca dentro', 'Versión 3: el mismo botón abre la web de la marca en una ventana dentro de Covefar, con «Volver a Covefar».']];
  var bar = document.createElement('div'), say = null, t = 0;
  bar.className = 'cmp'; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'Versión que se está viendo');
  bar.innerHTML = '<b>Comparar</b>' + V.map(function (v) { return '<button type="button" data-v="' + v[0] + '">' + v[1] + '<small>' + v[2] + '</small></button>'; }).join('');
  function pon(k, habla) {
    document.documentElement.setAttribute('data-marcas', k);
    [].forEach.call(bar.querySelectorAll('button'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === k)); });
    if (!habla) return;
    if (!say) { say = document.createElement('p'); say.className = 'cmp__say'; say.setAttribute('role', 'status'); document.body.appendChild(say); }
    say.textContent = V.filter(function (v) { return v[0] === k; })[0][3]; say.hidden = false;
    clearTimeout(t); t = setTimeout(function () { say.hidden = true; }, 6000);
  }
  bar.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) pon(b.getAttribute('data-v'), true); });
  document.body.appendChild(bar); pon('salir', false);
  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('a[href="editar/"]') : null;
    if (!a) return;
    e.preventDefault(); pon(document.documentElement.getAttribute('data-marcas'), false);
    if (!say) { say = document.createElement('p'); say.className = 'cmp__say'; document.body.appendChild(say); }
    say.textContent = 'El editor de la tienda no va en esta comparación. Sigue como estaba.'; say.hidden = false;
    clearTimeout(t); t = setTimeout(function () { say.hidden = true; }, 5000);
  }, true);
})();
</script>
</body>'''
web = os.path.join(OUT, 'index.html')
s = open(web, encoding='utf-8').read()
assert s.count('</body>') == 1
open(web, 'w', encoding='utf-8').write(s.replace('</body>', EXTRA))
n = sum(len(fs) for _, _, fs in os.walk(OUT))
print('listo:', OUT, n, 'archivos')
