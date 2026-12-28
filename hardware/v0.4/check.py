"""Fit, movement, load and balance checks for the whole robot. Run base.py, turret.py, arms.py and head.py first.
python check.py                                        all checks
python check.py scene yaw=35 left=wave phone=158x76x9 write robot_scene.pkl for render.py (also: exploded)"""
import pickle, sys, numpy as np, manifold3d as m3
from model import *
ARG = dict(a.split("=") for a in sys.argv if "=" in a)
RP, LP, YAW = ARG.get("left", "rest"), ARG.get("right", "rest"), float(ARG.get("yaw", 0))

if "scene" in sys.argv:      # write the assembled robot for render.py instead of checking it
    ex = "exploded" in sys.argv; tilt = float(ARG.get("tilt", 4)); size = [float(v) for v in ARG.get("phone", "158x76x9").split("x")]; S = {}
    DZ = {"charge_feet": -30, "battery_door": -45, "tub": -12, "wheels": -12, "rims": -12, "tires": -12, "light_bars": -12, "motors": 10, "main_plate": 20, "cover": 55, "chest_light": 55, "fenders": 55, "bearing": 78, "waist_ring": 92, "caster wheel": -45, "caster fork": -45, "battery": 22}
    UZ = {"keeper": 66, "floor": 118, "waist servo": 140, "neck": 215, "tilt servo": 215, "cradle": 235, "clamps": 235, "phone": 235, "clamp_nuts": 235}
    MAT = {"tub": "dark", "battery_door": "dark", "main_plate": "dark", "waist_ring": "dark", "charge_feet": "dark", "light_bars": "glow", "chest_light": "glow", "floor": "dark", "neck": "dark", "keeper": "dark", "cradle": "white", "phone": "glass", "clamp_nuts": "metal"}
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
cross(bcomp, {**base, **U0}, skip=[{"couplers", "wheels"}, {"bearing", "floor"}]); report("bearing", "floor", vol(bcomp["bearing"], U0["floor"]), 6.)      # they touch; cross({k: turn(v, 0) for k, v in ucomp.items()}, {**base, **U0}); flush("bought parts against printed parts")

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
lips = (hd.corners(H0["head_clamp_slim_left"], 147.7, 68.7) ^ phone(147.7, 68.7, 8.5).translate((0, -2.5, 0))).volume(); print("  positive control, lips in front of an S9:", round(lips), "mm3"); assert lips > 50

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
flush(f"lowering the left arm at waist angles {lo} to {hi}")
print("  left arm may stay in the pose for these waist angles (right arm: mirrored):", {k: v for k, v in FREE.items() if v != (-90, 90)}, "all others -90 to 90")

c1 = vol(head(-40, 174, 84)["phone"], upper["shell"] + upper["neck"]); c2 = vol(motor.translate((4, 0, 0)), base["tub"]); c3 = vol(turn(upper["floor"].translate((2, 0, 0)), 0), bcomp["bearing"])
print("positive controls", round(c1), round(c2), round(c3)); assert min(c1, c2, c3) > 100

# ---------------------------------------------------------------- mass and balance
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
dk, ct = dock_solid(), dock_contacts(); rest = {k: v for k, v in {**base, "caster": cylz(0, CY - 14, 20, 0, 40) ^ cylx(CY - 14, 20, 20, -8, 8)}.items() if k != "charge_feet"}; up0 = {k: turn(v, 0) for k, v in {**upper, **both("rest", "rest")}.items()}
for yc in (PAD_Y - 3, PAD_Y, PAD_Y + 4):      # y of the dock contacts in the frame of the robot. The caster stands on the 2.5 mm floor of the channel; the feet bend upwards and are checked by touch only
    D_ = dk.translate((0, yc, -2.55)); cross({**rest, **up0}, {"dock": D_}, f"contacts at y {yc:.0f}")
    lift = next(h for h in np.arange(0, 12, .25) if vol(base["charge_feet"].translate((0, 0, h)), ct.translate((0, yc, -2.2))) < .05); touch = sorted((base["charge_feet"].translate((0, 0, lift - .5)) ^ ct.translate((0, yc, -2.2))).decompose(), key=lambda m: m.bounding_box()[0])
    print(f"on the dock, contacts at y {yc:.0f}: pads bent up by {lift:.1f} mm, touching {len(touch)} contacts, dock face {yc + DOCK['face'] - 96:.0f} mm behind the body")
    if len(touch) != 2 or not 3 < lift < 8: report("charging pads", "dock contacts", 99., where=f"y {yc}")
flush("on the charging dock")
t = np.radians(NOSE_TILT); print("stair sensors see the floor", round(YA - (NOSE[1] - NOSE[2] * np.tan(t))), "mm ahead of each wheel axle, measured distance", round(NOSE[2] / np.cos(t)), "mm")
print("RESULT:", "all clear" if not bad else f"{bad} problems"); sys.exit(bool(bad))
