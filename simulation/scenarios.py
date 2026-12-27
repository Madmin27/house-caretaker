"""Household situations in the physics simulation, with the real decision code of the board. python scenarios.py"""
import sys
from robot_sim import *
STAIR = lambda y: f'<geom name="floor" type="box" size="3 {(y + 3) / 2} .1" pos="0 {(3 - y) / 2} -.1" material="floor" group="0"/><geom type="plane" size="6 6 .1" pos="0 0 -.17" material="floor" group="0"/>'   # floor ends at -y
def bar(y, h, w=.03, slope=True): return f'<geom type="box" size=".6 {w / 2} {h / 2}" pos="0 {-y} {h / 2}" rgba=".45 .4 .35 1" group="0" friction="1 .005 .0001"/>'
def robot(scene=FLOOR, on=True, **k): s = Robot(scene=scene, **k); s.start(); assert not on or s.wake(); s.max_tilt = 0; return s
def upright(s): return s.max_tilt < 15
R = []
def result(name, ok, note): R.append(bool(ok)); print(("ok    " if ok else "FAIL  ") + f"{name:58s} {note}", flush=True)
WANT = sys.argv[1:]
def case(f): (not WANT or f.__name__ in WANT) and f(); return f

@case
def stairs():
    for v in (100, 250):
        s = robot(STAIR(.8)); s.until(lambda q: False, 10, (v, 0)); result(f"stair edge at {v} mm/s", upright(s) and s.flag("Cliff"), f"wheel axle stops {(.8 - .035 + 0) * 1000 + (s.pos()[1]) * 1000:.0f} mm before the edge")
    for a in (20, 40, 55, 70):
        s = robot(STAIR(.8)); s.place(0, 0, np.radians(a)); s.until(lambda q: False, 6 / np.cos(np.radians(a)), (250, 0)); w = min(.8 + s.d.body("wheel_" + n).xpos[1] for n in "lr") * 1000
        s.max_tilt = 0; back = s.move(-100); result(f"stair edge met at an angle of {a} degrees", upright(s) and back, f"nearest wheel {w:.0f} mm from the edge, backs off")
@case
def obstacle():
    s = robot(FLOOR + '<geom type="box" size=".3 .05 .2" pos="0 -1.1 .2" group="0"/>'); s.until(lambda q: False, 10, (250, 0)); result("wall ahead", s.flag("ObstacleStop"), f"stops {(1.05 - .084 + s.pos()[1]) * 1000:.0f} mm away")
@case
def threshold():
    for h in (.005, .010, .015):
        s = robot(FLOOR + bar(.4, h)); s.until(lambda q: q.pos()[1] < -.75, 9, (200, 0)); result(f"door sill of {h * 1000:.0f} mm", upright(s), f"{'crossed' if s.pos()[1] < -.7 else 'stopped safely, not crossed'}, tilt up to {s.max_tilt:.0f} deg, fault {s.st[2]}")
@case
def slope():
    for a in (4, 8):
        s = robot(f'<geom name="floor" type="plane" size="6 6 .1" material="floor" euler="{-a} 0 0" group="0"/>', on=False); s.until(lambda q: False, 4, (200, 0)); d = np.hypot(*s.pos()[:2]); s.run(2); result(f"ramp of {a} degrees, uphill, then stop", d > .5, f"{d:.2f} m in 4 s, runs on {abs(np.hypot(*s.pos()[:2]) - d) * 1000:.0f} mm after the last command")
@case
def brake():
    s = robot(); [s.arm(k, LIFT) for k in (0, 1)]; s.max_tilt = 0; s.run(2, (250, 0)); v = s.st[4]; s.send(2); s.run(1.5); result("full stop while carrying, both arms out", upright(s) and v < 115, f"speed held at {v} mm/s, tilt {s.max_tilt:.1f} deg")
    s = robot(); s.run(2, (250, 0)); s.send(2); s.run(1.5); result("full stop at top speed", upright(s), f"tilt {s.max_tilt:.1f} deg")
@case
def waist():
    s = robot(); [s.arm(k, LIFT) for k in (0, 1)]; s.max_tilt = 0; ok = all([s.waist(88), s.waist(-88), s.waist(0)]); result("waist from side to side, both arms out", ok and upright(s), f"tilt {s.max_tilt:.1f} deg")
    s = robot(); s.waist(60); x = s.pos(); s.run(2, (250, 0)); result("drive command while the waist is turned", np.hypot(s.pos()[0] - x[0], s.pos()[1] - x[1]) < .003, "refused, robot stands")
    s = robot(); r = s.arm(LEFT, REACH); s.waist(40); r2 = s.arm(RIGHT, REACH); result("arm down on the wrong side", not r and not r2, "refused")
