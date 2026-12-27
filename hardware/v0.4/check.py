"""Fit, movement, load and balance checks for the whole robot. Run base.py, turret.py, arms.py and head.py first.
python check.py                                        all checks
python check.py scene yaw=35 right=wave phone=158x76x9 write robot_scene.pkl for render.py (also: exploded)"""
import pickle, sys, numpy as np, manifold3d as m3
from base import *
import turret as tu, arms, head as hd
SY, SZ, SEAT, AZ, XS = tu.SY, tu.SZ, tu.SEAT, tu.AZ, tu.XS

def load(t): return m3.Manifold(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
B0, T0, A0, H0 = ({k: load(t) for k, t in pickle.load(open(f + ".pkl", "rb")).items()} for f in ("base", "turret", "arms", "head"))
mir = lambda m: m.mirror((1, 0, 0))
def bx(x0, x1, y0, y1, z0, z1): return m3.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def cylx(y, z, r, x0, x1): return m3.Manifold.cylinder(x1 - x0, r, r, 64).rotate((0, 90, 0)).translate((x0, y, z))
def cylz(x, y, r, z0, z1): return m3.Manifold.cylinder(z1 - z0, r, r, 64).translate((x, y, z0))
def vol(a, b): return (a ^ b).volume()
ARG = dict(a.split("=") for a in sys.argv if "=" in a)
RP, LP, YAW = ARG.get("right", "rest"), ARG.get("left", "rest"), float(ARG.get("yaw", 0))
def turn(m, yaw): return m.rotate((0, 0, yaw)).translate((0, AX, 0))          # upper body frame to the world, counter-clockwise from above

# ---------------------------------------------------------------- parts
wheel = (B0["wheel_rim"] + B0["wheel_tire_TPU"]).translate((WX, YA, ZA))
bar = B0["light_bar"].mirror((0, 0, 1)).rotate((90, 0, 0))
base = {"tub": B0["base_tub"], "battery_door": B0["base_battery_door"], "main_plate": B0["base_main_plate"], "cover": B0["base_cover"], "waist_ring": B0["waist_ring"],
        "fenders": B0["fender_right"] + mir(B0["fender_right"]), "wheels": wheel + mir(wheel),
        "light_bars": bar.translate((LBX, YF, LBZ)) + bar.translate((-LBX, YF, LBZ)), "chest_light": B0["chest_light"].mirror((0, 0, 1)).rotate((90, 0, 0)).translate((0, YF, 71))}
upper = {"floor": T0["turret_floor"], "shell": T0["turret_shell"], "neck": T0["neck"], "keeper": B0["waist_keeper"]}
def phone(l, w, th): return m3.Manifold.batch_hull([m3.Manifold.cylinder(th, 9, 9, 48, True).rotate((90, 0, 0)).translate((sx * (l / 2 - 9), hd.YP - th / 2, sz * (w / 2 - 9))) for sx in (1, -1) for sz in (1, -1)])
def head(th, l=158., w=76., t=9.):    # th > 0 looks up
    size = "slim" if t <= 10 else "case"
    H = {"cradle": H0["head_cradle"], "clamps": hd.corners(H0[f"head_clamp_{size}_right"], l, w), "phone": phone(l, w, t).translate((0, -.02, 0))}
    c = [(sx * hd.SX, sz * (w / 2 - hd.EDGE)) for sx in (1, -1) for sz in (1, -1)]; rod = lambda rr, y0, y1: m3.Manifold.cylinder(y1 - y0, rr, rr, 32).rotate((-90, 0, 0)).translate((0, y0, 0))
    H["clamp_nuts"] = sum(((rod(4.5, hd.YB + .02, hd.YB + 4) + rod(1.5, hd.YC - 3.5, hd.YB + 6)).translate((x, 0, z)) for x, z in c), m3.Manifold())
    return {k: v.rotate((-th, 0, 0)).translate((0, 0, AZ)) for k, v in H.items()}

def arm_servos(up, fore):    # elbow and hand MG90S, in the frame of the upper body
    e = bx(arms.UL - 16.9, arms.UL + 5.9, -6.1, 6.1, arms.X0 + 3.3, arms.X0 + 26) + bx(arms.UL - 21.9, arms.UL + 10.9, -6.1, 6.1, arms.EAR, arms.EAR + 2.5) + m3.Manifold.cylinder(5.6, 5.8, 5.8, 48).translate((arms.UL, 0, arms.X0 + 26))
    z = arms.XC + arms.PV; F = arms.FA
    h = bx(F - 16.9, F + 5.9, -8.8, 13.9, z - 6.1, z + 6.1) + bx(F - 21.9, F + 10.9, -7.1, -4.6, z - 6.1, z + 6.1) + m3.Manifold.cylinder(5.6, 5.8, 5.8, 48).rotate((90, 0, 0)).translate((F, -8.8, z))
    y, zz = arms.elbow(up); return {"elbow_servo": arms.link(e, up, SY, SZ), "hand_servo": arms.link(h, fore, y, zz)}

# ---------------------------------------------------------------- bought parts, simplified
motor = cylx(YA, ZA, 12.5, MOTOR_FACE - 21, MOTOR_FACE - .02) + cylx(YA, ZA, 12.2, MOTOR_FACE - 60.7, MOTOR_FACE - 21) + cylx(YA, ZA, 3.5, MOTOR_FACE - 1, MOTOR_FACE + 2.5) + cylx(YA, ZA, 2, MOTOR_FACE, MOTOR_FACE + 11)
coupler = cylx(YA, ZA, 7., 72.4, 84.7)
caster = cylz(0, CY, 41, 0, 50) + bx(-19, 19, CY - 19, CY + 19, 50, ZS)
bcomp = {"motors": motor + mir(motor), "couplers": coupler + mir(coupler), "caster sweep": caster, "bearing": cylz(0, AX, BRG_R, ZBR, ZR) - cylz(0, AX, BRG_r, ZBR - 1, ZR + 1), "battery 104x27x66": bx(-52, 52, -19, 8, 22.5, 88.5),
         "ESP32-S3 board": bx(-32, 32, -50, -21, 74, 88), "motor drivers": bx(-52, -26, -52, -26, 63, 72) + bx(26, 52, -52, -26, 63, 72), "5 V converter": bx(-22, 22, -73, -52, 60, 73), "charger module": bx(-24, 24, 67, 86, 63, 65)}
tilt_servo = bx(XS - 27.5, XS + 10.5, -10, 10, AZ - 30.5, AZ + 10.2) + bx(XS, XS + 2.5, -10, 10, AZ - 37.4, AZ + 17.2) + cylx(0, AZ, 3, XS + 10, XS + 14) + cylx(0, AZ, 10, XS + 14.6, XS + 16.9)
waist_servo = bx(-10, 10, -30.2, 10.2, ZC, ZC + 37.7) + bx(-10, 10, -37.4, 17.2, EARS0 := ZC + 7.7, EARS0 + 2.5) + cylz(0, 0, 3, ZC - 4, ZC) + cylz(0, 0, 10, HORN_Z - 2.3, HORN_Z - .05)
sh = bx(SEAT - 30.5, SEAT + 10.2, SY - 30.2, SY + 10.2, SZ - 10, SZ + 10) + bx(SEAT - 2.5, SEAT, SY - 37.4, SY + 17.2, SZ - 10, SZ + 10) + cylx(SY, SZ, 3, SEAT + 10, SEAT + 14) + cylx(SY, SZ, 10, SEAT + 14.6, SEAT + 16.8)
conv = bx(11, 35, -36, 18, 98.5, 113.5)
ucomp = {"tilt servo": tilt_servo, "waist servo": waist_servo, "shoulder servos": sh + mir(sh), "6 V converters 54x24x15": conv + mir(conv), "servo driver board": bx(-31.5, 31.5, 19.5, 42.5, 99, 113)}

def side(P, s): return {f"{n}_{s}": m if s == "right" else mir(m) for n, m in P.items()}
def both(rp, lp): return {**side(arms.arm(A0, *arms.POSES[rp]), "right"), **side(arms.arm(A0, *arms.POSES[lp]), "left")}

if "scene" in sys.argv:      # write the assembled robot for render.py instead of checking it
    ex = "exploded" in sys.argv; tilt = float(ARG.get("tilt", 4)); size = [float(v) for v in ARG.get("phone", "158x76x9").split("x")]; S = {}
    DZ = {"battery_door": -45, "tub": -12, "wheels": -12, "rims": -12, "tires": -12, "light_bars": -12, "motors": 10, "main_plate": 20, "cover": 55, "chest_light": 55, "fenders": 55, "bearing": 78, "waist_ring": 92, "caster wheel": -45, "caster fork": -45, "battery": 22}
    UZ = {"keeper": 66, "floor": 118, "waist servo": 140, "neck": 215, "tilt servo": 215, "cradle": 235, "clamps": 235, "phone": 235, "clamp_nuts": 235}
    MAT = {"tub": "dark", "battery_door": "dark", "main_plate": "dark", "waist_ring": "dark", "light_bars": "glow", "chest_light": "glow", "floor": "dark", "neck": "dark", "keeper": "dark", "cradle": "white", "phone": "glass", "clamp_nuts": "metal"}
    def put(n, m, mt, dz=0):
        k = m.translate((0, 0, dz if ex else 0)).to_mesh(); S[n] = (np.array(k.vert_properties[:, :3]), np.array(k.tri_verts), mt)
    for n, m in base.items():
        if n != "wheels": put(n, m, MAT.get(n, "accent"), DZ[n])
    for n, m in {**upper, **both(RP, LP), **head(tilt, *size)}.items():
        if ex and n == "phone": m = m.translate((0, -40, 0))
        put(n, turn(m, YAW), MAT.get(n, next((c for k, c in (("hand", "white"), ("finger", "dark"), ("pads", "rubber")) if k in n), "accent")), UZ.get(n, 165))
    for n, k, mt in (("rims", "wheel_rim", "metal"), ("tires", "wheel_tire_TPU", "rubber")):
        w = B0[k].translate((WX + (25 if ex else 0), YA, ZA)); put(n, w + mir(w), mt, DZ[n])
    sw = cylx(CY + 14, 20, 20, -8, 8)
    put("caster wheel", sw, "rubber", -45); put("caster fork", bx(-11, 11, CY - 14, CY + 16, 24, 48) - bx(-9, 9, CY - 30, CY + 40, 0, 46) + bx(-19, 19, CY - 19, CY + 19, 48, 54), "metal", -45)
    for n, m, dz in (("tilt servo", tilt_servo, 215), ("shoulder servos", ucomp["shoulder servos"], 165), ("waist servo", waist_servo, 140)): put(n, turn(m, YAW), "black", dz)
    if ex: put("motors", bcomp["motors"], "metal", 10); put("battery", bcomp["battery 104x27x66"], "glow", 22); put("bearing", bcomp["bearing"], "metal", 78)
    if RP.startswith(("grab", "lift")):   # a toy block to show the hand at work
        u_, f_, o_ = arms.POSES[RP]; y_, z_ = arms.elbow(u_); g_ = np.radians(f_); r_ = arms.FA + arms.GRIP + 4; c_ = 19. if "big" in RP else 11.
        put("toy", turn(m3.Manifold.cube((2 * c_,) * 3, True).rotate((-f_, 0, 0)).translate((arms.XC, y_ - r_ * np.cos(g_), z_ + r_ * np.sin(g_))), YAW), "toy")
    lift = 235 if ex else 0; back = -40 if ex else 0
    pickle.dump((S, dict(HA=(0, AX, AZ + lift), HT=tilt, YAW=YAW, FY=hd.YP - size[2] - .15 + back)), open("robot_scene.pkl", "wb")); sys.exit()

bad = 0; worst = {}
def report(a, b, v, limit=1., where=""):
    global bad
    if v > limit:
        bad += 1; k = (a, b)
        if v > worst.get(k, (0, ""))[0]: worst[k] = (v, where)
def flush(title):
    print(title, "ok" if not worst else "")
    for (a, b), (v, w) in worst.items(): print("  COLLISION", a, "/", b, round(v, 1), "mm3", w)
    worst.clear()
def pairs(d, skip=()):
    k = list(d)
    for i in range(len(k)):
        for j in range(i):
            if {k[i][:4], k[j][:4]} == {"pads", "fing"} or {k[i], k[j]} in skip: continue    # buttons snap into the fingers
            report(k[i], k[j], vol(d[k[i]], d[k[j]]))
def cross(A, Bd, where="", skip=(), limit=1.):
    for n, m in A.items():
        for q, w in Bd.items():
            if {n, q} not in skip: report(n, q, vol(m, w), limit, where)

U0 = {k: turn(v, 0) for k, v in {**upper, **both("rest", "rest")}.items()}
pairs({**base, **U0}); flush("printed parts against each other")
pairs({**bcomp, **{k: turn(v, 0) for k, v in ucomp.items()}}, [{"motors", "couplers"}]); flush("bought parts against each other")
cross(bcomp, {**base, **U0}, skip=[{"couplers", "wheels"}]); cross({k: turn(v, 0) for k, v in ucomp.items()}, {**base, **U0}); flush("bought parts against printed parts")

# the head: every phone size, every tilt
SIZES = [(l, w, t) for l in hd.LEN for w in hd.WID for t in (7., 9.9, 13.4)]
KNOWN = {"Galaxy S7": (142.4, 69.6, 7.9), "Galaxy S9": (147.7, 68.7, 8.5), "Galaxy S9 with case": (153., 74., 12.), "Galaxy Note 9": (161.9, 76.4, 8.8), "Galaxy A12": (164., 75.8, 8.9), "Redmi Note 8": (158.3, 75.3, 8.4), "Huawei P20": (149.1, 70.8, 7.7), "Poco X3": (165.3, 76.8, 9.4)}
for n, s in KNOWN.items(): assert hd.LEN[0] <= s[0] <= hd.LEN[1] and hd.WID[0] <= s[1] <= hd.WID[1] and s[2] <= hd.THICK["case"], n
fixed = {**upper, "tilt servo": tilt_servo - cylx(0, AZ, 30, XS + 10.4, XS + 30), "shoulder servos": ucomp["shoulder servos"]}
side_arms = both("rest", "rest"); wave_arms = both("wave", "wave")
for s in SIZES + [KNOWN["Galaxy S9"]]:
    h = head(0, *s); pairs(h)
    for th in range(-10, 31, 10): cross(head(th, *s), {**fixed, **side_arms, **{k + " waving": v for k, v in wave_arms.items()}}, f"phone {s} tilt {th}")
flush("head: phones 138-174 x 66-84 mm, up to 13.4 mm thick, tilt -10 to 30")
lips = (hd.corners(H0["head_clamp_slim_right"], 147.7, 68.7) ^ phone(147.7, 68.7, 8.5).translate((0, -2.5, 0))).volume(); print("  positive control, lips in front of an S9:", round(lips), "mm3"); assert lips > 50

# the arms: routes, each step against everything that turns with them and against the base
order = [["rest", "raise", "wave", "raise", "rest"], ["rest", "lift", "reach", "grab", "lift", "drop", "lift", "rest"], ["grab_big", "lift_big", "drop_big"]]
hs = {th: head(th, 174., 84., 13.4) for th in (-10, 0, 15, 30)}
BW = {**base, "caster sweep": caster}
def inner(name, up, fore, f):
    A = arms.arm(A0, up, fore, f); S = arm_servos(up, fore); k = list(A)
    for i in range(len(k)):
        for j in range(i):
            if {k[i][:4], k[j][:4]} != {"pads", "fing"}: report(k[i], k[j], vol(A[k[i]], A[k[j]]), 2., name)
    both_ = {**A, **S}; cross(both_, upper, name); cross(both_, {"shoulder servo": sh}, name, limit=2.)
    for n, m in both_.items():
        for q, w in S.items():
            if q != n: report(n, q, vol(m, w), 2., name)
    for th, h in hs.items(): cross(both_, h, f"{name}, head {th}")
    return both_
def outer(P, yaw): return sum(vol(turn(m, yaw), w) for m in P.values() for w in BW.values())
def clear(P, yaw): return min(turn(m, yaw).bounding_box()[2] for m in P.values()) > 1.5 and outer(P, yaw) < 1.
for o in order:
    for a, b in zip(o, o[1:]):
        for t in np.linspace(0, 1, 7):
            P = inner(f"{a} to {b} {t:.2f}", *(np.array(arms.POSES[a]) * (1 - t) + np.array(arms.POSES[b]) * t))
            if not clear(P, 0): report("arm", "base or floor", 99., where=f"{a} to {b} {t:.2f}")
for f in np.arange(arms.SHUT, arms.OPEN + 1, 1.5): inner(f"fingers {f}", *arms.POSES["reach"][:2], f)
flush("arm routes, looking forwards")

# turning at the waist
Y = range(-90, 91, 5)
for y in Y:
    for n, m in {**{k: v for k, v in upper.items() if k != "keeper"}, "keeper": upper["keeper"]}.items():
        for q, w in {**base, "battery": bcomp["battery 104x27x66"]}.items(): report(n, q, vol(turn(m, y), w), where=f"yaw {y}")
FREE = {}
for p in arms.POSES:
    P = {**arms.arm(A0, *arms.POSES[p]), **arm_servos(*arms.POSES[p][:2])}; ok = [y for y in Y if clear(P, y)]
    lo = hi = 0
    while hi + 5 in ok: hi += 5
    while lo - 5 in ok: lo -= 5
    FREE[p] = (lo, hi)
    if p in ("rest", "raise", "wave", "lift", "lift_big", "drop", "drop_big") and (lo, hi) != (-90, 90): report("turning with the arm in " + p, "base", 99., where=str((lo, hi)))
flush("turning at the waist, -90 to 90")
lo, hi = max(FREE[p][0] for p in ("reach", "grab", "grab_big")), min(FREE[p][1] for p in ("reach", "grab", "grab_big"))
for y in range(lo, hi + 1, 10):          # lowering and lifting while turned
    for t in np.linspace(0, 1, 9):
        for f in (arms.SHUT, 17., arms.OPEN):
            k = np.array(arms.POSES["lift"][:2]) * (1 - t) + np.array(arms.POSES["reach"][:2]) * t
            if not clear({**arms.arm(A0, *k, f), **arm_servos(*k)}, y): report("lowering the arm", "base", 99., where=f"yaw {y} step {t:.2f} fingers {f}")
flush(f"lowering the right arm at waist angles {lo} to {hi}")
print("  right arm may stay in the pose for these waist angles (left arm: mirrored):", {k: v for k, v in FREE.items() if v != (-90, 90)}, "all others -90 to 90")

c1 = vol(head(-40, 174, 84)["phone"], upper["shell"] + upper["neck"]); c2 = vol(motor.translate((4, 0, 0)), base["tub"]); c3 = vol(turn(upper["floor"].translate((2, 0, 0)), 0), bcomp["bearing"])
print("positive controls", round(c1), round(c2), round(c3)); assert min(c1, c2, c3) > 100

# ---------------------------------------------------------------- mass and balance
import trimesh
def centroid(m): k = m.to_mesh(); return trimesh.Trimesh(np.array(k.vert_properties[:, :3]), np.array(k.tri_verts), process=False).center_mass
def item(m, f=.75): return (m.volume() / 1000 * 1.27 * f, centroid(m))
MB = [item(p) for p in base.values()] + [(200, (0, YA, ZA)), (420, (0, -5.5, 55)), (90, (0, CY, 28)), (110, (0, -40, 72)), (40, (0, 10, 60)), (50, (0, AX, 87.5))]
TOY = 50.
def links(up, fore, f, toy):   # right arm in the upper body frame: hand side, upper arm side
    A = arms.arm(A0, up, fore, f); S = arm_servos(up, fore); y, z = arms.elbow(up); g = np.radians(fore); r = arms.FA + arms.GRIP
    return [item(A[n]) for n in A if n != "upper_arm"] + [(14, centroid(S["hand_servo"])), (toy, np.array([arms.XC, y - r * np.cos(g), z + r * np.sin(g)]))], [item(A["upper_arm"]), (14, centroid(S["elbow_servo"]))]
HD = [item(m) for n, m in head(0, 158, 76, 9).items() if n not in ("phone", "clamp_nuts")] + [(220, (0, hd.YP - 5, AZ)), (12, (0, hd.YB, AZ))]
MT = [item(p) for p in upper.values()] + HD + [(55, (0, 0, AZ - 10)), (55, (0, -10, 112)), (110, (0, SY - 10, SZ)), (60, (0, -5, 106)), (30, (0, 30, 105))]
def upper_mass(rp, lp, toy=0.):
    M = list(MT)
    for p, s in ((rp, 1), (lp, -1)):
        a, b = links(*({**arms.POSES, "stretched": (0, 0, 6.)}[p]), toy); M += [(g, np.array([s * c[0], c[1], c[2]])) for g, c in a + b if g]
    return M
def total(M): m = sum(g for g, _ in M); return m, sum(g * np.array(c, float) for g, c in M) / m
def balance(rp, lp, yaw, toy=0.):
    c_, s_ = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    m, c = total(MB + [(g, (c_ * v[0] - s_ * v[1], s_ * v[0] + c_ * v[1] + AX, v[2])) for g, v in upper_mass(rp, lp, toy)])
    b = CY - YA; h = WX + WW / 2; s = (CY - c[1]) / b * h                # support: two wheels in front, caster behind
    return m, c, (c[1] - YA) / c[2], (CY - c[1]) / c[2], (s - abs(c[0])) * b / np.hypot(h, b) / c[2], (CY - c[1]) / b
m, c, fw, bk, sd, share = balance("rest", "rest", 0); print("mass g", round(m), "centre of gravity", c.round(1), "on driven wheels %", round(share * 100))
print("tipping limits in g: forwards %.2f backwards %.2f sideways %.2f" % (fw, bk, sd))
for n, (r_, l_, y_, t_) in {"both arms stretched forwards, a toy in each": ("stretched", "stretched", 0, TOY), "the same, turned 45": ("stretched", "stretched", 45, TOY), "the same, turned 90": ("stretched", "stretched", 90, TOY), "one arm picking up": ("reach", "rest", 0, TOY), "carrying, turned 90": ("lift", "lift", 90, TOY)}.items():
    v = balance(r_, l_, y_, t_); print("   %-45s forwards %.2f backwards %.2f sideways %.2f" % (n, *v[2:5]))
mu, cu = total(upper_mass("stretched", "stretched", TOY)); print("upper body g", round(mu), "centre", cu.round(1), "-> moment on the waist bearing N.m", round(mu / 1000 * 9.81 * np.hypot(cu[0], cu[1]) / 1000, 2))
I = sum(g / 1000 * ((c[0] ** 2 + c[1] ** 2) / 1e6) for g, c in upper_mass("stretched", "stretched", TOY)); print("waist: inertia kg.m2", round(I, 4), "-> kgf.cm to reach 60 deg/s in 0.3 s:", round(I * np.radians(60) / .3 / .0981, 2), "(MG996R about 9)")
mh, ch = total(HD); print("head g", round(mh), "torque on the tilt servo kgf.cm", round(mh / 1000 * np.hypot(ch[1], ch[2] - AZ) / 10, 2))
print("arm torque kgf.cm (shoulder MG996R about 9, elbow MG90S about 1.8):")
for n, p in {**arms.POSES, "stretched": (0, 0, 6.)}.items():
    a, b = links(*p, TOY); y, z = arms.elbow(p[0]); print("   %-10s shoulder %.2f  elbow %.2f" % (n, sum(g * (SY - c[1]) for g, c in a + b) / 1e4, sum(g * (y - c[1]) for g, c in a) / 1e4))
def opening(f, u): return 2 * (arms.PV + u * np.sin(np.radians(f)) - 5.1 * np.cos(np.radians(f)))
print("hand opening mm at the grip", round(opening(arms.OPEN, arms.GRIP)), "at the tip", round(opening(arms.OPEN, arms.TIP - 1)))
R0 = [turn(m, 0) for m in arms.arm(A0, *arms.POSES["reach"]).values()]; print("reach: lowest point", round(min(m.bounding_box()[2] for m in R0), 1), "mm above the floor,", round(YF - min(m.bounding_box()[1] for m in R0)), "mm ahead of the body; width with open hands", round(2 * max(m.bounding_box()[3] for m in R0)))
D0 = arms.arm(A0, *arms.POSES["drop"]); print("drop: fingers", round(min(m.bounding_box()[2] for n, m in D0.items() if "finger" in n)), "mm above the floor; height of the robot", round(max(m.bounding_box()[5] for m in head(0).values())))
print("rest: width", round(2 * max(m.bounding_box()[3] for m in both("rest", "rest").values())))
a = np.degrees(np.arctan2(-CN[1], -CN[0])); gap = CP[1] / -CN[1] * -CN[0]; print("stair sensors see the floor", round(YA - (CP[0] - gap)), "mm ahead of the axle, measured distance", round(CP[1] / -CN[1]), "mm")
print("RESULT:", "all clear" if not bad else f"{bad} problems"); sys.exit(bool(bad))
