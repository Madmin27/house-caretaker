"""Fit, head travel and balance checks for the whole robot. Run head.py and body.py first."""
import pickle, sys, numpy as np, manifold3d as m3
from body import *

def load(t): return m3.Manifold(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
B0 = {k: load(t) for k, t in pickle.load(open("body.pkl", "rb")).items()}
H0 = {k: load(t) for k, t in pickle.load(open("head.pkl", "rb")).items()}
mir = lambda m: m.mirror((1, 0, 0))
def bx(x0, x1, y0, y1, z0, z1): return m3.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def cylx(y, z, r, x0, x1): return m3.Manifold.cylinder(x1 - x0, r, r, 64).rotate((0, 90, 0)).translate((x0, y, z))
def cylz(x, y, r, z0, z1): return m3.Manifold.cylinder(z1 - z0, r, r, 64).translate((x, y, z0))

# arms: (upper arm angle, forearm angle) in the y-z plane, degrees; 0 points to the front, 90 up
POSE = {"right": (-122., 38.), "left": (-122., 62.)}
def arm(which):
    a, b = POSE[which]
    to = lambda m, ang, x, y, z: m.transform(np.array([[0, 0, 1, x], [-np.cos(np.radians(ang)), np.sin(np.radians(ang)), 0, y], [np.sin(np.radians(ang)), np.cos(np.radians(ang)), 0, z]]))
    u = to(B0["arm_upper"], a, 75., SY, SZ); ey, ez = SY - AL * np.cos(np.radians(a)), SZ + AL * np.sin(np.radians(a))
    f = to(B0["arm_forearm"], b, 75. + AT + .4, ey, ez)
    return (u, f) if which == "right" else (mir(u), mir(f))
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
    u, f = arm(s); parts["upper_arm_" + s] = u; parts["forearm_" + s] = f

motor = cylx(YA, ZA, 12.5, MOTOR_FACE - 21, MOTOR_FACE - .02) + cylx(YA, ZA, 12.2, MOTOR_FACE - 60.7, MOTOR_FACE - 21) + cylx(YA, ZA, 3.5, MOTOR_FACE - 1, MOTOR_FACE + 2.5) + cylx(YA, ZA, 2, MOTOR_FACE, MOTOR_FACE + 11)
coupler = cylx(YA, ZA, 7., 72.4, 84.7)
boards = {"battery 104x27x66": bx(-52, 52, -19, 8, 22.5, 88.5), "ESP32-S3 board": bx(-32, 32, 36, 65, 64, 78), "motor drivers": bx(-52, -26, -52, -26, 63, 72) + bx(26, 52, -52, -26, 63, 72),
          "5 V converter": bx(-22, 22, -60, -36, 63, 78), "charger module": bx(-24, 24, 67, 86, 63, 65)}
servo = bx(-16.5, XS + 10.5, AY - 10, AY + 10, AZ - 30.5, AZ + 10.2) + bx(XS, XS + 2.5, AY - 10, AY + 10, AZ - 37.4, AZ + 17.2) + cylx(AY, AZ, 10, XS + 10, XS + 16.9)
caster = cylz(0, CY, 41, 0, 50) + bx(-19, 19, CY - 19, CY + 19, 50, ZS)
comp = {"motors": motor + mir(motor), "couplers": coupler + mir(coupler), "servo": servo, "caster sweep": caster, **boards}

if "scene" in sys.argv:      # write the assembled robot for render.py instead of checking it
    tilt = 6; ex = "exploded" in sys.argv; S = {}
    MAT = {"tub": "dark", "battery_door": "dark", "main_plate": "dark", "torso": "accent", "neck": "dark", "fenders": "accent", "light_bars": "glow", "chest_light": "glow",
           "front_bezel": "black", "rear_shell": "white", "ears": "accent", "light_rings": "glow"}
    LIFT = {"battery_door": -45, "tub": -12, "wheels": -12, "light_bars": -12, "main_plate": 22, "torso": 60, "chest_light": 60, "fenders": 60, "neck": 95} if ex else {}
    def put(n, m, mt):
        k = m.translate((0, 0, LIFT.get(n, 125 if ex and n in HEAD else 60 if ex and "arm" in n else 0))).to_mesh(); S[n] = (np.array(k.vert_properties[:, :3]), np.array(k.tri_verts), mt)
    HEAD = head(tilt)
    HEAD["phone"] = (bx(-74, 74, -8, 0, -34, 34)).translate((0, -36, 0)).rotate((-tilt, 0, 0)).translate((0, AY, AZ))
    for n, m in {**parts, **HEAD}.items():
        if n != "wheels": put(n, m, MAT.get(n, "glass" if n == "phone" else "white" if "forearm" in n else "accent"))
    LIFT["rims"] = LIFT["tires"] = LIFT.get("wheels", 0)
    for n, k, mt in (("rims", "wheel_rim", "metal"), ("tires", "wheel_tire_TPU", "rubber")):
        w = B0[k].translate((WX + (25 if ex else 0), YA, ZA)); put(n, w + mir(w), mt)
    sw = lambda y, z: cylx(y, z, 20, -8, 8); D = -45 if ex else 0       # bought parts, simplified
    for n, m, mt, dz in (("caster wheel", sw(CY + 14, 20), "rubber", D), ("caster fork", bx(-11, 11, CY - 14, CY + 16, 24, 48) - bx(-9, 9, CY - 30, CY + 40, 0, 46) + bx(-19, 19, CY - 19, CY + 19, 48, 54), "metal", D),
                         ("servo", servo, "black", 125 if ex else 0), ("battery", boards["battery 104x27x66"], "glow", 22)) + ((("motors", comp["motors"], "metal", 12),) if ex else ()):
        if n == "battery" and not ex: continue
        LIFT[n] = dz; put(n, m, mt)
    pickle.dump((S, dict(HA=(0, AY, AZ + (125 if ex else 0)), HT=tilt, FACE=(0, 0, 0))), open("robot_scene.pkl", "wb")); sys.exit()

bad = 0
def report(a, b, v, limit=1.):
    global bad
    if v > limit: bad += 1; print("  COLLISION", a, "/", b, round(v, 1), "mm3")
def pairs(d):
    k = list(d)
    for i in range(len(k)):
        for j in range(i): report(k[i], k[j], (d[k[i]] ^ d[k[j]]).volume())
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
m = sum(g for g, _, _ in M); c = sum(g * v for g, v, _ in M) / m; base = CY - YA; front = (CY - c[1]) / base; half = WX + WW / 2
side = front * half * base / np.hypot(half, base)
print("mass g", round(m), "printed g", round(sum(g for g, _, n in M if n in parts or n == "head") - 200), "centre of gravity", c.round(1), "on driven wheels %", round(front * 100))
print("tipping limit in g: forwards", round((c[1] - YA) / c[2], 2), "backwards", round((CY - c[1]) / c[2], 2), "sideways", round(side / c[2], 2), "| static angle forwards", round(np.degrees(np.arctan((c[1] - YA) / c[2]))), "deg")
h = [(g, v) for g, v, n in M if n == "head"]; mh = sum(g for g, _ in h); ch = sum(g * v for g, v in h) / mh - np.array([0, AY, AZ])
print("head g", round(mh), "torque at the servo kgf.cm", round(mh / 1000 * np.hypot(ch[1], ch[2]) / 10, 2), "(MG996R: about 9)")
a = np.degrees(np.arctan2(-CN[1], -CN[0])); gap = CP[1] / -CN[1] * -CN[0]
print("stair sensors see the floor", round(YA - (CP[0] - gap)), "mm ahead of the axle, measured distance", round(CP[1] / -CN[1]), "mm, tilted", round(a), "deg down")
print("RESULT:", "all clear" if not bad else f"{bad} problems"); sys.exit(bool(bad))
