#!/usr/bin/env python3
"""Primera carga del catálogo de Talaria desde la web del importador oficial (talariaiberia.eu).

Uso: python3 -I tools/talaria.py <carpeta de descargas> "$PWD"

En la carpeta de descargas van las fotos de producto tal como las sirve talariaiberia.eu/cdn/shop/files/.
Escribe img/talaria/*.webp, data/talaria/*.json y la foto de la Komodo para la portada (img/intro/talaria-r*.webp).

Queda como registro, igual que tools/fotos.py y tools/specs.py: volver a ejecutarlo escribiría encima de lo que
edita la tienda. Los precios son los de talariaiberia.eu el 19 de diciembre de 2026, sin la gestión de la
matriculación; las especificaciones, las de sus fichas técnicas en PDF (Fichas_tecnicas_individuales_Talaria_A4.pdf).
"""
import json, os, sys
from PIL import Image

SRC, REPO = sys.argv[1], sys.argv[2]
PDF = 'https://cdn.shopify.com/s/files/1/0574/0131/1316/files/Fichas_tecnicas_individuales_Talaria_A4.pdf'
FUENTE = 'talariaiberia.eu'

def recorta(src, dst, lado=1000, margen=0.03, q=80):
    """La foto viene con mucho aire alrededor: se recorta a la moto (con su sombra) y se guarda en WebP con transparencia."""
    im = Image.open(os.path.join(SRC, src)).convert('RGBA')
    box = im.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox()
    m = round(im.width * margen)
    box = (max(0, box[0] - m), max(0, box[1] - m), min(im.width, box[2] + m), min(im.height, box[3] + m))
    im = im.crop(box); im.thumbnail((lado, lado), Image.LANCZOS)
    im.save(os.path.join(REPO, dst), 'WEBP', quality=q, method=6)
    return im

L1E = 'L1e: se matricula como ciclomotor eléctrico (equivalente a 50 cc). Se conduce desde los 15 años con el carnet AM.'
L3E = 'L3e: se matricula como moto eléctrica (equivalente a 125 cc). Carnet A1 desde los 16 años, A2 o A.'
MX = 'Sin homologar para carretera: se usa en circuito o en terrenos autorizados.'

def specs(motor, bateria, ciclo, prestaciones, medidas, homologacion, colores):
    g = [('Motor', motor), ('Batería y pantalla', bateria), ('Parte ciclo', ciclo), ('Prestaciones', prestaciones),
         ('Dimensiones y peso', medidas), ('Homologación', [('Versión', homologacion)]), ('Colores', [('Colores disponibles', colores)])]
    return [{'grupo': n, 'filas': [{'dato': d, 'valor': v} for d, v in filas]} for n, filas in g if filas]

def motor(v, nominal, maxima, par, rueda, extra=()):
    return [('Motor', 'IPM de imán permanente interno'), ('Refrigeración', 'Aire'), ('Tensión nominal', v), ('Potencia nominal', nominal),
            ('Potencia máxima', maxima), *extra, ('Par máximo', par), ('Par en rueda trasera', rueda), ('Regeneración', '4 modos de regeneración ajustables')]
def medidas(peso, dim, libre, ejes, asiento, manillar):
    return [('Peso con batería', peso), ('Largo x ancho x alto', dim), ('Altura libre al suelo', libre), ('Distancia entre ejes', ejes),
            ('Altura del asiento', asiento), ('Longitud del manillar', manillar)]
CUADRO = ('Material del cuadro', 'Aleación de aluminio AL 6061 T4 y T6')