@case
def link():
    s = robot(); s.waist(35); s.send(7, "BB", LEFT, REACH); s.run(2.); s.linked = False; s.run(.2); a = s.joint("shoulder_l"); s.run(5); result("Bluetooth lost while the arm goes down", abs(s.joint("shoulder_l") - a) < 1.5, f"arm holds at {a:.0f} deg"); s.linked = True; s.run(.5); result("   and after it is back", s.arm(LEFT, LIFT) and s.park(), "lifts and parks on command")
    s = robot(); s.waist(35); s.send(7, "BB", LEFT, REACH); s.run(2.); s.alive = False; s.run(1.3); a = s.joint("shoulder_l"); s.run(4); result("phone app hangs while the arm goes down", abs(s.joint("shoulder_l") - a) < 1.5, "arm holds")
@case
def blocked():
    G = grip_point(35); s = robot(FLOOR + f'<geom type="cylinder" size=".02 .2" pos="{G[0]} {G[1] + .0} .1" group="0"/>'); s.waist(35); s.max_tilt = 0; s.arm(LEFT, REACH); s.run(2); t = [abs(float(s.d.actuator(k).force[0])) for k in ("shoulder_l", "elbow_l")]; result("arm lowered onto a chair leg", upright(s), f"tilt {s.max_tilt:.1f} deg, servos press with {t[0] / KG:.1f} and {t[1] / KG:.1f} kgf.cm until lifted"); result("   lifting off again", s.arm(LEFT, LIFT) and s.park(), "parks")
@case
def pull():
    for w in (0, 88):
        lim = 0
        for g in range(50, 1001, 50):
            s = robot(); s.waist(w); [s.arm(k, LIFT) for k in (0, 1)]; s.max_tilt = 0; b = s.m.body("hand_l").id; s.d.xfrc_applied[b][2] = -g / 1000 * 9.81; s.run(1.5)
            if s.max_tilt > 6: break
            lim = g
        result(f"child pulls down on a stretched hand, waist {w}", lim >= 100, f"stays on its wheels up to {lim} g")
@case
def lifted():
    s = robot(); s.waist(30); s.arm(LEFT, LIFT); r = s.m.body("robot").id; s.d.xfrc_applied[r][2] = 2.7 * 9.81; s.run(.8); h = s.d.body("robot").xpos[2]; ok = s.arm(LEFT, REACH); s.d.xfrc_applied[r][:] = 0; result("somebody lifts the robot", h > .03 and not ok, "arm command refused in the air")
@case
def tipped():
    s = robot(); s.d.qvel[s.V("root") + 3] = 9.; s.run(2); on = int(s.out[10]); result("robot is knocked over", s.st[2] == 3 and on == 0, "wheels and servos off")
@case
def battery():
    s = robot(); s.waist(35); s.arm(LEFT, LIFT); s.battery = 12.; s.run(5); r = s.arm(LEFT, REACH); p = s.park(); result("battery low", not r and p, "refuses new work, still parks"); s = robot(); s.waist(35); s.arm(LEFT, LIFT); s.battery = 11.; s.run(4.); a = int(s.out[10]); s.run(4); result("battery empty", int(s.out[10]) == 0, "holds two seconds, then lets the servos go")
@case
def picking():
    n = ok = 0; rng = np.random.default_rng(1)
    for i in range(24):
        kind = ("sphere", "box", "cylinder")[i % 3]; d = rng.uniform(.018, .040 if kind != "box" else .028); side = i // 3 % 2; w = rng.uniform(8, 85) * (1 if side == LEFT else -1); G = grip_point(int(w), side); e = rng.uniform(-.005, .005, 2)
        s = robot(FLOOR + toy("toy", (G[0] + e[0], G[1] + e[1], d / 2 + .0005), d / 2, rng.uniform(.005, .05), shape=kind, yaw=rng.uniform(0, 90))); pick(s, int(w), d * 1000, side); s.run(1); good = s.d.body("toy").xpos[2] > .09; n += 1; ok += good
        if not good: print("        missed:", kind, f"{d * 1000:.0f} mm, waist {w:.0f}")
    result("picking up 24 random toys, 5 mm aiming error", ok >= 20, f"{ok} of {n} lifted")
print("RESULT:", "all good" if all(R) else f"{R.count(False)} problems"); sys.exit(not all(R))
