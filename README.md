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

## Especificaciones de cada modelo

Al abrir la ficha de un modelo se ven sus cuatro cifras principales y, debajo de los botones de llamar y pedir presupuesto, la tabla completa en «Especificaciones».

- Los datos están en `data/specs.json`. Los escribe `tools/specs.py` a partir de las fichas oficiales ya descargadas: `python3 -I tools/specs.py DIR_CFMOTO DIR_POLARIS "$PWD"`, y después `python3 -I tools/montar.py "$PWD"`.
- CFMOTO: los 33 modelos, de la ficha de cada uno en cfmoto.es (16 de diciembre de 2026). Las motos enlazan además su ficha técnica en PDF.
- Polaris: los 35 modelos. Once (los nueve Sportsman 600 y los RZR XP y XP 4) salen de las fichas guardadas de polaristeruel.es. Los otros 24 se copiaron el 16 de diciembre de 2026 de polaris-spain.com, la web oficial de Polaris España, porque polaristeruel.es y polaris.com rechazaban las descargas (error 403). Están en `data/specs-polaris-es.json`, con la ficha, el acabado y el precio de cada uno: se eligió el acabado cuyo precio «desde» coincide con el del catálogo.
- Se copia lo que dice el fabricante, con retoques de forma (unidades separadas, nombres de fila unificados). Correcciones: al U6 EV, que es eléctrico, se le quita la cilindrada que aparece por error en su web; al RZR Pro R se le quita «turboalimentado» del tipo de motor, porque es atmosférico (lo dice el texto de su propia ficha; el turbo es el Pro R Boost); se quita la fila de medidas de la caja cuando en la web de Polaris trae el dato de otra fila; y cuando Polaris da dos pesos según homologación, el peso se deja solo en la tabla.

## Vídeos de los vehículos rodando

Mientras la escena avanza, cada vehículo de la portada se ve en un vídeo corto con las ruedas girando; parado, o al deslizar hacia atrás, se ve su foto de siempre.

- Los vídeos están en `video/<vehículo>.mp4` (rzr, sportsman, z10, c5, mt1000). Son los bucles generados con Higgsfield a partir de la misma foto de la web, en formato «apilado»: arriba el color y abajo la silueta en gris, porque los móviles no reproducen vídeo con transparencia. La página los recompone en un `<canvas>` con WebGL.
- Los originales, los arranques y el script que los prepara están en la carpeta compartida del proyecto, `covefar-web/higgsfield/`.
- `data/films.json` guarda el ancho y el alto de cada uno; `tools/montar.py` pone el `<canvas>` de cada vehículo y `tools/unico.py` los incrusta en el HTML único.
- Se cargan después del resto de la página, uno tras otro. Si un vídeo no carga, el navegador no deja reproducirlo o el visitante pide menos movimiento o ahorro de datos, se queda la foto.
- Para probarlos en local hace falta servir la carpeta (`python3 -m http.server`), porque abriendo `index.html` como archivo el navegador no deja leer el vídeo desde WebGL. El HTML único sí funciona abierto como archivo.

## Portada de cada catálogo y fichas (18 de diciembre de 2026)

- La portada de Polaris, CFMOTO y Remolques es un plano de la animación: el nombre en grande sobre el horizonte, el mismo suelo en perspectiva con el color de la marca y el vehículo, que llega rodando desde el fondo y frena. La monta `hero()` en `tools/montar.py` con la foto original y las ruedas de la animación (puestas en el lado contrario, porque aquellas se recortaron de la foto dada la vuelta). El ancho de cada título en la letra estrecha está medido y apuntado en `EM`: si cambia un nombre, hay que volver a medirlo.
- Cada tarjeta de modelo enseña hasta dos cifras (cilindrada, potencia o peso) que salen de `data/specs.json`, y en CFMOTO el ahorro de la promoción, que es la resta de los dos precios de cfmoto.es.
- Los nombres de las gamas y las tarjetas aparecen al llegar a ellos. Sin JavaScript, con movimiento reducido o al imprimir se ven desde el principio.
- En la tienda se marca la fila del horario que toca hoy, con la hora de Teruel. No dice «abierto» ni «cerrado», porque no sabe de festivos.
