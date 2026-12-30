"""The assembled robot: printed parts, simplified bought parts, masses. Run base.py, turret.py, arms.py and head.py first."""
import pickle, os, numpy as np, manifold3d as m3
from base import *
import turret as tu, arms, head as hd
SY, SZ, SEAT, AZ, XS = tu.SY, tu.SZ, tu.SEAT, tu.AZ, tu.XS

def load(t): return m3.Manifold(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
B0, T0, A0, H0 = ({k: load(t) for k, t in pickle.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f + ".pkl"), "rb")).items()} for f in ("base", "turret", "arms", "head"))
mir = lambda m: m.mirror((1, 0, 0))
def bx(x0, x1, y0, y1, z0, z1): return m3.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def cylx(y, z, r, x0, x1): return m3.Manifold.cylinder(x1 - x0, r, r, 64).rotate((0, 90, 0)).translate((x0, y, z))
def cylz(x, y, r, z0, z1): return m3.Manifold.cylinder(z1 - z0, r, r, 64).translate((x, y, z0))
def vol(a, b): return (a ^ b).volume()
def turn(m, yaw): return m.rotate((0, 0, yaw)).translate((0, AX, 0))          # upper body frame to the world, counter-clockwise from above

# ---------------------------------------------------------------- parts
wheel = (B0["wheel_rim"] + B0["wheel_tire_TPU"]).translate((WX, YA, ZA))
bar = B0["light_bar"].mirror((0, 0, 1)).rotate((90, 0, 0))
base = {"tub": B0["base_tub"], "battery_door": B0["base_battery_door"], "main_plate": B0["base_main_plate"], "cover": B0["base_cover"], "waist_ring": B0["waist_ring"],
        "fenders": B0["fender_left"] + mir(B0["fender_left"]), "wheels": wheel + mir(wheel),
        "rear_fork": B0["rear_fork"], "foot_pods": B0["foot_pod_left"] + mir(B0["foot_pod_left"]),
        "light_bars": bar.translate((LBX, YF, LBZ)) + bar.translate((-LBX, YF, LBZ)), "chest_light": B0["chest_light"].mirror((0, 0, 1)).rotate((90, 0, 0)).translate((0, YF, 71))}
def feet(deg):         # both charging feet: 0 hanging down on the contacts, 90 folded away
    f = B0["charge_foot_left"].rotate((-deg, 0, 0)).translate((0, FY, FZ)); return f + mir(f)
FOLDED, DOWN = 90., 0.
upper = {"floor": T0["turret_floor"], "shell": T0["turret_shell"], "neck": T0["neck"], "keeper": B0["waist_keeper"]}
def phone(l, w, th): return m3.Manifold.batch_hull([m3.Manifold.cylinder(th, 9, 9, 48, True).rotate((90, 0, 0)).translate((sx * (l / 2 - 9), hd.YP - th / 2, sz * (w / 2 - 9))) for sx in (1, -1) for sz in (1, -1)])
def head(th, l=158., w=76., t=9.):    # th > 0 looks up
    size = "slim" if t <= 10 else "case"
    H = {"cradle": H0["head_cradle"], "clamps": hd.corners(H0[f"head_clamp_{size}_left"], l, w), "phone": phone(l, w, t).translate((0, -.02, 0))}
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
rear_wheel = cylx(CY, CZ, CR, -CW / 2, CW / 2) - cylx(CY, CZ, 6, -20, 20)
fe = lambda x0, x1, a0, a1, w: bx(x0, x1, FY - w, FY + w, FZ + a0, FZ + a1)
foot_servo = fe(FS - 22.7, FS, -5.9, 16.9, 6.1) + fe(FS - 21.2, FS - 18.72, -10.9, 21.9, 6.1) + cylx(FY, FZ, 5.8, FS - 28.3, FS - 22.7)
bcomp = {"motors": motor + mir(motor), "couplers": coupler + mir(coupler), "rear wheel": rear_wheel, "foot servos": foot_servo + mir(foot_servo), "bearing": cylz(0, AX, BRG_R, ZBR, ZR) - cylz(0, AX, BRG_r, ZBR - 1, ZR + 1), "battery 104x27x66": bx(-52, 52, -19, 8, 22.5, 88.5),
         "ESP32-S3 board": bx(-32, 32, -50, -21, 74, 88), "motor drivers": bx(-52, -26, -52, -26, 63, 72) + bx(26, 52, -52, -26, 63, 72), "5 V converter": bx(-22, 22, -73, -52, 60, 73), "charger module 48x19x12": bx(-24, 24, 68, 87, 60, 72), "phone charger 5 V 45x22x14": bx(-22, 22, 16, 38, 60, 74), "dust sensor 38x35x12": bx(25.5, 60.5, 40.5, 78.5, 60.5, 72.5)}
