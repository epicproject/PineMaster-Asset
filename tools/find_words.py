"""find-words.bin for the app's Find: the byte-pair code of CLIP's text model and the ordinary things a picture is
compared with. python find_words.py <tokenizer.json> <find-say.onnx> <things.txt> <out>"""
import json, struct, sys
import numpy as np, onnxruntime as ort
from tokenizers import Tokenizer
tok, say, things, out = sys.argv[1:5]
j = json.load(open(tok, encoding='utf8')); v = j['model']['vocab']; t = Tokenizer.from_file(tok); s = ort.InferenceSession(say)
b = bytearray(b'PFW1'); m = j['model']['merges']; b += struct.pack('<I', len(m))
for i, x in enumerate(m):
    p, q = x.split(' ') if isinstance(x, str) else x
    assert v[p + q] == 512 + i, (i, p, q)
    b += struct.pack('<HH', v[p], v[q])
names = open(things, encoding='utf8').read().strip().split('|'); b += struct.pack('<I', len(names))
for n in names:
    e = s.run(None, {'ids': np.array([t.encode('a photo of ' + n).ids], np.int64)})[0][0]
    b += bytes([len(n.encode())]) + n.encode() + np.round(e / np.abs(e).max() * 127).astype(np.int8).tobytes()
open(out, 'wb').write(b); print(len(m), 'pairs,', len(names), 'things,', len(b), 'bytes')
