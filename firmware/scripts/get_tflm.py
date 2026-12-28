# Fetches Google's TensorFlow Lite Micro in Espressif's version, and Espressif's fast kernels, at fixed commits.
# Both are Apache 2.0. They have no PlatformIO manifest, so this script writes one.
Import("env")
import json, os, subprocess
ROOT = os.path.join(env.subst("$PROJECT_DIR"), ".pio", "tflm")
REPOS = {"esp-tflite-micro": ("v1.3.1", "0032f1734e1e7b5fcf1b588cf1abb9ef53fed4c3"), "esp-nn": ("v1.1.0", "9195e969a7599c4355311fffabd2cd8a093ee691")}
for name, (tag, commit) in REPOS.items():
    d = os.path.join(ROOT, name)
    if not os.path.isdir(d):
        os.makedirs(ROOT, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", tag, f"https://github.com/espressif/{name}.git", d], check=True)
    have = subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    if have != commit:
        raise SystemExit(f"{name}: expected {commit}, got {have}")
T, N = (os.path.join(ROOT, n) for n in ("esp-tflite-micro", "esp-nn"))
INC = [f"-I{T}", f"-I{T}/third_party/flatbuffers/include", f"-I{T}/third_party/gemmlowp", f"-I{T}/third_party/ruy", f"-I{T}/third_party/kissfft", f"-I{N}/include", f"-I{N}/src/common"]
K = "tensorflow/lite/micro/kernels/"
KERNELS = "reshape conv_common depthwise_conv_common reduce reduce_common fully_connected_common logistic logistic_common kernel_util reshape_common esp_nn/conv esp_nn/depthwise_conv esp_nn/fully_connected".split()
json.dump({"name": "esp-tflite-micro", "version": tag, "frameworks": "*", "platforms": "*", "build": {
    "srcDir": ".", "includeDir": ".", "libArchive": True,
    "srcFilter": ["-<*>", "+<tensorflow/lite/micro/*.cc>", "-<tensorflow/lite/micro/*test*.cc>", "+<tensorflow/lite/micro/tflite_bridge/*.cc>", "+<tensorflow/lite/micro/memory_planner/greedy*.cc>", "+<tensorflow/lite/micro/memory_planner/linear*.cc>",
                  "+<tensorflow/lite/micro/arena_allocator/*.cc>", "+<tensorflow/lite/kernels/kernel_util.cc>", "+<tensorflow/lite/kernels/internal/*.cc>", "+<tensorflow/lite/kernels/internal/reference/*.cc>",
                  "+<tensorflow/lite/core/c/common.cc>", "+<tensorflow/lite/core/api/*.cc>", "+<tensorflow/lite/schema/schema_utils.cc>"] + [f"+<{K}{k}.cc>" for k in KERNELS],
    "flags": INC + ["-DTF_LITE_STATIC_MEMORY", "-DTF_LITE_DISABLE_X86_NEON", "-DESP_NN", "-DCONFIG_NN_OPTIMIZED=1", "-fno-exceptions", "-fno-rtti", "-O3", "-w", "-ffunction-sections", "-fdata-sections"]}},
    open(os.path.join(T, "library.json"), "w"), indent=1)
json.dump({"name": "esp-nn", "version": "1.1.0", "frameworks": "*", "platforms": "*", "build": {
    "srcDir": "src", "includeDir": "include", "libArchive": True, "srcFilter": ["-<*>", "+<*/*_ansi.c>", "+<*/*_opt.c>", "+<*/*_esp32s3.c>", "+<*/*_esp32s3.S>"],
    "flags": [f"-I{N}/include", f"-I{N}/src/common", "-DCONFIG_NN_OPTIMIZED=1", "-mlongcalls", "-fno-unroll-loops", "-O2", "-w"]}},
    open(os.path.join(N, "library.json"), "w"), indent=1)
env.Append(CCFLAGS=INC + ["-DTF_LITE_STATIC_MEMORY"])
