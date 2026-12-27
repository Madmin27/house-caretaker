# Body v0.3, real dimensions in mm. World axes: x right, -y front, z up, z=0 is the floor.
# Everything below the head. Run this file to write stl/ and body.pkl; run check_body.py for the fit checks.
from sdf import *
import numpy as np

HX = 72.                      # body half width
YF, YR = -84., 94.            # body front and rear
R = 18.                       # vertical edge radius
ZB, ZS, TS = 20., 54., 4.     # tub bottom, split plane, main plate thickness
ZP = ZS + TS                  # top of the main plate
ZT = 114.                     # flat top of the torso, neck base
YA, ZA, RW = -35., 40., 40.   # wheel axle and wheel radius
WX, WW = 75., 22.             # inner face of the wheel, wheel width
AY, AZ = 20., 168.            # head tilt pivot
CY = 68.                      # caster swivel axis
SY, SZ = 50., 90.             # shoulder pivot
W = 3.                        # wall
MOTOR_FACE = 69.              # gearbox face, against the tub side wall

SCREWS_THROUGH = [(60., -60.), (61., 18.)]   # M3x16 from below: tub + plate + torso
SCREWS_REAR = [(52., 78.)]                   # M3x12 from below: plate + torso
NECK_SCREWS = [(28., 12.), (28., 37.)]        # M3x12 from above: neck + torso
FENDER_SCREWS = [(-48., 92.), (-22., 92.)]   # (y, z), M3x12 from inside the torso
BATT = (55., -21., 11.)                      # battery opening: half length, y0, y1
LBX, LBZ = 33.5, 48.5                                   # light bar centre
CLIFF_X = 33.                                # stair sensors


# ---------------------------------------------------------------- helpers
def slab(v, a, b): return np.maximum(a - v, v - b)
def mx(*a):
    m = a[0]
    for k in a[1:]: m = np.maximum(m, k)
    return m
def cut(d, *a):
    for k in a: d = np.maximum(d, -k)
    return d
def B(q, x0, x1, y0, y1, z0, z1): return mx(slab(q.x, x0, x1), slab(q.y, y0, y1), slab(q.z, z0, z1))
def Z(q, x, y, r, z0, z1): return np.maximum(L(q.x - x, q.y - y) - r, slab(q.z, z0, z1))
def X(q, y, z, r, x0, x1): return np.maximum(L(q.y - y, q.z - z) - r, slab(q.x, x0, x1))
def Y(q, x, z, r, y0, y1): return np.maximum(L(q.x - x, q.z - z) - r, slab(q.y, y0, y1))
def rrect(a, b, ha, hb, r):   # 2D rounded rectangle
    u, v = np.abs(a) - ha + r, np.abs(b) - hb + r
    return L(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0) - r
def outline(q, off=0.):       # plan view of the body
    return rrect(q.x, q.y - (YF + YR) / 2, HX, (YR - YF) / 2, R) + off
