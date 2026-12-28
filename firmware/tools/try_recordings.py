"""Plays WAV, FLAC or OGG recordings to the ears of the board, on a computer, and prints what they report.
pip install ai-edge-litert numpy scipy soundfile; python tools/try_recordings.py folder-or-files...   (in the firmware folder)
Short recordings are repeated until they last 20 s, as in docs/hearing.md."""
import ctypes, os, subprocess, sys, tempfile, numpy as np, soundfile as sf
from collections import Counter
from math import gcd
from scipy.signal import resample_poly
from ai_edge_litert.interpreter import Interpreter
CODE = """#include "ears.h"
using hc::Ears;
extern "C" { void* e_new() { return new Ears(); } void e_free(void* e) { delete (Ears*)e; }
int e_feed(void* e, const float* x, int n) { for (int i = 0; i < n; i++) if (((Ears*)e)->feed(x[i])) return i + 1; return 0; }
const int8_t* e_patch(void* e) { return ((Ears*)e)->patch(); } int e_quiet(void* e) { return ((Ears*)e)->quiet(); }
int e_answer(void* e, const int8_t* o) { ((Ears*)e)->answer(o); return int(((Ears*)e)->poll()); } }"""
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); so = os.path.join(tempfile.mkdtemp(), "ears.so")
subprocess.run(["g++", "-O2", "-std=c++17", "-shared", "-fPIC", "-I", HERE + "/lib/core", "-x", "c++", "-", "-o", so], input=CODE, text=True, check=True)
L = ctypes.CDLL(so); L.e_new.restype = ctypes.c_void_p; L.e_patch.restype = ctypes.POINTER(ctypes.c_int8); V = ctypes.c_void_p
for f, a in dict(e_free=[V], e_feed=[V, V, ctypes.c_int], e_patch=[V], e_quiet=[V], e_answer=[V, V]).items(): getattr(L, f).argtypes = a
net = Interpreter(HERE + "/models/yamnet_core.tflite"); net.allocate_tensors(); I, O = net.get_input_details()[0]["index"], net.get_output_details()[0]["index"]
def listen(path):
    x, rate = sf.read(path, dtype="float32", always_2d=True); x = x.mean(1); g = gcd(rate, 16000)
    x = np.ascontiguousarray(resample_poly(x, 16000 // g, rate // g), np.float32); x = np.tile(x, int(np.ceil(20 * 16000 / max(len(x), 1)))); e = L.e_new(); i = 0; heard = set()
    while k := L.e_feed(e, x[i:].ctypes.data, len(x) - i):
        i += k
        if L.e_quiet(e): h = L.e_answer(e, None)
        else:
            net.set_tensor(I, np.ctypeslib.as_array(L.e_patch(e), (1, 96, 64)).copy()); net.invoke(); o = np.ascontiguousarray(net.get_tensor(O)); h = L.e_answer(e, o.ctypes.data)
        if h: heard.add(("", "alarm", "crying", "microphone silent")[h])
    L.e_free(e); return heard
files = [f for a in sys.argv[1:] for f in ([os.path.join(d, n) for d, _, m in os.walk(a) for n in sorted(m)] if os.path.isdir(a) else [a]) if f.lower().endswith((".wav", ".flac", ".ogg"))]
total = Counter()
for f in files: h = listen(f); total.update(h or {"nothing"}); print(f"{f}: {', '.join(sorted(h)) or 'nothing'}")
print(len(files), "recordings:", dict(total))
