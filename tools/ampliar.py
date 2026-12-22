"""Amplía ×4 una foto recortada (RGBA) con Real-ESRGAN, para las que solo existen en pequeño y se ven borrosas en grande:
la plataforma y el remolque de caballos (fotos de covefar.es, 800 px) y la 450MT (recorte del menú de cfmoto.es, 405 px).

Uso: python3 -I tools/ampliar.py <RealESRGAN_x4plus.pth> <entrada> <salida> [ancho final]
También sirve realesr-general-x4v3.pth (misma web, v0.2.5.0): red pequeña, diez veces más rápida, para las tiras de los neumáticos.
Los pesos son los oficiales: github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth (64 MB, no van
en el repo). Hace falta onnx y onnxruntime (pip), no PyTorch: los pesos se leen con un despickler que solo admite tensores
y la red (RRDBNet, 23 bloques) se monta a mano como grafo ONNX. Va por teselas; unos 35 s por cada 200 000 píxeles.
Bajo lo transparente se extiende antes el color del borde, para que la red no invente halos, y la transparencia se amplía aparte.
"""
import sys, os, time, tempfile, zipfile, pickle, io, collections
import numpy as np, cv2
from PIL import Image

def pesos(path):
    z = zipfile.ZipFile(path); base = [n for n in z.namelist() if n.endswith('data.pkl')][0][:-len('data.pkl')]
    class U(pickle.Unpickler):
        def find_class(self, mod, name):
            if (mod, name) == ('collections', 'OrderedDict'): return collections.OrderedDict
            if (mod, name) == ('torch._utils', '_rebuild_tensor_v2'):
                return lambda st, off, size, stride, *a: st[off:off + int(np.prod(size))].reshape(size) if size else st[off]
            if mod == 'torch' and name.endswith('Storage'): return name
            raise pickle.UnpicklingError(f'no permitido: {mod}.{name}')
        def persistent_load(self, pid):
            kind, typ, key, loc, n = pid
            assert kind == 'storage' and typ == 'FloatStorage', pid
            return np.frombuffer(z.read(f'{base}data/{key}'), np.float32)
    return U(io.BytesIO(z.read(base + 'data.pkl'))).load()

def grafo(sd, out):
    import onnx
    from onnx import helper as h, TensorProto as T, numpy_helper as nh
    nodes, inits = [], []; cnt = [0]
    def nm(p='t'): cnt[0] += 1; return f'{p}{cnt[0]}'
    def conv(x, key):
        w, b = nm('w'), nm('b'); inits.extend([nh.from_array(np.ascontiguousarray(sd[key + '.weight']), w), nh.from_array(np.ascontiguousarray(sd[key + '.bias']), b)])
        o = nm(); nodes.append(h.make_node('Conv', [x, w, b], [o], pads=[1, 1, 1, 1])); return o
    def lrelu(x): o = nm(); nodes.append(h.make_node('LeakyRelu', [x], [o], alpha=0.2)); return o
    def cat(xs): o = nm(); nodes.append(h.make_node('Concat', xs, [o], axis=1)); return o
    k02 = 'k02'; inits.append(nh.from_array(np.float32(0.2), k02))
    def res(x, y): m, o = nm(), nm(); nodes.append(h.make_node('Mul', [y, k02], [m])); nodes.append(h.make_node('Add', [m, x], [o])); return o
    def add(x, y): o = nm(); nodes.append(h.make_node('Add', [x, y], [o])); return o
    inits.append(nh.from_array(np.float32([1, 1, 2, 2]), 'sc2'))
    def up(x): o = nm(); nodes.append(h.make_node('Resize', [x, '', 'sc2'], [o], mode='nearest')); return o
    def rdb(x, p):
        x1 = lrelu(conv(x, p + '.conv1')); x2 = lrelu(conv(cat([x, x1]), p + '.conv2')); x3 = lrelu(conv(cat([x, x1, x2]), p + '.conv3'))
        x4 = lrelu(conv(cat([x, x1, x2, x3]), p + '.conv4')); x5 = conv(cat([x, x1, x2, x3, x4]), p + '.conv5')
        return res(x, x5)
    f = conv('x', 'conv_first'); b = f
    nb = 1 + max(int(k.split('.')[1]) for k in sd if k.startswith('body.'))
    for i in range(nb):
        r = b
        for j in (1, 2, 3): r = rdb(r, f'body.{i}.rdb{j}')
        b = res(b, r)
    f = add(f, conv(b, 'conv_body'))
    f = lrelu(conv(up(f), 'conv_up1')); f = lrelu(conv(up(f), 'conv_up2'))
    y = conv(lrelu(conv(f, 'conv_hr')), 'conv_last')
    nodes.append(h.make_node('Identity', [y], ['y']))
    g = h.make_graph(nodes, 'rrdb', [h.make_tensor_value_info('x', T.FLOAT, [1, 3, 'H', 'W'])], [h.make_tensor_value_info('y', T.FLOAT, [1, 3, 'H4', 'W4'])], inits)
    m = h.make_model(g, opset_imports=[h.make_opsetid('', 13)]); m.ir_version = 8
    onnx.save(m, out); return nb