def rounded(d2, dz, r):       # extrusion with a rounded edge
    a, b = d2 + r, dz + r
    return L(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r
def convex(a, b, pts):        # convex polygon, counter-clockwise points in the (a, b) plane
    d = -1e3
    for (a0, b0), (a1, b1) in zip(pts, pts[1:] + pts[:1]):
        n = np.hypot(a1 - a0, b1 - b0); d = np.maximum(d, ((a - a0) * (b1 - b0) - (b - b0) * (a1 - a0)) / n)
    return d
def slot(a, b, half, r): return L(np.maximum(np.abs(a) - half, 0), b) - r

# ---------------------------------------------------------------- 1 tub
CN = np.array([-22., -20.]) / np.hypot(22, 20)      # normal of the front chamfer (y, z)
CP = (-72., 31.)                                    # its centre; the stair sensors look along the normal
def chamfer(q): return (q.y - CP[0]) * CN[0] + (q.z - CP[1]) * CN[1]
def on_chamfer(q):                                  # local frame: x across, u up the chamfer, w outwards
    y, z = q.y - CP[0], q.z - CP[1]
    return P(q.x, -CN[1] * y + CN[0] * z, CN[0] * y + CN[1] * z)
def tub_solid(q, off=0.):
    d = rounded(outline(q, off), ZB + off - q.z, 8.)
    return si(d, chamfer(q) + off, 5.)
def tub(p):
    q = p.ab(); o = np.maximum(tub_solid(q), slab(q.z, 0, ZS)); o = np.maximum(o, q.y - 26)
    d = cut(o, np.maximum(tub_solid(q, W), q.y - 23))
    add = [B(q, 12, 15, -52, -22, ZB + 1, ZA), B(q, 38, 41, -52, -22, ZB + 1, ZA),      # motor saddles
           B(q, 0, 57, 11.6, 14, ZB + 1, ZS),                                            # battery guide
           B(q, -1, 13, -82, -78.5, 41, ZS)]                                             # flat pad for the front sensor
    for x, y in SCREWS_THROUGH: add += [Z(q, x, y, 5.4, ZB + .5, ZS), B(q, x, HX, y - 1.5, y + 1.5, ZB + 6, ZS)]
    add += [Z(q, 61, -5, 4.6, ZB + 1, 34)]
    d = U(d, np.maximum(U(*add), np.maximum(tub_solid(q), q.y - 26)))
    d = cut(d, X(q, YA, ZA, 12.75, -1, MOTOR_FACE), X(q, YA, ZA, 4.2, 60, 80))
    for s in (-8.5, 8.5): d = cut(d, X(q, YA + s, ZA, 1.7, 60, 80))
    d = cut(d, B(q, -1, BATT[0], BATT[1] + .5, BATT[2] - .5, 10, 34), Z(q, 61, -5, 1.25, 10, 32))
    for x, y in SCREWS_THROUGH: d = cut(d, Z(q, x, y, 3.3, 10, ZS - 4), Z(q, x, y, 1.7, 10, 60))
    # front: distance sensor in the middle, a light bar on each side
    d = cut(d, np.maximum(rrect(q.x, q.z - LBZ, 6, 3.5, 1), slab(q.y, -95, -76)), Y(q, 10, LBZ, .9, -82.5, -70))
    d = cut(d, np.maximum(rrect(q.x - LBX, q.z - LBZ, 18.7, 3.5, 3), slab(q.y, -95, -76)), np.maximum(rrect(q.x - LBX, q.z - LBZ, 19.9, 3.4, 2.2), slab(q.y, -80.95, -76)))
    c = on_chamfer(q)                                                                      # stair sensors
    d = cut(d, np.maximum(rrect(c.x - CLIFF_X, c.y, 5.5, 3, 1), np.abs(c.z) - 12))
    return cut(d, np.maximum(L(np.abs(c.x - CLIFF_X) - 10, c.y) - .9, slab(c.z, -12, -.9)))

# ---------------------------------------------------------------- 2 battery door
def battery_door(p):
    q = p.ab(); d = np.maximum(rrect(q.x, q.y + 5, 67, 21, 6), slab(q.z, ZB - 2.6, ZB))
    d = U(d, cut(B(q, -1, BATT[0] - .4, BATT[1] + .9, BATT[2] - .9, ZB - .1, ZB + 2.4), B(q, -1, BATT[0] - 2.4, BATT[1] + 2.9, BATT[2] - 2.9, ZB - .2, ZB + 3)))
    d = cut(d, Z(q, 61, -5, 1.7, 10, 30))
    for x in (0, 13, 26, 39): d = cut(d, np.maximum(slot(q.y + 5, q.x - x, 9, 1.7), slab(q.z, 10, 30)))
    return d

# ---------------------------------------------------------------- 3 main plate
def main_plate(p):
    q = p.ab(); d = np.maximum(outline(q), slab(q.z, ZS, ZP))
    d = U(d, np.maximum(np.maximum(np.abs(q.x - 58.5) - 1.5, slab(q.y, -46, 10)), slab(q.z, ZP - .1, ZP + 5)),        # stiffeners
          np.maximum(np.maximum(np.abs(q.x) - 55, np.abs(q.y - 14.2) - 1.4), slab(q.z, ZP - .1, ZP + 5)))
    d = cut(d, B(q, -1, BATT[0], BATT[1], BATT[2], 40, 80))
    for x, y in SCREWS_THROUGH + SCREWS_REAR: d = cut(d, Z(q, x, y, 1.7, 40, 80))
    for x, y in ((28, -62), (30, 27)): d = cut(d, np.maximum(rrect(q.x - x, q.y - y, 8, 5, 3), slab(q.z, 40, 80)))    # cables
    for a in (45, 135):                                                                                                  # caster
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); y = p.y - CY; u, v = c * p.x + s * y, -s * p.x + c * y
        d = cut(d, np.maximum(slot(np.abs(u) - 19, v, 5, 2.2), slab(p.z, 40, 80)))
    for x in (10, 34, 48):                                                                                               # cable-tie slots
        for y in (-74, -50, -30, 44, 64, 84):
            if abs(y - CY) < 25 and x < 40 or (x, y) == (48, 84): continue
            d = cut(d, np.maximum(slot(q.y - y, q.x - x, 2, 1.3), slab(q.z, 40, 80)))
    return d