# (archivo, nombre, gama, precio, carnet, etiqueta, foto de origen, descripción, cifras, especificaciones)
MODELOS = [
    ('komodo-l3e', 'Komodo L3e', 'komodo', 7390, 'A1', '', 'Komodo_L3e_green_wing_w.png',
     'La moto eléctrica más potente de Talaria, homologada L3e: se matricula como una 125 cc. 32 kW de pico, 754 N·m a la rueda y de 0 a 50 km/h en 1,9 segundos, con modos Eco, Sport e Hyper y marcha atrás. En la versión L3e la potencia va limitada a 22 kW. Kit Supermotard disponible.',
     [('Potencia', '43,5 CV'), ('Velocidad', '115 km/h'), ('Autonomía', '115 km'), ('Peso', '98 kg')],
     specs(motor('97,2 V', '6.000 W', '32.000 W (43,5 CV)', '90 Nm', '754 Nm (piñón 48T)', [('Limitación en L3e', '22 kW')]),
           [('Batería de litio', 'Iones de litio, 97,2 V 45 Ah'), ('Tiempo de carga', '2,5 horas'), ('Pantalla', 'TFT multifunción XL')],
           [CUADRO, ('Horquilla delantera', 'Recorrido de 250 mm, compresión y rebote regulables'), ('Amortiguador', 'Talaria Factory 720 LBS, 320 mm, compresión y rebote regulables'),
            ('Neumáticos (del./tras.)', '70/100-21 / 90/100-18'), ('Frenos (del./tras.)', 'Discos hidráulicos MX DOT 4')],
           [('Velocidad máxima', '115 km/h'), ('Autonomía', '115 km')],
           medidas('98 kg', '2200 x 810 x 1220 mm', '315 mm', '1380 mm', '910 mm', '780 mm'), L3E, 'Negro / Azul / Verde / Blanco')),
    ('komodo-mx', 'Komodo MX', 'komodo', 6990, '', 'Solo circuito', 'komodo_mx_black_wing.png',
     'La Komodo de circuito, sin homologar: toda la potencia, 3 kg menos y pantalla LCD. Para enduro, pistas MX y terrenos autorizados.',
     [('Potencia', '43,5 CV'), ('Velocidad', '115 km/h'), ('Autonomía', '115 km'), ('Peso', '95 kg')],
     specs(motor('97,2 V', '6.000 W', '32.000 W (43,5 CV)', '90 Nm', '754 Nm (piñón 48T)'),
           [('Batería de litio', 'Iones de litio, 97,2 V 45 Ah'), ('Tiempo de carga', '2,5 horas'), ('Pantalla', 'LCD digital')],
           [CUADRO, ('Horquilla delantera', 'Recorrido de 250 mm, compresión y rebote regulables'), ('Amortiguador', 'Talaria Factory 720 LBS, 320 mm, compresión y rebote regulables'),
            ('Neumáticos (del./tras.)', '70/100-21 / 90/100-18'), ('Frenos (del./tras.)', 'Discos hidráulicos MX DOT 4')],
           [('Velocidad máxima', '115 km/h'), ('Autonomía', '115 km')],
           medidas('95 kg', '2200 x 810 x 1220 mm', '315 mm', '1380 mm', '910 mm', '780 mm'), MX, 'Negro / Azul / Verde / Blanco')),
    ('sting-pro-l1e', 'Sting PRO L1e', 'sting/pro', 5490, 'AM', '', 'sting_pro_l1e_-_azul.png',
     'La Talaria MX5 en versión L1e (TL5500): viene con el kit de homologación (retrovisores, intermitentes y ficha técnica) para matricularla como ciclomotor, limitada de fábrica a 45 km/h. Batería de 72 V y 40 Ah, horquilla de doble pletina y modos Eco, Sport e Hyper. Kit Supermotard disponible.',
     [('Potencia', '18,2 CV'), ('Velocidad', '45 km/h'), ('Autonomía', '100 km'), ('Peso', '75,5 kg')],
     specs(motor('72 V', '5.500 W', '13.400 W (18,2 CV)', '45 Nm', '500 Nm (piñón 48T)'),
           [('Batería de litio', 'Iones de litio, 72 V 40 Ah'), ('Tiempo de carga', '2,5 horas'), ('Pantalla', 'TFT multifunción XL')],
           [CUADRO, ('Horquilla delantera', 'Recorrido de 200 mm, compresión y rebote regulables'), ('Amortiguador', 'Talaria Factory 550 LBS, compresión y rebote regulables'),
            ('Neumáticos (del./tras.)', '70/100-19 / 80/100-19'), ('Frenos (del./tras.)', 'Discos hidráulicos MX DOT 4')],
           [('Velocidad máxima', '45 km/h (limitada)'), ('Autonomía', '100 km')],
           medidas('75,5 kg', '1890 x 815 x 1155 mm', '260 mm', '1250 mm', '840 mm', '780 mm'), L1E, 'Azul / Rojo')),
    ('sting-pro-mx', 'Sting PRO MX', 'sting/pro', 5990, '', 'Solo circuito', 'sting_pro_mx_-_roja.png',
     'La Sting PRO de off-road, sin limitar y sin homologar: 13,4 kW y hasta 100 km/h, para circuito y terrenos autorizados.',
     [('Potencia', '18,2 CV'), ('Velocidad', '100 km/h'), ('Autonomía', '100 km'), ('Peso', '74 kg')],
     specs(motor('72 V', '5.500 W', '13.400 W (18,2 CV)', '45 Nm', '500 Nm (piñón 48T)'),
           [('Batería de litio', 'Iones de litio, 72 V 40 Ah'), ('Tiempo de carga', '2,5 horas'), ('Pantalla', 'LCD digital')],
           [CUADRO, ('Horquilla delantera', 'Recorrido de 200 mm, compresión y rebote regulables'), ('Amortiguador', 'Talaria Factory 550 LBS, compresión y rebote regulables'),
            ('Neumáticos (del./tras.)', '70/100-19 / 80/100-19'), ('Frenos (del./tras.)', 'Discos hidráulicos MX DOT 4')],
           [('Velocidad máxima', '100 km/h'), ('Autonomía', '100 km')],
           medidas('74 kg', '1880 x 770 x 1088 mm', '260 mm', '1250 mm', '840 mm', '780 mm'), MX, 'Azul / Rojo')),
    ('sting-r-l1e', 'Sting R L1e', 'sting/r', 5590, 'AM', '', 'sting_r_l1e_blue.png',
     'La Sting R matriculable como ciclomotor, limitada a 45 km/h. Para la ciudad, el pueblo y la montaña, con batería extraíble de 60 V y 45 Ah y suspensiones de 200 mm de recorrido. Kit Supermotard disponible.',
     [('Potencia', '4,76 CV'), ('Velocidad', '45 km/h'), ('Autonomía', '85 km'), ('Peso', '68 kg')],
     specs(motor('60 V', '4.000 W', '3.500 W (4,76 CV)', '45 Nm', '376 Nm (piñón 44T)'),
           [('Batería de litio', 'Celdas 21700 (5000 mAh por celda), 60 V 45 Ah'), ('Tiempo de carga', '2,5 horas'), ('Pantalla', 'TFT multifunción XL')],
           [CUADRO, ('Horquilla delantera', 'Talaria Factory, compresión y rebote regulables'), ('Amortiguador', 'Talaria Factory 550 LBS, compresión y rebote regulables'),
            ('Neumáticos (del./tras.)', '70/100-19 / 80/100-19'), ('Frenos (del./tras.)', 'Discos hidráulicos Oversized')],
           [('Velocidad máxima', '45 km/h (limitada)'), ('Autonomía', '85 km')],
           medidas('68 kg', '1890 x 815 x 1155 mm', '260 mm', '1225 mm', '840 mm', '760 mm'), L1E, 'Verde / Azul')),
    ('sting-r-l3e', 'Sting R L3e', 'sting/r', 5590, 'A1', '', 'sting_r_l3e_green.png',
     'La Sting R que se matricula como una 125 cc, con ABS: 9 kW y 85 km/h con solo 68 kg. Cien por cien homologada para circular por vía pública, y lista para la montaña y el circuito. Kit Supermotard disponible.',
     [('Potencia', '12,2 CV'), ('Velocidad', '85 km/h'), ('Autonomía', '85 km'), ('Peso', '68 kg')],
     specs(motor('60 V', '4.000 W', '9.000 W (12,2 CV)', '45 Nm', '376 Nm (piñón 44T)'),
           [('Batería de litio', 'Celdas 21700 (5000 mAh por celda), 60 V 45 Ah'), ('Tiempo de carga', '2,5 horas'), ('Pantalla', 'TFT multifunción XL')],
           [CUADRO, ('Horquilla delantera', 'Talaria Factory, compresión y rebote regulables'), ('Amortiguador', 'Talaria Factory 550 LBS, compresión y rebote regulables'),
            ('Neumáticos (del./tras.)', '70/100-19 / 80/100-19'), ('Frenos (del./tras.)', 'Discos hidráulicos Oversized con ABS')],
           [('Velocidad máxima', '85 km/h'), ('Autonomía', '85 km')],
           medidas('68 kg', '1880 x 770 x 1088 mm', '260 mm', '1225 mm', '840 mm', '760 mm'), L3E, 'Verde / Azul')),
    ('xxx-pro-l1e', 'xXx PRO L1e', 'xxx', 4390, 'AM', '', 'xxxprol1e.webp',
     'Compacta, ligera y ágil: 58 kg, ruedas de 17 pulgadas y batería de litio de 60 V y 40 Ah. Homologada L1e, se matricula como ciclomotor, para moverte por la ciudad y disfrutar de las carreteras secundarias.',
     [('Potencia', '8,16 CV'), ('Velocidad', '45 km/h'), ('Autonomía', '80 km'), ('Peso', '58 kg')],
     specs(motor('60 V', '2.500 W', '6.000 W (8,16 CV)', '34 Nm', '233 Nm (piñón 48T)'),
           [('Batería de litio', 'Celdas LG 21700, 60 V 40 Ah'), ('Tiempo de carga', '2,5 horas'), ('Pantalla', 'TFT multifunción XL')],
           [CUADRO, ('Horquilla delantera', 'Talaria, compresión y rebote regulables'), ('Amortiguador', 'Talaria Factory, compresión y rebote regulables'),
            ('Neumáticos (del./tras.)', '70/90-17 / 80/90-17 CST Supermotard, o 70/100-19 / 80/100-17 CST Enduro'), ('Frenos (del./tras.)', 'Discos hidráulicos')],
           [('Velocidad máxima', '45 km/h (limitada)'), ('Autonomía', '80 km')],
           medidas('58 kg', '1850 x 770 x 1070 mm', '255 mm', '1235 mm', '810 mm', '760 mm'), L1E, 'Negro')),
    ('xxx-mini-pro', 'XXX Mini PRO', 'xxx', 3290, '', 'Solo circuito', 'xxx-mini.webp',
     'Toda la diversión de la xXx en un formato más compacto, para pilotos jóvenes, principiantes o de menor estatura. Rueda de 14 pulgadas delante y de 12 detrás, y asiento bajo para una conducción accesible. Para uso recreativo fuera de la vía pública.',
     [('Potencia', '6,8 CV'), ('Velocidad', '65 km/h'), ('Autonomía', '50 km'), ('Peso', '52 kg')],
     specs(motor('60 V', '2.000 W', '5.000 W (6,8 CV)', '34 Nm', '233 Nm (piñón 48T)'),
           [('Batería de litio', 'Celdas LG, 60 V 25 Ah'), ('Tiempo de carga', '2,5 horas'), ('Pantalla', 'LCD digital')],
           [CUADRO, ('Horquilla delantera', 'Talaria, compresión y rebote regulables'), ('Amortiguador', 'Talaria Factory, compresión y rebote regulables'),
            ('Neumáticos (del./tras.)', '60/100-14 / 80/100-12'), ('Frenos (del./tras.)', 'Discos hidráulicos')],
           [('Velocidad máxima', '65 km/h'), ('Autonomía', '50 km')],
           medidas('52 kg', '1840 x 770 x 940 mm', '240 mm', '1235 mm', '740 mm', '760 mm'), MX, 'Negro')),
    ('junior-16', 'Junior JR-16', 'junior', 1300, '', '6 a 9 años', 'main.webp',
     'La primera moto eléctrica de los futuros pilotos, para niños de 6 a 9 años. Arranque por botón, acelerador de puño y dos modos que eligen los padres: 10 km/h para los primeros metros y 16 km/h cuando ya domina el terreno. El sillín se regula en altura e inclinación. Para recintos privados y circuitos, sin carnet.',
     [('Potencia', '720 W'), ('Velocidad', '16 km/h'), ('Autonomía', '25 km'), ('Asiento', '50–57 cm')],
     specs([('Motor', 'Eléctrico'), ('Tensión nominal', '22,14 V'), ('Potencia nominal', '360 W'), ('Potencia máxima', '720 W (pico)'),
            ('Modos de conducción', '2 modos: 10 km/h y 16 km/h'), ('Arranque', 'Por botón'), ('Acelerador', 'De puño')],
           [('Batería', 'Litio, 22,14 V 10 Ah'), ('Tiempo de carga', '1,4 horas (aprox.)')],
           [('Horquilla delantera', 'Con suspensión'), ('Freno', 'De disco'), ('Neumáticos (del./tras.)', '2.40-16 / 2.40-16')],
           [('Velocidad máxima', '16 km/h'), ('Autonomía', 'Hasta 25 km')],
           [('Altura del asiento', '50–57 cm, regulable en altura e inclinación')],
           'Edad recomendada: de 6 a 9 años. Uso recreativo en recintos privados y circuitos; no requiere permiso de conducir.', 'Naranja')),
]