def grafo_v3(sd, out):
    """La red pequeña (SRVGGNetCompact): convoluciones seguidas de PReLU, y al final se suma la foto ampliada a lo bruto."""
    import onnx
    from onnx import helper as h, TensorProto as T, numpy_helper as nh
    nodes, inits, x = [], [nh.from_array(np.float32([1, 1, 4, 4]), 'sc4')], 'x'
    for i in range(1 + max(int(k.split('.')[1]) for k in sd)):
        w = np.ascontiguousarray(sd[f'body.{i}.weight']); inits.append(nh.from_array(w if w.ndim > 1 else w.reshape(-1, 1, 1), f'w{i}')); e = [x, f'w{i}']
        if w.ndim > 1: inits.append(nh.from_array(np.ascontiguousarray(sd[f'body.{i}.bias']), f'b{i}')); nodes.append(h.make_node('Conv', e + [f'b{i}'], [f't{i}'], pads=[1, 1, 1, 1]))
        else: nodes.append(h.make_node('PRelu', e, [f't{i}']))
        x = f't{i}'
    nodes += [h.make_node('DepthToSpace', [x], ['d'], blocksize=4, mode='CRD'), h.make_node('Resize', ['x', '', 'sc4'], ['g'], mode='nearest', coordinate_transformation_mode='asymmetric', nearest_mode='floor'), h.make_node('Add', ['d', 'g'], ['y'])]
    g = h.make_graph(nodes, 'v3', [h.make_tensor_value_info('x', T.FLOAT, [1, 3, 'H', 'W'])], [h.make_tensor_value_info('y', T.FLOAT, [1, 3, 'H4', 'W4'])], inits)
    m = h.make_model(g, opset_imports=[h.make_opsetid('', 13)]); m.ir_version = 8
    onnx.save(m, out)


def x4(rgb, tile=192, pad=12):
    """rgb float 0..1 (H, W, 3) → (4H, 4W, 3), por teselas con solape."""
    H, W = rgb.shape[:2]; out = np.zeros((H * 4, W * 4, 3), np.float32)
    for y in range(0, H, tile):
        for x in range(0, W, tile):
            y0, y1, x0, x1 = max(0, y - pad), min(H, y + tile + pad), max(0, x - pad), min(W, x + tile + pad)
            r = S.run(None, {'x': np.ascontiguousarray(rgb[y0:y1, x0:x1].transpose(2, 0, 1)[None])})[0][0].transpose(1, 2, 0)
            ya, xa = (y - y0) * 4, (x - x0) * 4; h, w = (min(H, y + tile) - y) * 4, (min(W, x + tile) - x) * 4
            out[y * 4:y * 4 + h, x * 4:x * 4 + w] = r[ya:ya + h, xa:xa + w]
    return out.clip(0, 1)

PTH, SRC, OUT = sys.argv[1:4]
import onnxruntime as ort
sd = pesos(PTH); sd = sd.get('params_ema', sd.get('params', sd))
tmp = os.path.join(tempfile.mkdtemp(), 'x4plus.onnx'); (grafo if 'conv_first.weight' in sd else grafo_v3)(sd, tmp)
so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 4
S = ort.InferenceSession(tmp, so, providers=['CPUExecutionProvider'])
a = np.array(Image.open(SRC).convert('RGBA')); t = time.time(); al = a[..., 3]
m = (al < 8).astype(np.uint8) * 255
rgb = cv2.inpaint(np.ascontiguousarray(a[..., :3]), m, 4, cv2.INPAINT_TELEA) if m.any() else a[..., :3]
big = x4(rgb.astype(np.float32) / 255)
if not m.any(): A = np.ones(big.shape[:2], np.float32)
elif al.size > 4e5: A = np.clip((cv2.resize(al.astype(np.float32) / 255, big.shape[1::-1], interpolation=cv2.INTER_CUBIC) - .5) * 1.8 + .5, 0, 1)      # en una foto grande el borde ya es bueno, y así tarda la mitad
else: A = x4(np.repeat(al[..., None], 3, 2).astype(np.float32) / 255).mean(-1)
im = Image.fromarray((np.dstack([big, A]) * 255).round().astype(np.uint8))
if len(sys.argv) > 4:
    w = int(sys.argv[4]); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
im.save(OUT, **({'quality': 86, 'method': 6} if OUT.endswith('.webp') else {}))
print('ok', OUT, im.size, round(time.time() - t), 's')