# ---------------------------------------------------------------- 4 torso
def torso_solid(q, off=0.):
    d = rounded(outline(q, off), q.z - ZT + off, 10.)
    d = si(d, ell(P(q.x, q.y - 8, q.z - 50), 102 - off, 150 - off, 68 - off), 8.)
    n = np.hypot(64, 26); return si(d, (-26 * (q.y + 84) + 64 * (q.z - 86.5)) / n + off, 12.)
def torso(p):
    q = p.ab(); o = np.maximum(torso_solid(q), ZP - q.z)
    o = su(o, X(q, SY, SZ, 13.5, 60, 74.5), 2.)                                        # shoulder pads
    d = cut(o, torso_solid(q, W))
    d = U(d, np.maximum(rrect(p.x, p.y - AY - 4.5, 36, 20.5, 7), slab(p.z, ZT - 5, ZT)))       # flat seat for the neck
    add = []
    for x, y in SCREWS_THROUGH + SCREWS_REAR:                                        # 45 degree gussets, so they print upside down
        add += [mx(U(L(q.x - x, q.y - y) - 5., np.maximum(slab(q.x, x, HX), np.abs(q.y - y) - 1.5)), ZP - q.z, (q.z - q.x - ZP - 20 + x) * .707)]
    for x, y in NECK_SCREWS: add += [Z(q, x, y, 5., ZT - 15, ZT)]
    add += [X(q, SY, SZ, 9, 66, 72)]
    for y, z in FENDER_SCREWS: add += [X(q, y, z, 5.5, 62, 72)]
    d = U(d, np.maximum(U(*add), torso_solid(q)))
    for x, y in SCREWS_THROUGH + SCREWS_REAR: d = cut(d, Z(q, x, y, 1.25, 40, ZP + 12))
    for x, y in NECK_SCREWS: d = cut(d, Z(q, x, y, 1.25, ZT - 13, ZT + 5))
    for y, z in FENDER_SCREWS: d = cut(d, X(q, y, z, 1.7, 40, 90))
    d = cut(d, X(q, SY, SZ, 2.2, 40, 90))
    d = cut(d, np.maximum(rrect(p.x, p.y - 20, 9, 7, 3), slab(p.z, 100, 130)))        # head cables
    d = cut(d, Y(p, 0, 71, 11, -95, -70), Y(p, 0, 71, 12.7, -80.95, -70))                                              # chest light
    d = cut(d, np.maximum(rrect(p.x + 17, p.z - 72, 9.8, 6.6, .5), slab(p.y, 85, 100)), Y(p, 17, 72, 4.1, 85, 100))   # switch, charge socket
    for k in range(4): d = cut(d, np.maximum(L(q.y - (-6 + k * 9) - (q.z - 74) * .35, np.maximum(np.abs(q.z - 74) - 7, 0)) - 1.6, 60 - q.x))   # gills
    return d