_side = cylx(*MIC, 7., 65, 68.9) + cylx(*PIR, 5., 57, 73) + bx(57, 60, PIR[0] - 5, PIR[0] + 5, PIR[1] - 5, PIR[1] + 5)
bcomp["microphones and heat sensors"] = _side + mir(_side) + m3.Manifold.cylinder(12, 5, 5, 48).rotate((-90, 0, 0)).translate((PIR_REAR[0], 82.9, PIR_REAR[1]))
tilt_servo = bx(XS - 27.5, XS + 10.5, -10, 10, AZ - 30.5, AZ + 10.2) + bx(XS, XS + 2.5, -10, 10, AZ - 37.4, AZ + 17.2) + cylx(0, AZ, 3, XS + 10, XS + 14) + cylx(0, AZ, 10, XS + 14.6, XS + 16.9)
waist_servo = bx(-10, 10, -30.2, 10.2, ZC, ZC + 37.7) + bx(-10, 10, -37.4, 17.2, EARS0 := ZC + 7.7, EARS0 + 2.5) + cylz(0, 0, 3, ZC - 4, ZC) + cylz(0, 0, 10, HORN_Z - 2.3, HORN_Z - .05)
sbody = bx(SEAT - 30., SEAT + tu.TOP, SY - 30.2, SY + 10.2, SZ - 10, SZ + 10) + bx(SEAT - 2.5, SEAT, SY - 37.4, SY + 17.2, SZ - 10, SZ + 10) + cylx(SY, SZ, 3, SEAT + tu.TOP - .5, SEAT + 12.2)     # without its horn
sh = sbody + cylx(SY, SZ, 10, arms.HORN + .1, arms.HORN + 2.3)
conv = bx(11.5, 34.5, -36, 18, 98.5, 116.5)
ucomp = {"tilt servo": tilt_servo, "waist servo": waist_servo, "shoulder servos": sh + mir(sh), "6 V converters 54x23x18": conv + mir(conv), "servo driver board 62.5x25.4": bx(-31.3, 31.3, 20, 45.4, 99, 113)}

def side(P, s): return {f"{n}_{s}": m if s == "left" else mir(m) for n, m in P.items()}
def both(rp, lp): return {**side(arms.arm(A0, *arms.POSES[rp]), "left"), **side(arms.arm(A0, *arms.POSES[lp]), "right")}


# ---------------------------------------------------------------- masses in grams
import trimesh
def centroid(m): k = m.to_mesh(); return trimesh.Trimesh(np.array(k.vert_properties[:, :3]), np.array(k.tri_verts), process=False).center_mass
def item(m, f=.75): return (m.volume() / 1000 * 1.27 * f, centroid(m))
def _mb(): return [item(p) for p in base.values()] + [(200, (0, YA, ZA)), (420, (0, -5.5, 55)), (77, (0, CY, CZ)), (28, (0, FY, FZ + 5)), item(feet(FOLDED)), (110, (0, -40, 72)), (40, (0, 10, 60)), (50, (0, AX, 87.5))]
MB = _mb()
TOY = 50.
def links(up, fore, f, toy):   # left arm in the upper body frame: hand side, upper arm side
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
    b = CY - YA; h = WX + WW / 2; z = c[2] - FLOOR; s = (CY - c[1]) / b * h                # support: two wheels in front, the omni wheel behind
    return m, c, (c[1] - YA) / z, (CY - c[1]) / z, (s - abs(c[0])) * b / np.hypot(h, b) / z, (CY - c[1]) / b

# ---------------------------------------------------------------- the charging dock of a Roborock S5 Max (CDZ11RR / CDZ12RR)
# Measured from photographs with a ruler, about +-2 mm. Local axes: y = 0 is the line of the two contacts, +y towards its back.
DOCK = dict(contact_x=40., contact_z=14., deck=10., width=120., tip=-52., channel=25., channel_end=29., face=49., back=99., body_w=130., height=98.)
def dock_solid():
    D = DOCK; hw = D["width"] / 2; hull = lambda pts: m3.Manifold.hull_points(np.array(pts, float))
    wing = hull([(x, y, z) for x in (D["channel"] + 4, hw) for y, z in ((-34, 0), (-34, 1.5), (-14, D["deck"]), (D["face"] + 6, D["deck"]), (D["face"] + 6, 0))])
    base = m3.Manifold.cylinder(2.5, 75, 75, 96).translate((0, 23, 0)) ^ bx(-hw, hw, D["tip"], D["face"] + 6, 0, 2.5)
    end = bx(-hw, hw, D["channel_end"] + 3, D["face"] + 6, 0, D["deck"]); r = (D["back"] - D["face"]) / 2; yc = D["face"] + r
    body = m3.Manifold.batch_hull([cylz(s * (D["body_w"] / 2 - r), yc, r, 0, D["height"]) for s in (1, -1)])
    return wing + mir(wing) + base + end + body
def dock_contacts(press=0.): return sum((bx(s * 40 - 2.4, s * 40 + 2.4, -6, 6, DOCK["deck"] - 2, DOCK["contact_z"] - press) for s in (1, -1)), m3.Manifold())
