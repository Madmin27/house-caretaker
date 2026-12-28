# Lower body v0.4, real dimensions in mm. World axes: x left, -y front, z up, z=0 is the floor.
# Wheels, battery and the waist bearing. Run this file to write stl/ and base.pkl; run check.py for the fit checks.
from sdf import *
import numpy as np

HX = 72.                      # body half width
YF, YR = -84., 94.            # body front and rear
R = 18.                       # vertical edge radius
ZB, ZS, TS = 20., 54., 4.     # tub bottom, split plane, main plate thickness
ZP = ZS + TS                  # top of the main plate
ZT = 93.                      # flat deck, the upper body turns above it
YA, ZA, RW = -35., 40., 40.   # wheel axle and wheel radius
WX, WW = 75., 22.             # inner face of the wheel, wheel width
AX = 46.                      # turning axis of the upper body
CY, CS = 74., 35.             # caster swivel axis, and the largest radius its wheel may sweep
W = 3.                        # wall
MOTOR_FACE = 69.              # gearbox face, against the tub side wall

SCREWS_THROUGH = [(60., -60.), (61., 18.)]   # M3x16 from below: tub + plate + torso
SCREWS_REAR = [(52., 78.)]                   # M3x12 from below: plate + torso
FENDER_SCREWS = [(-70., 77.1), (-8., 83.3)]  # (y, z), M3x12 from inside the cover
BRG_R, BRG_r, BRG_T = 32.5, 25., 7.          # 6810-2RS ball bearing, 50 x 65 x 7 mm
ZR = ZT - 2.                                 # top of the bearing, the clamp ring lies on it
ZBR = ZR - BRG_T                             # bottom of the bearing
ZC = ZT + 1.                                 # front face of the waist servo, underside of the upper body
HORN_Z = ZC - 4.4                            # the disc horn of the waist servo stands on this face
RING_SCREWS = [(37. * np.cos(a), AX + 37. * np.sin(a)) for a in np.radians((45, 135, 225, 315))]
FOOT_SCREWS = [(27., 72.), (27., 88.)]       # charging feet, M3x10 countersunk with nut
PAD_X, PAD_Y, PAD_Z = 40., 52., 8.           # middle of the charging pads; the contacts of the dock are 80 mm apart and 14 mm high
BATT = (55., -21., 11.)                      # battery opening: half length, y0, y1
LBX, LBZ = 33.5, 48.5                                   # light bar centre
NOSE, NOSE_TILT = (88., -91., 60.), 20.      # stair sensors: one on the tip of each fender, straight ahead of its wheel, looking down and a little forwards
def nose(q):                                 # local frame of the sensor: x across, v forwards, w against the view
    c, s = np.cos(np.radians(NOSE_TILT)), np.sin(np.radians(NOSE_TILT)); y, z = q.y - NOSE[1], q.z - NOSE[2]
    return P(q.x - NOSE[0], -c * y + s * z, s * y + c * z)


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
CP = (-72., 31.)                                    # its centre
def chamfer(q): return (q.y - CP[0]) * CN[0] + (q.z - CP[1]) * CN[1]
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
    return d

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
    for x, y in SCREWS_THROUGH + SCREWS_REAR + FOOT_SCREWS: d = cut(d, Z(q, x, y, 1.7, 40, 80))
    for x, y in ((28, -62), (30, 27)): d = cut(d, np.maximum(rrect(q.x - x, q.y - y, 8, 5, 3), slab(q.z, 40, 80)))    # cables
    for a in (45, 135):                                                                                                  # caster
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); y = p.y - CY; u, v = c * p.x + s * y, -s * p.x + c * y
        d = cut(d, np.maximum(slot(np.abs(u) - 19, v, 5, 2.2), slab(p.z, 40, 80)))
    for x in (10, 34, 48):                                                                                               # cable-tie slots
        for y in (-74, -50, -30, 44, 64, 84):
            if abs(y - CY) < 25 and x < 40 or (x, y) == (48, 84): continue
            d = cut(d, np.maximum(slot(q.y - y, q.x - x, 2, 1.3), slab(q.z, 40, 80)))
    return d

# ---------------------------------------------------------------- 4 cover with the waist bearing
def cover_solid(q, off=0.): return rounded(outline(q, off), q.z - ZT + off, 7.)
def ring_shape(p, grow=0.):
    d = L(p.x, p.y - AX) - 36. - grow
    for x, y in RING_SCREWS: d = np.minimum(d, L(p.x - x, p.y - y) - 4.6 - grow)
    return d
