// El servidor del editor de la tienda (/editar/). Son tres direcciones bajo /api/, en Cloudflare Pages Functions:
//
//   POST /api/entrar   { clave }                      -> { token, caduca }
//   GET  /api/datos                                   -> lo que se edita, leído de GitHub, y el commit del que sale
//   POST /api/guardar  { base, mensaje, cambios }     -> un commit en el repositorio con esos cambios
//
// Solo hay una contraseña, la de la variable secreta CLAVE_EDITOR: no hay cuentas ni forma de crearlas.
// Guardar es hacer un commit en la rama que publica el alojamiento; la web se vuelve a montar sola.
//
// Variables del proyecto en Cloudflare Pages (Settings > Variables and Secrets):
//   CLAVE_EDITOR   (secreta)  la contraseña del editor
//   GITHUB_TOKEN   (secreta)  token de GitHub con permiso de escritura en «Contents» de este repositorio
//   GITHUB_REPO    (opcional) por defecto rodrigorios03/covefar-web.
//   GITHUB_BRANCH  (opcional) por defecto main

const REPO = 'rodrigorios03/covefar-web.';
const SESION = 7 * 24 * 3600;            // segundos que vale una entrada
const MAX_JSON = 300 * 1024;             // tamaño máximo de un archivo de datos
const MAX_FOTO = 4 * 1024 * 1024;        // y de una foto, ya reducida por el editor
const MAX_CAMBIOS = 40;

// Lo único que el editor puede escribir o borrar
const RE_MODELO = /^data\/(polaris|cfmoto|talaria)\/[a-z0-9][a-z0-9-]{0,80}\.json$/;
const RE_FOTO = /^img\/(polaris|cfmoto|talaria|remolques)\/[a-z0-9][a-z0-9-]{0,100}\.(jpg|png|webp)$/;
const SUELTOS = ['data/remolques.json', 'data/tienda.json', 'data/textos.json'];

const enc = new TextEncoder();
const json = (obj, status = 200) => new Response(JSON.stringify(obj), {
  status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex' },
});
const error = (status, mensaje) => json({ error: mensaje }, status);