# ---------------------------------------------------------------- 5 neck (MG996R servo)
XS = 11.
def neck(p):
    prof = lambda: convex(p.y, p.z, [(AY - 14, ZT), (AY + 22, ZT), (AY + 22, ZT + 16), (AY + 14, AZ + 8), (AY + 9, AZ + 19.5), (AY - 9, AZ + 19.5), (AY - 14, AZ + 8)])
    f = prof(); q = p.ab()
    d = U(np.maximum(rrect(p.x, p.y - AY - 4.5, 34, 18.5, 6), slab(p.z, ZT, ZT + 4)), np.maximum(f, slab(p.x, XS - 4, XS)), np.maximum(f, slab(p.x, -27, -23)),
          B(p, -25, XS - 1, AY + 11.6, AY + 14.6, ZT, AZ - 6))
    d = cut(d, B(p, XS - 5, XS + 1, AY - 10.3, AY + 10.3, AZ - 30.9, AZ + 10.6))
    for dy in (-5, 5):
        for dz in (14.6, -34.9): d = cut(d, X(p, AY + dy, AZ + dz, 1.9, XS - 5, XS + 1))
    d = cut(d, X(p, AY, AZ, 2.15, -30, -20), np.maximum(rrect(p.x + 1.5, p.y - 20, 7, 6.5, 2), slab(p.z, 100, ZT + 5)))
    for x, y in NECK_SCREWS: d = cut(d, Z(q, x, y, 1.7, 100, ZT + 6))
    return cut(d, B(p, -18, 2, AY + 10, AY + 16, ZT + 12, ZT + 30))

# ---------------------------------------------------------------- 6 fender (right side; mirror for the left)
def fender(q):
    y, z = q.y - YA, q.z - ZA; r = L(y, z); a = np.degrees(np.arctan2(z, -y))
    d = si(np.abs(r - 48.8) - 2.6, np.abs(q.x - 88) - 15, 1.2)
    d = np.maximum(np.maximum(d, (14 - a) * .85), (a - 152) * .85)
    d = ss(d, np.maximum(np.abs(r - 52.3) - 1.4, np.abs(q.x - 88) - 4), 1.)            # groove for a light strip
    b = rounded(rrect(y - 0., z - 53, 19, 7.5, 5), np.abs(q.x - 68) - 14, 2.)          # mounting block
    b = np.maximum(b, 46.4 - r); b = np.maximum(b, 58 - q.x)
    d = su(d, b, 4.)
    d = np.maximum(d, .25 - torso_solid(q.ab())); d = np.maximum(d, 46.2 - r)
    for yy, zz in FENDER_SCREWS: d = cut(d, X(q, yy, zz, 1.25, 50, 79))
    return d

# ---------------------------------------------------------------- 7 wheel (local: x=0 is the inner face)
def rim(q):
    r = L(q.y, q.z); a = np.arctan2(q.z, q.y); s = slab(q.x, 0, WW)
    d = np.maximum(np.abs(r - 33.7) - 2.3, s)
    u = ((a * 5 / (2 * np.pi)) % 1 - .5) * 2 * np.pi / 5; c, n = r * np.cos(u), r * np.sin(u)
    d = su(d, mx(np.abs(n) - (6.5 - .08 * r), slab(q.x, 3, WW - 2 - .1 * r), r - 33, -c), 2.)
    d = su(d, np.maximum(r - 13, s), 2.); d = np.maximum(d, s)
    d = U(d, np.maximum(np.abs(r - 35.5) - 1.3, np.abs(q.x - WW / 2) - 1.5))           # tyre ridge
    hx = mx(np.abs(q.y), np.abs(.5 * q.y + .8660254 * q.z), np.abs(.5 * q.y - .8660254 * q.z)) - 6.15
    return cut(d, np.maximum(r - 8.2, slab(q.x, -1, 10)), np.maximum(hx, slab(q.x, 9.9, 18.9)), np.maximum(r - 2.2, slab(q.x, 0, 30)), np.maximum(r - 4.6, q.x * -1 + 20.4))
