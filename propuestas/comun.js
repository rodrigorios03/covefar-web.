/* Lo que comparten las tres propuestas: el catálogo (datos.js, que sale de data/), los precios,
   la ficha de cada modelo y el selector de remolques. Cada propuesta pone su diseño encima. */
(function () {
  const C = window.COVEFAR;
  const RAIZ = document.documentElement.dataset.raiz || '.';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  C.esc = esc;
  C.src = p => (window.COVEFAR_DENTRO || {})[p] || RAIZ + '/' + p;   // COVEFAR_DENTRO: las fotos metidas en la página (--unico)
  C.MARCAS = { polaris: 'Polaris', cfmoto: 'CFMOTO', talaria: 'Talaria' };
  C.USOS = [
    { id: 'quad', titulo: 'Quads', uno: 'Quad' },
    { id: 'trabajo', titulo: 'Buggys de trabajo', uno: 'Buggy de trabajo' },
    { id: 'deportivo', titulo: 'Buggys deportivos', uno: 'Buggy deportivo' },
    { id: 'moto', titulo: 'Motos', uno: 'Moto' },
    { id: 'electrica', titulo: 'Eléctricas', uno: 'Moto eléctrica' },
    { id: 'infantil', titulo: 'Infantiles', uno: 'Infantil' }
  ];
  C.usoDe = m => C.USOS.find(u => u.id === m.uso);
  C.gamaDe = m => (C.gamas[m.marca] || []).find(g => g.id === m.gama) || { titulo: '', tipo: '' };
  C.porId = id => C.modelos.find(m => m.id === id);
  C.ahora = m => m.oferta || m.precio || 0;
  C.eur = n => n.toLocaleString('es-ES', { maximumFractionDigits: 0, useGrouping: 'always' }).replace(/\s/g, '.') + ' €';
  /* El precio de un modelo: el de oferta con el anterior tachado, o «Consultar precio». */
  C.precio = m => {
    if (!C.ahora(m)) return '<span class="pvp pvp--consulta">Consultar precio</span>';
    return '<span class="pvp"><small>Desde</small> <b>' + C.eur(C.ahora(m)) + '</b>' +
      (m.oferta && m.precio > m.oferta ? ' <s>' + C.eur(m.precio) + '</s>' : '') + '</span>';
  };
  C.telefono = C.tienda.telefono;
  C.tel = 'tel:+34' + C.tienda.telefono.replace(/\D/g, '');
  C.correoPara = asunto => 'mailto:' + C.tienda.correo + '?subject=' + encodeURIComponent(asunto);
  C.MAPA = 'https://www.google.com/maps/dir/?api=1&destination=Covefar%2C+Ctra.+Alca%C3%B1iz+65%2C+44003+Teruel';

  /* Para qué se quiere el remolque. Cada uso tira de un tipo de data/remolques.json. */
  const tipo = id => C.remolques.find(r => r.id === id) || { fotos: [], titulo: '' };
  C.REMOLQUE_USOS = [
    { id: 'caballos', titulo: 'Caballos', frase: 'Llevar uno o dos caballos', texto: 'Remolques de uno y dos caballos, con rampa trasera y puerta de servicio.',
      marcas: [{ nombre: 'Ifor Williams', url: 'https://www.iwt.co.uk/' }, { nombre: 'Cheval Liberté', url: 'https://www.cheval-liberte.com/' }] },
    { id: 'ganadero', titulo: 'Ganado', frase: 'Mover ovejas, terneros o cerdos', texto: 'Ganaderos de uno y dos ejes, con laterales de chapa o de rejilla.' },
    { id: 'perros', titulo: 'Perros', frase: 'Salir de caza con la rehala', texto: 'Remolques con departamentos ventilados y portón por cada lado.' },
    { id: 'carga', titulo: 'Carga y leña', frase: 'Leña, escombro, muebles o herramienta', texto: 'De carga abiertos, con sobrelaterales, basculantes y con toldo.' },
    { id: 'plataformas', titulo: 'Coches y maquinaria', frase: 'Subir un coche, un tractor pequeño o una mini', texto: 'Plataformas y portacoches de dos ejes, con rampas.' },
    { id: 'motos', titulo: 'Motos y quads', frase: 'Llevar la moto, el quad o el buggy', texto: 'Portamotos de uno a tres raíles y plataformas para quad.' }
  ].map(u => Object.assign(u, { fotos: tipo(u.id).fotos, tipo: tipo(u.id).titulo }));

  C.hoy = () => { const d = new Date().getDay(); return d === 0 ? 2 : d === 6 ? 1 : 0; };  // fila del horario de tienda.json
  C.horario = () => C.tienda.horario.map((h, i) =>
    '<div class="hor' + (i === C.hoy() ? ' hor--hoy' : '') + '"><dt>' + esc(h.dias) + '</dt><dd>' + esc(h.horas) + '</dd></div>').join('');

  /* ---------- la ficha de un modelo: una ventana encima de la página ---------- */
  let dlg;
  function specsListas() {
    if (window.COVEFAR_SPECS) return Promise.resolve();
    return new Promise(ok => { const s = document.createElement('script'); s.src = 'specs.js'; s.onload = s.onerror = ok; document.head.appendChild(s); });
  }
  C.ficha = id => {
    const m = C.porId(id); if (!m) return;
    if (!dlg) {
      dlg = document.createElement('dialog'); dlg.className = 'ficha'; document.body.appendChild(dlg);
      dlg.addEventListener('click', e => { if (e.target === dlg || e.target.closest('[data-cerrar]')) dlg.close(); });
    }
    const g = C.gamaDe(m), nota = (C.textos[m.marca] || {}).nota || '';
    const sellos = [m.etiqueta, m.carnet && 'Carnet ' + m.carnet].filter(Boolean).map(s => '<span class="sello">' + esc(s) + '</span>').join('');
    dlg.innerHTML =
      '<article class="ficha__caja" aria-labelledby="ficha-h">' +
      '<button class="ficha__cerrar" data-cerrar aria-label="Cerrar la ficha">Cerrar</button>' +
      '<div class="ficha__foto">' + (m.foto ? '<img src="' + C.src(m.foto) + '" alt="' + esc(C.MARCAS[m.marca] + ' ' + m.nombre) + '">' : '') + '</div>' +
      '<div class="ficha__txt">' +
      '<p class="ficha__sobre">' + esc(C.MARCAS[m.marca]) + (g.titulo ? ' · ' + esc(g.titulo) : '') + ' · ' + esc(C.usoDe(m).uno) + '</p>' +
      '<h2 class="ficha__h" id="ficha-h">' + esc(m.nombre) + '</h2>' +
      (sellos ? '<p class="ficha__sellos">' + sellos + '</p>' : '') +
      '<p class="ficha__pvp">' + C.precio(m) + '</p>' +
      (m.desc ? '<p class="ficha__desc">' + esc(m.desc) + '</p>' : '') +
      (m.cifras.length ? '<dl class="ficha__cifras">' + m.cifras.map(c => '<div><dt>' + esc(c[0]) + '</dt><dd>' + esc(c[1]) + '</dd></div>').join('') + '</dl>' : '') +
      '<p class="ficha__botones"><a class="boton boton--1" href="' + C.correoPara('Presupuesto: ' + C.MARCAS[m.marca] + ' ' + m.nombre) + '">Pedir presupuesto</a>' +
      '<a class="boton boton--2" href="' + C.tel + '">Llamar al ' + esc(C.telefono) + '</a></p>' +
      '<p class="ficha__correo">O escribe a ' + esc(C.tienda.correo) + '</p>' +
      '<div class="ficha__specs" data-specs><p class="ficha__espera">Cargando las especificaciones…</p></div>' +
      (nota ? '<p class="ficha__nota">' + esc(nota) + '</p>' : '') +
      '</div></article>';
    dlg.showModal(); dlg.scrollTop = 0;
    specsListas().then(() => {
      const caja = dlg.querySelector('[data-specs]'), s = (window.COVEFAR_SPECS || {})[m.id] || [];
      if (!caja || !dlg.open) return;
      caja.innerHTML = s.length ? '<h3 class="ficha__h3">Especificaciones</h3>' + s.map((gr, i) =>
        '<details' + (i === 0 ? ' open' : '') + '><summary>' + esc(gr[0]) + '</summary><table>' +
        gr[1].map(f => '<tr><th scope="row">' + esc(f[0]) + '</th><td>' + esc(f[1]) + '</td></tr>').join('') + '</table></details>').join('') : '';
    });
  };
  document.addEventListener('click', e => {
    const a = e.target.closest('[data-ficha]'); if (a) { e.preventDefault(); C.ficha(a.dataset.ficha); }
  });

  /* Una fila que se desliza de lado con flechas: <div data-fila>…</div> y botones data-mover="-1|1" data-de="id". */
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-mover]'); if (!b) return;
    const f = document.getElementById(b.dataset.de); if (f) f.scrollBy({ left: +b.dataset.mover * f.clientWidth * 0.8, behavior: 'smooth' });
  });
})();