async function hmac(clave, texto) {
  const k = await crypto.subtle.importKey('raw', enc.encode(clave), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const firma = await crypto.subtle.sign('HMAC', k, enc.encode(texto));
  return [...new Uint8Array(firma)].map((b) => b.toString(16).padStart(2, '0')).join('');
}
function iguales(a, b) {                 // sin atajos: no delata por el tiempo cuánto acierta
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}
// La contraseña se compara sin guiones, espacios ni mayúsculas: K7QM-X2RD vale igual que «k7qm x2rd»
const limpia = (s) => String(s || '').toUpperCase().replace(/[^A-Z0-9]/g, '');

async function sesionValida(request, env) {
  const m = /^Bearer (\d{1,12})\.([0-9a-f]{64})$/.exec(request.headers.get('authorization') || '');
  if (!m || Number(m[1]) < Date.now() / 1000) return false;
  return iguales(m[2], await hmac(env.CLAVE_EDITOR, 'sesion.' + m[1]));
}

async function github(env, query, variables) {
  const r = await fetch((env.GITHUB_API || 'https://api.github.com') + '/graphql', {
    method: 'POST',
    headers: { authorization: 'Bearer ' + env.GITHUB_TOKEN, 'content-type': 'application/json', 'user-agent': 'covefar-editor' },
    body: JSON.stringify({ query, variables }),
  });
  const cuerpo = await r.json().catch(() => null);
  if (!r.ok || !cuerpo || cuerpo.errors) {
    const detalle = cuerpo && cuerpo.errors ? cuerpo.errors.map((e) => e.message).join('; ') : 'HTTP ' + r.status;
    throw new Error(detalle);
  }
  return cuerpo.data;
}

const ARBOL = '{ ... on Tree { entries { name object { ... on Blob { text } } } } }';
const TEXTO = '{ ... on Blob { text } }';
const LEER = `query($owner: String!, $name: String!, $ref: String!, $pol: String!, $cf: String!, $tal: String!, $rem: String!, $tie: String!, $tex: String!, $est: String!) {
  repository(owner: $owner, name: $name) {
    ref(qualifiedName: $ref) { target { oid } }
    polaris: object(expression: $pol) ${ARBOL}
    cfmoto: object(expression: $cf) ${ARBOL}
    talaria: object(expression: $tal) ${ARBOL}
    remolques: object(expression: $rem) ${TEXTO}
    tienda: object(expression: $tie) ${TEXTO}
    textos: object(expression: $tex) ${TEXTO}
    estructura: object(expression: $est) ${TEXTO}
  }
}`;
const CABEZA = 'query($owner: String!, $name: String!, $ref: String!) { repository(owner: $owner, name: $name) { ref(qualifiedName: $ref) { target { oid } } } }';
const COMMIT = 'mutation($input: CreateCommitOnBranchInput!) { createCommitOnBranch(input: $input) { commit { oid } } }';

function repo(env) {
  const completo = env.GITHUB_REPO || REPO, rama = env.GITHUB_BRANCH || 'main';
  const [owner, ...resto] = completo.split('/');
  return { completo, rama, owner, name: resto.join('/'), ref: 'refs/heads/' + rama };
}

async function datos(env) {
  const r = repo(env), en = (p) => r.rama + ':' + p;
  const d = (await github(env, LEER, {
    owner: r.owner, name: r.name, ref: r.ref, pol: en('data/polaris'), cf: en('data/cfmoto'), tal: en('data/talaria'),
    rem: en('data/remolques.json'), tie: en('data/tienda.json'), tex: en('data/textos.json'), est: en('data/estructura.json'),
  })).repository;
  if (!d || !d.ref) throw new Error('no se encuentra la rama ' + r.rama);
  const leer = (blob) => { try { return JSON.parse(blob.text); } catch (e) { return null; } };
  const modelos = (arbol) => {
    const out = {};
    for (const e of (arbol && arbol.entries) || []) {
      if (!e.name.endsWith('.json') || !e.object) continue;
      const m = leer(e.object);
      if (m && typeof m === 'object' && !Array.isArray(m)) out[e.name.slice(0, -5)] = m;
    }
    return out;
  };
  return {
    base: d.ref.target.oid,
    polaris: modelos(d.polaris), cfmoto: modelos(d.cfmoto), talaria: modelos(d.talaria),
    remolques: (d.remolques && leer(d.remolques)) || {}, tienda: (d.tienda && leer(d.tienda)) || {},
    textos: (d.textos && leer(d.textos)) || {}, estructura: (d.estructura && leer(d.estructura)) || {},
  };
}

function esFoto(b64, ext) {              // los primeros bytes dicen qué es de verdad
  let b;
  try { b = atob(b64.slice(0, 24)); } catch (e) { return false; }
  const c = (i) => b.charCodeAt(i);
  if (ext === 'jpg') return c(0) === 0xff && c(1) === 0xd8;
  if (ext === 'png') return c(0) === 0x89 && b.slice(1, 4) === 'PNG';
  return b.slice(0, 4) === 'RIFF' && b.slice(8, 12) === 'WEBP';
}
function base64(texto) {                 // texto UTF-8 -> base64
  const bytes = enc.encode(texto);
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s);
}
const esObjeto = (v) => v && typeof v === 'object' && !Array.isArray(v);