def tire(q):
    r = L(q.y, q.z); a = np.arctan2(q.z, q.y); s = slab(q.x, 0, WW)
    d = rounded(r - RW, np.abs(q.x - WW / 2) - WW / 2, 2.5); d = np.maximum(d, 36.05 - r)
    d = cut(d, np.maximum(r - 36.95, np.abs(q.x - WW / 2) - 1.65))
    n = 24; u = (a * n / (2 * np.pi) + np.abs(q.x - WW / 2) * .05) % 1
    return cut(d, mx(np.abs(u - .5) * 2 * np.pi * RW / n - 1.5, 38.2 - r, 1. - np.abs(q.x - WW / 2)))

# ---------------------------------------------------------------- 8 small parts
def caster_shim(p):
    d = np.maximum(rrect(p.x, p.y, 20, 20, 3), slab(p.z, 0, 2))
    for a in (45, 135):
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); u, v = c * p.x + s * p.y, -s * p.x + c * p.y
        d = cut(d, np.maximum(slot(np.abs(u) - 19, v, 5, 2.2), slab(p.z, -1, 3)))
    return d
def light_bar(p):      # local: z=0 is the outer face
    return U(np.maximum(rrect(p.x, p.y, 18.5, 3.3, 2.8), slab(p.z, 0, 3.4)), np.maximum(rrect(p.x, p.y, 19.6, 3.1, 2), slab(p.z, 3.1, 4.4)))
def chest_light(p):    # ring and dot, z=0 is the outer face
    r = L(p.x, p.y); d = U(np.maximum(r - 10.8, slab(p.z, 0, 3.4)), np.maximum(r - 12.4, slab(p.z, 3.1, 4.4)))
    return cut(d, np.maximum(np.abs(r - 7) - 1.1, p.z - 1.2))

# ---------------------------------------------------------------- 9 arms: posed by hand, held by friction, no motors
AL, FL, AT = 52., 48., 12.    # upper arm, forearm, thickness
def upper_arm(p):      # local: shoulder at the origin, elbow at (AL, 0), z = thickness
    s = np.abs(p.z - AT / 2) - AT / 2
    d = rounded(cap(P(p.x, p.y, p.z * 0), (0, 0, 0), (AL, 0, 0), 12.5, 10.5), s, 2.5)
    return cut(d, np.maximum(L(p.x, p.y) - 2.2, s - 1), np.maximum(L(p.x, p.y) - 4.6, AT - 4.5 - p.z), np.maximum(L(p.x - AL, p.y) - 2.2, s - 1), np.maximum(L(p.x - AL, p.y) - 4.6, p.z - 4.5))
def forearm(p):        # local: elbow at the origin, wrist at (FL, 0), three fingers
    s = np.abs(p.z - AT / 2) - AT / 2; f = P(p.x, p.y, p.z * 0)
    d = rounded(U(cap(f, (0, 0, 0), (FL, 0, 0), 11, 8.5)), s, 2.5)
    k = lambda pts, w, z0: np.maximum(U(*[cap(f, a + (0,), b + (0,), r0, r1) for a, b, r0, r1 in pts]), np.abs(p.z - z0) - w)
    up = [((FL + 4, 4), (FL + 17, 11), 3.8, 3.5), ((FL + 17, 11), (FL + 30, 6), 3.5, 3.)]
    dn = [((FL + 4, -4), (FL + 15, -10), 3.8, 3.5), ((FL + 15, -10), (FL + 27, -6), 3.5, 3.)]
    d = su(d, U(k(up, 2.5, 2.5), k(up, 2.5, AT - 2.5), k(dn, 2.8, AT / 2)), 1.5); d = np.maximum(d, s)
    return cut(d, np.maximum(L(p.x, p.y) - 2.2, s - 1), np.maximum(L(p.x, p.y) - 4.6, AT - 4.5 - p.z))

