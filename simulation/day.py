"""What a day costs: battery and money. Plain sums with the assumptions written down; nothing here is measured yet. python day.py
Change a number and run it again. Watts are taken from the 12.8 V battery, so the losses of the converters are included."""
import os
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../android/app/src/main/assets/mind/")
USABLE = 41 * .8                                             # Wh

# ---------------------------------------------------------------- watts
PHONE_AWAKE, PHONE_ASLEEP = 3.0 / .75, .06 / .75             # screen, camera, recognition | Bluetooth only (Galaxy S9 class)
BOARD_REST = {"ESP32-S3, both cores listening": .30, "servos without a signal, 11": .42, "four converters, idle": .20, "dust sensor, 15 % of the time": .09, "lights, dim": .07, "microphones, heat sensors, gyro": .03}
BOARD_AWAKE = {**BOARD_REST, "dust sensor, 15 % of the time": .09, "three distance sensors": .25, "lights": .3, "servos holding": .5}
rest, awake, drive = sum(BOARD_REST.values()) + PHONE_ASLEEP, sum(BOARD_AWAKE.values()) + PHONE_AWAKE, 15.

# ---------------------------------------------------------------- cents. Dollars per million tokens, December 2026: input, output, cache write, cache read
HAIKU, SONNET = (.1, .5, .125, .01), (2., 10., 2.5, .1)
FIXED = sum(os.path.getsize(A + f) for f in ("prompt.txt", "tools.json")) / 3.6; PICTURE, REPORT, WORDS = 23 * 18, 250, 150
cent = lambda usd: usd / 1e4
peek = cent((300 + PICTURE) * HAIKU[0] + 60 * HAIKU[1])
def think(n, cached=True, model=SONNET):
    """n steps: look at a picture, choose a tool."""
    IN, OUT, WRITE, READ = model; c = cent(FIXED * WRITE); step = PICTURE + REPORT + WORDS; old = 0.
    for k in range(n): c += cent((FIXED * READ if k else 0) + (old * READ + step * WRITE if cached else (min(k, 3) * PICTURE + k * (REPORT + WORDS) + step) * IN) + WORDS * OUT); old += step
    return c

minute = cent(FIXED * SONNET[3] + (PICTURE + REPORT + WORDS) * SONNET[0] + WORDS * SONNET[1])      # one picture a minute, instructions always in the cache

# ---------------------------------------------------------------- an ordinary day
LOOKS, LOOK_S = 40, 30                                       # times something wakes the phone, seconds awake each time
PEEKS, THOUGHTS, STEPS, TALKS = 6, 2, 10, 4                   # of these: one-picture questions, thoughts with movement, short conversations
PEOPLE_H, DRIVE_H = 1.0, .15                                 # hours awake with people around, hours of driving
up = LOOKS * LOOK_S / 3600 + PEOPLE_H
wh = up * awake + DRIVE_H * (drive - awake) + (24 - up) * rest; always = 24 * awake + DRIVE_H * (drive - awake)
money = PEEKS * peek + THOUGHTS * think(STEPS) + TALKS * think(3, model=HAIKU)
if __name__ == "__main__":
    print(f"resting {rest:.1f} W, awake {awake:.1f} W, driving {drive:.0f} W; the instructions are about {FIXED:.0f} tokens")
    print(f"one-picture question {peek:.3f} cents | conversation, 3 steps, Haiku {think(3, model=HAIKU):.2f} | with Sonnet 3 steps {think(3):.1f}, 10 steps {think(10):.1f} (without the cache {think(10, False):.1f}), 40 steps {think(40):.0f} ({think(40, False):.0f})")
    print(f"{'':34}{'Wh a day':>10}{'hours on a charge':>20}{'cents a day':>14}")
    for n, w, m in (("always awake, a thought a minute", always, 1440 * minute), ("always awake, thinks when needed", always, money), ("sleeps, looks first, then thinks", wh, money)): print(f"{n:34}{w:10.0f}{USABLE / w * 24:20.0f}{m:14.1f}")
    print("resting, largest first:", ", ".join(f"{k} {v:.2f}" for k, v in sorted(BOARD_REST.items(), key=lambda q: -q[1])), f"phone {PHONE_ASLEEP:.2f}")
