# Web de Covefar Teruel: Polaris, CFMOTO, Talaria y remolques

Página estática: `index.html` + `img/`. Se abre con cualquier servidor estático.

- La portada es una animación ligada al scroll con fotos reales: los vehículos pasan rodando, se suben al remolque y después se elige catálogo.
- Los cuatro catálogos (Polaris, CFMOTO, Talaria y Remolques) salen de `data/`, y la tienda los cambia desde «Editar página», con una contraseña.

## Cómo edita la tienda

En el pie de la web hay un enlace, «Editar página», que lleva a `/editar/`. Pide una contraseña, la única que hay: no existen cuentas ni forma de crearlas. Dentro, la tienda cambia formularios y pulsa «Guardar y publicar».

| En el editor | Archivo | Qué se cambia |
|---|---|---|
| CFMOTO, Polaris, Talaria | `data/cfmoto/*.json`, `data/polaris/*.json`, `data/talaria/*.json` (uno por modelo) | Nombre, gama, precio, oferta, foto, descripción, si se enseña, cifras y especificaciones. Añadir y borrar modelos |
| Remolques | `data/remolques.json` | Las fotos de cada tipo de remolque y su orden |
| Tienda y horario | `data/tienda.json` | Teléfono, correo, horario y el texto del apartado de la tienda |
| Textos | `data/textos.json` | Textos de entrada, de cada gama y de cada grupo, y la nota de precios |

- `editar/index.html` es el editor: una página sola, sin dependencias. Reduce las fotos a 1400 px antes de subirlas.
- `functions/api/[[ruta]].js` es su servidor (Cloudflare Pages Functions). Comprueba la contraseña, lee los datos del repositorio y guarda cada cambio como un commit en `main` con la API de GitHub. Solo deja escribir en los archivos de la tabla y en `img/polaris/`, `img/cfmoto/`, `img/talaria/` e `img/remolques/`.
- Las gamas y los grupos, y su orden, están en `data/estructura.json`. Lo leen `tools/montar.py` y el editor: para añadir una gama o un grupo basta con cambiarlo ahí.
- El diseño, la animación de la portada y la dirección no se tocan desde el editor.
- `tools/montar.py` no se cae con datos raros: un modelo sin precio sale con «Consultar precio», uno sin foto sale con el emblema, y lo que no se puede pintar se salta con un `AVISO` en la salida.
- Si alguien cambia el repositorio mientras la tienda tiene el editor abierto, el editor avisa y pide recargar en vez de pisar el cambio.

## Cómo se publica

En Cloudflare Pages, con el repositorio conectado:

- Orden de compilación: `python3 tools/publicar.py`. Carpeta de salida: `dist`.
- Variables secretas del proyecto: `CLAVE_EDITOR` (la contraseña del editor, de 12 caracteres o más) y `GITHUB_TOKEN` (un token de GitHub con permiso de lectura y escritura en «Contents» de este repositorio). Sin ellas la web funciona y el editor dice que no está configurado.
- Para cambiar la contraseña se cambia `CLAVE_EDITOR` y se vuelve a desplegar; las sesiones abiertas dejan de valer.

- Variable normal `URL_WEB`: la dirección pública de la web, sin barra final (por ejemplo `https://motor.covefar.es`). Con ella `tools/publicar.py` añade el `sitemap.xml`, la dirección canónica y la imagen que sale al compartir el enlace (`img/compartir.jpg`). Sin ella la web se publica igual, sin esas tres cosas.
- `robots.txt` y los datos de la tienda para Google (JSON-LD, con el teléfono y el horario de `data/tienda.json`) se generan siempre.
- La web no carga nada de terceros ni guarda nada en el navegador del visitante: la letra (Instrument Sans) va en `img/letra/`. Por eso no lleva aviso de cookies. Si algún día se añade analítica o un mapa incrustado, hay que revisarlo.