# name: (function, quantity, bounds, resolution, print rotation, material for the pictures)
PARTS = {
    "body_tub": (tub, 1, (-73, 73, -85, 27, 19, 55), .5, (0, 0, 0), "dark"),
    "body_battery_door": (battery_door, 1, (-68, 68, -27, 17, 16, 24), .4, (0, 0, 0), "dark"),
    "body_main_plate": (main_plate, 1, (-73, 73, -85, 95, 53, 64), .5, (0, 0, 0), "dark"),
    "body_torso": (torso, 1, (-76, 76, -85, 95, 57, 115), .5, (180, 0, 0), "accent"),
    "body_neck": (neck, 1, (-35, 35, -4, 44, 113, 189), .4, (0, 0, 0), "dark"),
    "body_fender_right": (fender, 1, (56, 105, -90, 20, 48, 104), .4, (0, 90, 0), "accent"),
    "wheel_rim": (rim, 2, (-1, 23, -37, 37, -37, 37), .4, (0, 90, 0), "metal"),
    "wheel_tire_TPU": (tire, 2, (-1, 23, -41, 41, -41, 41), .4, (0, 90, 0), "rubber"),
    "caster_shim": (caster_shim, 2, (-21, 21, -21, 21, -1, 3), .4, (0, 0, 0), "metal"),
    "light_bar": (light_bar, 2, (-23, 23, -6, 6, -1, 5), .3, (180, 0, 0), "glow"),
    "chest_light": (chest_light, 1, (-15, 15, -15, 15, -1, 5), .3, (180, 0, 0), "glow"),
    "arm_upper": (upper_arm, 2, (-14, 64, -14, 14, -1, 13), .4, (0, 0, 0), "accent"),
    "arm_forearm": (forearm, 2, (-13, 83, -17, 17, -1, 13), .4, (0, 0, 0), "white"),
}

def build_part(f, bb, h):
    """Mesh a part. Faces lying exactly on grid planes can give an ambiguous mesh, so shift the grid slightly and retry."""
    from head import build
    for k in range(6):
        e = .5 + k * .037; b = tuple(v - e * h if i % 2 == 0 else v for i, v in enumerate(bb))
        try: return build(f, b, h).simplify(.06)
        except Exception as x: print("   retry:", x)
    raise SystemExit("no valid mesh")

if __name__ == "__main__":
    import os, pickle
    from head import to_trimesh, save
    os.makedirs("stl", exist_ok=True); O = {}
    for n, (f, qty, bb, h, rot, mt) in PARTS.items():
        print(n); m = build_part(f, bb, h); O[n] = to_trimesh(m)
        out = [(n, m.rotate(rot), qty)]
        if n.endswith("_right"): out.append((n.replace("_right", "_left"), m.mirror((1, 0, 0)).rotate((rot[0], -rot[1], rot[2])), qty))
        for name, k, c in out:
            t = to_trimesh(k); t.apply_translation(-t.bounds[0]); t = save(t, f"stl/{name}_x{c}.stl")
            low = t.triangles_center[:, 2] < .05
            print("  ", name, "print size", t.extents.round(1), "cm3", round(t.volume / 1000, 1), "bed contact cm2", round(t.area_faces[low].sum() / 100, 1), "triangles", len(t.faces))
    pickle.dump(O, open("body.pkl", "wb"))
