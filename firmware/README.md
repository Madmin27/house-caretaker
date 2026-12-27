# Firmware (ESP32-S3)

Not written yet. It will handle:

- BLE link to the phone, compatible with `Protocol.kt` in the app
- Two 12 V gear motors with encoders, closed-loop speed control
- Head tilt servo, -10 to +30 degrees
- Three VL53L0X sensors: one for obstacles ahead, two looking down for stairs.
  The decision to stop is made on the board and never depends on the phone.
- Battery voltage monitoring and low-voltage shutdown