`tools/publicar.py` se ejecuta en cada commit de `main`:

1. Aligera las fotos nuevas del catálogo (lado mayor de 1400 px) y las deja derechas.
2. Ejecuta `tools/montar.py`, que rellena en `index.html` los bloques `<!-- gen:... -->` y los datos de la tienda marcados con `<!--t:...-->`.
3. Copia a `dist/` solo `index.html`, `escena.js`, `img/`, `video/` y `editar/`, y apunta en `version.txt` el commit publicado, que es lo que mira el editor para decir «Publicado».

Necesita Python 3 y Pillow (`requirements.txt`); si Pillow falta, lo instala.

El `index.html` del repositorio es a la vez la plantilla y el último resultado. Después de un cambio hecho desde el editor puede ir un paso por detrás de `data/` hasta que alguien vuelva a ejecutar `tools/montar.py`; lo publicado siempre sale de `data/`.

Para probar el editor en local: `python3 tools/publicar.py` y `npx wrangler pages dev dist --binding CLAVE_EDITOR=... --binding GITHUB_TOKEN=...`.

## Cómo se regenera a mano

1. `python3 -I tools/montar.py "$PWD"`: rellena `index.html` a partir de `data/`.
2. `python3 -I tools/unico.py index.html salida.html`: opcional, un único HTML con las imágenes dentro.
3. `python3 -I tools/rodar.py <descargas> "$PWD"`: solo si cambian los vehículos de la portada; los voltea y saca las ruedas que giran. Después, `python3 -I tools/remolque.py "$PWD"` para las llantas del remolque.

`tools/fotos.py` y `tools/specs.py` hicieron la primera carga del catálogo desde las webs oficiales. Quedan como registro: ya no se usan, porque escribirían encima de lo que edita la tienda.

Para revisar: `node tools/capturas-intro.mjs "$PWD/index.html" shots` y `node tools/capturas-catalogos.mjs "$PWD/index.html" shots`.

## Skills de diseño instaladas en `.claude/skills/`

- `impeccable` (Paul Bakaus, Apache 2.0): https://github.com/pbakaus/impeccable
- `design-taste-frontend` (Taste Skill de Leonxlnx, MIT): https://github.com/Leonxlnx/taste-skill
- Las 22 skills de Emil Kowalski (MIT): https://github.com/emilkowalski/skills

## De dónde sale cada foto

