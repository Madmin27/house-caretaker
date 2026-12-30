"""The physics model driven by the real decision code of the board. Commands are the same bytes the phone app sends over Bluetooth."""
import ctypes, os, struct, subprocess, numpy as np
from robot_model import *
DIR = os.path.dirname(os.path.abspath(__file__)); SO = os.path.join(DIR, "core.so")
subprocess.run(["g++", "-std=c++17", "-O2", "-shared", "-fPIC", "-I", os.path.join(DIR, "../firmware/lib/core"), os.path.join(DIR, "core_api.cpp"), "-o", SO], check=True)
LIB = ctypes.CDLL(SO); LIB.hc_new.restype = ctypes.c_void_p; LIB.hc_send.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
LIB.hc_step.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_int)]
REST, LIFT, REACH, DROP, RAISE = range(5); LEFT, RIGHT = 0, 1      # the robot's own left and right
FLAGS = "ObstacleStop ObstacleSlow Cliff SensorFault BatteryLow BatteryEmpty Charging Driving ReverseLimit LinkTimeout ImuPresent BatteryUnknown UpperReady UpperMoving UpperParked UpperRefused".split()
PER_COUNT = 2 * np.pi / (11 * 4 * 46.8)

class Robot(Sim):
    def __init__(s, delay=3, **kw):
        super().__init__(**kw); s.core = LIB.hc_new(); s.seq = 0; s.linked = s.alive = True; s.ticks = 0; s.t = 0.; s.out = np.zeros(13); s.st = [0] * 5; s.cnt = [0., 0.]; s.last = None
        s.hist = []; s.delay = delay; s.each = None; s.max_tilt = 0.; s.slip = 0.; s.charging = s.cable = False; s.live_dock = True; s.gyro_error = .03; s.rng = np.random.default_rng(0); s.dock = any(s.m.body(i).name == "dock" for i in range(s.m.nbody))
    def start(s, x=0., y=0., yaw=0.):          # arms in the rest pose, everything still off
        s.place(x, y, yaw); s.pose(snap=True); s.last = [s.wheel(n) for n in "lr"]; s.run(.3); s.max_tilt = 0.
    def send(s, op, fmt="", *a): s.seq = (s.seq + 1) & 255; b = struct.pack("<BB" + fmt, op, s.seq, *a); assert LIB.hc_send(s.core, b, len(b)), (op, a)
    def flag(s, n): return bool(s.st[0] >> FLAGS.index(n) & 1)
    def tick(s):
        if s.alive and s.ticks % 12 == 0: s.send(11)
        s.ticks += 1; s.hist.append(s.sensors()); see = s.hist[max(0, len(s.hist) - 1 - s.delay)]
        c = []
        for i, n in enumerate("lr"):
            w = s.wheel(n); s.cnt[i] += (w - s.last[i]) / PER_COUNT; s.last[i] = w; k = int(s.cnt[i]); s.cnt[i] -= k; c.append(k)
        on = s.on_contacts() if s.dock else {}; s.touch = len({k[0] for k in on}) == 2 and len({k[1] for k in on}) == 2; s.charging = s.touch and s.live_dock or s.cable
        I = (ctypes.c_float * 12)(.02, *c, *see, s.battery, s.linked, s.tilt(), s.charging, s.touch, s.d.qvel[s.V("root") + 5] + s.gyro_error + s.rng.normal(0, .002)); O = (ctypes.c_float * 13)(); S = (ctypes.c_int * 5)()
        LIB.hc_step(s.core, I, O, S); s.out = np.array(O[:]); s.st = list(S); o = s.out; s.duty = [o[0], o[1]]
        on = int(o[10]) | 32 * int(o[12]); v = {"tilt": o[2], "waist": o[3], "foot_l": o[11], "foot_r": o[11]}
        for k, n in enumerate("lr"): v |= {f"shoulder_{n}": o[4 + 3 * k], f"elbow_{n}": o[5 + 3 * k], f"finger_{n}": o[6 + 3 * k]}
        for k, a in v.items():
            bit = 32 if k.startswith("foot") else {"w": 1, "e": 2, "s": 4, "f": 8, "t": 16}[k[0]]; j = k + "o" if k.startswith("finger") else k; act = s.d.actuator(k)
            live = k == "tilt" or k.startswith("foot") or on & bit
            act.ctrl = np.radians(a) if live else s.d.qpos[s.J(j)]     # a servo without pulses is held by its gearbox friction only
            if not live: s.d.qfrc_applied[s.V(j)] = 0
        s.step(.02); s.t += .02; s.max_tilt = max(s.max_tilt, s.tilt())
        if s.each: s.each(s)
    def run(s, sec, drive=None):
        for i in range(round(sec / .02)):
            if drive is not None and i % 10 == 0: s.send(1, "hh", *drive)
            s.tick()
    def until(s, cond, limit=15., drive=None):
        t = s.t; i = 0
        while s.t - t < limit:
            if drive is not None and i % 10 == 0: s.send(1, "hh", *(drive(s) if callable(drive) else drive))
            s.tick(); i += 1
            if cond(s): return True
        return False
    # --- the commands of docs/protocol.md
    def still(s, limit=15.): s.run(.06); return s.until(lambda q: not q.flag("UpperMoving"), limit)
    def wake(s): s.send(10, "B", 1); return s.until(lambda q: q.flag("UpperReady"), 6)
    def park(s): s.send(10, "B", 2); return s.still()
    def waist(s, deg): s.send(9, "b", deg); s.run(.02); return s.still() and not s.flag("UpperRefused")
    def arm(s, side, pose): s.send(7, "BB", side, pose); s.run(.02); return s.still() and not s.flag("UpperRefused")
    def hand(s, side, percent): s.send(8, "BB", side, percent); s.run(.02); return s.still() and not s.flag("UpperRefused")
    def head(s, deg): s.send(3, "b", deg)
    def dock_in(s): s.send(12, "B", 1); s.run(.04); s.until(lambda q: q.st[1] != 1, 15); return s.st[1] == 2
    def dock_out(s): s.send(12, "B", 0); s.run(.04); s.until(lambda q: q.st[1] != 1, 14); return s.st[1] == 2
    def move(s, mm=0, deg=0.): s.send(5, "hh", mm, int(deg * 10)); s.run(.04); s.until(lambda q: q.st[1] != 1, 20); return s.st[1] == 2
    def joint(s, n): return float(np.degrees(s.d.qpos[s.J(n)]))
