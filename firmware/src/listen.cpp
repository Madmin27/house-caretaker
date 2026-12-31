#include "listen.h"

#include <Arduino.h>
#include <driver/i2s.h>
#include <esp_heap_caps.h>
#include <freertos/stream_buffer.h>

#include <algorithm>
#include <new>

#include "pins.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/schema/schema_generated.h"

extern const uint8_t MODEL_START[] asm("_binary_models_yamnet_core_tflite_start");
extern const uint8_t MODEL_END[] asm("_binary_models_yamnet_core_tflite_end");

static constexpr i2s_port_t PORT = I2S_NUM_0;
static constexpr size_t ARENA = 512 * 1024, STREAM = 2 * 4 * hc::Ears::RATE;      // two seconds of sound from two microphones
static StreamBufferHandle_t stream;
static StaticStreamBuffer_t streamControl;
static QueueHandle_t events;
static volatile bool ready = false;
static volatile int16_t lastBearing = hc::NO_BEARING;
static volatile uint32_t lastBearingAt = 0;
static volatile float loud[2] = {0, 0};

static void* psram(size_t n) { return heap_caps_aligned_alloc(16, n, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT); }

// Reads the microphone without a gap while the model is busy.
static void captureTask(void*) {
    static int32_t raw[512];
    static int16_t pcm[512];
    static hc::SoundBearing where;
    for (;;) {
        size_t n = 0;
        if (i2s_read(PORT, raw, sizeof raw, &n, portMAX_DELAY) != ESP_OK) { vTaskDelay(pdMS_TO_TICKS(100)); continue; }
        n /= sizeof raw[0];
        for (size_t i = 0; i < n; i++) pcm[i] = int16_t(constrain(raw[i] >> MICROPHONE_SHIFT, -32768, 32767));
        for (size_t i = 0; i + 1 < n; i += 2) {
            if (MICROPHONES_SWAPPED) std::swap(pcm[i], pcm[i + 1]);
            for (int k = 0; k < 2; k++) if (const float a = std::abs(pcm[i + k]) / 32768.f; a > loud[k]) loud[k] = a;
            if (where.feed(pcm[i] / 32768.f, pcm[i + 1] / 32768.f)) { lastBearing = where.bearing(); lastBearingAt = millis(); const Listened h{hc::Heard::Sound, int16_t(where.bearing())}; xQueueSend(events, &h, 0); }
        }
        xStreamBufferSend(stream, pcm, n * sizeof pcm[0], 0);
    }
}

static void modelTask(void*) {
    const size_t size = MODEL_END - MODEL_START;
    auto* model = static_cast<uint8_t*>(psram(size));
    auto* arena = static_cast<uint8_t*>(psram(ARENA));
    void* room = psram(sizeof(hc::Ears));
    if (!model || !arena || !room) { log_e("not enough PSRAM for the sound model"); vTaskDelete(nullptr); return; }
    memcpy(model, MODEL_START, size);
    auto* ears = new (room) hc::Ears();
    static tflite::MicroMutableOpResolver<6> ops;
    ops.AddReshape(); ops.AddConv2D(); ops.AddDepthwiseConv2D(); ops.AddMean(); ops.AddFullyConnected(); ops.AddLogistic();
    static tflite::MicroInterpreter net(tflite::GetModel(model), ops, arena, ARENA);
    if (net.AllocateTensors() != kTfLiteOk || net.input(0)->bytes != hc::Ears::FRAMES * hc::Ears::BANDS || net.output(0)->bytes != 521) {
        log_e("the sound model does not start"); vTaskDelete(nullptr); return;
    }
    ready = true;
    uint32_t patches = 0;
    static int16_t pcm[512];
    for (;;) {
        const size_t n = xStreamBufferReceive(stream, pcm, sizeof pcm, portMAX_DELAY) / sizeof pcm[0];
        for (size_t i = 0; i + 1 < n; i += 2) {                       // the model listens with the left ear
            if (!ears->feed(pcm[i] / 32768.f)) continue;
            const int8_t* out = nullptr;
            const uint32_t t = millis();
            if (!ears->quiet()) {
                memcpy(net.input(0)->data.int8, ears->patch(), net.input(0)->bytes);
                if (net.Invoke() == kTfLiteOk) out = net.output(0)->data.int8;
            }
            if (patches++ % 60 == 1) Serial.printf("ears: %s, %u ms per second of sound\n", out ? "listening" : "quiet", unsigned(millis() - t));
            ears->answer(out);
            const Listened h{ears->poll(), millis() - lastBearingAt < 10000 ? lastBearing : hc::NO_BEARING};
            if (h.kind != hc::Heard::Nothing) xQueueSend(events, &h, 0);
        }
    }
}

void listenBegin() {
    events = xQueueCreate(8, sizeof(Listened));
    auto* storage = static_cast<uint8_t*>(psram(STREAM + 1));
    if (!storage) { log_e("no PSRAM: the board cannot listen"); return; }
    stream = xStreamBufferCreateStatic(STREAM + 1, 1024, storage, &streamControl);
    i2s_config_t c = {};
    c.mode = i2s_mode_t(I2S_MODE_MASTER | I2S_MODE_RX);
    c.sample_rate = hc::Ears::RATE;
    c.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
    c.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;                   // L/R of the left microphone goes to ground, of the right one to 3.3 V
    c.communication_format = I2S_COMM_FORMAT_STAND_I2S;
    c.dma_buf_count = 8; c.dma_buf_len = 256;
    i2s_pin_config_t p = {};
    p.mck_io_num = I2S_PIN_NO_CHANGE; p.bck_io_num = PIN_MIC_SCK; p.ws_io_num = PIN_MIC_WS; p.data_out_num = I2S_PIN_NO_CHANGE; p.data_in_num = PIN_MIC_SD;
    if (i2s_driver_install(PORT, &c, 0, nullptr) != ESP_OK || i2s_set_pin(PORT, &p) != ESP_OK) { log_e("microphone driver"); return; }
    disableCore0WDT();                                               // one run of the model keeps core 0 busy for about half a second; the control loop on core 1 stays watched
    xTaskCreatePinnedToCore(captureTask, "microphone", 3072, nullptr, 2, nullptr, 0);
    xTaskCreatePinnedToCore(modelTask, "ears", 8192, nullptr, 1, nullptr, 0);      // lowest priority: sensors and Bluetooth come first
}

Listened listenPoll() {
    Listened h{hc::Heard::Nothing, hc::NO_BEARING};
    if (events) xQueueReceive(events, &h, 0);
    return h;
}
void listenLevels(float out[2]) { for (int k = 0; k < 2; k++) { out[k] = loud[k]; loud[k] = 0; } }
bool listenReady() { return ready; }