os.makedirs(os.path.join(REPO, 'img/talaria'), exist_ok=True)
os.makedirs(os.path.join(REPO, 'data/talaria'), exist_ok=True)
for slug, nombre, gama, precio, carnet, etiqueta, src, desc, cifras, esp in MODELOS:
    recorta(src, f'img/talaria/{slug}.webp')
    m = {'nombre': nombre, 'gama': gama, 'precio': precio, 'oferta': None, 'carnet': carnet, 'etiqueta': etiqueta, 'foto': f'/img/talaria/{slug}.webp',
         'descripcion': desc, 'visible': True, 'orden': None, 'cifras': [{'dato': d, 'valor': v} for d, v in cifras], 'especificaciones': esp,
         'ficha_pdf': PDF, 'fuente': FUENTE}
    with open(os.path.join(REPO, 'data/talaria', slug + '.json'), 'w', encoding='utf-8') as f:
        json.dump(m, f, ensure_ascii=False, indent=2); f.write('\n')

# --- la portada: la Komodo L3e verde. La foto oficial ya mira a la derecha, así que no se voltea y sus rótulos se leen bien.
# Las ruedas no giran sueltas como las de los buggys: en una moto de perfil la horquilla y el basculante las tapan.
im = recorta('Komodo_L3e_green_wing_w.png', 'img/intro/talaria-r.webp', lado=1100, margen=0.004, q=84)
W, H = im.size
g = im.resize((320, round(H * 320 / W)), Image.LANCZOS); w, h = g.size
g.resize((max(8, w // 14), h), Image.BILINEAR).resize((round(w * 1.25), h), Image.BILINEAR).save(os.path.join(REPO, 'img/intro/talaria-r-b.webp'), 'WEBP', quality=40, method=6)
p = os.path.join(REPO, 'data/intro.json'); meta = json.load(open(p, encoding='utf-8'))
alt = 'Talaria Komodo L3e'
meta['talaria'] = {'w': W, 'h': H, 'alt': alt, 'src': 'talaria-r', 'right': True}      # la misma foto sirve para «Elige catálogo» y la portada del catálogo
meta['talaria-r'] = {'w': W, 'h': H, 'alt': alt, 'wheels': []}
json.dump(meta, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', len(MODELOS), 'modelos;', 'portada', W, 'x', H)