def toy(name, pos, size=.018, mass=.03, rgba=".95 .42 .08 1", shape="box", friction="1.0 .01 .0006", yaw=0.):
    sz = {"box": f"{size} {size} {size}", "sphere": f"{size}", "cylinder": f"{size} {size}"}[shape]
    return f'<body name="{name}" pos="{pos[0]} {pos[1]} {pos[2]}" euler="0 0 {yaw}"><freejoint/><geom type="{shape}" size="{sz}" mass="{mass}" rgba="{rgba}" friction="{friction}" condim="6" group="1"/></body>'
FLOOR = '<geom name="floor" type="plane" size="6 6 .1" material="floor" group="0" friction="1 .005 .0001"/>'

def grip_point(waist, side=LEFT, fingers=0.):
    """Where the hand closes on the floor, in metres, for a robot at the origin looking towards -y."""
    y0, z0 = A.elbow(A.POSES["reach"][0]); g = np.radians(A.POSES["reach"][1]); r = A.FA + A.GRIP; k = 1 if side == LEFT else -1
    x, y = k * A.XC, y0 - r * np.cos(g); c, n = np.cos(np.radians(waist)), np.sin(np.radians(waist)); return np.array([c * x - n * y, n * x + c * y + B.AX]) / 1000
def percent(width_mm, squeeze=3.5):
    """Hand opening to ask for when the toy is this wide: a little less than its width, so the servo presses without stalling hard."""
    f = np.degrees(np.arcsin(np.clip((width_mm / 2 - squeeze - 13 + 5.1) / 42, -1, 1))); return int(np.clip(round((f + 7) / 27 * 100), 0, 100))
def pick(s, waist, width, side=LEFT):
    """The whole sequence, as the phone app will send it. True when every step was accepted."""
    return all([s.waist(waist), s.arm(side, LIFT), s.hand(side, 100), s.arm(side, REACH), s.hand(side, percent(width)), s.arm(side, LIFT)])