async function guardar(env, cuerpo) {
  const cambios = cuerpo && cuerpo.cambios;
  if (!Array.isArray(cambios) || !cambios.length || cambios.length > MAX_CAMBIOS) return error(400, 'No hay cambios que guardar.');
  if (typeof cuerpo.base !== 'string' || !/^[0-9a-f]{40}$/.test(cuerpo.base)) return error(400, 'Falta la versión de partida.');
  const additions = [], deletions = [], vistos = new Set();
  for (const c of cambios) {
    const ruta = c && c.ruta;
    if (typeof ruta !== 'string' || vistos.has(ruta)) return error(400, 'Cambio repetido o sin archivo.');
    vistos.add(ruta);
    const modelo = RE_MODELO.test(ruta), foto = RE_FOTO.exec(ruta);
    if (c.borrar === true) {
      if (!modelo) return error(400, 'Eso no se puede borrar desde el editor.');
      deletions.push({ path: ruta });
    } else if (foto) {
      if (typeof c.base64 !== 'string' || c.base64.length > MAX_FOTO * 4 / 3 + 4 || !/^[A-Za-z0-9+/]+={0,2}$/.test(c.base64) || !esFoto(c.base64, foto[2])) {
        return error(400, 'La foto no vale: tiene que ser JPG, PNG o WebP y pesar menos de 4 MB.');
      }
      additions.push({ path: ruta, contents: c.base64 });
    } else if (modelo || SUELTOS.includes(ruta)) {
      if (!esObjeto(c.json)) return error(400, 'Datos mal formados en ' + ruta + '.');
      if (modelo && (typeof c.json.nombre !== 'string' || !c.json.nombre.trim())) return error(400, 'El modelo necesita un nombre.');
      const texto = JSON.stringify(c.json, null, 2) + '\n';
      if (texto.length > MAX_JSON) return error(400, 'Demasiado texto en ' + ruta + '.');
      additions.push({ path: ruta, contents: base64(texto) });
    } else {
      return error(400, 'El editor no puede escribir en ' + ruta + '.');
    }
  }
  const r = repo(env);
  const cabeza = (await github(env, CABEZA, { owner: r.owner, name: r.name, ref: r.ref })).repository.ref.target.oid;
  if (cabeza !== cuerpo.base) {
    return error(409, 'La web ha cambiado desde que abriste el editor. Vuelve a cargar la página y repite el cambio.');
  }
  const mensaje = String(cuerpo.mensaje || 'cambios').replace(/\s+/g, ' ').trim().slice(0, 90);
  try {
    const d = await github(env, COMMIT, { input: {
      branch: { repositoryNameWithOwner: r.completo, branchName: r.rama },
      message: { headline: 'Editor: ' + mensaje },
      expectedHeadOid: cabeza,
      fileChanges: { additions, deletions },
    } });
    return json({ ok: true, base: d.createCommitOnBranch.commit.oid });
  } catch (e) {
    if (/expected|branch to point/i.test(e.message)) {
      return error(409, 'La web ha cambiado desde que abriste el editor. Vuelve a cargar la página y repite el cambio.');
    }
    throw e;
  }
}

export async function onRequest({ request, env, params }) {
  const ruta = [].concat(params.ruta || []).join('/');
  try {
    if (limpia(env.CLAVE_EDITOR).length < 12 || !env.GITHUB_TOKEN) {
      return error(503, 'El editor no está configurado todavía: faltan la contraseña o el permiso de GitHub en el alojamiento.');
    }
    if (ruta === 'entrar' && request.method === 'POST') {
      const cuerpo = await request.json().catch(() => ({}));
      const [a, b] = await Promise.all([hmac(env.CLAVE_EDITOR, 'clave.' + limpia(cuerpo.clave)), hmac(env.CLAVE_EDITOR, 'clave.' + limpia(env.CLAVE_EDITOR))]);
      if (!iguales(a, b)) {
        await new Promise((r) => setTimeout(r, 1500));      // probar contraseñas a ciegas sale lento
        return error(401, 'Contraseña incorrecta.');
      }
      const caduca = Math.floor(Date.now() / 1000) + SESION;
      return json({ token: caduca + '.' + await hmac(env.CLAVE_EDITOR, 'sesion.' + caduca), caduca });
    }
    if (!(await sesionValida(request, env))) return error(401, 'Hay que volver a entrar con la contraseña.');
    if (ruta === 'datos' && request.method === 'GET') return json(await datos(env));
    if (ruta === 'guardar' && request.method === 'POST') {
      const cuerpo = await request.json().catch(() => null);
      return await guardar(env, cuerpo);
    }
    return error(404, 'No existe.');
  } catch (e) {
    console.error('editor:', e && e.message);
    return error(502, 'No se ha podido hablar con GitHub. Prueba otra vez en un minuto.');
  }
}
