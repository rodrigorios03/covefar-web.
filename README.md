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

## Pendiente del cliente

- Confirmar precios (Polaris: precios "desde" de polaristeruel.es; CFMOTO: cfmoto.es; diciembre de 2026).
- Confirmar el horario (covefar.es y polaristeruel.es no dicen lo mismo) y que la tienda vende CFMOTO.
- Aviso legal y política de privacidad.
