/* La animación de la portada: cada vehículo, con su foto oficial convertida en relieve, entra rodando en una fotografía de
   verdad (la placa), se queda en ella mientras se mira y sale. El sitio no se construye: suelo, luz y horizonte son los de la foto,
   y aquí solo se le añade lo que el vehículo le hace: su sombra, el peso de las ruedas y la hierba que las tapa.
   WebGL 2 sin bibliotecas. Si el navegador no puede, la página sigue con la animación de fotos.

   Ejes: X a la derecha, Y arriba, Z hacia la cámara; en metros. Cada vehículo avanza en su rumbo H, sacado de la perspectiva
   de su foto (th). Sobre el suelo se usan dos coordenadas: s (metros a lo largo del rumbo, desde el centro del vehículo) y
   n (metros hacia el lado contrario a la cámara).
   La placa no es un telón quieto: su suelo se tiende sobre el suelo de verdad y lo que está de pie se levanta al fondo, a la
   distancia a la que está en la foto. Así la cámara puede acompañar al vehículo: el suelo le pasa por debajo de las ruedas a la
   velocidad a la que ruedan, y el fondo se mueve menos, como desde otro coche.
   Las placas las prepara tools/placas.py; el relieve, tools/escena.py. */
window.Escena = (function () {
  'use strict';

  /* ------------------------------------------------------------------ los sitios */
  // foto: th rumbo, m metros por píxel, a dónde pisa la rueda de delante (tanto por uno), h altura y d distancia de la cámara,
  // suelo: la altura de cámara, el rumbo, el eje y la vía con que las tres ruedas que se ven pisan donde pisan en su foto; con eso se hace la sombra
  // eje entre ejes, via entre ruedas, largo y ancho de la caja que da sombra; pil el conductor: izquierda, arriba y ancho en
  // tanto por ciento de la foto, y si va por detrás de ella (a), por delante (b) o en dos partes; tono cuánto se oscurece
  var COCHES = [
    { k: 'rzr', tono: 0.95, pil: [27.72, 10.25, 13.52, 'b'], th: 28.8, m: 0.00306, a: [0.43, 0.925], suelo: [1.46, 34.3, 2.41, 1.72], h: 1.3, d: 6.2, eje: 2.64, via: 1.62, largo: 3.5, ancho: 1.9, alto: 1.8 },
    { k: 'sportsman', pil: [24.48, -45.54, 32.64, 'ab'], th: 30.4, m: 0.0023, a: [0.455, 0.977], suelo: [0.68, 35.3, 1.37, 1.20], h: 0.95, d: 6.6, eje: 1.45, via: 1.12, largo: 2.2, ancho: 1.3, alto: 1.95 },
    { k: 'u10', tono: 0.95, pil: [50.87, 13.58, 12.26, 'b'], th: 39.8, m: 0.00278, a: [0.595, 0.99], suelo: [1.04, 38.7, 2.94, 1.44], h: 1.14, d: 7.2, eje: 2.95, via: 1.32, largo: 4.1, ancho: 1.7, alto: 2 },
    { k: 'c5', pil: [21.28, -49.51, 43.78, 'ab'], th: 36.6, m: 0.0022, a: [0.485, 0.988], suelo: [1.67, 38.1, 1.24, 0.96], h: 1.25, d: 6.2, eje: 1.3, via: 0.95, largo: 2.1, ancho: 1.25, alto: 1.9 },
    { k: 'mt450', tono: 1, pil: [28.63, -14.79, 46.25, 'ab'], th: 49, m: 0.00186, a: [0.82, 0.968], suelo: [1.33, 49.0, 1.41, 0.00], h: 1.3, d: 6.6, eje: 1.505, via: 0, largo: 2.3, ancho: 0.7, alto: 1.9 },
    { k: 'talaria', tono: 1, pil: [28.21, -32.7, 49.11, 'ab'], th: 54.3, m: 0.00198, a: [0.82, 0.967], suelo: [1.22, 54.3, 1.33, 0.00], h: 1.3, d: 6.6, eje: 1.41, via: 0, largo: 2, ancho: 0.7, alto: 2 }
  ];
  // hz: fila del horizonte en la foto (tanto por uno); pared: fila en la que acaba el suelo libre y empieza lo que está de pie
  // u: qué parte de la foto queda en el centro de una pantalla ancha; z: si se amplía; esc y dx: lo grande que se ve el vehículo y cuánto se aparta del centro; pie: altura de la pantalla en la que pisa
  // sigue: metros que la cámara lo acompaña hasta donde se hizo la foto; entra: cuánto viene por detrás de su sitio al empezar
  // movil: lo mismo en vertical; uf es la parte de la franja del móvil que queda en el centro; foto: cuánto se encoge la foto, si le sobra cielo liso y suelo para repetirlos por el borde
  // sol: de dónde viene (x, y, z). som: cuánto oscurece la sombra, lo borrosa que es y cuánto se cierra debajo del vehículo
  // luz: color y fuerza con que se revela el vehículo; mod: cuánto lo modela el sol; bruma: color, y a cuántos metros se come la mitad
  // hund: centímetros de rueda que tapa el suelo; marcha: metros por segundo a los que va mientras posa, para el barrido (parado del todo parecería un recorte);
  // polvo: cuánto lleva pegado del suelo; bache: lo que se mueve la suspensión
  var SITIOS = [
    { k: 'desierto', hz: 0.5, pared: 0.585, u: 0.58, z: 1.16, sol: [-0.5, 0.62, -0.25], som: [0.4, 1.4, 0.62], luz: [1.2, 1.1, 1.02], mod: 0.45, bruma: [0.8, 0.68, 0.6, 110], hund: 3, marcha: 6, polvo: 0.3, bache: 0.7 },
    { k: 'pista', hz: 0.505, pared: 0.545, u: 0.5, sigue: 3, entra: 1.6, sol: [-0.35, 0.85, 0.1], som: [0.5, 0.8, 0.6], luz: [1.02, 1, 0.96], mod: 0.5, bruma: [0.7, 0.7, 0.7, 300], hund: 4, marcha: 3, polvo: 0.24, bache: 0.4, rastra: 1 },
    { k: 'ganado', hz: 0.49, pared: 0.6, u: 0.515, esc: 0.72, dx: 0.225, pie: 0.26, entra: 0.6, sigue: 2.4, movil: { u: 0.605, uf: 0.605, dx: 0.175, esc: 0.68, foto: 0.8 }, sol: [-0.3, 0.9, 0.1], som: [0.24, 2.6, 0.62], luz: [1.0, 0.97, 0.93], mod: 0.15, bruma: [0.78, 0.77, 0.76, 70], hund: 9, marcha: 1.5, polvo: 0.2, bache: 0.6 },
    { k: 'bosque', hz: 0.62, pared: 0.69, u: 0.56, sigue: 2.8, entra: 1.2, sol: [-0.1, 0.95, 0.1], som: [0.26, 2.8, 0.64], luz: [0.88, 0.89, 0.9], mod: 0.15, bruma: [0.3, 0.31, 0.32, 80], hund: 2, marcha: 5, polvo: 0.2, bache: 0.7 },
    { k: 'puerto', hz: 0.585, pared: 0.7, u: 0.5, sigue: 3, entra: 1.4, sol: [-0.1, 0.95, 0.1], som: [0.3, 2.4, 0.6], luz: [0.95, 0.97, 1], mod: 0.15, bruma: [0.6, 0.64, 0.66, 300], hund: 0, marcha: 8, polvo: 0.05, bache: 0.1 },
    { k: 'senda', hz: 0.48, pared: 0.6, u: 0.44, z: 1.14, sigue: 1.9, entra: 0.9, sol: [0.45, 0.6, 0.5], som: [0.55, 0.8, 0.6], luz: [1.03, 0.97, 0.88], mod: 0.55, bruma: [0.6, 0.6, 0.6, 300], hund: 2, marcha: 4.5, polvo: 0.22, bache: 0.8 },
    { k: 'patio', hz: 0.62, pared: 0.7, u: 0.45, sol: [-0.4, 0.75, -0.3], som: [0, 1, 0], luz: [1, 1, 1], mod: 0, bruma: [0.6, 0.6, 0.6, 300], hund: 0, bache: 0 }
  ];

  /* ------------------------------------------------------------------ utilidades */
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function azar(i) { var x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
  function norma(v) { var l = Math.hypot(v[0], v[1], v[2]); return [v[0] / l, v[1] / l, v[2] / l]; }

  /* ------------------------------------------------------------------ los programas */
  var COMUN = '#version 300 es\nprecision highp float;precision highp int;\n';
  var LENTE = 'uniform vec3 cam;uniform vec4 lente;' +      // lente: escala x, escala y, desplazamiento x, desplazamiento y
    'vec4 ver(vec3 w){vec3 q=w-cam;float z=-q.z;return vec4(lente.x*q.x+lente.z*z,lente.y*q.y+lente.w*z,(z*600.3-120.)/599.7,z);}\n';
  // lo último de todo, igual para la foto del sitio y para el vehículo: es lo que hace que parezcan una sola fotografía
  var TONO = 'uniform vec2 tam;' +
    'float rnd(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}' +
    'vec3 copia(vec3 c){vec2 q=gl_FragCoord.xy/tam-.5;c*=1.-dot(q,q)*.22;return c+(rnd(gl_FragCoord.xy)-.5)*.022;}\n';
  // la placa: qué punto de la foto se ve en cada píxel. El rayo sale de la cámara, que está movida viaje.xy metros (derecha, hacia
  // atrás) de donde se hizo la foto, y da en el suelo o en la pared del fondo (a viaje.z metros de la foto); ese punto se busca en
  // ella. pl: tamaño de la foto en unidades de la lente y punto de ella que cae en og; og: un punto de la pantalla y la lente de ahora
  var PLACA = 'uniform sampler2D placa;uniform vec4 pl,viaje;uniform vec3 og;vec2 enPlacaDe(vec2 p,vec2 c){vec2 r=(p-og.xy)/og.z;' +
    'float t=min(r.y<-1e-5?-viaje.w/r.y:1e6,viaje.z+c.y);vec2 q=vec2(c.x+r.x*t,r.y*t)/(t-c.y);return vec2(pl.z+q.x/pl.x,pl.w-q.y/pl.y);}' +
    'vec2 enPlaca(vec2 p){return enPlacaDe(p,viaje.xy);}\n';

  var V_PLACA = '#version 300 es\nin vec2 q;void main(){gl_Position=vec4(q*2.-1.,.9999,1.);}';
  // barre: lo que avanza la cámara mientras el obturador está abierto. Es el barrido de seguir un coche con la cámara: el suelo de
  // cerca se corre, el fondo apenas y el vehículo sale nítido
  var F_PLACA = COMUN + TONO + PLACA + 'uniform vec2 barre;uniform float tomas;out vec4 o;void main(){vec3 c=vec3(0.);vec2 p=gl_FragCoord.xy;' +
    'if(dot(barre,barre)<1e-6)c=texture(placa,enPlaca(p),-.3).rgb;' +
    'else{float j=rnd(p)-.5;for(int i=0;i<8;i++){if(float(i)>=tomas)break;vec3 k=texture(placa,enPlacaDe(p,viaje.xy+barre*((float(i)+.5+j)/tomas-.5))).rgb;c+=k*k;}c=sqrt(c/tomas);}' +
    'o=vec4(copia(c),1.);}';

  // lo que el vehículo le hace al suelo: se multiplica sobre la foto. Cada píxel por debajo del horizonte es un punto del suelo
  var F_SOMBRA = COMUN + 'uniform vec2 tam;uniform vec3 cam,cen,sol,som;uniform vec4 pasa;uniform vec4 lente,ejes,caja,ojo,plano;uniform float pie,via,pisa,rastra;uniform sampler2D foto;out vec4 o;' +
    // del suelo hacia el sol, se mira si el rayo cruza la silueta del vehículo tal como la ve la cámara
    'float sombra(vec2 q){vec2 sd=vec2(dot(sol.xz,ejes.xy),dot(sol.xz,ejes.zw))/sol.y;float s=0.;' +
    'for(int i=0;i<30;i++){float y=(float(i)+.5)/30.;y=y*(.45+.55*y)*caja.z;vec2 r=q+sd*y;' +
    'float d=smoothstep(caja.x+.1,caja.x-.15,abs(r.x))*smoothstep(caja.y+.1,caja.y-.12,abs(r.y));if(d<=0.)continue;' +
    'vec3 w=vec3(cen.x+ejes.x*r.x+ejes.z*r.y,y,cen.z+ejes.y*r.x+ejes.w*r.y);float k=ojo.y/(ojo.y-w.z);' +
    'vec2 uv=(vec2(w.x*k,ojo.x+(w.y-ojo.x)*k)-plano.xy)/plano.zw;vec2 fu=max(abs(uv-.5)-.5,0.);float cae=1.-smoothstep(0.,.07,fu.x+fu.y);if(cae<=0.)continue;uv=clamp(uv,0.,1.);' +
    's=max(s,d*cae*smoothstep(.12,1.,textureLod(foto,vec2(uv.x,1.-uv.y),4.+min(2.,som.y*.5)+y*som.y).a));}return s;}\n' +
    'void main(){vec2 v=((gl_FragCoord.xy-pasa.xy)*pasa.w/tam+vec2(pasa.z,0.))*2.-1.;v.y+=pie/tam.y*2.;float ba=lente.w-v.y;if(ba<.004)discard;float z=lente.y*cam.y/ba;' +
    'vec2 P=vec2(cam.x+(v.x-lente.z)*z/lente.x,cam.z-z)-cen.xz;vec2 q=vec2(dot(P,ejes.xy),dot(P,ejes.zw)),a=abs(q);vec3 c=vec3(1.);' +
    'float lim=caja.z*1.4+.8;if(a.x<caja.x+lim&&a.y<caja.y+lim){' +
    'float s=som.x*sombra(q);' +
    'float bajo=(1.-smoothstep(caja.x*.5,caja.x*1.22,a.x))*(1.-smoothstep(caja.y*.35,caja.y*1.45,a.y));' +
    'vec2 w=vec2(a.x-pisa,a.y-via*.5);float toca=exp(-dot(w*vec2(3.2,5.),w*vec2(3.2,5.))),pega=exp(-dot(w*vec2(6.5,11.),w*vec2(6.5,11.)));' +
    'c*=mix(vec3(1.),vec3(.96,.98,1.03)*(1.-s),smoothstep(0.,.2,s));c*=1.-som.z*bajo*.8;c*=1.-.42*toca;c*=1.-.45*pega;}' +
    // la rastra es una malla de eslabones que va tumbada: la malla, su sombra y el peine que deja en la arena
    'if(rastra>0.&&a.y<1.2&&q.x<-1.6){float br=smoothstep(1.06,1.,a.y),w=fwidth(q.y)+fwidth(q.x)*.6;' +
    'float e=q.y+.012*sin(q.x*2.3),p=mix(.5+.5*sin(e*6.283/.09),.5,smoothstep(.02,.07,fwidth(q.y))),gr=.6+.4*sin(q.x*1.7)*sin(q.x*.63+q.y*2.);' +
    'float d=smoothstep(-1.72,-1.76,q.x)*smoothstep(-2.8,-2.76,q.x);vec2 m=abs(fract(vec2(q.x+q.y,q.x-q.y)/.085)-.5)*.085;float g=.009;' +
    'float ma=1.-smoothstep(g,g+w,min(m.x,m.y));ma=mix(ma,.5,smoothstep(.02,.06,w))*(.7+.3*sin(q.x*7.+sin(q.y*5.)*1.6)*sin(q.y*3.1+q.x*2.));' +
    'c*=1.-br*(d*(.16+.6*ma)+.13*p*gr*smoothstep(-2.75,-2.95,q.x));}' +
    'o=vec4(c,1.);}';

  // la rastra que lleva enganchada el quad: tubos de hierro
  var V_TUBO = COMUN + LENTE + 'in vec3 p;in float k;out float a;uniform vec4 pasa;uniform vec2 tam;uniform float pie;void main(){a=k;vec4 g=ver(p);vec2 e=(g.xy/g.w*.5+.5)*tam-vec2(pasa.z*tam.x,pie);g.xy=((e/pasa.w+pasa.xy)/tam*2.-1.)*g.w;gl_Position=g;}';
  var F_TUBO = COMUN + TONO + 'in float a;out vec4 o;void main(){float l=sqrt(max(0.,1.-a*a));o=vec4(copia(vec3(.16,.155,.15)*(.35+.9*l*smoothstep(-.9,.7,a))),1.);}';

  // el vehículo: la foto oficial doblada según su relieve
  var V_COCHE = COMUN + LENTE + 'uniform sampler2D relieve;uniform vec4 ojo,plano,pose,ejes;in vec2 q;out vec2 uv;out float alto,dist;' +
    // ojo: altura, distancia, fondo del relieve, cuánto; pose: avance, bote, cabeceo, 0
    'void main(){uv=vec2(q.x,1.-q.y);vec3 b=vec3(plano.xy+q*plano.zw,0.);alto=clamp(b.y/plano.w,0.,1.);float z=texture(relieve,uv).r;' +
    'float iz=mix(1./(ojo.y+ojo.z),1./ojo.y,z);float k=mix(1.,1./(iz*ojo.y),ojo.w);vec3 c=vec3(0.,ojo.x,ojo.y);vec3 w=c+(b-c)*k;' +
    'float sus=smoothstep(.12,.55,alto);w.y+=pose.y*sus+pose.z*(q.x-.5)*sus;w.xz+=ejes.xy*pose.x;dist=length(w-cam);gl_Position=ver(w);}';
  var F_COCHE = COMUN + TONO + PLACA + 'uniform sampler2D foto,relieve;uniform vec3 luz,sol;uniform vec4 bruma;uniform float mod_,hz,hund,polvo;uniform vec4 plano,apoyo;in vec2 uv;in float alto,dist;out vec4 o;' +
    'vec3 lin(vec3 c){return c*c;}' +
    'void main(){float gr=log2(float(textureSize(foto,0).x)/1280.),gf=log2(float(textureSize(placa,0).x)/2048.);vec4 t=texture(foto,uv,-.35);if(t.a<.004)discard;' +
    'vec3 c=lin(t.rgb/max(t.a,.001));vec2 e=vec2(1./256.,0.);float solido=smoothstep(.55,.95,t.a);' +
    'float gx=texture(relieve,uv+e.xy).r-texture(relieve,uv-e.xy).r,gy=texture(relieve,uv+e.yx).r-texture(relieve,uv-e.yx).r;' +
    'vec3 n=normalize(vec3(-gx*9.,gy*9.+.25,1.));float s=max(0.,dot(n,sol));' +
    // lo que hay alrededor, sacado de la propia foto y muy borroso: el cielo por arriba y el suelo por abajo
    'vec2 a=enPlaca(gl_FragCoord.xy);vec3 cie=lin(textureLod(placa,vec2(clamp(a.x,.1,.9),hz*(.2+.6*(1.-alto))),6.5+gf).rgb),sue=lin(textureLod(placa,vec2(clamp(a.x,.15,.85),mix(hz,1.,.6)),6.5+gf).rgb);' +
    'vec3 alr=mix(sue,cie,smoothstep(.1,.6,alto+n.y*.35));' +
    'vec3 k=c*luz*mix(1.,.68+.95*s,mod_)*mix(.5,1.,smoothstep(-.04,.3,alto));' +
    // el polvo del camino: se agarra a lo negro y a lo que queda cerca del suelo, y más a lo que mira hacia arriba
    'float ma=max(c.r,max(c.g,c.b)),osc=1.-smoothstep(.02,.16,ma),su=texture(relieve,uv*vec2(3.1,2.3)).r;' +
    'float po=polvo*(1.-smoothstep(.12,.62,alto))*osc*(.55+.45*smoothstep(-.2,.6,n.y))*(.7+.6*su);k+=sue*po*solido*(.05+.5*smoothstep(0.,.07,dot(k,vec3(.33))));' +
    'k+=sue*.012*(1.-smoothstep(0.,.55,alto))*solido;' +
    // el reflejo del sitio en la chapa y la luz que muerde los bordes
    'float bo=1.-smoothstep(.62,1.,textureLod(foto,uv,4.2+gr).a),br=dot(k,vec3(.33));k=mix(k,alr,(.004+.09*smoothstep(.02,.4,br))*solido);k+=alr*bo*.035*solido;' +
    'k=mix(bruma.rgb,k,exp(-max(0.,dist-5.)*.693/bruma.w)*.997);' +
    'k=mix(vec3(dot(k,vec3(.3,.59,.11))),k,.93);k=sqrt(max(k,0.));' +
    // la hierba y la arena de delante tapan el pie de las ruedas: el corte sigue el dibujo de la propia foto
    'float ta=1.;if(hund>0.){vec2 b2=plano.xy+vec2(uv.x,1.-uv.y)*plano.zw;float sube=b2.y-(b2.x<apoyo.z?apoyo.x:b2.x>apoyo.w?apoyo.y:0.);float b=dot(textureLod(placa,a,1.+gf).rgb-textureLod(placa,a,4.+gf).rgb,vec3(.33));float h=hund*clamp(.55+b*3.,.12,1.2);ta=smoothstep(h-.035,h+.03,sube);}' +
    'float al=t.a*mix(.75,1.,solido)*ta;o=vec4(copia(k)*al,al);}';
  // compone la foto con sus ruedas girando
  var V_PIEZA = COMUN + 'uniform vec4 cj;uniform vec4 gi;uniform vec2 tm;uniform vec4 tr;in vec2 q;out vec2 uv;void main(){vec2 p=(q-.5)*cj.zw*tm;p.x*=gi.z;' +
    'float c=cos(gi.y),s=sin(gi.y);p=vec2(c*p.x-s*p.y,s*p.x+c*p.y);p+=(cj.xy+cj.zw*.5)*tm;gl_Position=vec4(p/tm*2.-1.,0.,1.);' +
    'vec2 r=q-.5;c=cos(-gi.x);s=sin(-gi.x);uv=vec2(c*r.x-s*r.y,s*r.x+c*r.y)+.5;uv=uv*tr.xy+tr.zw;}';
  var F_PIEZA = COMUN + 'uniform sampler2D foto;uniform float op,tono;in vec2 uv;out vec4 o;void main(){o=texture(foto,uv)*op;o.rgb*=tono;}';

  // el paso de un sitio a otro: lo que se acaba de pintar del sitio de al lado, fundido encima de este
  var V_FUNDE = V_PLACA;
  var F_FUNDE = COMUN + 'uniform vec2 tam;uniform sampler2D foto;uniform float op;out vec4 o;void main(){o=vec4(texture(foto,gl_FragCoord.xy/tam).rgb*op,op);}';

  /* ------------------------------------------------------------------ el motor */
  function crear(cv, els, base) {
    var gl = null;
    try { gl = cv.getContext('webgl2', { alpha: false, antialias: true, depth: false, stencil: false, powerPreference: 'high-performance' }); } catch (e) {}
    if (!gl) return null;
    var viva = true;
    var esc = { ok: false, sitios: SITIOS, coches: COCHES };

    var ATR = { q: 0, p: 0, k: 1 };
    function programa(v, f) {
      var p = gl.createProgram(), a = gl.createShader(gl.VERTEX_SHADER), b = gl.createShader(gl.FRAGMENT_SHADER), u = {};
      gl.shaderSource(a, v); gl.compileShader(a); gl.shaderSource(b, f); gl.compileShader(b); gl.attachShader(p, a); gl.attachShader(p, b);
      Object.keys(ATR).forEach(function (n) { if (new RegExp('in (vec\\d|float) ' + n + ';').test(v)) gl.bindAttribLocation(p, ATR[n], n); });
      gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p) || gl.getShaderInfoLog(a) || gl.getShaderInfoLog(b));
      for (var i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { var x = gl.getActiveUniform(p, i); u[x.name] = [gl.getUniformLocation(p, x.name), x.type]; }
      return { p: p, u: u };
    }
    function pon(pr, vals) {
      for (var n in vals) {
        var u = pr.u[n]; if (!u) continue;
        var v = vals[n];
        if (u[1] === gl.FLOAT) gl.uniform1f(u[0], v);
        else if (u[1] === gl.FLOAT_VEC2) gl.uniform2fv(u[0], v);
        else if (u[1] === gl.FLOAT_VEC3) gl.uniform3fv(u[0], v);
        else if (u[1] === gl.FLOAT_VEC4) gl.uniform4fv(u[0], v);
        else gl.uniform1i(u[0], v);
      }
    }
    function tex(op) {
      var t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, op.espejo ? gl.MIRRORED_REPEAT : gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, op.espejo ? gl.MIRRORED_REPEAT : gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, op.mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
      return t;
    }
    // las imágenes se piden una vez y se suben cuando llegan
    // en pantallas anchas, el vehículo, sus ruedas y el paisaje llegan en grande (img/escena/hd/); en el móvil no se notaría y pesan el triple
    var fina = window.innerWidth >= 760, GRANDE = /\/(placa-\w+|(rzr|sportsman|u10|c5)-(r|[wt]\d)|(mt450|talaria)-r-u)\.webp$/;
    var fotos = {}, subidas = [];
    // y pasan a la tarjeta de una en una, con un respiro entre medias: todas a la vez pararían el deslizamiento
    function descarga() { if (!viva) return; subidas[0](); subidas.shift(); if (subidas.length) setTimeout(descarga, esc.lista0 ? (esc.prisa ? 60 : 24) : 0); }
    function foto(src, op) {
      if (fotos[src]) return fotos[src];
      var f = fotos[src] = { t: null, w: 0, h: 0, lista: false, mal: false, espera: [] }, im = new Image();
      im.onload = function () {
        function sube() {
          if (!viva) return;
          f.t = tex(op); f.w = im.naturalWidth; f.h = im.naturalHeight;
          gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !!op.alfa);
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
          gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
          if (op.mip) gl.generateMipmap(gl.TEXTURE_2D);
          f.lista = true; f.espera.forEach(function (c) { c(); }); f.espera = [];
        }
        if (im.decode) im.decode().then(turno, turno); else turno();
        function turno() { subidas.push(sube); if (subidas.length === 1) setTimeout(descarga, 0); }
      };
      im.onerror = function () { if (gr) { gr = false; im.src = src; return; } f.mal = true; f.espera.forEach(function (c) { c(); }); f.espera = []; };
      var suya = window.ESCENA_IMG && window.ESCENA_IMG[src], gr = !suya && fina && GRANDE.test(src);
      im.src = suya || (gr ? base + 'hd/' + src.split('/').pop() : src);
      return f;
    }
    function malla(nx, ny) {
      var v = [], ix = [];
      for (var j = 0; j <= ny; j++) for (var i = 0; i <= nx; i++) v.push(i / nx, j / ny);
      for (j = 0; j < ny; j++) for (i = 0; i < nx; i++) { var a = j * (nx + 1) + i, b = a + nx + 1; ix.push(a, a + 1, b, b, a + 1, b + 1); }
      return malla0(new Float32Array(v), new Uint16Array(ix));
    }
    function malla0(v, ix) {
      var o = { vao: gl.createVertexArray(), n: ix.length };
      gl.bindVertexArray(o.vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STATIC_DRAW);
      gl.bindVertexArray(null);
      return o;
    }
    function dibuja(m) { gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, m.n, gl.UNSIGNED_SHORT, 0); }

    var P = {}, cuad, red, tubos, datos = new Float32Array(16 * 6 * 80), nt = 0;
    try {
      P.placa = programa(V_PLACA, F_PLACA); P.sombra = programa(V_PLACA, F_SOMBRA); P.tubo = programa(V_TUBO, F_TUBO); P.coche = programa(V_COCHE, F_COCHE);
      P.pieza = programa(V_PIEZA, F_PIEZA); P.funde = programa(V_FUNDE, F_FUNDE);
    } catch (e) { if (window.console) console.warn('Escena:', e.message); return null; }
    cuad = malla(1, 1); red = malla(110, 80);
    tubos = { vao: gl.createVertexArray(), b: gl.createBuffer() };
    gl.bindVertexArray(tubos.vao); gl.bindBuffer(gl.ARRAY_BUFFER, tubos.b); gl.bufferData(gl.ARRAY_BUFFER, datos.byteLength, gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 16, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 16, 12);
    gl.bindVertexArray(null);

    // las piezas de la foto del vehículo (llantas y neumáticos) se leen de la propia página, donde las pone tools/montar.py
    function piezas(el) {
      var out = { base: null, bajo: [], neum: [], llanta: [] }, pic = el.querySelector('.veh__pic');
      function pc(e, n) { return parseFloat(e.style[n]) / 100; }
      var w = +pic.getAttribute('width'), h = +pic.getAttribute('height');
      out.w = w; out.h = h; out.base = foto(pic.getAttribute('src'), { alfa: 1, mip: 1 });
      [].forEach.call(el.querySelectorAll('.tr'), function (e) {
        var i = e.querySelector('[data-tr]'), s = e.querySelector('[data-trs]');
        out.neum.push({ c: [pc(e, 'left'), pc(e, 'top'), pc(e, 'width'), pc(e, 'height')], k: +i.getAttribute('data-k'), tau: +i.getAttribute('data-tau'),
          f: foto(i.style.backgroundImage.replace(/^url\(["']?|["']?\)$/g, ''), { alfa: 1 }), b: s && foto(s.getAttribute('src'), { alfa: 1 }) });
      });
      [].forEach.call(el.querySelectorAll('.wh'), function (e) {
        var im = e.querySelectorAll('img'), tr = e.style.transform, sx = /scaleX\(([-\d.]+)\)/.exec(tr), gi = /rotate\(([-\d.]+)deg\)/.exec(tr), an = pc(e, 'width');
        out[e.classList.contains('wh--under') ? 'bajo' : 'llanta'].push({ c: [pc(e, 'left'), pc(e, 'top'), an, an * w / h], sx: sx ? +sx[1] : 1, gi: gi ? +gi[1] / 57.2958 : 0,
          f: foto(im[0].getAttribute('src'), { alfa: 1 }), b: im[1] && foto(im[1].getAttribute('src'), { alfa: 1 }) });
      });
      return out;
    }
    var coches = COCHES.map(function (c, i) {
      var t = c.th * Math.PI / 180, o = Object.create(c);
      o.H = [Math.sin(t), Math.cos(t)]; o.N = [Math.cos(t), -Math.sin(t)]; o.el = els[i]; o.p = null; o.giro = 0; o.radio = +els[i].getAttribute('data-r');
      return o;
    });
    function prepara(i) {      // un sitio y su vehículo, listos para verse
      var s = SITIOS[i], c = coches[i]; if (!s || s.pedido) return; s.pedido = true;
      s.ff = foto(base + 'placa-' + s.k + '.webp', { mip: 1, espejo: 1 });
      if (c) {
        c.p = piezas(c.el); c.z = foto(base + 'relieve-' + c.k + '.webp', {});
        c.W = c.p.w * c.m; c.ex = Math.max(0, -c.pil[1] / 100) + (c.pil[1] < 0 ? 0.02 : 0); c.A = c.p.h * c.m * (1 + c.ex);
        c.p.pil = c.pil[3].split('').map(function (l) { return { capa: l, f: foto(base + 'piloto-' + c.k + '-' + l + '.webp', { alfa: 1 }) }; }); var ax = (c.a[0] - 0.5) * c.W;
        c.plano = [-c.W / 2, -(1 - c.a[1]) * c.p.h * c.m, c.W, c.A];
        c.prof = c.eje * c.H[1] + c.via * Math.abs(c.N[1]) + 0.35;
        c.t = tex({ mip: 1 }); c.tw = fina ? 2048 : 1280; c.tt = Math.round(c.tw * c.p.h * (1 + c.ex) / c.p.w); gl.texStorage2D(gl.TEXTURE_2D, 1 + Math.floor(Math.log2(Math.max(c.tw, c.tt))), gl.RGBA8, c.tw, c.tt);
        c.fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, c.fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, c.t, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      }
    }
    function lista(i) {
      var s = SITIOS[i], c = coches[i]; if (!s || !s.pedido) return false;
      var f = [s.ff]; if (c) f = f.concat([c.p.base, c.z], c.p.bajo.map(function (p) { return p.f; }), c.p.llanta.map(function (p) { return p.f; }), c.p.neum.map(function (p) { return p.f; }), c.p.pil.map(function (p) { return p.f; }));
      for (var k = 0; k < f.length; k++) if (!f[k].lista) { if (f[k].mal) esc.rota = true; return false; }
      esc.lista0 = true;      // el primer sitio ya se ve: desde aquí se carga sin prisa
      return true;
    }

    /* ---- un fotograma ---- */
    var W = 0, H = 0;
    function usa(i, t) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); }
    function compone(c, borroso) {
      var p = c.p, pr = P.pieza; gl.bindFramebuffer(gl.FRAMEBUFFER, c.fb); gl.viewport(0, 0, c.tw, c.tt); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(pr.p); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.disable(gl.DEPTH_TEST);
      function pinta(f, cj, giro, gi, sx, tr, op, tono) { if (!f || !f.lista || op < 0.01) return; usa(0, f.t); pon(pr, { foto: 0, cj: [cj[0], (cj[1] + c.ex) / (1 + c.ex), cj[2], cj[3] / (1 + c.ex)], gi: [giro, gi, sx, 0], tm: [c.p.w, c.p.h * (1 + c.ex)], tr: tr, op: op, tono: tono || 1 }); dibuja(cuad); }
      var T = [1, 1, 0, 0], g = c.giro;
      function rueda(r) { pinta(r.f, r.c, g, r.gi, r.sx, T, 1); if (r.b) pinta(r.b, r.c, g, r.gi, r.sx, T, borroso); }
      function piloto(l) { p.pil.forEach(function (q) { if (q.capa === l && q.f.lista) { var a = c.pil[2] / 100; pinta(q.f, [c.pil[0] / 100, c.pil[1] / 100, a, a * p.w / p.h * q.f.h / q.f.w], 0, 0, 1, T, 1, c.tono || 0.84); } }); }
      p.bajo.forEach(rueda); piloto('a'); pinta(p.base, [0, 0, 1, 1], 0, 0, 1, T, 1);
      p.neum.forEach(function (n) { var f = ((Math.floor(g * 57.2958 / n.tau * n.k) % n.k) + n.k) % n.k; pinta(n.f, n.c, 0, 0, 1, [1 / n.k, 1, f / n.k, 0], 1); if (n.b) pinta(n.b, n.c, 0, 0, 1, T, borroso); });
      p.llanta.forEach(rueda); piloto('b');
      usa(0, c.t); gl.generateMipmap(gl.TEXTURE_2D); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
    }
    // est: { i sitio, m avance del vehículo desde donde posa, s avance de la cámara que lo acompaña (0: donde se hizo la foto), v velocidad del vehículo y vs la de la cámara, en m/s, frena cabeceo, zoom, otro { el est del sitio de al lado }, funde cuánto se ve ese otro 0..1 }
    esc.pinta = function (est) {
      var o = est.otro, mez = o && est.funde > 0.004 && lista(o.i) && lista(est.i);
      if (o && est.funde > 0.004 && !lista(est.i)) return pinta1(o);
      if (mez) {
        pinta1(o, 0.5); gl.activeTexture(gl.TEXTURE0);
        if (!copia) { copia = tex({}); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); } else gl.bindTexture(gl.TEXTURE_2D, copia);
        var cw = cv.width >> 1, ch = cv.height >> 1;      // se funde y va en movimiento: a la mitad no se nota, y dibujar los dos sitios cuesta poco más que uno
        if (copia.w !== cw || copia.h !== ch) { gl.copyTexImage2D(gl.TEXTURE_2D, 0, gl.RGB, 0, 0, cw, ch, 0); copia.w = cw; copia.h = ch; } else gl.copyTexSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 0, 0, cw, ch);
      }
      var ok = pinta1(est);
      if (mez && ok) {
        var pr = P.funde; gl.useProgram(pr.p); usa(0, copia); pon(pr, { foto: 0, tam: [cv.width, cv.height], op: est.funde });
        gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); dibuja(cuad); gl.bindVertexArray(null);
      }
      return ok;
    };
    var copia = null;
    function pinta1(est, k) {
      var s = SITIOS[est.i], c = coches[est.i] || coches[2], con = !!coches[est.i], w = k ? cv.width >> 1 : cv.width, h = k ? cv.height >> 1 : cv.height;
      if (!viva || !w || !h) return false;
      W = w; H = h; gl.viewport(0, 0, W, H);
      var retrato = H > W, ancho = c.W || 2.9, alto = c.A || 1.9, mo = retrato ? s.movil || {} : s, medio = !con ? 0 : (mo.dx || (retrato ? 0 : 0.085)) * W;      // en ancho el vehículo se aparta para dejar sitio al rótulo
      if (!lista(est.i)) { gl.clearColor(Math.sqrt(s.bruma[0]) * 0.8, Math.sqrt(s.bruma[1]) * 0.8, Math.sqrt(s.bruma[2]) * 0.8, 1); gl.clear(gl.COLOR_BUFFER_BIT); return false; }
      var zoom = est.zoom || 1, ppm = con ? Math.min((retrato ? 0.96 : 0.62) * (mo.esc || 1) * W / ancho, (retrato ? 0.42 : 0.62) * (mo.esc || 1) * H / alto) : Math.min(W / 3.2, H / 4.4);      // píxeles por metro donde pisa la rueda de delante
      var pie = (retrato ? 0.33 : s.pie || 0.2) * H, m = est.m, sol = norma(s.sol);
      // la placa: su horizonte a la altura del de la cámara y lo bastante grande para llenar la pantalla
      var ar = s.ff.w / s.ff.h, hz0 = pie + ppm * c.h, hp = 1.004 * (fina && s.z || mo.foto || 1) * Math.max(hz0 / (1 - s.hz), (H - hz0) / s.hz, W / ar), an = hp * ar, me = W / 2 / an, u = clamp(fina ? mo.u || s.u : mo.uf || 0.5, me, 1 - me) + medio / an;
      var f0 = ppm * c.d, sa = est.s || 0, viaje = [c.H[0] * sa, c.H[1] * sa, c.h * f0 / ((s.pared - s.hz) * hp), c.h]; if (!con) viaje[0] = viaje[1] = 0;
      ppm *= zoom; var f = ppm * c.d, og = [W / 2 + medio, pie + ppm * c.h, f];      // al acercarse, todo crece desde donde pisa la rueda
      var cam = [viaje[0], c.h, c.d + viaje[1]], lente = [2 * f / W, 2 * f / H, 2 * medio / W, 2 * (pie - H / 2) / H + 2 * f * c.h / c.d / H];
      var com = { cam: cam, lente: lente, tam: [W, H], sol: sol, pl: [an / f0, hp / f0, u, s.hz], viaje: viaje, og: og };
      var ejes = con && [c.H[0], c.H[1], c.N[0], c.N[1]];

      if (con) compone(c, clamp((Math.max(est.v, s.marcha) - 2) / 12, 0, 0.75));
      gl.disable(gl.DEPTH_TEST); gl.depthMask(false); gl.disable(gl.BLEND);
      var pr = P.placa; gl.useProgram(pr.p); pon(pr, com); usa(0, s.ff.t); var ob = con ? Math.min(Math.max(Math.abs(est.vs || 0), s.marcha) * 0.018, 0.3) : 0; pon(pr, { placa: 0, tomas: fina ? 8 : 5, barre: [c.H[0] * ob, c.H[1] * ob] }); dibuja(cuad);
      if (!con) { gl.bindVertexArray(null); return true; }

      // el suelo bajo el vehículo, visto como en su foto, y llevado con él a donde esté: pasa = dónde pisa la rueda ahora, dónde pisa parado en el centro, y cuánto mengua por la distancia
      var g = c.suelo, gt = g[1] * Math.PI / 180, gH = [Math.sin(gt), Math.cos(gt)], gN = [Math.cos(gt), -Math.sin(gt)], ax = (c.a[0] - 0.5) * c.W, lej = (cam[2] - c.H[1] * m) / c.d, og0 = W / 2 + medio + ppm * ax;
      if (lej < 0.12) lej = 0.12;
      function pisa(s0, n0) { var x = ax + gH[0] * s0 + gN[0] * n0, z = gH[1] * s0 + gN[1] * n0, k = c.d / (c.d - z); return [x * k, g[0] * (1 - k)]; }      // en la foto, dónde toca el suelo cada rueda
      var atras = pisa(-g[2], 0), alla = g[3] ? pisa(0, g[3]) : [1e6, 0];
      var gcen = [ax - gH[0] * g[2] / 2 + gN[0] * g[3] / 2, 0, -gH[1] * g[2] / 2 + gN[1] * g[3] / 2], suelo = { cam: [0, g[0], c.d], cen: gcen, ejes: [gH[0], gH[1], gN[0], gN[1]],
        lente: [lente[0], lente[1], lente[2], 2 * (pie - H / 2) / H + 2 * f * g[0] / c.d / H], pasa: [W / 2 + medio + ppm * (ax + c.H[0] * m - viaje[0]) / lej, pie + ppm * c.h * (1 - 1 / lej), og0 / W, lej], pie: pie };
      pr = P.sombra; gl.useProgram(pr.p); pon(pr, com); pon(pr, suelo); usa(0, c.t);
      pon(pr, { foto: 0, som: s.som, via: g[3], pisa: g[2] / 2, rastra: s.rastra || 0, caja: [c.largo / 2, c.ancho / 2, c.alto, 0], ojo: [g[0], c.d, 0, 0], plano: c.plano });
      gl.enable(gl.BLEND); gl.blendFunc(gl.DST_COLOR, gl.ZERO); dibuja(cuad);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);

      if (s.rastra) {
        nt = 0; rastra();
        pr = P.tubo; gl.useProgram(pr.p); pon(pr, com); pon(pr, suelo); gl.bindBuffer(gl.ARRAY_BUFFER, tubos.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, datos.subarray(0, nt * 4));
        gl.bindVertexArray(tubos.vao); gl.drawArrays(gl.TRIANGLES, 0, nt);
      }
      function tubo(s0, n0, y0, s1, n1, y1, g) {
        var a = [gcen[0] + gH[0] * s0 + gN[0] * n0, gcen[2] + gH[1] * s0 + gN[1] * n0], b = [gcen[0] + gH[0] * s1 + gN[0] * n1, gcen[2] + gH[1] * s1 + gN[1] * n1];
        var dx = b[0] - a[0], dy = y1 - y0, l = Math.hypot(dx, dy) || 1, px = -dy / l * g, py = dx / l * g; if (py < 0) { px = -px; py = -py; }
        [[a, y0, -1], [b, y1, -1], [a, y0, 1], [a, y0, 1], [b, y1, -1], [b, y1, 1]].forEach(function (v) { datos.set([v[0][0] + px * v[2], v[1] + py * v[2], v[0][1], v[2]], nt * 4); nt++; });
      }
      function rastra() {      // la barra de la que tira y sus dos cadenas hasta la bola; la malla la dibuja el suelo
        tubo(-1.74, 1.02, 0.045, -1.74, -1.02, 0.045, 0.024);
        tubo(-1.74, -0.7, 0.05, -1.0, 0, 0.3, 0.009); tubo(-1.74, 0.7, 0.05, -1.0, 0, 0.3, 0.009);
      }

      pr = P.coche; gl.useProgram(pr.p); pon(pr, com); usa(0, c.t); usa(1, c.z.t); usa(2, s.ff.t);
      // la suspensión sigue los bultos del camino: dependen de por dónde va, así que parado no se mueve nada
      var x = m * 1.7, bo = (Math.sin(x) * 0.5 + Math.sin(x * 2.3 + 1) * 0.3 + Math.sin(x * 0.6 + 2) * 0.5) * 0.02 * s.bache, ca = Math.sin(x * 0.9 + 0.7) * 0.02 * s.bache + (est.frena || 0) * 0.05;
      pon(pr, { foto: 0, relieve: 1, placa: 2, hz: s.hz, hund: s.hund / 100, polvo: s.polvo || 0, luz: s.luz, mod_: s.mod, bruma: s.bruma, ojo: [c.h, c.d, c.prof, 0.5 * clamp(1 - Math.abs(m - sa) / 4, 0, 1)], plano: c.plano, apoyo: [atras[1], alla[1], (atras[0] + ax) / 2, (ax + alla[0]) / 2], pose: [m, bo, ca, 0], ejes: ejes });
      dibuja(red); gl.bindVertexArray(null);
      return true;
    }
    esc.gira = function (i, metros) { var c = coches[i]; if (c && c.p) c.giro += metros / (c.radio * c.W); };
    esc.prepara = prepara; esc.lista = lista;
    cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); viva = false; esc.rota = true; });
    esc.ok = true;
    return esc;
  }
  return { crear: crear, SITIOS: SITIOS, COCHES: COCHES };
})();
