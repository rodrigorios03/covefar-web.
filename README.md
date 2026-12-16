# Web de Covefar Teruel: Polaris, CFMOTO y remolques

Página estática: `index.html` + `img/`. Se abre con cualquier servidor estático.

- La portada es una animación ligada al scroll con fotos reales: los vehículos pasan rodando, se suben al remolque y después se elige catálogo.
- Los tres catálogos (Polaris, CFMOTO y Remolques) salen de `data/*.json`, con el contenido de covefar.es, la web oficial de Polaris de la tienda y cfmoto.es.

## Cómo se regenera

1. `python3 -I tools/fotos.py <descargas> "$PWD"`: prepara `img/` y `data/` a partir de las fotos descargadas.
2. `python3 -I tools/rodar.py <descargas> "$PWD"`: voltea los vehículos de la portada y saca las llantas que giran.
3. `python3 -I tools/montar.py "$PWD"`: rellena en `index.html` los bloques `<!-- gen:... -->` (vehículos de la portada y los tres catálogos).
4. `python3 -I tools/unico.py index.html salida.html`: opcional, un único HTML con las imágenes dentro.

Para revisar: `node tools/capturas-intro.mjs "$PWD/index.html" shots` y `node tools/capturas-catalogos.mjs "$PWD/index.html" shots`.

## Skills de diseño instaladas en `.claude/skills/`

- `impeccable` (Paul Bakaus, Apache 2.0): https://github.com/pbakaus/impeccable
- `design-taste-frontend` (Taste Skill de Leonxlnx, MIT): https://github.com/Leonxlnx/taste-skill
- Las 22 skills de Emil Kowalski (MIT): https://github.com/emilkowalski/skills

## De dónde sale cada foto

- Polaris: polaristeruel.es, la web oficial de la tienda. Fichas y fotos de gama de los modelos 2027.
- CFMOTO: cfmoto.es. Comprobado el 16 de diciembre de 2026: mismos modelos y mismas fotos que el listado oficial.
- Vehículos de la animación: Polaris RZR XP y Sportsman 600 (renders 2027 de polaristeruel.es) y CFMOTO Z10, C5 y 1000MT-X (los modelos nuevos de cfmoto.es).
- Remolques, fachada y los remolques de la portada: covefar.es, fotos propias de la tienda subidas entre 2019 y 2022.

## Confirmado por el cliente (16 de diciembre de 2026)

- La tienda vende CFMOTO, los precios valen y el horario se queda como está.

## Pendiente del cliente

- Fotos nuevas de los remolques y de la tienda, si las de covefar.es se han quedado antiguas.
- Aviso legal y política de privacidad.
