"""Fit, head travel and balance checks for the whole robot. Run head.py, body.py and arms.py first."""
import pickle, sys, numpy as np, manifold3d as m3
from body import *
import arms

def load(t): return m3.Manifold(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
B0 = {k: load(t) for k, t in pickle.load(open("body.pkl", "rb")).items()}
H0 = {k: load(t) for k, t in pickle.load(open("head.pkl", "rb")).items()}
A0 = {k: load(t) for k, t in pickle.load(open("arms.pkl", "rb")).items()}
mir = lambda m: m.mirror((1, 0, 0))
def bx(x0, x1, y0, y1, z0, z1): return m3.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def cylx(y, z, r, x0, x1): return m3.Manifold.cylinder(x1 - x0, r, r, 64).rotate((0, 90, 0)).translate((x0, y, z))
def cylz(x, y, r, z0, z1): return m3.Manifold.cylinder(z1 - z0, r, r, 64).translate((x, y, z0))

RP = next((a.split("=")[1] for a in sys.argv if a.startswith("right=")), "rest")
LP = next((a.split("=")[1] for a in sys.argv if a.startswith("left=")), "rest")
def arm_servos(up, fore):    # elbow and hand MG90S, in the world
    e = bx(arms.UL - 16.9, arms.UL + 5.9, -6.1, 6.1, arms.X0 + 3.3, arms.X0 + 26) + bx(arms.UL - 21.9, arms.UL + 10.9, -6.1, 6.1, arms.EAR, arms.EAR + 2.5) + m3.Manifold.cylinder(5.6, 5.8, 5.8, 48).translate((arms.UL, 0, arms.X0 + 26))
    z = arms.XC + arms.PV; F = arms.FA
    h = bx(F - 16.9, F + 5.9, -8.8, 13.9, z - 6.1, z + 6.1) + bx(F - 21.9, F + 10.9, -7.1, -4.6, z - 6.1, z + 6.1) + m3.Manifold.cylinder(5.6, 5.8, 5.8, 48).rotate((90, 0, 0)).translate((F, -8.8, z))
    y, zz = arms.elbow(up); return {"elbow_servo": arms.link(e, up, SY, SZ), "hand_servo": arms.link(h, fore, y, zz)}
def head(th):   # th > 0 looks up
    e = H0["ear"].translate((85.1, 6, 0)); l = H0["light_ring"].translate((98.3, 6, 0))
    parts = {"front_bezel": H0["front_bezel"], "rear_shell": H0["rear_shell"], "ears": e + mir(e), "light_rings": l + mir(l)}
    return {k: v.translate((0, -36, 0)).rotate((-th, 0, 0)).translate((0, AY, AZ)) for k, v in parts.items()}

wheel = (B0["wheel_rim"] + B0["wheel_tire_TPU"]).translate((WX, YA, ZA))
parts = {k[5:]: v for k, v in B0.items() if k.startswith("body_") and "fender" not in k}
parts["fenders"] = B0["body_fender_right"] + mir(B0["body_fender_right"])
parts["wheels"] = wheel + mir(wheel)
parts["light_bars"] = B0["light_bar"].mirror((0, 0, 1)).rotate((90, 0, 0)).translate((LBX, YF, LBZ)) + B0["light_bar"].mirror((0, 0, 1)).rotate((90, 0, 0)).translate((-LBX, YF, LBZ))
parts["chest_light"] = B0["chest_light"].mirror((0, 0, 1)).rotate((90, 0, 0)).translate((0, YF, 71))
for s in ("right", "left"):
    pose = arms.POSES[RP if s == "right" else LP]
    for n, m in arms.arm(A0, *pose).items(): parts[f"{n}_{s}"] = m if s == "right" else mir(m)

motor = cylx(YA, ZA, 12.5, MOTOR_FACE - 21, MOTOR_FACE - .02) + cylx(YA, ZA, 12.2, MOTOR_FACE - 60.7, MOTOR_FACE - 21) + cylx(YA, ZA, 3.5, MOTOR_FACE - 1, MOTOR_FACE + 2.5) + cylx(YA, ZA, 2, MOTOR_FACE, MOTOR_FACE + 11)
coupler = cylx(YA, ZA, 7., 72.4, 84.7)
boards = {"battery 104x27x66": bx(-52, 52, -19, 8, 22.5, 88.5), "ESP32-S3 board": bx(-32, 32, 36, 65, 64, 78), "motor drivers": bx(-52, -26, -52, -26, 63, 72) + bx(26, 52, -52, -26, 63, 72),
          "5 V converter": bx(-22, 22, -60, -36, 63, 78), "servo power 6 V": bx(-33, 33, 10, 34, 63, 79), "charger module": bx(-24, 24, 67, 86, 63, 65)}
servo = bx(-16.5, XS + 10.5, AY - 10, AY + 10, AZ - 30.5, AZ + 10.2) + bx(XS, XS + 2.5, AY - 10, AY + 10, AZ - 37.4, AZ + 17.2) + cylx(AY, AZ, 10, XS + 10, XS + 16.9)
caster = cylz(0, CY, 41, 0, 50) + bx(-19, 19, CY - 19, CY + 19, 50, ZS)
shoulder = bx(SEAT - 30.5, SEAT + 10.2, SY - 30.2, SY + 10.2, SZ - 10, SZ + 10) + bx(SEAT - 2.5, SEAT, SY - 37.4, SY + 17.2, SZ - 10, SZ + 10) + cylx(SY, SZ, 3, SEAT + 10, SEAT + 14) + cylx(SY, SZ, 10, SEAT + 14.6, SEAT + 16.8)
comp = {"shoulder servos": shoulder + mir(shoulder), "motors": motor + mir(motor), "couplers": coupler + mir(coupler), "servo": servo, "caster sweep": caster, **boards}

if "scene" in sys.argv:      # write the assembled robot for render.py instead of checking it
    tilt = 6; ex = "exploded" in sys.argv; S = {}
    MAT = {"tub": "dark", "battery_door": "dark", "main_plate": "dark", "torso": "accent", "neck": "dark", "fenders": "accent", "light_bars": "glow", "chest_light": "glow",
           "front_bezel": "black", "rear_shell": "white", "ears": "accent", "light_rings": "glow"}
    LIFT = {"battery_door": -45, "tub": -12, "wheels": -12, "light_bars": -12, "main_plate": 22, "torso": 60, "chest_light": 60, "fenders": 60, "neck": 95} if ex else {}
    def put(n, m, mt):
        k = m.translate((0, 0, LIFT.get(n, 125 if ex and n in HEAD else 60 if ex and n.endswith(("_right", "_left")) else 0))).to_mesh(); S[n] = (np.array(k.vert_properties[:, :3]), np.array(k.tri_verts), mt)
    HEAD = head(tilt)
    HEAD["phone"] = (bx(-74, 74, -8, 0, -34, 34)).translate((0, -36, 0)).rotate((-tilt, 0, 0)).translate((0, AY, AZ))
    for n, m in {**parts, **HEAD}.items():
        if n != "wheels": put(n, m, MAT.get(n, "glass" if n == "phone" else next((c for k, c in (("hand", "white"), ("finger", "dark"), ("pads", "rubber")) if k in n), "accent")))
    LIFT["rims"] = LIFT["tires"] = LIFT.get("wheels", 0)
    for n, k, mt in (("rims", "wheel_rim", "metal"), ("tires", "wheel_tire_TPU", "rubber")):
        w = B0[k].translate((WX + (25 if ex else 0), YA, ZA)); put(n, w + mir(w), mt)
    sw = lambda y, z: cylx(y, z, 20, -8, 8); D = -45 if ex else 0       # bought parts, simplified
    for n, m, mt, dz in (("caster wheel", sw(CY + 14, 20), "rubber", D), ("caster fork", bx(-11, 11, CY - 14, CY + 16, 24, 48) - bx(-9, 9, CY - 30, CY + 40, 0, 46) + bx(-19, 19, CY - 19, CY + 19, 48, 54), "metal", D),
                         ("servo", servo, "black", 125 if ex else 0), ("shoulder servos", shoulder + mir(shoulder), "black", 60 if ex else 0), ("battery", boards["battery 104x27x66"], "glow", 22)) + ((("motors", comp["motors"], "metal", 12),) if ex else ()):
        if n == "battery" and not ex: continue
        LIFT[n] = dz; put(n, m, mt)
    if RP == "reach" or RP.startswith("grab") or RP.startswith("lift"):   # a toy block to show the hand at work
        u_, f_, o_ = arms.POSES[RP]; y_, z_ = arms.elbow(u_); g_ = np.radians(f_); r_ = arms.FA + arms.GRIP + 4
        c_ = 11. if RP in ("grab", "lift") else 19.; at = (arms.XC, y_ - r_ * np.cos(g_), z_ + r_ * np.sin(g_)) if RP != "reach" else (arms.XC, y_ - r_ * np.cos(g_), c_)
        put("toy", (m3.Manifold.cube((2 * c_,) * 3, True)).rotate((0 if RP == "reach" else -f_, 0, 0)).translate(at), "toy")
    pickle.dump((S, dict(HA=(0, AY, AZ + (125 if ex else 0)), HT=tilt, FACE=(0, 0, 0))), open("robot_scene.pkl", "wb")); sys.exit()

bad = 0
def report(a, b, v, limit=1.):
    global bad
    if v > limit: bad += 1; print("  COLLISION", a, "/", b, round(v, 1), "mm3")
def pairs(d):
    k = list(d)
    for i in range(len(k)):
        for j in range(i):
            if {k[i][:4], k[j][:4]} == {"pads", "fing"}: continue    # buttons snap into the fingers
            report(k[i], k[j], (d[k[i]] ^ d[k[j]]).volume())
print("printed parts against each other"); pairs(parts)
print("components against printed parts")
for a, x in comp.items():
    for n, p in parts.items():
        if a == "couplers" and n == "wheels": continue
        report(a, n, (x ^ p).volume())
print("components against each other")
k = list(comp)
for i in range(len(k)):
    for j in range(i):
        if {k[i], k[j]} == {"motors", "couplers"}: continue
        report(k[i], k[j], (comp[k[i]] ^ comp[k[j]]).volume())
print("head travel")
fixed = {**parts, "servo": servo - cylx(AY, AZ, 30, XS + 10, XS + 30)}
for th in range(-10, 31, 5):
    h = head(th)
    for n, p in h.items():
        for m, s in fixed.items(): report(f"{n} at {th} deg", m, (p ^ s).volume())
print("arm travel")
quiet = {k: v for k, v in parts.items() if not k.endswith(("_right", "_left"))}
hd = {th: head(th) for th in (-10, 0, 15, 30)}
def arm_check(name, up, fore, f):
    A = arms.arm(A0, up, fore, f); S = arm_servos(up, fore)
    k = list(A)
    for i in range(len(k)):
        for j in range(i):
            if {k[i][:4], k[j][:4]} == {"pads", "fing"}: continue
            report(f"{name}: {k[i]}", k[j], (A[k[i]] ^ A[k[j]]).volume(), 2.)
    for n, m in {**A, **S}.items():
        for q, w in quiet.items(): report(f"{name}: {n}", q, (m ^ w).volume())
        for q, w in S.items():
            if q != n: report(f"{name}: {n}", q, (m ^ w).volume(), 2.)
        for th, h in hd.items():
            for q, w in h.items(): report(f"{name}: {n}", f"{q} at {th}", (m ^ w).volume())
        report(f"{name}: {n}", "shoulder servo", (m ^ shoulder).volume(), 2.)
        lo = m.bounding_box()[2]
        if lo < 1.5: report(f"{name}: {n}", "floor", 99.)
    return A
# the hand opens and closes only at the end of a move; these are the moves the firmware may make
ROUTES = [["rest", "raise", "wave", "raise", "rest"], ["rest", "lift", "reach", "grab", "lift", "drop", "lift", "rest"], ["grab_big", "lift_big", "drop_big"]]
for a, b in [k for o in ROUTES for k in zip(o, o[1:])]:
    for t in np.linspace(0, 1, 7): arm_check(f"{a} to {b} {t:.2f}", *(np.array(arms.POSES[a]) * (1 - t) + np.array(arms.POSES[b]) * t))
for f in np.arange(arms.SHUT, arms.OPEN + 1, 1.5): arm_check(f"fingers {f}", *arms.POSES["reach"][:2], f)
# positive controls: these must collide, otherwise the check itself is broken
c1 = (head(75)["rear_shell"] ^ parts["torso"]).volume() + (head(-60)["front_bezel"] ^ parts["torso"]).volume(); c2 = ((motor.translate((4, 0, 0))) ^ parts["tub"]).volume()
print("positive controls", round(c1), round(c2)); assert c1 > 100 and c2 > 100

# ---- mass and balance
rho = {"wheels": 1.25}; M = []
def add(g, c, label): M.append((g, np.array(c, float), label))
def centroid(m):
    import trimesh; k = m.to_mesh(); t = trimesh.Trimesh(np.array(k.vert_properties[:, :3]), np.array(k.tri_verts), process=False); return t.center_mass
for n, p in parts.items(): add(p.volume() / 1000 * rho.get(n, 1.27) * .75, centroid(p), n)
for n, p in head(0).items(): add(p.volume() / 1000 * 1.27 * (.45 if n == "rear_shell" else .7), centroid(p), "head")
add(200, (0, AY - 36 - 3, AZ), "head"); add(200, (0, YA, ZA), "motors"); add(420, (0, -5.5, 55), "battery"); add(55, (0, AY, AZ - 10), "servo"); add(90, (0, CY, 28), "caster")
add(150, (0, 20, 70), "boards and wiring"); add(60, (0, 10, 60), "screws")
for s, sg, pose in (("right", 1, RP), ("left", -1, LP)):
    for n, k in arm_servos(*arms.POSES[pose][:2]).items(): c0 = centroid(k); add(14, (sg * c0[0], c0[1], c0[2]), "arm servos")
    add(55, (sg * 57, SY - 10, SZ), "arm servos")
m = sum(g for g, _, _ in M); c = sum(g * v for g, v, _ in M) / m; base = CY - YA; front = (CY - c[1]) / base; half = WX + WW / 2
side = front * half * base / np.hypot(half, base)
print("mass g", round(m), "printed g", round(sum(g for g, _, n in M if n in parts or n == "head") - 200), "centre of gravity", c.round(1), "on driven wheels %", round(front * 100))
print("tipping limit in g: forwards", round((c[1] - YA) / c[2], 2), "backwards", round((CY - c[1]) / c[2], 2), "sideways", round(side / c[2], 2), "| static angle forwards", round(np.degrees(np.arctan((c[1] - YA) / c[2]))), "deg")
h = [(g, v) for g, v, n in M if n == "head"]; mh = sum(g for g, _ in h); ch = sum(g * v for g, v in h) / mh - np.array([0, AY, AZ])
print("head g", round(mh), "torque at the servo kgf.cm", round(mh / 1000 * np.hypot(ch[1], ch[2]) / 10, 2), "(MG996R: about 9)")
# ---- arms: load on the joints with a 50 g toy, worst case is a stretched, level arm
TOY = 50.
def links(up, fore, f=6.):
    A = arms.arm(A0, up, fore, f); S = arm_servos(up, fore); y, z = arms.elbow(up); g = np.radians(fore); r = arms.FA + arms.GRIP
    G = lambda n: (A[n].volume() / 1000 * 1.27 * .75, centroid(A[n]))
    hnd = [G(n) for n in A if n != "upper_arm"] + [(14, centroid(S["hand_servo"])), (TOY, np.array([arms.XC, y - r * np.cos(g), z + r * np.sin(g)]))]
    return hnd, [G("upper_arm"), (14, centroid(S["elbow_servo"]))], y
def torques(up, fore):
    hnd, upr, y = links(up, fore); return sum(g * (SY - c[1]) for g, c in hnd + upr) / 1e4, sum(g * (y - c[1]) for g, c in hnd) / 1e4
print("arm torque kgf.cm (shoulder MG996R about 9, elbow MG90S about 1.8):")
for n, (u, fo, _) in {**arms.POSES, "stretched level": (0, 0, 0)}.items(): print("   %-16s shoulder %.2f  elbow %.2f" % ((n,) + torques(u, fo)))
def opening(f, u): return 2 * (arms.PV + u * np.sin(np.radians(f)) - 5.1 * np.cos(np.radians(f)))
print("hand opening mm at the grip", round(opening(arms.OPEN, arms.GRIP)), "at the tip", round(opening(arms.OPEN, arms.TIP - 1)), "| closed at the tip", round(opening(arms.SHUT, arms.TIP - 1), 1), "| grip force at 1 kgf.cm, g:", round(1000 / (arms.GRIP / 10) / 2), "per finger")
R0 = arms.arm(A0, *arms.POSES["reach"]); lo = min(m.bounding_box()[2] for m in R0.values()); fr = min(m.bounding_box()[1] for m in R0.values())
print("reach: lowest point", round(lo, 1), "mm above the floor,", round(YF - fr), "mm ahead of the body; width over the arms", round(2 * max(m.bounding_box()[3] for m in R0.values())))
D0 = arms.arm(A0, *arms.POSES["drop"]); print("drop: fingers", round(min(m.bounding_box()[2] for n, m in D0.items() if "finger" in n)), "mm above the floor")
SW = [(g, c) for g, c, n in M if not n.startswith(("upper_arm", "hand", "elbow", "finger", "pads"))]
for n in ("reach", "lift", "stretched level"):
    u, fo = {**arms.POSES, "stretched level": (0, 0, 0)}[n][:2]; hnd, upr, _ = links(u, fo); T = SW + (hnd + upr) * 2
    mm = sum(g for g, _ in T); cy, cz = sum(g * c[1] for g, c in T) / mm, sum(g * c[2] for g, c in T) / mm
    print("   both arms", n, "with a toy in each: tipping limit forwards", round((cy - YA) / cz, 2), "g")
a = np.degrees(np.arctan2(-CN[1], -CN[0])); gap = CP[1] / -CN[1] * -CN[0]
print("stair sensors see the floor", round(YA - (CP[0] - gap)), "mm ahead of the axle, measured distance", round(CP[1] / -CN[1]), "mm, tilted", round(a), "deg down")
print("RESULT:", "all clear" if not bad else f"{bad} problems"); sys.exit(bool(bad))