def cover(p):
    q = p.ab(); o = np.maximum(cover_solid(q), ZP + .06 - q.z); r = L(p.x, p.y - AX)
    d = cut(o, cover_solid(q, W)); add = []
    for x, y in SCREWS_THROUGH + SCREWS_REAR:                                        # 45 degree gussets, so they print upside down
        add += [mx(U(L(q.x - x, q.y - y) - 5., np.maximum(slab(q.x, x, HX), np.abs(q.y - y) - 1.5)), ZP - q.z, (q.z - q.x - ZP - 20 + x) * .707)]
    for y, z in FENDER_SCREWS: add += [X(q, y, z, 5.5, 64, 72)]
    seat = np.maximum(ring_shape(p, .4), slab(p.z, ZBR - 4, ZT))                      # bearing seat, open for the hub of the upper body
    seat = cut(seat, np.maximum(r - 29.5, slab(p.z, ZBR - 5, ZT + 1)))
    a = np.arctan2(p.y - AX, p.x); arms = mx(np.abs(r * np.sin((a * 3 / 2 / np.pi % 1 - .5) * 2 * np.pi / 3)) - 5., slab(p.z, ZBR - 8, ZBR - 4), r - 33.)
    drop = np.maximum(np.abs(r - 32.) - 2.4, slab(p.z, ZBR - 8, ZBR - 3))             # ring that carries the three arms
    add += [seat, arms, drop, np.maximum(r - 12.6, slab(p.z, ZBR - 8, HORN_Z))]
    d = cut(d, np.maximum(r - 29.5, slab(p.z, ZBR - 5, ZT + 1)))
    d = U(d, np.maximum(U(*add), o))
    d = cut(d, np.maximum(r - BRG_R - .1, slab(p.z, ZBR - .05, ZT + 1)), np.maximum(ring_shape(p, .2), slab(p.z, ZR, ZT + 1)))
    d = cut(d, np.maximum(r - 10.4, slab(p.z, HORN_Z - 2.4, ZT)), np.maximum(r - 4.2, slab(p.z, 60, ZT)))              # horn of the waist servo
    for k in range(4):
        c, s = np.cos(k * np.pi / 2), np.sin(k * np.pi / 2)
        d = cut(d, np.maximum(cap(P(p.x, p.y - AX, p.z * 0), (6.6 * c, 6.6 * s, 0), (8 * c, 8 * s, 0), .9), slab(p.z, 60, ZT)))
    for x, y in RING_SCREWS: d = cut(d, Z(p, x, y, 1.25, ZR - 9, ZT))
    for x, y in SCREWS_THROUGH + SCREWS_REAR: d = cut(d, Z(q, x, y, 1.25, 40, ZP + 12))
    for y, z in FENDER_SCREWS: d = cut(d, X(q, y, z, 1.7, 40, 90))
    d = cut(d, Y(p, 0, 71, 11, -95, -70), Y(p, 0, 71, 12.7, -80.95, -70))                                              # chest light
    d = cut(d, np.maximum(rrect(p.x + 17, p.z - 72, 9.8, 6.6, .5), slab(p.y, 85, 100)), Y(p, 17, 72, 4.1, 85, 100))   # switch, charge socket
    d = cut(d, np.maximum(L(q.y + 77, q.z - 70) - 3.2, 55 - q.x))                                                         # cables of the stair sensors
    for k in range(3): d = cut(d, np.maximum(L(q.y - (28 + k * 9) - (q.z - 74) * .35, np.maximum(np.abs(q.z - 74) - 6, 0)) - 1.6, 60 - q.x))   # gills
    return d

# ---------------------------------------------------------------- 5 clamp ring over the outer race, keeper under the inner race
def waist_ring(p):
    d = np.maximum(ring_shape(p), slab(p.z, ZR, ZT)); d = cut(d, L(p.x, p.y - AX) - 30.2)
    for x, y in RING_SCREWS: d = cut(d, np.maximum(L(p.x - x, p.y - y) - 1.7 - np.clip(p.z - ZT + 1.7, 0, 2), slab(p.z, 60, ZT + 1)))
    return d
KEEP = [(21.8 * np.cos(a), 21.8 * np.sin(a)) for a in np.radians((90, 210, 330))]
def waist_keeper(p):      # local: axis at the origin, z in the world
    r = L(p.x, p.y); d = mx(r - 27.3, 18.5 - r, slab(p.z, ZBR - 2.6, ZBR))
    for x, y in KEEP: d = cut(d, np.maximum(L(p.x - x, p.y - y) - 1.5 - np.clip(ZBR - 1.2 - p.z, 0, 1.4), slab(p.z, 60, ZT)))
    return d

