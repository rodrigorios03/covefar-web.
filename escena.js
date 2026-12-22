/* La animación de la portada en 3D: cada vehículo, con su foto oficial convertida en relieve, rueda por un sitio con suelo,
   sol, sombras y polvo propios. WebGL 2 sin bibliotecas. Si el navegador no puede, la página sigue con la animación de fotos.

   Ejes: X a la derecha, Y arriba, Z hacia la cámara; en metros. Cada vehículo avanza en su rumbo H, sacado de la perspectiva
   de su foto (th). Sobre el suelo se usan dos coordenadas: s (metros a lo largo del rumbo, desde el centro del vehículo) y
   n (metros hacia el lado contrario a la cámara). El camino recorrido se suma a s: así corre el suelo y todo lo que hay en él.
   Las piezas (img/escena) las prepara tools/escena.py. */
window.Escena = (function () {
  'use strict';

  /* ------------------------------------------------------------------ los sitios */
  // foto: th rumbo, m metros por píxel, a dónde pisa la rueda de delante (tanto por uno), h altura y d distancia de la cámara,
  // eje entre ejes, via entre ruedas, largo y ancho de la caja que da sombra; pil el conductor: izquierda, arriba y ancho en
  // tanto por ciento de la foto, y si va por detrás de ella (a), por delante (b) o en dos partes; tono cuánto se oscurece
  var COCHES = [
    { k: 'rzr', tono: 0.95, pil: [27.72, 10.25, 13.52, 'b'], th: 28.8, m: 0.00306, a: [0.417, 0.908], h: 1.3, d: 6.2, eje: 2.64, via: 1.62, largo: 3.5, ancho: 1.9, alto: 1.8 },
    { k: 'sportsman', pil: [24.48, -45.54, 32.64, 'ab'], th: 30.4, m: 0.0023, a: [0.439, 0.97], h: 0.95, d: 6.6, eje: 1.45, via: 1.12, largo: 2.2, ancho: 1.3, alto: 1.95 },
    { k: 'u10', tono: 0.95, pil: [50.87, 13.58, 12.26, 'b'], th: 39.8, m: 0.00278, a: [0.588, 0.993], h: 1.14, d: 7.2, eje: 2.95, via: 1.32, largo: 4.1, ancho: 1.7, alto: 2 },
    { k: 'c5', pil: [21.28, -49.51, 43.78, 'ab'], th: 36.6, m: 0.0022, a: [0.477, 0.998], h: 1.25, d: 6.2, eje: 1.3, via: 0.95, largo: 2.1, ancho: 1.25, alto: 1.9 },
    { k: 'mt450', tono: 1, pil: [28.63, -14.79, 46.25, 'ab'], th: 49, m: 0.00186, a: [0.81, 0.966], h: 1.3, d: 6.6, eje: 1.505, via: 0, largo: 2.3, ancho: 0.7, alto: 1.9 },
    { k: 'talaria', tono: 1, pil: [28.21, -32.7, 49.11, 'ab'], th: 54.3, m: 0.00198, a: [0.809, 0.961], h: 1.3, d: 6.6, eje: 1.41, via: 0, largo: 2, ancho: 0.7, alto: 2 }
  ];
  // sol: de dónde viene (x, y, z). luz y sombra: colores en lineal. niebla: color y a cuántos metros se come la mitad.
  // fondo: cielo cuánto de la foto se puede repetir hacia arriba, hz altura del horizonte dentro de la foto, ang radianes que abarca, u parte que se ve en el centro
  var SITIOS = [
    { k: 'desierto', suelos: ['arena', 'arena'], fondo: { cielo: 0.1, hz: 0.84, ang: 1.25, u: 0.5 }, sol: [-0.62, 0.52, 0.3], luz: [1.5, 1.27, 0.98], amb: [0.3, 0.33, 0.43],
      niebla: [0.79, 0.47, 0.25, 260], polvo: [0.86, 0.6, 0.38, 1], vel: 13, bache: 1, rodada: 1, sucio: [0.6, 0.34, 0.14, 0.75], tinte: [1.06, 0.99, 0.9] },
    { k: 'pista', suelos: ['pista', 'tierra'], fondo: { cielo: 0.34, hz: 0.955, ang: 0.86, u: 0.6 }, sol: [-0.45, 0.72, 0.42], luz: [1.22, 1.15, 1.02], amb: [0.36, 0.4, 0.48],
      niebla: [0.62, 0.6, 0.55, 420], polvo: [0.78, 0.71, 0.6, 0.5], vel: 4.2, bache: 0.35, rodada: 0.5, sucio: [0.42, 0.35, 0.26, 0.6], tinte: [1.02, 1, 0.97] },
    { k: 'ganado', suelos: ['hierba', 'paja'], fondo: { cielo: 0.17, hz: 0.97, ang: 1, u: 0.42 }, sol: [-0.4, 0.75, 0.45], luz: [1.12, 1.08, 0.96], amb: [0.42, 0.45, 0.48],
      niebla: [0.5, 0.56, 0.5, 420], polvo: [0.8, 0.72, 0.5, 0.12], vel: 3.4, bache: 0.5, rodada: 0.35, sucio: [0.16, 0.14, 0.07, 0.4], tinte: [1, 1, 0.98] },
    { k: 'bosque', suelos: ['tierra', 'hierba'], fondo: { cielo: 0.4, hz: 0.9, ang: 0.95, u: 0.45 }, sol: [-0.5, 0.7, 0.35], luz: [1.12, 1.04, 0.86], amb: [0.3, 0.35, 0.34],
      niebla: [0.3, 0.37, 0.26, 120], polvo: [0.5, 0.41, 0.3, 0.42], vel: 7, bache: 1.1, rodada: 1, sucio: [0.13, 0.09, 0.055, 0.85], tinte: [0.97, 1, 0.95] },
    { k: 'puerto', suelos: ['asfalto', 'hierba'], fondo: { cielo: 0.3, hz: 0.8, ang: 0.86, u: 0.46 }, sol: [-0.5, 0.68, 0.45], luz: [1.25, 1.2, 1.08], amb: [0.36, 0.41, 0.5],
      niebla: [0.45, 0.55, 0.62, 520], polvo: [0.6, 0.6, 0.58, 0], vel: 19, bache: 0.15, rodada: 0, sucio: [0.2, 0.2, 0.2, 0.22], tinte: [1, 1, 1] },
    { k: 'senda', suelos: ['tierra', 'hierba'], fondo: { cielo: 0.1, hz: 0.7, ang: 1.0, u: 0.42 }, sol: [-0.55, 0.5, 0.25], luz: [1.4, 1.14, 0.82], amb: [0.32, 0.34, 0.4],
      niebla: [0.6, 0.52, 0.38, 260], polvo: [0.74, 0.6, 0.42, 0.7], vel: 9, bache: 1, rodada: 0.6, sucio: [0.24, 0.155, 0.085, 0.7], tinte: [1.05, 0.99, 0.9] },
    { k: 'patio', suelos: ['grava', 'hierba'], fondo: { cielo: 0.17, hz: 0.97, ang: 1.35, u: 0.4, de: 'ganado' }, sol: [-0.4, 0.75, 0.45], luz: [1.15, 1.1, 1], amb: [0.42, 0.45, 0.5],
      niebla: [0.6, 0.62, 0.6, 420], polvo: [0.76, 0.72, 0.64, 0], vel: 0, bache: 0, rodada: 0, tinte: [1, 1, 1] }
  ];
  var MAPA = 512, CELDA = 0.5, PER = MAPA * CELDA;      // el terreno: una baldosa de 256 x 256 m que se repite

  /* ------------------------------------------------------------------ utilidades */
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function paso(a, b, v) { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); }
  function azar(i) { var x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
  function norma(v) { var l = Math.hypot(v[0], v[1], v[2]); return [v[0] / l, v[1] / l, v[2] / l]; }
  var DADOS = new Float32Array(4096); for (var di = 0; di < 4096; di++) DADOS[di] = azar(di);
  // ruido suave que se repite cada `per` celdas
  function ruido(x, y, per, sem) {
    var xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi;
    function g(a, b) { a = ((a % per) + per) % per; b = ((b % per) + per) % per; return DADOS[(a * 57 + b * 131 + sem * 1013) & 4095]; }
    fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10); fy = fy * fy * fy * (fy * (fy * 6 - 15) + 10);
    var a = g(xi, yi), b = g(xi + 1, yi), c = g(xi, yi + 1), d = g(xi + 1, yi + 1);
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
  }
  function capas(x, y, per, n, sem) { var s = 0, a = 0.5; for (var i = 0; i < n; i++) { s += a * ruido(x, y, per, sem + i); x *= 2; y *= 2; per *= 2; a *= 0.5; } return s; }

  // la altura del terreno en cada sitio; r a lo largo del camino, n hacia el lado de allá (de -128 a 128)
  var ALTURA = {
    desierto: function (r, n) {
      var w = capas(r / 64, n / 64, 4, 3, 3) * 34, q = (n + w) / 42.6667 + r / 128;
      var o = ruido(r / 42.6667 + w * 0.012, q, 6, 9), c = 1 - Math.abs(2 * o - 1);
      var duna = Math.pow(c, 1.7) * 11 + capas(r / 32, n / 32, 8, 3, 21) * 2.4;
      var lado = n > 0 ? paso(5, 34, n) : paso(12, 40, -n);
      return duna * lado + (capas(r / 8, n / 8, 32, 2, 5) - 0.37) * 0.24 * paso(1.6, 5, Math.abs(n));
    },
    pista: function () { return 0; },
    ganado: function (r, n) { return (capas(r / 32, n / 32, 8, 3, 7) - 0.4) * 1.6 * paso(7, 30, Math.abs(n)); },
    bosque: function (r, n) {
      return capas(r / 21.3333, n / 21.3333, 12, 3, 4) * 3.4 * paso(3.2, 16, Math.abs(n)) + paso(4, 60, n) * 5
        + (capas(r / 4, n / 4, 64, 2, 6) - 0.37) * 0.22 * paso(0.4, 2.4, Math.abs(Math.abs(n) - 0.48));
    },
    puerto: function (r, n) {
      var e = Math.abs(n - 0.6), t = capas(r / 42.6667, n / 42.6667, 6, 4, 11);
      return n > 0 ? -paso(5, 26, e) * 9 + paso(5.5, 12, e) * 1.6 * t : paso(4.6, 12, e) * (0.6 + 5 * t) * paso(4, 40, e);
    },
    senda: function (r, n) {
      return capas(r / 32, n / 32, 8, 4, 13) * (n > 0 ? 3.4 : 7) * paso(1.6, 16, Math.abs(n)) - paso(7, 34, n) * 11 + (capas(r / 5.3333, n / 5.3333, 48, 2, 2) - 0.37) * 0.3 * paso(0.5, 1.6, Math.abs(n));
    },
    patio: function () { return 0; }
  };

  /* ------------------------------------------------------------------ los programas */
  var COMUN = '#version 300 es\nprecision highp float;precision highp int;\n';
  var LENTE = 'uniform vec3 cam;uniform vec4 lente;' +      // lente: escala x, escala y, desplazamiento x, desplazamiento y
    'vec4 ver(vec3 w){vec3 q=w-cam;float z=-q.z;return vec4(lente.x*q.x+lente.z*z,lente.y*q.y+lente.w*z,(z*600.3-120.)/599.7,z);}\n';
  var TONO = 'uniform vec2 tam;uniform vec4 niebla;' +
    'float rnd(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}' +
    'vec3 bruma(vec3 c,float d){return mix(niebla.rgb,c,exp(-d*.693/niebla.w));}' +
    'vec3 revelar(vec3 c){c*=1.04;c=c*(1.+c*.12)/(1.+c*.32);c=sqrt(max(c,0.));vec2 q=gl_FragCoord.xy/tam-.5;c*=1.-dot(q,q)*.34;' +
    'return mix(c,smoothstep(0.,1.,c),.28)+(rnd(gl_FragCoord.xy)-.5)*.014;}\n';

  var V_SUELO = COMUN + LENTE + 'uniform highp sampler2D alt;uniform vec4 ejes;uniform vec3 cen;uniform float andado;in vec2 q;out vec3 P;out vec2 sn;' +
    'float hh(ivec2 i){return texelFetch(alt,i&511,0).r;}' +
    'float h(vec2 p){p=p/' + CELDA.toFixed(1) + ';vec2 f=fract(p);ivec2 i=ivec2(floor(p));return mix(mix(hh(i),hh(i+ivec2(1,0)),f.x),mix(hh(i+ivec2(0,1)),hh(i+1),f.x),f.y);}' +
    'void main(){float z=.7*pow(400.,q.y);vec3 w=vec3(cam.x+q.x*(z+1.5),0.,cam.z-z);vec2 d=w.xz-cen.xz;sn=vec2(dot(d,ejes.xy),dot(d,ejes.zw));' +
    'w.y=h(vec2(sn.x+andado,sn.y));P=w;gl_Position=ver(w);}';

  var F_SUELO = COMUN + 'uniform vec3 cam;' + TONO +
    'uniform sampler2D ta,tb,mapa,foto;uniform vec4 ejes;uniform vec3 cen,sol,luz,amb;uniform float andado,mov,barrido,rodada,via,pisa;' +
    'uniform vec4 caja;uniform vec4 ojo;uniform vec4 plano;in vec3 P;in vec2 sn;out vec4 o;vec2 gx,gy;' +
    // el ruido sale de una textura: una lectura en vez de cuatro senos, y el suelo es lo que más cuesta de cada fotograma
    'uniform sampler2D ruido;float vr(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return textureLod(ruido,(i+f+.5)/256.,0.).r;}' +
    // la textura, con el barrido del movimiento a lo largo de la marcha
    'vec3 tx(sampler2D t,vec2 p,float m){vec3 c=textureGrad(t,p/m,gx/m,gy/m).rgb;return c*c;}' +
    'vec3 tierra(sampler2D t,vec2 p,float m){float k=smoothstep(.4,.6,vr(p*.23));vec3 a=vec3(0.),b=a;if(k<1.)a=tx(t,p,m);if(k>0.)b=tx(t,p.yx*1.13+vec2(3.1,7.7),m*1.9);return mix(a,b,k);}' +      // casi siempre basta con una de las dos
    // la sombra del vehículo: del suelo hacia el sol, se mira si el rayo cruza su silueta tal como la ve la cámara
    'float sombra(){vec2 q=sn-vec2(mov,0.);vec2 sd=vec2(dot(sol.xz,ejes.xy),dot(sol.xz,ejes.zw))/sol.y;' +
    'vec2 lejos=q+sd*caja.z*.5;if(abs(lejos.x)>caja.x+caja.z+.6||abs(lejos.y)>caja.y+caja.z+.6)return 0.;float s=0.;' +
    'for(int i=0;i<30;i++){float y=(float(i)+.5)/30.;y=y*(.45+.55*y)*caja.z;vec2 r=q+sd*y;' +
    'float d=smoothstep(caja.x+.1,caja.x-.15,abs(r.x))*smoothstep(caja.y+.1,caja.y-.12,abs(r.y));if(d<=0.)continue;' +
    'vec3 w=vec3(cen.x+ejes.x*r.x+ejes.z*r.y,y,cen.z+ejes.y*r.x+ejes.w*r.y);float k=ojo.y/(ojo.y-w.z);' +
    'vec2 uv=(vec2(w.x*k,ojo.x+(w.y-ojo.x)*k)-plano.xy)/plano.zw;if(uv.x<0.||uv.x>1.||uv.y<0.||uv.y>1.)continue;' +
    's=max(s,d*smoothstep(.12,1.,textureLod(foto,vec2(uv.x,1.-uv.y),4.+y*.9).a));}return s;}\n' +
    'float mota(vec2 p){return vr(p*3.7)*.5+vr(p*8.3+5.)*.32+vr(p*17.+2.)*.18;}' +
    'float bulto(vec2 p,float d){vec2 e=vec2(dot(sol.xz,ejes.xy),dot(sol.xz,ejes.zw))*.05;return clamp(1.+(mota(p)-mota(p+e))*4.*smoothstep(30.,6.,d),.45,1.5);}\n' +
    '//SITIO\n' +
    'void main(){vec2 p=vec2(sn.x+andado,sn.y);float d=length(P-cam);gx=dFdx(p);gy=dFdy(p);' +
    'vec2 b=vec2(barrido,0.);if(abs(gx.x)>abs(gy.x))gx+=b*sign(gx.x);else gy+=b*sign(gy.x);' +
    'vec4 m=texture(mapa,p/' + PER.toFixed(1) + ');vec3 nn=vec3(m.x*2.-1.,0.,m.y*2.-1.);nn.y=sqrt(max(0.,1.-dot(nn,nn)));float claro=m.z,hueco=m.w;' +
    'vec3 sl=vec3(dot(sol.xz,ejes.xy),sol.y,dot(sol.xz,ejes.zw));float brillo=0.;vec3 c=sitio(p,sn-vec2(mov,0.),d,nn,claro,brillo);' +
    'float som=sombra();float cae=max(0.,dot(nn,sl));' +
    'vec2 q0=sn-vec2(mov,0.);vec2 q=abs(q0);float bajo=(1.-smoothstep(caja.x*.55,caja.x*1.15,q.x))*(1.-smoothstep(caja.y*.5,caja.y*1.35,q.y));' +
    'vec2 w=vec2(abs(q0.x)-pisa,abs(q0.y)-via*.5);float toca=exp(-dot(w*vec2(3.4,5.2),w*vec2(3.4,5.2)));' +
    'vec3 l=luz*cae/sl.y*.72*claro*(1.-som*.93)+amb*hueco*(.55+.45*nn.y)*(1.-bajo*.62);l*=1.-toca*.72*step(.1,caja.x);' +
    'vec3 e=normalize(P-cam);vec3 rf=reflect(e,vec3(0.,1.,0.));brillo*=pow(max(0.,dot(rf,sol)),24.)*(1.-som);' +
    'o=vec4(revelar(bruma(c*l*1.12+luz*brillo,d)),1.);}';

  // lo propio de cada sitio: color del suelo según r,n; v son las coordenadas desde el vehículo
  var RODADA = 'float rod(vec2 v,float an,float paso){float e=min(abs(abs(v.y)-via*.5),1.);float d=smoothstep(an,an*.72,e)*step(v.x,.2);' +
    'return d*(.55+.45*smoothstep(-.2,.3,sin((v.x+andado)*6.283/paso+abs(e)*26.)));}';
  var SITIO_GLSL = {
    desierto: RODADA + 'vec3 sitio(vec2 p,vec2 v,float d,inout vec3 nn,inout float cl,inout float br){vec3 c=mix(tierra(ta,p,3.4),tx(ta,p,23.)*1.02,smoothstep(8.,60.,d)*.6);' +
      'c*=vec3(.98,.88,.8)*(.8+.3*vr(p*.09))*mix(1.,bulto(p*.7,d),.4);float r=rod(v,.17,.16)*rodada*step(v.x,via);r*=exp(v.x*.02);return c*(1.-.42*r);}',
    pista: RODADA + 'vec3 sitio(vec2 p,vec2 v,float d,inout vec3 nn,inout float cl,inout float br){vec3 a=tierra(ta,p,2.6);' +
      'vec3 sucia=a*(.86+.12*vr(p*.5))*mix(1.,bulto(p,d),.9);' +
      // lo ya rastrillado: detrás del quad y todas las pasadas de más allá, con el surco del peine
      'float n=v.y,pas=floor((n+1.05)/2.1);float hecha=max(step(1.05,n),step(v.x,-1.95)*step(abs(n),1.05));' +
      'float w=length(vec2(dFdx(p.y),dFdy(p.y)))*14.;float peine=mix(.5+.5*sin((n+.012*sin(p.x*2.3))*6.283/.1),.5,smoothstep(.6,3.,w*3.));' +
      'vec3 lisa=mix(a,vec3(dot(a,vec3(.34))),.2)*(.8+.24*peine)*(mod(pas,2.)<1.?1.03:.93);float borde=smoothstep(.1,.0,abs(fract((n+1.05)/2.1+.5)-.5)*2.1);' +
      'lisa*=1.-.14*borde;vec3 c=mix(sucia,lisa,hecha);' +
      'float r=rod(v,.13,.13)*rodada*step(-1.95,v.x);c*=1.-.3*r;return mix(c,tierra(tb,p,3.)*.55,smoothstep(24.,24.4,n));}',
    ganado: RODADA + 'vec3 sitio(vec2 p,vec2 v,float d,inout vec3 nn,inout float cl,inout float br){vec3 g=mix(tierra(ta,p,1.9),tierra(ta,p,6.),smoothstep(5.,30.,d));g*=vec3(1.02,.94,.74)*(.66+.62*vr(p*.31)*(.6+.8*vr(p*1.7)))*mix(1.,bulto(p*1.3,d),.75);' +
      'g=mix(g,g*vec3(1.25,1.1,.8),smoothstep(.45,.8,vr(p*.12+4.)));' +
      'float r=rod(v,.16,.3)*rodada;g*=1.-.3*r;' +
      // el heno: la hilera de las vacas y el reguero que va dejando el U10
      'float t=vr(p*vec2(1.7,2.6))*.55+vr(p*vec2(6.,7.))*.45;float h1=smoothstep(.62,.28,abs(p.y-4.7)+(t-.5)*.8);' +
      'float h2=smoothstep(.5,.22,abs(v.y+.1)+(t-.5)*.7)*smoothstep(-2.2,-2.9,v.x);float h=max(h1,h2);' +
      'vec3 s=tierra(tb,p,.8)*vec3(2.5,2.5,1.9)*(.6+.7*t)*bulto(p*1.6,d);g*=1.-.45*smoothstep(0.,.4,h);return mix(g,s,smoothstep(.25,.55,h));}',
    bosque: RODADA + 'vec3 sitio(vec2 p,vec2 v,float d,inout vec3 nn,inout float cl,inout float br){float t=vr(p*.7)*.6+vr(p*2.9)*.4;vec3 a=tierra(ta,p,2.4)*vec3(.82,.76,.68)*bulto(p,d);' +
      'vec3 g=tierra(tb,p,3.6)*vec3(.7,.62,.42)*(.5+.75*vr(p*1.1));vec3 h=mix(a*vec3(.8,.62,.45),g,smoothstep(.35,.7,vr(p*.4+3.)));' +
      'float cam=smoothstep(2.6,1.5,abs(p.y)+(t-.5)*1.6);vec3 c=mix(h,a,cam);' +
      'float eje=exp(-pow((abs(p.y)-.5)*3.4,2.));c*=1.-.35*eje;float r=rod(v,.14,.17)*rodada;c*=1.-.35*r;' +
      // charcos en las rodadas, que reflejan el cielo
      'float ch=smoothstep(.74,.84,vr(vec2(p.x*.6,p.y*1.3+4.))*eje*1.05+t*.12);vec3 e=normalize(P-cam);float fr=pow(1.-abs(e.y),3.);' +
      'c=mix(c,vec3(.05,.045,.035)+vec3(.3,.36,.37)*fr*(.6+.5*vr(p*vec2(3.,9.))),ch*.85);br=ch*.5;' +
      // la luz entra a manchas entre las copas
      'cl*=.3+.9*smoothstep(.42,.62,vr(p*.38+11.)*.65+vr(p*1.3)*.35);return c;}',
    puerto: 'vec3 sitio(vec2 p,vec2 v,float d,inout vec3 nn,inout float cl,inout float br){float n=p.y-.6;vec3 a=tierra(ta,p,2.2)*(.86+.2*vr(p*vec2(.05,.8)));' +
      'float w=fwidth(p.y)*.7+.004;float ras=vr(p*9.)*.35+.65;float l=smoothstep(.075+w,.075-w,abs(abs(n)-3.25));' +
      'l=max(l,smoothstep(.07+w,.07-w,abs(n-0.))*smoothstep(.02,.0,abs(fract(p.x/9.)-.22)-.22));a=mix(a,vec3(.66,.65,.6),l*ras*.9);br=.05;' +
      'float t=vr(p*1.4)*.6+vr(p*5.)*.4;vec3 g=tierra(tb,p,2.2)*vec3(1.,.82,.55)*(.4+.8*vr(p*.5)*(.5+vr(p*2.1)))*mix(1.,bulto(p,d),.8);vec3 k=vec3(.3,.28,.25)*(.5+.9*vr(p*17.));' +
      'vec3 f=mix(k,g,smoothstep(4.1,5.,abs(n)+(t-.5)*1.2));return mix(a,f,smoothstep(3.55,3.62,abs(n)+(t-.5)*.12));}',
    senda: RODADA + 'vec3 sitio(vec2 p,vec2 v,float d,inout vec3 nn,inout float cl,inout float br){float t=vr(p*1.1)*.55+vr(p*4.3)*.45;vec3 a=tierra(ta,p,2.2)*vec3(1.2,1.1,.96)*bulto(p,d);' +
      'vec3 g=tierra(tb,p,2.1)*vec3(1.22,.86,.5)*(.4+.85*vr(p*.6)*(.5+.9*vr(p*2.3)))*mix(1.,bulto(p,d),.85);g=mix(g,a*.8,smoothstep(.62,.8,vr(p*.34+6.)*.7+t*.3));float w=smoothstep(1.15,.55,abs(p.y+.35*sin(p.x*.13)*0.)+(t-.5)*1.1);' +
      'float r=rod(v,.09,.12)*rodada;return mix(g,a*(1.-.3*r),w);}',
    patio: 'vec3 sitio(vec2 p,vec2 v,float d,inout vec3 nn,inout float cl,inout float br){vec3 a=mix(vec3(.3,.28,.24),tierra(ta,p,1.15),.62)*(.8+.34*vr(p*.25));vec3 g=tierra(tb,p,5.)*vec3(1.05,.98,.8)*(.6+.6*vr(p*.4));' +
      'return mix(a,g,smoothstep(17.,18.5,-(P.z)+(vr(p*.6)-.5)*3.));}'
  };

  var V_FONDO = '#version 300 es\nin vec2 q;void main(){gl_Position=vec4(q*2.-1.,.9999,1.);}';
  var F_FONDO = COMUN + TONO + 'uniform sampler2D foto;uniform vec4 f;uniform vec4 g;out vec4 o;' +      // f: px por imagen en ancho y alto, u central, fila del horizonte; g: horizonte en px, desplazamiento, 0, 0
    'void main(){float gf=log2(float(textureSize(foto,0).x)/2048.);vec2 p=gl_FragCoord.xy;float u=f.z+(p.x-tam.x*.5-g.y)/f.x;float v=f.w-(p.y-g.x)/f.y;float fuera=max(0.,-v);' +
    'u=abs(mod(u+1.,2.)-1.);v=v<0.?min(-v,g.z):v;vec3 c=textureLod(foto,vec2(u,min(v,.995)),(3.6+gf)*smoothstep(0.,.07,fuera)).rgb;' +
    'vec3 a=textureLod(foto,vec2(mix(u,.5,.5),.06),6.5+gf).rgb;c=mix(c,a*(1.-.22*smoothstep(0.,2.4,fuera)),smoothstep(0.,g.z*1.1,fuera));c*=c;' +
    'c=mix(c,niebla.rgb,.5*smoothstep(.12,0.,(p.y-g.x)/tam.y)*smoothstep(-.05,.02,(p.y-g.x)/tam.y));o=vec4(revelar(c*1.08),1.);}';

  // los recortes que hay de pie en el sitio, las sombras que echan, el polvo y los trozos que saltan
  var V_COSA = COMUN + LENTE + 'in vec3 p;in vec4 t;in vec4 c;in float k;out vec2 uv;out vec4 col;out float d;flat out int cual;out float al;' +
    'void main(){uv=t.xy;al=t.z;col=c;cual=int(k+.5);d=length(p-cam);gl_Position=ver(p);}';
  var F_COSA = COMUN + TONO + 'uniform sampler2D t0,t1,t2,t3,t4,t5,t6;uniform vec3 luz,amb;in vec2 uv;in vec4 col;in float d;flat in int cual;in float al;out vec4 o;' +
    'void main(){int k=cual&7;vec4 t=k==0?texture(t0,uv):k==1?texture(t1,uv):k==2?texture(t2,uv):k==3?texture(t3,uv):k==4?texture(t4,uv):k==5?texture(t5,uv):texture(t6,uv);' +
    'if(cual>=16){o=vec4(0.,0.,0.,smoothstep(.1,.8,t.a)*col.a);o.rgb*=o.a;return;}' +      // sombra
    'if(cual>=8){float a=t.a*col.a;o=vec4(revelar(bruma(col.rgb*(luz*(.35+.6*t.r)+amb*.8),d))*a,a);return;}' +      // polvo
    'if(t.a<.02)discard;vec3 c=t.rgb/max(t.a,.001);c*=c;c*=col.rgb*(luz*.78+amb)*mix(.45,1.,smoothstep(0.,.16,al));' +
    'o=vec4(revelar(bruma(c,d))*t.a*col.a,t.a*col.a);}';

  // el vehículo: la foto oficial doblada según su relieve
  var V_COCHE = COMUN + LENTE + 'uniform sampler2D relieve;uniform float ex;uniform vec4 ojo;uniform vec4 plano;uniform vec4 pose;uniform vec4 ejes;in vec2 q;out vec2 uv;out float alto;out float dist;' +
    // ojo: altura, distancia, fondo del relieve, cuánto; pose: avance, bote, cabeceo, 0
    'void main(){uv=vec2(q.x,1.-q.y);vec3 b=vec3(plano.xy+q*plano.zw,0.);alto=clamp(b.y/plano.w,0.,1.);float z=texture(relieve,uv).r;' +
    'float iz=mix(1./(ojo.y+ojo.z),1./ojo.y,z);float k=mix(1.,1./(iz*ojo.y),ojo.w);vec3 c=vec3(0.,ojo.x,ojo.y);vec3 w=c+(b-c)*k;' +
    'float sus=smoothstep(.12,.55,alto);w.y+=pose.y*sus+pose.z*(q.x-.5)*sus;w.xz+=ejes.xy*pose.x;dist=length(w-cam);gl_Position=ver(w);}';
  var F_COCHE = COMUN + TONO + 'uniform sampler2D foto,relieve,fondo;uniform float ex;uniform vec3 luz,amb,sol,tinte,rebote;uniform vec4 lejos,sucio;in vec2 uv;in float alto;in float dist;out vec4 o;' +
    // fondo y lejos: la foto de lo que hay detrás y qué fila es el horizonte; sucio: color de la tierra del sitio y cuánta lleva encima
    'float vr(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(rnd(i),rnd(i+vec2(1,0)),f.x),mix(rnd(i+vec2(0,1)),rnd(i+1.),f.x),f.y);}' +
    'void main(){float gr=log2(float(textureSize(foto,0).x)/1280.),gf=log2(float(textureSize(fondo,0).x)/2048.);vec4 t=texture(foto,uv,-.35);if(t.a<.004)discard;' +
    // un punto de nitidez, sin tocar los bordes
    'vec4 bl=texture(foto,uv,1.3);t.rgb=clamp(t.rgb+.35*(t.rgb-bl.rgb)*smoothstep(.97,1.,bl.a),0.,t.a);vec3 c=t.rgb/max(t.a,.001);vec2 e=vec2(1./256.,0.),r=uv;' +
    'float gx=texture(relieve,r+e.xy).r-texture(relieve,r-e.xy).r,gy=texture(relieve,r+e.yx).r-texture(relieve,r-e.yx).r;' +
    'vec3 n=normalize(vec3(-gx*9.,gy*9.+.25,1.));float s=max(0.,dot(n,sol));float solido=smoothstep(.55,.95,t.a);c*=c;' +
    // lo que hay alrededor, muy borroso: cielo por arriba y suelo por abajo
    'vec2 v=gl_FragCoord.xy/tam;vec3 cie=textureLod(fondo,vec2(clamp(.5+(v.x-.5)*.6,.1,.9),lejos.x*(.25+.6*(1.-alto))),6.+gf).rgb;cie*=cie;' +
    'vec3 alr=mix(sucio.rgb*(luz*.5+amb),cie*1.15,smoothstep(.12,.6,alto+n.y*.35));' +
    // barro y polvo del camino, más cuanto más abajo
    'float m=vr(uv*vec2(26.,20.))*.55+vr(uv*vec2(70.,55.)+3.)*.3+vr(uv*190.)*.15;float y=alto;' +
    'float su=sucio.a*clamp(smoothstep(.42,.0,y)*1.15-m*.55,0.,1.)+sucio.a*.16*smoothstep(.75,.1,y)*m;float cl=dot(c,vec3(.33));c=mix(c,sucio.rgb*(.16+min(cl*3.2,.75)+.2*m),su*.6);' +
    'vec3 l=tinte*(amb*1.35+luz*(.3+.95*s));l*=mix(.5,1.,smoothstep(-.02,.3,alto));' +
    'vec3 k=c*l*1.12+(rebote*.022*(1.-alto)+amb*.004+luz*s*s*.014)*solido;' +
    // el reflejo del sitio en la chapa y la luz que muerde los bordes
    'float bo=1.-smoothstep(.62,1.,textureLod(foto,uv,4.2+gr).a);float br=dot(k,vec3(.33));k=mix(k,alr,(.012+.07*smoothstep(.02,.4,br))*solido);k+=alr*bo*(.03+.1*s)*solido;' +
    'o=vec4(revelar(bruma(k,max(0.,dist-6.5)))*t.a,t.a*mix(.75,1.,solido));o.rgb*=mix(.75,1.,solido);}';
  // compone la foto con sus ruedas girando
  var V_PIEZA = COMUN + 'uniform vec4 cj;uniform vec4 gi;uniform vec2 tm;uniform vec4 tr;in vec2 q;out vec2 uv;void main(){vec2 p=(q-.5)*cj.zw*tm;p.x*=gi.z;' +
    'float c=cos(gi.y),s=sin(gi.y);p=vec2(c*p.x-s*p.y,s*p.x+c*p.y);p+=(cj.xy+cj.zw*.5)*tm;gl_Position=vec4(p/tm*2.-1.,0.,1.);' +
    'vec2 r=q-.5;c=cos(-gi.x);s=sin(-gi.x);uv=vec2(c*r.x-s*r.y,s*r.x+c*r.y)+.5;uv=uv*tr.xy+tr.zw;}';
  var F_PIEZA = COMUN + 'uniform sampler2D foto;uniform float op,tono;in vec2 uv;out vec4 o;void main(){o=texture(foto,uv)*op;o.rgb*=tono;}';

  // el paso de un sitio a otro: lo que se acaba de pintar del sitio de al lado, fundido encima de este
  var V_FUNDE = V_FONDO;
  var F_FUNDE = COMUN + 'uniform vec2 tam;uniform sampler2D foto;uniform float op;out vec4 o;void main(){o=vec4(texture(foto,gl_FragCoord.xy/tam).rgb*op,op);}';

  /* ------------------------------------------------------------------ el motor */
  function crear(cv, els, base) {
    var gl = null;
    try { gl = cv.getContext('webgl2', { alpha: false, antialias: true, depth: true, stencil: false, powerPreference: 'high-performance' }); } catch (e) {}
    if (!gl) return null;
    var aniso = gl.getExtension('EXT_texture_filter_anisotropic'), fijo = null, viva = true;
    var esc = { ok: false, sitios: SITIOS, coches: COCHES };

    var ATR = { q: 0, p: 0, t: 1, c: 2, k: 3 };
    var par = gl.getExtension('KHR_parallel_shader_compile');
    function lanza(v, f) {      // se manda compilar y no se espera: la tarjeta lo hace por su cuenta
      var p = gl.createProgram(), a = gl.createShader(gl.VERTEX_SHADER), b = gl.createShader(gl.FRAGMENT_SHADER);
      gl.shaderSource(a, v); gl.compileShader(a); gl.shaderSource(b, f); gl.compileShader(b); gl.attachShader(p, a); gl.attachShader(p, b);
      Object.keys(ATR).forEach(function (n) { if (new RegExp('in (vec\\d|float) ' + n + ';').test(v)) gl.bindAttribLocation(p, ATR[n], n); });
      gl.linkProgram(p);
      return { p: p, a: a, b: b };
    }
    function acaba(l) {
      var p = l.p, u = {};
      if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p) || gl.getShaderInfoLog(l.a) || gl.getShaderInfoLog(l.b));
      for (var i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { var a = gl.getActiveUniform(p, i); u[a.name] = [gl.getUniformLocation(p, a.name), a.type]; }
      return { p: p, u: u };
    }
    function programa(v, f) { return acaba(lanza(v, f)); }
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
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, op.rep ? gl.REPEAT : gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, op.rep ? gl.REPEAT : gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, op.near ? gl.NEAREST : gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, op.near ? gl.NEAREST : op.mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
      if (op.rep && op.mip && aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(window.innerWidth < 760 ? 6 : 12, gl.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
      return t;
    }
    // las imágenes se piden una vez y se suben cuando llegan
    // en pantallas anchas, el vehículo, sus ruedas y el paisaje llegan en grande (img/escena/hd/); en el móvil no se notaría y pesan el triple
    var fina = window.innerWidth >= 760, GRANDE = /\/(fondo-\w+|(rzr|sportsman|u10|c5)-(r|[wt]\d)|(mt450|talaria)-r-u)\.webp$/;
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

    var P = {}, cuad, suelo, red, cosas, humo, mata, pala, ruido;
    var MAXQ = 900, datos = new Float32Array(MAXQ * 4 * 12), nq = 0;
    try {
      P.fondo = programa(V_FONDO, F_FONDO); P.cosa = programa(V_COSA, F_COSA); P.coche = programa(V_COCHE, F_COCHE);
      P.pieza = programa(V_PIEZA, F_PIEZA); P.funde = programa(V_FUNDE, F_FUNDE);
    } catch (e) { if (window.console) console.warn('Escena:', e.message); return null; }
    (function () {
      var b = new Uint8Array(65536); for (var i = 0; i < 65536; i++) b[i] = azar(i * 1.37 + 5) * 256;
      ruido = tex({ rep: 1 }); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, 256, 256, 0, gl.RED, gl.UNSIGNED_BYTE, b); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
    })();
    cuad = malla(1, 1); red = malla(110, 80);
    (function () {      // el suelo: un abanico desde la cámara, con más detalle cerca
      var nx = 150, ny = 190, v = [], ix = [];
      for (var j = 0; j <= ny; j++) for (var i = 0; i <= nx; i++) v.push((i / nx * 2 - 1) * 1.25, j / ny);
      for (j = 0; j < ny; j++) for (i = 0; i < nx; i++) { var a = j * (nx + 1) + i, b = a + nx + 1; ix.push(a, a + 1, b, b, a + 1, b + 1); }
      suelo = malla0(new Float32Array(v), new Uint16Array(ix));
    })();
    (function () {      // las cosas sueltas: un solo búfer que se rellena en cada fotograma, ya ordenado de lejos a cerca
      var ix = new Uint16Array(MAXQ * 6);
      for (var i = 0; i < MAXQ; i++) ix.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3], i * 6);
      cosas = { vao: gl.createVertexArray(), b: gl.createBuffer() };
      gl.bindVertexArray(cosas.vao); gl.bindBuffer(gl.ARRAY_BUFFER, cosas.b); gl.bufferData(gl.ARRAY_BUFFER, datos.byteLength, gl.DYNAMIC_DRAW);
      [[0, 3, 0], [1, 4, 3], [2, 4, 7], [3, 1, 11]].forEach(function (a) { gl.enableVertexAttribArray(a[0]); gl.vertexAttribPointer(a[0], a[1], gl.FLOAT, false, 48, a[2] * 4); });
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STATIC_DRAW);
      gl.bindVertexArray(null);
    })();
    function deLienzo(c, op) {
      var t = tex(op || { mip: 1 }); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.generateMipmap(gl.TEXTURE_2D); return t;
    }
    (function () {      // cuatro bocanadas de polvo: el rojo es cuánta luz les da por arriba, el alfa lo espesas que son
      var L = 128, w = L * 4, b = new Uint8Array(w * L * 4);
      for (var k = 0; k < 4; k++) for (var y = 0; y < L; y++) for (var x = 0; x < L; x++) {
        var u = x / L * 2 - 1, v = y / L * 2 - 1, d = Math.hypot(u, v);
        var n = capas(x / 26 + k * 9, y / 26 + k * 5, 64, 4, 30 + k), a = paso(0, 0.5, (1 - d) * 1.15 - (0.62 - n) * 1.1) * paso(1, 0.8, d);
        var i = (y * w + k * L + x) * 4;
        b[i] = clamp(150 - v * 90 + (n - 0.5) * 190, 0, 255); b[i + 1] = b[i + 2] = b[i]; b[i + 3] = a * 255;
      }
      humo = tex({ mip: 1 }); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, L, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); gl.generateMipmap(gl.TEXTURE_2D);
      var c = document.createElement('canvas'); c.width = 1024; c.height = 256; var g = c.getContext('2d');      // cuatro matas de hierba
      for (k = 0; k < 4; k++) for (i = 0; i < 95; i++) {
        var h = azar(k * 200 + i), x0 = k * 256 + 128 + (azar(i * 3 + k) - 0.5) * 120, al = (0.35 + 0.65 * azar(i * 7 + k)) * 215 * (1 - Math.abs(x0 - k * 256 - 128) / 110), dx = (azar(i * 5 + k * 3) - 0.5) * 120 + (x0 - k * 256 - 128) * 0.7;
        var gr = g.createLinearGradient(0, 256, 0, 256 - al), cl = 60 + h * 50;
        gr.addColorStop(0, 'rgb(' + (40 + h * 20 | 0) + ',' + (58 + h * 24 | 0) + ',22)'); gr.addColorStop(1, 'rgb(' + (cl * 1.35 | 0) + ',' + (cl * 1.55 | 0) + ',' + (cl * 0.62 | 0) + ')');
        g.fillStyle = gr; g.beginPath(); g.moveTo(x0 - 3.4, 256); g.quadraticCurveTo(x0 + dx * 0.15 - 2, 256 - al * 0.6, x0 + dx, 256 - al); g.quadraticCurveTo(x0 + dx * 0.15 + 3, 256 - al * 0.55, x0 + 3.4, 256); g.fill();
      }
      g.globalCompositeOperation = 'destination-out'; gr = g.createLinearGradient(0, 200, 0, 256); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(0.9, '#000'); g.fillStyle = gr; g.fillRect(0, 196, 1024, 60);      // el pie se pierde en el suelo
      mata = deLienzo(c);
      c = document.createElement('canvas'); c.width = 512; c.height = 256; g = c.getContext('2d'); g.clearRect(0, 0, 512, 256);      // piezas pintadas: valla, quitamiedos y rastra
      var m = g.createLinearGradient(0, 0, 0, 60);      // quitamiedos: chapa ondulada, 4 m
      m.addColorStop(0, '#8d9296'); m.addColorStop(0.14, '#e3e6e8'); m.addColorStop(0.32, '#a9aeb2'); m.addColorStop(0.5, '#5c6165'); m.addColorStop(0.68, '#c9cdd0'); m.addColorStop(0.86, '#8a8f93'); m.addColorStop(1, '#4d5154');
      g.fillStyle = m; g.fillRect(0, 0, 256, 60); g.fillStyle = 'rgba(40,42,44,.5)'; g.fillRect(126, 0, 2, 60); g.fillStyle = '#70757a'; g.fillRect(116, 60, 24, 68);
      m = g.createLinearGradient(0, 128, 0, 256);      // valla blanca de madera, 3 m
      g.fillStyle = '#c9c7c0'; g.fillRect(8, 132, 18, 124); g.fillStyle = '#f2f1ec'; g.fillRect(8, 132, 12, 124);
      [146, 188, 226].forEach(function (y) { g.fillStyle = '#eeede8'; g.fillRect(0, y, 256, 15); g.fillStyle = '#b9b7b0'; g.fillRect(0, y + 11, 256, 4); });
      g.fillStyle = '#6d5a45'; g.fillRect(300, 132, 14, 124); g.fillStyle = '#8b765d'; g.fillRect(300, 132, 7, 124);      // poste de madera y alambre
      g.fillStyle = 'rgba(70,70,72,.9)'; [150, 176, 202, 228].forEach(function (y) { g.fillRect(256, y, 256, 1.6); });
      pala = deLienzo(c);
    })();

    // el mapa de un sitio: alturas, y con ellas la inclinación, la sombra de unas lomas sobre otras y lo hundido que está cada punto.
    // Son 262.000 puntos: se hacen a ratos de unos milisegundos, para que el dedo no note nada. Devuelve true al terminar
    function terreno(s) {
      var N = MAPA, f = ALTURA[s.k], T = s.obra || (s.obra = { j: 0, h: new Float32Array(N * N), b: new Uint8Array(N * N * 4), luz: false }), h = T.h, b = T.b, i, j, fin = Date.now() + (esc.prisa ? 2 : 7);
      if (!T.luz) {
        for (; T.j < N; T.j++) { if (Date.now() > fin) return false; var n = (T.j < N / 2 ? T.j : T.j - N) * CELDA; for (i = 0; i < N; i++) h[T.j * N + i] = f(i * CELDA, n); }
        for (j = N / 2 - 24; j < N / 2 + 24; j++) for (i = 0; i < N; i++) {      // el canto de la baldosa cae a 128 m: se cose
          var k = Math.abs(j + 0.5 - N / 2) / 24, a = h[(N / 2 - 25) * N + i], z = h[(N / 2 + 24) * N + i], m = a + (z - a) * (j - N / 2 + 24) / 48;
          h[j * N + i] = m + (h[j * N + i] - m) * k * k;
        }
        T.luz = true; T.j = 0; return false;
      }
      var c = COCHES[Math.min(SITIOS.indexOf(s), 5)], t = c.th * Math.PI / 180, S = norma(s.sol), sr = S[0] * Math.sin(t) + S[2] * Math.cos(t), sn = S[0] * Math.cos(t) - S[2] * Math.sin(t), l = Math.hypot(sr, sn), pend = S[1] / l * CELDA, llano = s.k === 'pista' || s.k === 'patio', d;
      sr /= l; sn /= l;
      function H(x, y) { return h[(y & 511) * N + (x & 511)]; }
      for (; T.j < N; T.j++) {
        if (Date.now() > fin) return false;
        j = T.j;
        for (i = 0; i < N; i++) {
          var o = j * N + i, dx = (H(i + 1, j) - H(i - 1, j)) / (2 * CELDA), dy = (H(i, j + 1) - H(i, j - 1)) / (2 * CELDA), q = 1 / Math.sqrt(dx * dx + 1 + dy * dy), som = 1, ao = 0, y0 = h[o] + 0.05;
          if (!llano) {
            for (d = 1; d < 46; d += d < 12 ? 1 : 2) { var e = H(Math.round(i + sr * d), Math.round(j + sn * d)) - y0 - pend * d; if (e > 0) som = Math.min(som, 1 - Math.min(1, e / 0.35)); }
            for (d = 0; d < 8; d++) ao += Math.max(0, (H(i + VEC[d][0], j + VEC[d][1]) - h[o]) / 4.5);
          }
          b[o * 4] = (-dx * q * 0.5 + 0.5) * 255; b[o * 4 + 1] = (-dy * q * 0.5 + 0.5) * 255; b[o * 4 + 2] = som * 255; b[o * 4 + 3] = clamp(1 - ao / 8 * 0.9, 0.35, 1) * 255;
        }
      }
      s.h = h; s.obra = null;
      s.alt = tex({ rep: 1, near: 1 }); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, N, N, 0, gl.RED, gl.FLOAT, h);
      s.mapa = tex({ rep: 1, mip: 1 }); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, N, N, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); gl.generateMipmap(gl.TEXTURE_2D);
      return true;
    }
    var VEC = [[9, 0], [6, 6], [0, 9], [-6, 6], [-9, 0], [-6, -6], [0, -9], [6, -6]];
    function altura(s, r, n) { var x = r / CELDA, y = n / CELDA, i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, N = MAPA; function H(a, b) { return s.h[(b & 511) * N + (a & 511)]; } return (H(i, j) * (1 - f) + H(i + 1, j) * f) * (1 - g) + (H(i, j + 1) * (1 - f) + H(i + 1, j + 1) * f) * g; }

    // lo que hay de pie: [textura, ancho, alto, r, n, del revés, aire, mueve]; se repite cada `per` metros de camino
    function poblar(s) {
      var L = [], i, z = azar; s.per = 120;
      function A(t, w, h, r, n, rev, x) { L.push({ t: t, w: w, h: h, r: r, n: n, rev: rev, x: x || {} }); }
      if (s.k === 'ganado') {
        s.per = 84; s.tx = ['vaca1', 'vaca2', 'vaca3', 'vaca4', '*mata', '*pala'];
        for (i = 0; i < 17; i++) { var t = [0, 3, 1, 3, 0, 1, 3, 2][i % 8]; A(t, [2.5, 2.75, 2.35, 2.6][t], [1.83, 1.75, 1.84, 1.79][t], i * 4.94 + z(i) * 1.6, 5.7 + z(i + 40) * 1.5, z(i + 9) > 0.5, { vaca: 1 + i }); }
        for (i = 0; i < 9; i++) { t = [3, 1, 0][i % 3]; A(t, 2.5, 1.76, i * 9.3 + z(i + 70) * 5, 15 + z(i + 80) * 22, z(i + 3) > 0.5, { vaca: 30 + i }); }
        for (i = 0; i < 28; i++) A(5, 3, 1.35, i * 3, 11.6, 0, { uv: [0.5, 0.5, 1, 1], plano: 1 });
      } else if (s.k === 'bosque') {
        s.per = 96; s.tx = ['abeto', 'pino', '*mata', '*mata', '*mata', '*mata'];
        for (i = 0; i < 74; i++) { var n = 7 + Math.pow(z(i + 5), 1.2) * 34, p = z(i + 21) > (n < 13 ? 0.3 : 0.6); if (i % 6 === 0) n = -7.5 - z(i) * 9; A(p ? 1 : 0, p ? 4 : 5.6 + z(i) * 3, p ? 13.5 : 8 + z(i) * 5, i * 96 / 74 + z(i + 60) * 1.2, n, z(i + 8) > 0.5, { tono: 0.6 + z(i + 2) * 0.35 }); }
      } else if (s.k === 'puerto') {
        s.per = 96; s.tx = ['abeto', '*mata', '*pala', '*mata', '*mata', '*mata'];
        for (i = 0; i < 24; i++) A(2, 4, 0.84, i * 4, 4.75, 0, { uv: [0, 0, 0.5, 0.5], plano: 1 });
        for (i = 0; i < 16; i++) A(0, 4.6, 7 + z(i) * 4, i * 6 + z(i + 3) * 4, 34 + z(i + 12) * 46, z(i) > 0.5, { tono: 0.75 });
      } else if (s.k === 'senda') {
        s.per = 110; s.tx = ['abeto', '*mata', '*mata', '*mata', '*mata', '*mata'];
        for (i = 0; i < 15; i++) A(0, 2.4 + z(i) * 2, 3 + z(i) * 3.4, i * 7.3 + z(i + 3) * 5, 11 + z(i + 12) * 50, z(i) > 0.5, { tono: 0.85 });
      } else if (s.k === 'pista') {
        s.per = 60; s.tx = ['*pala', '*pala', '*mata', '*mata', '*mata', '*mata'];
        for (i = 0; i < 20; i++) A(0, 3, 1.35, i * 3, 23.5, 0, { uv: [0, 0.5, 0.5, 1], plano: 1 });
      } else s.tx = ['*mata', '*mata', '*mata', '*mata', '*mata', '*mata'];
      if (s.k === 'ganado' || s.k === 'puerto' || s.k === 'senda' || s.k === 'bosque') {
        var im = s.tx.indexOf('*mata'), cu = { ganado: 420, puerto: 260, senda: 420, bosque: 200 }[s.k];
        for (i = 0; i < cu; i++) {
          var a = Math.pow(z(i * 3.7 + 1), 1.5) * 13, lado = z(i * 1.9 + 4) > 0.42 ? 1 : -1, min = { ganado: 1.2, puerto: 4.9, senda: 1.05, bosque: 2.4 }[s.k];
          n = lado * (min + a); if (s.k === 'puerto') n += 0.6; if (s.k === 'ganado' && Math.abs(n - 4.7) < 0.7) n += 1.5;
          var g = (s.k === 'ganado' ? 0.13 : 0.19) * (0.6 + z(i + 0.3) * 0.9), k = i % 4;
          A(im, g * 1.5, g, z(i * 2.3 + 7) * s.per, n, z(i) > 0.5, { uv: [k / 4, 0, k / 4 + 0.25, 1], mata: 1, tono: 0.75 + z(i + 0.7) * 0.5 });
        }
      }
      s.cosas = L;
    }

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
      var s = SITIOS[i], c = coches[i]; if (!s || s.pedido) return; s.pedido = true; s.obrero = lanza(V_SUELO, F_SUELO.replace('//SITIO', SITIO_GLSL[s.k]));
      s.fs = s.suelos.map(function (n) { return foto(base + 'suelo-' + n + '.webp', { rep: 1, mip: 1 }); });
      s.ff = foto(base + 'fondo-' + (s.fondo.de || s.k) + '.webp', { mip: 1 });
      poblar(s);
      s.ft = s.tx.map(function (n) { return n[0] === '*' ? null : foto(base + n + '.webp', { alfa: 1, mip: 1 }); });
      if (c) {
        c.p = piezas(c.el); c.z = foto(base + 'relieve-' + c.k + '.webp', {});
        c.W = c.p.w * c.m; c.ex = Math.max(0, -c.pil[1] / 100) + (c.pil[1] < 0 ? 0.02 : 0); c.A = c.p.h * c.m * (1 + c.ex);
        c.p.pil = c.pil[3].split('').map(function (l) { return { capa: l, f: foto(base + 'piloto-' + c.k + '-' + l + '.webp', { alfa: 1 }) }; }); var ax = (c.a[0] - 0.5) * c.W;
        c.plano = [-c.W / 2, -(1 - c.a[1]) * c.p.h * c.m, c.W, c.A];
        c.cen = [ax - c.H[0] * c.eje / 2 + c.N[0] * c.via / 2, 0, -c.H[1] * c.eje / 2 + c.N[1] * c.via / 2];
        c.prof = c.eje * c.H[1] + c.via * Math.abs(c.N[1]) + 0.35;
        c.t = tex({ mip: 1 }); c.tw = fina ? 2048 : 1280; c.tt = Math.round(c.tw * c.p.h * (1 + c.ex) / c.p.w); gl.texStorage2D(gl.TEXTURE_2D, 1 + Math.floor(Math.log2(Math.max(c.tw, c.tt))), gl.RGBA8, c.tw, c.tt);
        c.fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, c.fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, c.t, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      }
      s.pr = null;
    }
    function lista(i, hacer) {      // con `hacer`, adelanta lo que le falte
      var s = SITIOS[i], c = coches[i]; if (!s || !s.pedido) return false;
      var f = s.fs.concat([s.ff], s.ft.filter(Boolean)); if (c) f = f.concat([c.p.base, c.z], c.p.bajo.map(function (p) { return p.f; }), c.p.llanta.map(function (p) { return p.f; }), c.p.neum.map(function (p) { return p.f; }), c.p.pil.map(function (p) { return p.f; }));
      for (var k = 0; k < f.length; k++) if (!f[k].lista) { if (f[k].mal) esc.rota = true; return false; }
      if (!s.pr) {      // el programa y el terreno se hacen con las fotos ya en casa
        if (par && !gl.getProgramParameter(s.obrero.p, par.COMPLETION_STATUS_KHR) && !gl.isContextLost()) return false;
        try { s.pr = acaba(s.obrero); } catch (e) { if (window.console) console.warn('Escena:', e.message); esc.rota = true; return false; }
        return false;
      }
      if (!s.h) return hacer && terreno(s);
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
    function quad(a, b, c, d, uv, al0, al1, col, k) {      // esquinas: abajo izq., abajo der., arriba izq., arriba der.
      if (nq >= MAXQ) return; var o = nq * 48, D = datos, e = [a, b, c, d];
      for (var i = 0; i < 4; i++) {
        var q = e[i]; D[o] = q[0]; D[o + 1] = q[1]; D[o + 2] = q[2]; D[o + 3] = i & 1 ? uv[2] : uv[0]; D[o + 4] = i & 2 ? uv[1] : uv[3]; D[o + 5] = i & 2 ? al1 : al0; D[o + 6] = 0;
        D[o + 7] = col[0]; D[o + 8] = col[1]; D[o + 9] = col[2]; D[o + 10] = col[3]; D[o + 11] = k; o += 12;
      }
      nq++;
    }
    // est: { i sitio, m avance del vehículo respecto a la cámara, andado metros, v velocidad m/s, hora s, polvo cuánto se ve el que levanta 0..1, ladeo -1..1, zoom, otro { el est del sitio de al lado }, funde cuánto se ve ese otro 0..1 }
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
        gl.disable(gl.DEPTH_TEST); gl.depthMask(false); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); dibuja(cuad); gl.depthMask(true); gl.bindVertexArray(null);
      }
      return ok;
    };
    var copia = null;
    function pinta1(est, k) {
      var s = SITIOS[est.i], c = coches[est.i] || coches[2], con = !!coches[est.i], w = k ? cv.width >> 1 : cv.width, h = k ? cv.height >> 1 : cv.height;
      if (!viva || !w || !h) return false;
      W = w; H = h; gl.viewport(0, 0, W, H);
      var medio = H > W || !con ? 0 : 0.085 * W;      // en ancho el vehículo se aparta para dejar sitio al rótulo
      if (!lista(est.i)) { gl.clearColor(Math.sqrt(s.niebla[0]) * 0.9, Math.sqrt(s.niebla[1]) * 0.9, Math.sqrt(s.niebla[2]) * 0.9, 1); gl.clear(gl.COLOR_BUFFER_BIT); return false; }
      var retrato = H > W, ancho = c.W || 2.9, alto = c.A || 1.9;
      var ppm = Math.min((retrato ? 0.96 : 0.62) * W / ancho, (retrato ? 0.42 : 0.62) * H / alto) * (est.zoom || 1);      // píxeles por metro donde pisa la rueda de delante
      if (!con) ppm = Math.min(W / 3.2, H / 4.4);
      var pie = (retrato ? 0.33 : 0.2) * H, f = ppm * c.d, hz = pie + ppm * c.h;
      var cx = est.ladeo * 0.42 + Math.sin(est.hora * 0.37) * 0.07, cy = c.h + Math.sin(est.hora * 0.29 + 1) * 0.03, tb = est.v * 0.0016 * s.bache;
      var cam = [cx, cy, c.d], tiem = est.hora * 31;
      var lente = [2 * f / W, 2 * f / H, 2 * (f * cx / c.d + medio) / W + Math.sin(tiem) * tb * 0.2, 2 * (pie - H / 2) / H + 2 * f * cy / c.d / H + Math.sin(tiem * 1.31 + 2) * tb * 0.3];
      var sol = norma(s.sol), com = { cam: cam, lente: lente, tam: [W, H], niebla: s.niebla, sol: sol, luz: s.luz, amb: s.amb };
      var ejes = [c.H[0], c.H[1], c.N[0], c.N[1]], cen = con ? c.cen : [0, 0, 0], S = est.andado, m = est.m;

      if (con) compone(c, clamp((est.v - 5) / 14, 0, 0.75));
      gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthFunc(gl.LEQUAL); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT);
      // el cielo y lo que se ve al fondo
      var pr = P.fondo, an = f * s.fondo.ang; gl.useProgram(pr.p); pon(pr, com); usa(0, s.ff.t);
      var hpx = H / 2 + lente[3] * H / 2;
      pon(pr, { foto: 0, f: [an, an * s.ff.h / s.ff.w, s.fondo.u + S * 0.00006, s.fondo.hz], g: [hpx, lente[2] * W / 2, s.fondo.cielo, 0] });
      gl.depthMask(false); dibuja(cuad); gl.depthMask(true);
      // el suelo
      pr = s.pr; gl.useProgram(pr.p); pon(pr, com);
      usa(0, s.fs[0].t); usa(1, s.fs[1].t); usa(2, s.mapa); usa(3, con ? c.t : humo); usa(4, s.alt); usa(5, ruido);
      pon(pr, { ta: 0, tb: 1, mapa: 2, foto: 3, alt: 4, ruido: 5, ejes: ejes, cen: cen, andado: S % (PER * 9), mov: m, barrido: est.v * 0.011, rodada: s.rodada, via: c.via, pisa: c.eje / 2,
        caja: con ? [c.largo / 2, c.ancho / 2, c.alto, 0] : [0.001, 0.001, 0, 0], ojo: [c.h, c.d, 0, 0], plano: con ? c.plano : [0, 0, 1, 1] });
      dibuja(suelo);

      // lo que hay de pie, sus sombras y el polvo, de lejos a cerca y con el vehículo en su sitio
      var arr = [], sx = -sol[0] / sol[1], sz = -sol[2] / sol[1];
      function mundo(sv, n) { return [cen[0] + c.H[0] * sv + c.N[0] * n, cen[2] + c.H[1] * sv + c.N[1] * n]; }
      nq = 0;
      s.cosas.forEach(function (q) {
        var sv = ((q.r - S) % s.per + s.per) % s.per; sv = sv - s.per + 14;
        var e = mundo(sv, q.n), z = c.d - e[1]; if (z < 0.9 || z > 190) return;
        var lim = (Math.abs(lente[2]) + 1) / lente[0] * z + q.w; if (Math.abs(e[0] - cam[0]) > lim * 1.15) return;
        arr.push({ q: q, x: e[0], z: e[1], y: q.x.plano ? 0 : altura(s, sv + S, q.n), d: z, sv: sv });
      });
      arr.sort(function (a, b) { return b.d - a.d; });
      arr.forEach(function (a) {      // las sombras, tumbadas sobre el suelo
        var q = a.q; if (q.x.mata || a.d > 60 || s.k === 'bosque') return; var hs = q.h, dx = sx * hs, dz = sz * hs, y = a.y + 0.03, uv = q.x.uv || [0, 0, 1, 1], u = q.rev ? [uv[2], uv[1], uv[0], uv[3]] : uv;
        if (q.x.plano) { var p0 = mundo(a.sv, q.n), p1 = mundo(a.sv + q.w, q.n); quad([p0[0], y, p0[1]], [p1[0], y, p1[1]], [p0[0] + dx, y, p0[1] + dz], [p1[0] + dx, y, p1[1] + dz], u, 0, 1, [0, 0, 0, 0.42], 16 + q.t); }
        else quad([a.x - q.w / 2, y, a.z + 0.05], [a.x + q.w / 2, y, a.z + 0.05], [a.x - q.w / 2 + dx, y, a.z + dz], [a.x + q.w / 2 + dx, y, a.z + dz], u, 0, 1, [0, 0, 0, 0.5], 16 + q.t);
      });
      var zv = con ? c.d - (cen[2] + c.H[1] * m) + 0.1 : 1e9, delante = -1;
      function cosa(a) {
        var q = a.q, uv = q.x.uv || [0, 0, 1, 1], u = q.rev ? [uv[2], uv[1], uv[0], uv[3]] : uv, t = q.x.tono || 1, al = q.x.mata ? paso(34, 22, a.d) : 1; if (al <= 0) return;
        var y = a.y - (q.x.mata ? 0.015 : 0.03), col = [t, t, t, al];
        if (q.x.mata) col = [t * 1.5, t * 1.5, t * 1.35, al]; if (q.x.mata && s.k === 'senda') col = [t * 1.9, t * 1.45, t * 1.1, al]; if (q.x.mata && s.k === 'bosque') col = [t * 0.6, t * 0.66, t * 0.55, al];
        if (q.x.plano) { var p0 = mundo(a.sv, q.n), p1 = mundo(a.sv + q.w, q.n); quad([p0[0], y, p0[1]], [p1[0], y, p1[1]], [p0[0], y + q.h, p0[1]], [p1[0], y + q.h, p1[1]], u, 0.3, 1, col, q.t); return; }
        var v = q.x.vaca, mece = v ? Math.sin(est.hora * 1.1 + v * 2.1) * 0.012 : q.x.mata ? Math.sin(est.hora * 2.3 + q.r) * 0.03 * q.h * 3 : Math.sin(est.hora * 0.8 + q.r) * 0.05;
        var alza = v ? 1 + Math.sin(est.hora * 1.7 + v) * 0.006 : 1;
        quad([a.x - q.w / 2, y, a.z], [a.x + q.w / 2, y, a.z], [a.x - q.w / 2 + mece, y + q.h * alza, a.z], [a.x + q.w / 2 + mece, y + q.h * alza, a.z], u, 0, 1, col, q.t);
      }
      // el polvo: cada bocanada nace en una rueda y se queda atrás mientras sube y se abre
      var hu = [];
      if (con && s.polvo[3] > 0 && est.v > 0.4) {
        var fu = s.polvo[3] * clamp(est.v / s.vel, 0, 1.5) * (est.polvo == null ? 1 : est.polvo), ruedas = c.via ? [[-c.eje / 2, -c.via / 2], [-c.eje / 2, c.via / 2], [c.eje / 2, -c.via / 2], [c.eje / 2, c.via / 2]] : [[-c.eje / 2, 0], [c.eje / 2, 0]];
        if (s.k === 'pista') ruedas = [[-2.3, -0.7], [-2.3, 0], [-2.3, 0.7], [-0.7, 0.5]];
        ruedas.forEach(function (ru, ir) {
          var del = ru[0] > 0, N = del ? 9 : 22, vida = del ? 0.55 : s.k === 'pista' ? 1.5 : 1.7;
          for (var j = 0; j < N; j++) {
            var g = est.hora / vida + j / N + ir * 0.13, ci = Math.floor(g), e = g - ci, z = azar(ci * 7 + j * 13 + ir * 101), z2 = azar(ci * 3 + j * 29 + ir * 17);
            var sv = m + ru[0] - 0.25 - est.v * vida * e * (0.62 + z * 0.3), n = ru[1] + (z2 - 0.5) * (0.3 + e * 1.8), p = mundo(sv, n), ta = (del ? 0.22 : 0.34) + e * (del ? 0.7 : 1.5 + z);
            // el que pasa pegado a la cámara se desvanece: de cerca sería una mancha
            hu.push({ d: c.d - p[1], x: p[0], y: 0.06 + ta * 0.38 + e * e * 0.9 * (0.4 + z), z: p[1], ta: ta, al: fu * (del ? 0.36 : 0.66) * paso(0, 0.08, e) * Math.pow(1 - e, 1.5) * paso(1.8, 4.6, c.d - p[1]), k: Math.floor(z * 4), g: z2 * 6.28 + e * 0.6 });
          }
        });
      }
      // y lo que salta de las ruedas de atrás: arena, barro o briznas de heno
      var gr = [];
      if (con && est.v > 1 && (s.k === 'desierto' || s.k === 'bosque' || s.k === 'senda' || s.k === 'ganado')) for (var j = 0; j < 90; j++) {
        var vi = 0.75, g = est.hora / vi + j / 90, ci = Math.floor(g), e = (g - ci) * vi, a1 = azar(ci * 5 + j * 17), a2 = azar(ci * 11 + j * 3), a3 = azar(ci * 2 + j * 41), hen = s.k === 'ganado';
        if (hen && j > 60) break;
        var sv = m - (hen ? c.largo / 2 : c.eje / 2 + 0.2) - est.v * e * (hen ? 1 : 0.45 + a1 * 0.4), n = hen ? (a2 - 0.5) * 0.7 : (j % 2 ? 1 : -1) * c.via / 2 + (a2 - 0.5) * (0.24 + e), y = hen ? 0.95 - 4.9 * e * e * (0.6 + a1) : 0.1 + (1.2 + a3 * 2.6) * e - 4.9 * e * e;
        if (y < 0) continue; var p = mundo(sv, n); gr.push({ d: c.d - p[1], x: p[0], y: y, z: p[1], ta: hen ? 0.05 + a3 * 0.06 : 0.008 + a3 * a3 * 0.02, al: 0.9, gr: 1, g: a1 * 6.28 + e * 6, hen: hen });
      }
      function bocanada(b) {
        var c1 = Math.cos(b.g) * b.ta, s1 = Math.sin(b.g) * b.ta, k = b.k || 0, al = b.ta * (b.col ? 0.45 : 0.8);
        if (b.gr) {
          var l = b.hen ? 0.12 : 1, q = s.k === 'bosque' ? [0.1, 0.075, 0.05, b.al] : b.hen ? [0.75, 0.55, 0.24, b.al] : [s.polvo[0] * 0.62, s.polvo[1] * 0.55, s.polvo[2] * 0.48, b.al], uv = b.hen ? [0.11, 0.46, 0.13, 0.54] : [0.05, 0.2, 0.2, 0.8];
          quad([b.x - c1 + s1 * l, b.y - s1 - c1 * l, b.z], [b.x + c1 + s1 * l, b.y + s1 - c1 * l, b.z], [b.x - c1 - s1 * l, b.y - s1 + c1 * l, b.z], [b.x + c1 - s1 * l, b.y + s1 + c1 * l, b.z], uv, 0, 1, q, 14); return;
        }
        quad([b.x - b.ta, b.y - al, b.z], [b.x + b.ta, b.y - al, b.z], [b.x - b.ta, b.y + al, b.z], [b.x + b.ta, b.y + al, b.z], b.g > 3 ? [k / 4, 0, k / 4 + 0.25, 1] : [k / 4 + 0.25, 0, k / 4, 1], 0, 1, (b.col || s.polvo).slice(0, 3).concat(b.al), 14);
      }
      // la tierra suelta que se amontona contra cada rueda: tapa el borde de la goma y la mete en el suelo
      if (con && s.k !== 'puerto') (c.via ? [[-1, -1], [1, -1], [1, 1]] : [[-1, 0], [1, 0]]).forEach(function (ru, ir) {
        for (var j = 0; j < 5; j++) {
          var z = azar(Math.floor(S * 5 + j * 0.2 + ir) * 5 + j * 11 + ir * 37), p = mundo(m + ru[0] * c.eje / 2 + (j - 2) * 0.09, ru[1] * c.via / 2 + ru[1] * 0.02), l = s.luz, q = s.sucio;
          hu.push({ d: Math.min(c.d - p[1], zv) - 0.3, x: p[0], y: 0.03 + z * 0.02, z: p[1] + 0.25, ta: 0.17 + z * 0.06, al: 0.34 * (1 - Math.abs(j - 2) * 0.22), k: j & 3, g: z * 6.28, col: [q[0] * 0.75, q[1] * 0.7, q[2] * 0.66] });
        }
      });
      if (con && s.k === 'pista') hu.push({ d: zv + 0.6, rastra: 1 });
      var todo = arr.concat(hu, gr).sort(function (a, b) { return b.d - a.d; });
      todo.forEach(function (a) { if (delante < 0 && a.d < zv) delante = nq; if (a.q) cosa(a); else if (a.rastra) rastra(); else bocanada(a); });
      if (delante < 0) delante = nq;
      function barra(s0, n0, y0, s1, n1, y1, g) {      // un tubo de hierro
        var a = mundo(m + s0, n0), b = mundo(m + s1, n1), dx = b[0] - a[0], dy = y1 - y0, l = Math.hypot(dx, dy) || 1, px = -dy / l * g, py = dx / l * g, q = [0.05, 0.05, 0.055, 1], uv = [0.11, 0.46, 0.13, 0.54];
        quad([a[0] - px, y0 - py, a[1]], [b[0] - px, y1 - py, b[1]], [a[0] + px, y0 + py, a[1]], [b[0] + px, y1 + py, b[1]], uv, 0, 1, q, 14);
      }
      function rastra() {      // la rastra: un bastidor con sus púas, enganchado a la bola del quad
        var t = Math.sin(S * 3.1) * 0.008, y = 0.1 + t, i;
        for (i = 0; i <= 2; i++) barra(-1.75 - i * 0.42, 1, y, -1.75 - i * 0.42, -1, y, 0.022);
        for (i = 0; i <= 4; i++) barra(-1.75, -1 + i * 0.5, y, -2.59, -1 + i * 0.5, y, 0.018);
        for (i = 0; i < 3; i++) for (var k = 0; k <= 12; k++) barra(-1.75 - i * 0.42, -1 + k / 6, y, -1.8 - i * 0.42, -1 + k / 6, 0.01, 0.009);
        barra(-1.75, -0.6, y, -1.05, 0, 0.36, 0.02); barra(-1.75, 0.6, y, -1.05, 0, 0.36, 0.02);
      }
      gl.bindBuffer(gl.ARRAY_BUFFER, cosas.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, datos.subarray(0, nq * 48));
      function tanda(a, b) {
        if (b <= a) return; var pr = P.cosa; gl.useProgram(pr.p); pon(pr, com);
        for (var i = 0; i < 6; i++) { var n = s.tx[i]; usa(i, n === '*mata' ? mata : n === '*pala' ? pala : s.ft[i].t); }
        usa(6, humo);
        pon(pr, { t0: 0, t1: 1, t2: 2, t3: 3, t4: 4, t5: 5, t6: 6 });
        gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
        gl.bindVertexArray(cosas.vao); gl.drawElements(gl.TRIANGLES, (b - a) * 6, gl.UNSIGNED_SHORT, a * 12);
      }
      gl.enable(gl.DEPTH_TEST); tanda(0, delante);
      if (con) {
        pr = P.coche; gl.useProgram(pr.p); pon(pr, com); usa(0, c.t); usa(1, c.z.t); usa(2, s.ff.t);
        var x = S * 1.7, bo = (Math.sin(x) * 0.5 + Math.sin(x * 2.3 + 1) * 0.3 + Math.sin(x * 0.6 + 2) * 0.5) * 0.02 * s.bache * clamp(est.v / s.vel, 0.15, 1.4), ca = Math.sin(x * 0.9 + 0.7) * 0.02 * s.bache + (est.frena || 0) * 0.05;
        pon(pr, { foto: 0, relieve: 1, fondo: 2, lejos: [s.fondo.hz, 0, 0, 0], sucio: s.sucio, ex: c.ex, ojo: [c.h, c.d, c.prof, clamp(1 - Math.abs(m) / 14, 0, 1)], plano: c.plano, pose: [m, bo, ca, 0], ejes: ejes, tinte: s.tinte, rebote: [s.polvo[0], s.polvo[1], s.polvo[2]] });
        gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.disable(gl.DEPTH_TEST); gl.depthMask(false); dibuja(red); gl.enable(gl.DEPTH_TEST);
      }
      tanda(delante, nq);
      gl.depthMask(true); gl.bindVertexArray(null);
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
