# yamnet_core.tflite

The convolution part of **YAMNet**, Google's model for 521 kinds of sound, licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0).

- Source: `tensorflow_lite_support/cc/test/testdata/task/audio/yamnet_audio_classifier_with_metadata.tflite` in [tensorflow/tflite-support](https://github.com/tensorflow/tflite-support). The Android app contains that file unchanged.
- Changed here: the first 14 operations, which turn sound into a picture of its frequencies, and the final conversion to floating point were cut off. The weights are untouched. `firmware/lib/core/ears.h` does the first part on the board; `mel.h` holds its constants.
- `python tools/make_ears_model.py` repeats the cut. `python tools/try_recordings.py folder` plays recordings to it.