- Polaris: polaristeruel.es, la web oficial de la tienda. Fichas y fotos de gama de los modelos 2027.
- CFMOTO: cfmoto.es. Comprobado el 16 de diciembre de 2026: mismos modelos y mismas fotos que el listado oficial.
- Talaria: talariaiberia.eu, las fotos de producto del importador oficial.
- Vehículos de la animación: Polaris RZR Pro R Boost Ultra Edition y Sportsman XP 1000 S (renders de prensa 2027 de Polaris), CFMOTO U10 XL PRO (el buggy de seis plazas), C5 y 450MT (cfmoto.es) y Talaria Komodo L3e (talariaiberia.eu).
- El buggy de CFMOTO es el UFORCE U10 XL PRO, el seis plazas más nuevo y más caro de cfmoto.es (20.995 €). Su foto es el recorte del menú de cfmoto.es («U10 XL PRO.webp», 1200 × 900 con transparencia), recortado a su caja y a 1040 px (`img/intro/u10.webp`); `tools/rodar.py <descargas> "$PWD" u10` saca la volteada, gira los rótulos (CFMOTO de la parrilla y del estribo, UFORCE de la caja) y las cuatro ruedas. Es también la portada del catálogo de CFMOTO y su foto en «Elige catálogo». Antes pasaba el Z10.
- La moto de CFMOTO es la 450MT. Solo hay una foto oficial limpia en tres cuartos, el recorte del menú de cfmoto.es («IMAGEN_MENÚ_450MT.webp», 405 px): se amplía con `tools/ampliar.py`, se recorta a la moto y se pasa por `tools/moto.py mt450`. Antes pasaba la 1000MT-X.
- El RZR Pro R Boost es el Polaris más nuevo y más caro del catálogo (2027, 275 CV; Ultra Edition desde 57.990 €). Su foto es el render de prensa de Polaris (polaris-orv.media, «2027-RZR-ProRBoost-ULTRA-US-MatteBlackCrystal-cgi-3qfrontLeft», 1280 × 720 con transparencia), recortado a su caja. `tools/rodar.py <descargas> "$PWD" rzr` saca la foto volteada, los rótulos y las llantas. `tools/recortar.py` sirve para un render que venga sobre blanco, como los de polaristeruel.es.
- El quad es el Sportsman XP 1000 S, el más caro del catálogo (20.490 €). Su foto es el render de prensa en tres cuartos, como el resto de vehículos (polaris-orv.media, «2027-ATV-Sportsman-XP1000S-T3a-CraterGray-cgi-3qFrontLeft», https://polaris-orv.media/wp_uploads/polaris-orv/2026/08/6a8eb42f4e270.png), recortado a su caja (1011 × 594). Para rehacerlo se guarda ese recorte como `img/intro/sportsman.webp`, se lanza `tools/rodar.py <descargas> "$PWD" sportsman` y se borra el recorte. Se probó antes la foto de perfil y no encajaba con los demás, que van todos en diagonal.
- Las ruedas giran enteras, con su neumático. La llanta es un disco que se gira. El neumático no puede girar como un disco porque se ve en tres cuartos: `tools/rodar.py` lo trata como un cuerpo de revolución con las medidas de `NEUMATICOS` (centro, cuánto se aplasta el círculo, perfil de la goma y cada cuántos grados se repite el dibujo de los tacos) y saca una tira de 12 fotogramas (`img/intro/<vehículo>-t<n>.webp`) que cubren un paso de ese dibujo; la página enseña uno u otro según lo que ha girado la rueda, y a mucha velocidad funde la versión borrosa (`-t<n>s.webp`). En el RZR la tira es solo la banda de rodadura y el disco lleva la cara entera de la rueda; en el Sportsman, el U10 y el C5 el disco es solo la llanta y la tira lleva el neumático entero, flanco incluido (con el flanco en el disco, sus tacos y su luz giraban sobre los de la tira y se veía un doble borde). Del C5 no está en el repositorio la foto original (`c5.webp`): `rodar.py` parte entonces de la ya preparada (`c5-r.webp`) y solo saca las ruedas. `hide` y `arc` dejan fuera lo que tapa la rueda por delante (un guardabarros, los brazos de la suspensión). La lista sale en `data/intro.json`, en `treads` de cada vehículo. La portada del catálogo usa las mismas piezas y el mismo giro: `arriveCover` en `index.html` lee en cada fotograma cuánto ha avanzado el vehículo que llega y gira todas sus ruedas lo mismo, con el tope de `spin`. Antes lo hacía una animación de CSS que daba más vueltas a las ruedas que se ven pequeñas y, al arrancar, varias vueltas del dibujo entre un fotograma y el siguiente: las ruedas parpadeaban o parecían ir hacia atrás.
- Giran todas las ruedas que se ven de cada vehículo, también las del otro lado (se ven por dentro: no llevan disco y su tira arranca en la llanta): tres en el RZR, cuatro en el Sportsman y el U10, tres en el C5 y las dos de cada moto.
- En el remolque los vehículos van en fila por la línea del piso (`deck`), menos la 450MT, que va por el lado de acá y se pinta delante del quad (`LOAD` en `tools/montar.py`: sitio a lo ancho y orden de pintado). En fila detrás del quad quedaba tapada y su rueda delantera asomaba suelta por debajo de él.
- En el remolque también giran: cada vehículo sube con sus ruedas (las mismas piezas, sin la versión borrosa) y giran según lo que avanza por el suelo y por el piso de la plataforma; quietos arriba, no giran. Las dos llantas del remolque giran cuando arranca, no cuando aparece, porque llega aparcado. `tools/remolque.py` recorta de `plataforma.webp` la corona de cada llanta donde están sus ventanas (`plataforma-w1.webp`, `-w2.webp`; el buje y el neumático se quedan en la foto) y apunta en `data/intro.json` dónde va y cuánto se inclina y se aplasta. Hay que pasarlo después de `rodar.py` si se rehace la plataforma.
- El giro se suma fotograma a fotograma en `index.html` (función `spin`, la misma para el desfile y el remolque) (lo que avanza el suelo bajo el vehículo desde el fotograma anterior, entre el radio de la rueda al tamaño que tiene en ese momento). Antes se dividía todo el camino recorrido entre un radio que va creciendo, y del tercer vehículo en adelante las ruedas iban lentas o hacia atrás. El avance por fotograma se frena suavemente en un cuarto del dibujo más fino de la rueda (los tacos, o los radios cruzados de una moto, que se repiten cada 20°): por encima de eso el ojo ve el dibujo parado o al revés.
- Todos pisan la misma línea: cada foto trae un margen distinto por debajo de las ruedas (la sombra), y `tools/montar.py` (`suelo`) lo saca de las tiras de los neumáticos y baja cada vehículo lo suyo, en el desfile (`--gk`), sobre el remolque (`data-g`) y en «Elige catálogo» (`--g`).
- Remolques, fachada y los remolques de la portada: covefar.es, fotos propias de la tienda subidas entre 2019 y 2022. La plataforma de la animación y el remolque de caballos solo existen a 800 px y se veían borrosos en grande: están ampliados con `tools/ampliar.py` (Real-ESRGAN ×4; ver su cabecera) y guardados a 2200 y 1400 px. A la plataforma se le redondeó además el borde del recorte, que venía en escalera, y se le quitó un resto naranja junto a la rueda jockey. Si se relanza `tools/rodar.py` entero (sin nombres de vehículo) vuelve a escribir la plataforma pequeña y hay que ampliarla otra vez.

## Talaria, la cuarta marca (19 de diciembre de 2026)

- Fuente: talariaiberia.eu, el importador oficial de Talaria para España (Euromoto Distribution). Seis modelos y nueve fichas, una por versión: Komodo L3e y MX, Sting PRO L1e y MX, Sting R L1e y L3e, xXx PRO L1e, XXX Mini PRO y Junior JR-16.
- Precios: los de la tienda en línea del importador el 19 de diciembre de 2026, sin la gestión de la matriculación (que allí es un extra de 199 € en L1e y 250 € en L3e).
- Especificaciones: las de las fichas técnicas oficiales en PDF (`Fichas_tecnicas_individuales_Talaria_A4.pdf`), que cada ficha enlaza. La limitación a 22 kW de la Komodo L3e sale de su página de producto. Donde la página y el PDF no coinciden (peso y autonomía de la XXX Mini PRO) se ha seguido el PDF.
- La etiqueta de la foto es el carnet (`carnet`: AM en L1e, A1 en L3e) o, si no se matricula, el campo `etiqueta` del archivo del modelo («Solo circuito», «6 a 9 años»).
- `tools/talaria.py <descargas> "$PWD"` hizo la primera carga: recorta las fotos oficiales, escribe `data/talaria/` y prepara la foto de la portada. Queda como registro.
- En la animación pasa la Komodo L3e negra detrás de la moto de CFMOTO, con «TALARIA» en el horizonte en vez del nombre del modelo y el rótulo «Talaria eléctricas» debajo; el catálogo se titula igual, «Talaria eléctricas», y se sube la última al remolque. Es la foto oficial en tres cuartos (talariaiberia.eu, «komodo_l3e_4.png», 2666 × 1774 sobre blanco), como el resto de vehículos; la primera versión usaba la de perfil y la moto parecía ir de lado.
- Para rehacerla: `python3 -I tools/recortar.py komodo_l3e_4.jpg corte.png 1` y `python3 -I tools/moto.py talaria corte.png "$PWD"`. Esa foto ya mira a la derecha, así que la de la animación es la foto tal cual, y la que mira a la izquierda («Elige catálogo» y la portada del catálogo) es su espejo, con los rótulos TALARIA y KOMODO vueltos a girar.
- Las ruedas de una moto son de radios y las tapan la horquilla y el basculante, así que no valen los discos de `tools/rodar.py`. `tools/moto.py` quita de la foto lo que gira (radios y disco de freno, dentro de la llanta) y deja lo quieto; la rueda gira por debajo de la foto (`under` en `data/intro.json`, clase `wh--under`). La llanta no gira (es negra y no se nota), pero el neumático sí: es la franja entre dos elipses (`gomas` en `MOTOS`: el borde con la llanta y la silueta de la goma), y de ella sale una tira de 12 fotogramas como las de `rodar.py`, que va encima de la foto; `hide` deja fuera la horquilla, el basculante y el chasis. La CFMOTO 450MT se hace con el mismo script (`python3 -I tools/moto.py mt450 <recorte ampliado> "$PWD"`): su foto mira a la izquierda (`espejo`), lo quieto se da a mano (`fijo`) y en la trasera, que va casi tapada, los radios se ven por dos ventanas (`ventana`). Lo que gira en las cuatro ruedas de las dos motos no sale de la foto sino que se dibuja (`radios` en cada rueda, función `sintetica`): 36 radios cruzados, el buje y, delante, el disco de freno con su araña. Recortado de la foto arrastraba trozos de horquilla, de pinza y de disco que al girar se veían pasar. Las opciones `media` y `como` siguen en el script para una moto cuyos radios sí se puedan sacar de la foto. Archivos: `talaria-r-u.webp` (animación, con hueco), `talaria-u.webp` (portada del catálogo, con hueco), `talaria-r.webp` (la moto entera, sin hueco; la página ya no la usa, porque al remolque sube también con las ruedas girando), `talaria.webp` («Elige catálogo») y `talaria-w1`, `-w2` con sus versiones borrosas y `talaria-t1`, `-t2`, los neumáticos.
- «Elige catálogo» sale de `CHOOSE` en `tools/montar.py` (bloque `gen:choose`) y los enlaces a «los otros catálogos», de `CATALOGOS`.

## Confirmado por el cliente (16 de diciembre de 2026)

- La tienda vende CFMOTO, los precios valen y el horario se queda como está.

## Pendiente del cliente

- Fotos nuevas de los remolques y de la tienda, si las de covefar.es se han quedado antiguas.
- Aviso legal y política de privacidad.

## Especificaciones de cada modelo

Al abrir la ficha de un modelo se ven sus cuatro cifras principales y, junto a los botones de llamar y pedir presupuesto, el botón «Especificaciones completas», que abre la tabla entera debajo.

- Los datos están en el archivo de cada modelo (`data/polaris/*.json` y `data/cfmoto/*.json`, campos `cifras` y `especificaciones`) y se cambian desde el editor. La primera carga la hizo `tools/specs.py` a partir de las fichas oficiales.
- CFMOTO: los 33 modelos, de la ficha de cada uno en cfmoto.es (16 de diciembre de 2026). Las motos enlazan además su ficha técnica en PDF.
- Polaris: los 35 modelos. Once (los nueve Sportsman 600 y los RZR XP y XP 4) salen de las fichas guardadas de polaristeruel.es. Los otros 24 se copiaron el 16 de diciembre de 2026 de polaris-spain.com, la web oficial de Polaris España, porque polaristeruel.es y polaris.com rechazaban las descargas (error 403). Están en `data/specs-polaris-es.json`, con la ficha, el acabado y el precio de cada uno: se eligió el acabado cuyo precio «desde» coincide con el del catálogo.
- Se copia lo que dice el fabricante, con retoques de forma (unidades separadas, nombres de fila unificados). Correcciones: al U6 EV, que es eléctrico, se le quita la cilindrada que aparece por error en su web; al RZR Pro R se le quita «turboalimentado» del tipo de motor, porque es atmosférico (lo dice el texto de su propia ficha; el turbo es el Pro R Boost); se quita la fila de medidas de la caja cuando en la web de Polaris trae el dato de otra fila; y cuando Polaris da dos pesos según homologación, el peso se deja solo en la tabla.

## Animación de la portada en 3D (22 de diciembre de 2026)

La portada se mueve con el deslizamiento. Cada modelo entra rodando en una fotografía de verdad, se queda mientras se mira y sale hacia la cámara, y la foto se funde con la siguiente: RZR Pro R Boost en el desierto, Sportsman rastrillando una pista de arena, U10 XL PRO entre vacas (pasa por detrás de una), C5 en el bosque, 450MT en un puerto de montaña y Talaria en un camino de los Dolomitas. Al final esperan en una explanada el remolque y «Elige catálogo».

- `escena.js` es el motor, en WebGL 2 y sin librerías. El sitio no se construye: es una foto entera, con su suelo, su luz y su horizonte (antes era un terreno con texturas, árboles y polvo, y parecía un videojuego). Encima solo se dibuja lo que el vehículo le hace: la sombra, que sale de su silueta y del sol de esa foto; el peso de cada rueda, y la hierba o la arena que le tapan el pie. La foto tampoco está quieta: su suelo se tiende sobre el suelo y lo que está de pie se levanta al fondo, a la distancia a la que está (`pared`), y la cámara acompaña al vehículo, así que el suelo le pasa por debajo de las ruedas y el fondo se mueve menos. Al elegir una foto, el camino tiene que ir de la izquierda del fondo a la derecha de delante, que es hacia donde miran todos los vehículos, y no puede haber nada de pie en ese paso. Los sitios están en `SITIOS` (horizonte, encuadre, sol, sombra y luz) y los vehículos en `COCHES` (medidas reales, dónde pisa cada rueda y piloto). Mientras posa, el suelo y el fondo salen con el barrido de una foto hecha siguiendo al vehículo (`marcha` son los metros por segundo que aparenta), y la goma lleva el polvo del sitio (`polvo`). Al soltar, sigue avanzando a cámara lenta unos segundos y se para; después no se dibuja nada.
- Los vehículos son las fotos oficiales de «De dónde sale cada foto», las mismas de `img/intro/` y con sus mismas ruedas, que giran justo lo que avanza el vehículo. `suelo`, en `COCHES`, es la perspectiva con la que sus tres ruedas visibles tocan el suelo en la foto original; si se cambia una foto hay que volver a medirla, o parecerá que flota. No son modelos 3D completos: se ven siempre desde ese ángulo.
- `index.html` reparte el deslizamiento: `PASE` es el trozo que le toca a cada sitio. `FUNDE` es lo que dura el paso de un sitio a otro. No lleva polvo a propósito: tapaba la imagen y parecía una mancha. Las piezas se cargan un sitio detrás de otro, así que la portada arranca con el primero. Si el dispositivo va justo, baja la resolución del lienzo.
- El deslizamiento no mueve la imagen directamente: `sigue()` la lleva con un muelle sin rebote, con un tope de velocidad para que un gesto rápido no se salte vehículos. Al soltar entre dos, `reposo()` la lleva hasta el que tocaba, sin mover la página. Con mala conexión, si el sitio siguiente no ha llegado, `espera()` deja posando al vehículo que se ve hasta que llegue. Mientras se desliza, la carga de lo siguiente va más despacio (`prisa`), y en los fundidos el sitio de al lado se dibuja a la mitad.
- Sin WebGL 2, con ahorro de datos o si falla algo, sale la animación anterior con las fotos sobre el suelo dibujado. Con «reducir movimiento» sale directamente «Elige catálogo».
- Para quitarla basta con borrar la línea `<script src="escena.js"></script>` de `index.html`: vuelve la animación anterior.
- En pantallas de 760 px o más, los vehículos, sus ruedas y las fotos de los sitios se piden en grande, de `img/escena/hd/` (los vehículos los amplía `tools/grande.py`, con Real-ESRGAN a partir de las mismas fotos), y el lienzo va a la resolución real de la pantalla, hasta el doble. Si se cambia una foto de `img/intro/`, hay que rehacer su versión grande.
- Las fotos de los sitios las prepara `tools/placas.py` a partir de siete fotos (la del ganado, ampliada por un lado con Adobe) de la colección gratuita de Adobe Stock (sus números están en `PLACAS`): la entera en `img/escena/hd/placa-*.webp` y la franja que se ve en un móvil en `img/escena/placa-*.webp`. A la pista del bosque le pone grava de verdad (`grava()`), porque en la foto original salía borrosa y rosada. El relieve de cada vehículo (Depth Anything V2), que sirve para darle la luz, lo hace `tools/escena.py`. Los pilotos (`piloto-*.webp`) son también recortes de Adobe Stock gratuito. Los hace `tools/pilotos.py`: el del RZR y los de las motos, con fotos de gente montada en moto en la misma postura (306191727, 306191715, 504309920 y 427461730); los de los dos quads y el del U10, con fotos oficiales de CFMOTO de la CFORCE 1000 Touring y la 625 Touring, que tienen el mismo manillar y el mismo estribo. Si cambia un piloto hay que rehacer el relieve, porque lo incluye.

## Vídeos de los vehículos rodando

Ahora mismo ningún vehículo lleva vídeo: todos ruedan con las ruedas de su foto, que giran al milímetro con el deslizamiento (llanta y neumático), y `data/films.json` está vacío. Los vídeos del Z10, el C5 y la 1000MT-X se quitaron porque tapaban esas ruedas al deslizar deprisa. El mecanismo sigue en la página por si se vuelve a querer: mientras la escena avanza, un vehículo con vídeo se ve en un bucle corto con las ruedas girando; parado, o al deslizar hacia atrás, se ve su foto de siempre.

- Un vídeo va en `video/<vehículo>.mp4` y se apunta en `data/films.json`. Eran bucles generados con Higgsfield a partir de la misma foto de la web, en formato «apilado»: arriba el color y abajo la silueta en gris, porque los móviles no reproducen vídeo con transparencia. La página los recompone en un `<canvas>` con WebGL.
- Los originales, los arranques y el script que los prepara están en la carpeta compartida del proyecto, `covefar-web/higgsfield/`.
- `data/films.json` guarda el ancho y el alto de cada uno; `tools/montar.py` pone el `<canvas>` de cada vehículo y `tools/unico.py` los incrusta en el HTML único.
- Se cargan después del resto de la página, uno tras otro. Si un vídeo no carga, el navegador no deja reproducirlo o el visitante pide menos movimiento o ahorro de datos, se queda la foto.
- Para probarlos en local hace falta servir la carpeta (`python3 -m http.server`), porque abriendo `index.html` como archivo el navegador no deja leer el vídeo desde WebGL. El HTML único sí funciona abierto como archivo.

## Portada de cada catálogo y fichas (18 de diciembre de 2026)

- La portada de Polaris, CFMOTO, Talaria y Remolques es un plano de la animación: el nombre en grande sobre el horizonte, el mismo suelo en perspectiva con el color de la marca y el vehículo, que llega rodando desde el fondo y frena. La monta `hero()` en `tools/montar.py` con la foto original y las ruedas de la animación (puestas en el lado contrario, porque aquellas se recortaron de la foto dada la vuelta). El ancho de cada título en la letra estrecha está medido y apuntado en `EM`: si cambia un nombre, hay que volver a medirlo.
- Cada tarjeta de modelo enseña hasta dos cifras (cilindrada, potencia o peso) que salen de las «cifras» del archivo de cada modelo, y en CFMOTO el ahorro de la promoción, que es la resta de los dos precios de cfmoto.es.
- Los nombres de las gamas y las tarjetas aparecen al llegar a ellos. Sin JavaScript, con movimiento reducido o al imprimir se ven desde el principio.
- En la tienda se marca la fila del horario que toca hoy, con la hora de Teruel. No dice «abierto» ni «cerrado», porque no sabe de festivos.

## Fotos de más y vídeo en la ficha (21 de diciembre de 2026)

Al abrir la ficha de un modelo, la foto se desliza: primero la de siempre, luego el vídeo si lo hay y después las fotos de más, con un contador y puntos. Debajo de las cifras, que ahora salen en grande, está «Lo que lo hace especial»: las fotos con título, con su texto; al tocar una se abre el texto y la foto pasa a esa.

- Van en el archivo de cada modelo: `galeria` (lista de fotos con `foto`, `titulo`, `texto`, `nota` y `origen`) y `video` (el código de un vídeo de YouTube). Se cambian desde el editor, en «Más fotos y vídeo». `tools/montar.py` las pasa a la ficha con `galeria()` y `video()`; si una foto tiene transparencia, se ve entera sobre el fondo en vez de recortada.
- La primera carga (313 fotos, en `img/<marca>/galeria/`, a 1100 px en webp) salió de las webs oficiales: CFMOTO de la página de cada modelo en cfmoto.es (33 de 33, con el título y el texto de sus apartados), Polaris de polaris-orv.media, el banco de imágenes oficial de Polaris (27 de 35) y Talaria de talariaiberia.eu (8 de 9). El enlace de cada foto original queda en `origen`. Cuando la foto es de otra versión de la misma gama, la ficha lo dice en `nota`.
- Sin foto de más: en Polaris General 1000 EPS Deluxe ABS, Outlaw 110 EFI, Phoenix 200, Ranger 150 EFI, RZR 200 EFI, Scrambler XP 1000 S, Sportsman 110 EFI y Sportsman 6x6 600; en Talaria la XXX Mini PRO.
- Vídeo: 28 modelos llevan uno (21 de diciembre de 2026), siempre de los canales oficiales de la marca en YouTube: Polaris Off Road y Polaris Off Road International, CFMOTO (@CFMOTOOFFICIAL y, para la 800MT Explore, CFMOTO Motorcycles) y TALARIA_OFFICIAL (Komodo). Varios Sportsman 600 llevan el vídeo del Sportsman 570, que es el mismo quad con el nombre de antes; el Ranger 1000 y el Ranger XP 1000 comparten el de la gama Nordic Pro; los C4 y C5 comparten uno, igual que los dos CFORCE 625. Se cambia pegando otro enlace en el editor. El vídeo sale siempre el último, después de las fotos. Al pulsarlo se abre una ventana del tamaño de la ficha con el reproductor de YouTube dentro; no se sale de la web. Si la página está dentro de otra (como la vista previa de Claude) o se abre como archivo, YouTube no deja reproducirlo, y la ventana lo explica en vez de enseñar una página rota. No se descargan: los vídeos son de las marcas en YouTube, y cfmoto.es y talariaiberia.eu no publican archivos de vídeo. La página no carga nada de YouTube hasta que el visitante pulsa el vídeo, y entonces usa youtube-nocookie.com. Es lo único de fuera que carga la web: si se pone algún vídeo, hay que nombrarlo en la política de privacidad.