# ---------------------------------------------------------------- 6 fender (left side; mirror for the right)
def fender(q):
    y, z = q.y - YA, q.z - ZA; r = L(y, z); a = np.degrees(np.arctan2(z, -y))
    d = si(np.abs(r - 48.8) - 2.6, np.abs(q.x - 88) - 15, 1.2)
    d = np.maximum(np.maximum(d, (14 - a) * .85), (a - 152) * .85)
    d = ss(d, np.maximum(np.abs(r - 51.6) - 1.5, np.abs(q.x - 88) - 4), 1.)            # groove for a light strip
    for yy, zz in FENDER_SCREWS: d = su(d, rounded(L(q.y - yy, q.z - zz) - 4.6, np.abs(q.x - 77) - 9, 2.), 3.)
    n = nose(q); d = np.maximum(su(d, box(n.t(0, -1, 1.5), 14.4, 9, 3.2, 2.), 4.), q.x - 102.95)                    # nose with the stair sensor, board on top
    d = cut(d, np.maximum(rrect(n.x, n.y, 13.2, 6.2, 1.), slab(n.z, 1., 40)))            # board pocket, 25 x 11 mm
    d = cut(d, np.maximum(rrect(n.x, n.y, 5.5, 3.2, 1), slab(n.z, -20, 9)))              # window
    for k in (-10, 10): d = cut(d, np.maximum(L(n.x - k, n.y) - .8, slab(n.z, -1., 9)))
    d = np.maximum(d, .25 - cover_solid(q.ab())); d = np.maximum(d, 46.2 - r)
    for yy, zz in FENDER_SCREWS: d = cut(d, X(q, yy, zz, 1.25, 50, 83))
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
LEAF = [(88., 16.), (82., 16.), (PAD_Y + 6, PAD_Z + 1.2), (PAD_Y - 6, PAD_Z + .5), (PAD_Y - 10, PAD_Z + 3), (PAD_Y - 14, PAD_Z + 8)]
def charge_foot(p):    # left foot. A thin leaf presses the pad onto the contact and gives way when the robot drives over a sill
    d = B(p, 21, 50, 67, 92, ZS - 4, ZS - .02)                                                                                           # x = 50 is the side it is printed on
    post = U(B(p, 39, 50, 81, 92, 15.5, ZS), np.maximum(B(p, 39, 50, 71, 92, 15, ZS), (60. - p.y + (p.z - ZS) * -.45)))                      # leans back, clear of the caster
    d = U(d, post)
    leaf = np.full_like(p.x, 1e3)
    for (y0, z0), (y1, z1) in zip(LEAF, LEAF[1:]): leaf = np.minimum(leaf, cap(P(p.x * 0, p.y, p.z), (0, y0, z0), (0, y1, z1), .6, .6))
    d = U(d, np.maximum(leaf, slab(p.x, 27.5, 50)))
    d = cut(d, np.maximum(L(p.x, p.y - CY) - CS - 1.2, slab(p.z, 0, ZS - 4)))
    for x, y in FOOT_SCREWS: d = cut(d, np.maximum(L(p.x - x, p.y - y) - 1.7 - np.clip(ZS - 2.3 - p.z, 0, 1.7), slab(p.z, 40, 60)))
    return cut(d, X(p, 86, 24, 1.6, 30, 60), B(p, 47.2, 48.4, PAD_Y - 5, PAD_Y + 5, 5, 14), B(p, 29, 30.2, PAD_Y - 5, PAD_Y + 5, 5, 14))       # cable; two slots hold the metal strip, 10 mm wide, across the pad
def light_bar(p):      # local: z=0 is the outer face
    return U(np.maximum(rrect(p.x, p.y, 18.5, 3.3, 2.8), slab(p.z, 0, 3.4)), np.maximum(rrect(p.x, p.y, 19.6, 3.1, 2), slab(p.z, 3.1, 4.4)))
def chest_light(p):    # ring and dot, z=0 is the outer face
    r = L(p.x, p.y); d = U(np.maximum(r - 10.8, slab(p.z, 0, 3.4)), np.maximum(r - 12.4, slab(p.z, 3.1, 4.4)))
    return cut(d, np.maximum(np.abs(r - 7) - 1.1, p.z - 1.2))

# name: (function, quantity, bounds, resolution, print rotation, material for the pictures)
PARTS = {
    "base_tub": (tub, 1, (-73, 73, -85, 27, 19, 55), .5, (0, 0, 0), "dark"),
    "base_battery_door": (battery_door, 1, (-68, 68, -27, 17, 16, 24), .4, (0, 0, 0), "dark"),
    "base_main_plate": (main_plate, 1, (-73, 73, -85, 95, 53, 64), .5, (0, 0, 0), "dark"),
    "base_cover": (cover, 1, (-73, 73, -85, 95, 57, 94), .4, (180, 0, 0), "accent"),
    "waist_ring": (waist_ring, 1, (-43, 43, 3, 89, 90, 94), .35, (0, 0, 0), "dark"),
    "waist_keeper": (waist_keeper, 1, (-29, 29, -29, 29, 80, 85), .35, (180, 0, 0), "dark"),
    "fender_left": (fender, 1, (56, 105, -106, 20, 48, 93), .4, (0, 90, 0), "accent"),
    "wheel_rim": (rim, 2, (-1, 23, -37, 37, -37, 37), .4, (0, 90, 0), "metal"),
    "wheel_tire_TPU": (tire, 2, (-1, 23, -41, 41, -41, 41), .4, (0, 90, 0), "rubber"),
    "caster_shim": (caster_shim, 2, (-21, 21, -21, 21, -1, 3), .4, (0, 0, 0), "metal"),
    "charge_foot_left": (charge_foot, 1, (20, 51, 35, 93, 6, 55), .25, (0, 90, 0), "dark"),
    "light_bar": (light_bar, 2, (-23, 23, -6, 6, -1, 5), .3, (180, 0, 0), "glow"),
    "chest_light": (chest_light, 1, (-15, 15, -15, 15, -1, 5), .3, (180, 0, 0), "glow"),
}

if __name__ == "__main__": export(PARTS, "base.pkl")
