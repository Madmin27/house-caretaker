"""Cuts the convolution part out of Google's YAMNet for the ESP32 and writes the mel filters for ears.h.
pip install ai-edge-litert flatbuffers numpy; python tools/make_ears_model.py   (in the firmware folder)"""
import urllib.request, numpy as np, flatbuffers
from ai_edge_litert import schema_py_generated as S
URL = "https://raw.githubusercontent.com/tensorflow/tflite-support/master/tensorflow_lite_support/cc/test/testdata/task/audio/yamnet_audio_classifier_with_metadata.tflite"
m = S.ModelT.InitFromObj(S.Model.GetRootAs(urllib.request.urlopen(URL).read(), 0)); g = m.subgraphs[0]; ops = g.operators
W = np.frombuffer(np.asarray(m.buffers[g.tensors[ops[10].inputs[1]].buffer].data, np.uint8).tobytes(), np.float32).reshape(64, 257)
q = g.tensors[ops[13].outputs[0]].quantization; print("input scale and zero", q.scale, q.zeroPoint)      # IN_SCALE and IN_ZERO in ears.h
# keep the convolution part
keep=ops[14:15]+ops[16:46]; keep[1].inputs=np.array([keep[0].outputs[0]]+list(keep[1].inputs[1:]),np.int32)
g.operators=keep; g.inputs=np.array([ops[13].outputs[0]],np.int32); g.outputs=np.array([ops[45].outputs[0]],np.int32)
used=[]; 
for o in keep:
    for t in list(o.inputs)+list(o.outputs):
        if t not in used and t>=0: used.append(t)
R={t:i for i,t in enumerate(used)}
g.tensors=[g.tensors[t] for t in used]
for o in keep: o.inputs=np.array([R[t] if t>=0 else -1 for t in o.inputs],np.int32); o.outputs=np.array([R[t] for t in o.outputs],np.int32)
g.inputs=np.array([R[g.inputs[0]]],np.int32); g.outputs=np.array([R[g.outputs[0]]],np.int32)
bu=[m.buffers[0]]; M={0:0}
for T in g.tensors:
    if T.buffer not in M: M[T.buffer]=len(bu); bu.append(m.buffers[T.buffer])
    T.buffer=M[T.buffer]
m.buffers=bu; codes=sorted({o.opcodeIndex for o in keep}); m.operatorCodes=[m.operatorCodes[c] for c in codes]
for o in keep: o.opcodeIndex=codes.index(o.opcodeIndex)
m.metadata=None; m.metadataBuffer=None; m.signatureDefs=None; m.description="Convolution part of Google YAMNet (Apache License 2.0), cut from yamnet_audio_classifier_with_metadata.tflite; see models/NOTICE.md"
f = flatbuffers.Builder(5_000_000); f.Finish(m.Pack(f),b"TFL3"); o=bytes(f.Output()); open("models/yamnet_core.tflite","wb").write(o)
rows, vals = [], []
for r in W:
    k = np.nonzero(r)[0]; rows.append((k[0], k[-1] + 1 - k[0])); vals += list(r[k[0]:k[-1] + 1])
num = lambda v: (t := "%.6g" % v) + ("f" if "." in t or "e" in t else ".f")
t = "// Mel filters of Google YAMNet (Apache License 2.0), copied from the constants of its published model. Made by tools/make_ears_model.py.\n#pragma once\n#include <cstdint>\nnamespace hc {\nstruct MelBand { uint16_t first, count; };        // spectrum bins, 31.25 Hz each\nconstexpr MelBand MEL_BANDS[64] = {" + ", ".join("{%d, %d}" % r for r in rows) + "};\nconstexpr float MEL_WEIGHTS[%d] = {" % len(vals)
for i in range(0, len(vals), 12): t += "\n    " + ", ".join(map(num, vals[i:i + 12])) + ","
open("lib/core/mel.h", "w").write(t + "\n};\n}  // namespace hc\n")
