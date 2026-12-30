# Lower body, real dimensions in mm. World axes: x left, -y front, z up. The floor is at z = FLOOR; the wheels were enlarged in v0.5, so it lies below 0.
# Wheels, battery and the waist bearing. Run this file to write stl/ and base.pkl; run check.py for the fit checks.
from sdf import *
import numpy as np

HX = 72.                      # body half width
YF, YR = -84., 94.            # body front and rear
R = 18.                       # vertical edge radius
ZB, ZS, TS = 20., 54., 4.     # tub bottom, split plane, main plate thickness
ZP = ZS + TS                  # top of the main plate
ZT = 93.                      # flat deck, the upper body turns above it
YA, ZA, RW = -35., 35., 47.   # wheel axle and wheel radius
FLOOR = ZA - RW               # -12: the tub hangs 32 mm above the floor
ZF, LUG = 40., 3.             # centre of the fender arch; depth of the tread
WX, WW = 75., 22.             # inner face of the wheel, wheel width
AX = 46.                      # turning axis of the upper body
CY, CR, CW = 70., 29., 26.    # rear wheel: a 58 mm omni wheel, 26 mm wide, 12 mm bore. It rolls sideways by itself, nothing swivels
CZ = FLOOR + CR               # its axle
W = 3.                        # wall
MOTOR_FACE = 69.              # gearbox face, against the tub side wall

SCREWS_THROUGH = [(60., -60.), (61., 18.)]   # M3x16 from below: tub + plate + torso
SCREWS_REAR = [(62., 86.)]                   # M3x12 from below: plate + torso
FENDER_SCREWS = [(-70., 77.1), (-8., 83.3)]  # (y, z), M3x12 from inside the cover
BRG_R, BRG_r, BRG_T = 32.5, 25., 7.          # 6810-2RS ball bearing, 50 x 65 x 7 mm
ZR = ZT - 2.                                 # top of the bearing, the clamp ring lies on it
ZBR = ZR - BRG_T                             # bottom of the bearing
ZC = ZT + 1.                                 # front face of the waist servo, underside of the upper body
HORN_Z = ZC - 4.4                            # the disc horn of the waist servo stands on this face
RING_SCREWS = [(37. * np.cos(a), AX + 37. * np.sin(a)) for a in np.radians((45, 135, 225, 315))]
FORK_SCREWS = [(22.5, CY - 11), (22.5, CY + 11)]   # rear wheel fork, M3x12 with nut
FY, FZ, FR, FX = 72., 32., 35., 40.          # folding charging feet: axis of their servo, length, middle of the pad. The contacts of the dock are 80 mm apart
POD_SCREWS = [(64., 60.), (54., 83.5)]       # M3x10 from above into the pods that carry these servos
FS = 69.5                                    # outer end of the foot servo; its ears lie 18.7 mm further in, the shaft points inwards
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
    for x, y in SCREWS_THROUGH + SCREWS_REAR + FORK_SCREWS + POD_SCREWS: d = cut(d, Z(q, x, y, 1.7, 40, 80))
    for x, y in ((28, -62), (30, 27)): d = cut(d, np.maximum(rrect(q.x - x, q.y - y, 8, 5, 3), slab(q.z, 40, 80)))    # cables
    d = cut(d, np.maximum(rrect(q.x - 64, q.y - FY, 5, 4, 2), slab(q.z, 40, 80)))                                       # cable of the foot servo
    for x in (10, 34, 48):                                                                                               # cable-tie slots
        for y in (-74, -50, -30, 44):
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
    add += [np.maximum(np.abs(L(q.y - MIC[0], q.z - MIC[1]) - 7.95) - .75, slab(q.x, 66.6, 70))]                         # seat of the round microphone board, 14 mm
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
    m = L(q.y - MIC[0], q.z - MIC[1]); d = cut(d, np.maximum(m - .9 - np.clip(q.x - 70, 0, 2), 60 - q.x))                 # sound hole, wider outside
    d = cut(d, X(q, *PIR, 5.1, 60, 80), Y(p, *PIR_REAR, 5.1, 85, 100))                                                    # lenses of the movement sensors AM312
    for k in range(4): d = cut(d, mx(np.maximum(L(p.x - (30 + k * 6) - (p.z - 70) * .35, np.maximum(np.abs(p.z - 70) - 6, 0)) - 1.6, 85 - p.y)))      # air for the dust sensor
    for k in range(3): d = cut(d, np.maximum(L(q.y - (28 + k * 9) - (q.z - 74) * .35, np.maximum(np.abs(q.z - 74) - 6, 0)) - 1.6, 60 - q.x))   # gills
    return d

MIC, PIR, PIR_REAR = (57.5, 69.), (70., 79.), (1.5, 80.)     # (y, z) in both side walls; (x, z) in the rear wall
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
    y, z = q.y - YA, q.z - ZF; r = L(y, z); a = np.degrees(np.arctan2(z, -y))
    d = si(np.abs(r - 48.8) - 2.6, np.abs(q.x - 88) - 15, 1.2)
    d = np.maximum(np.maximum(d, (14 - a) * .85), (a - 152) * .85)
    d = ss(d, np.maximum(np.abs(r - 51.6) - 1.5, np.abs(q.x - 88) - 4), 1.)            # groove for a light strip
    for yy, zz in FENDER_SCREWS: d = su(d, rounded(L(q.y - yy, q.z - zz) - 4.6, np.abs(q.x - 77) - 9, 2.), 3.)
    n = nose(q); d = np.maximum(su(d, box(n.t(0, -1, 1.5), 14.4, 9, 3.2, 2.), 4.), q.x - 102.95)                    # nose with the stair sensor, board on top
    d = cut(d, np.maximum(rrect(n.x, n.y, 13.2, 6.2, 1.), slab(n.z, 1., 40)))            # board pocket, 25 x 11 mm
    d = cut(d, np.maximum(rrect(n.x, n.y, 5.5, 3.2, 1), slab(n.z, -20, 9)))              # window
    for k in (-10, 10): d = cut(d, np.maximum(L(n.x - k, n.y) - .8, slab(n.z, -1., 9)))
    d = np.maximum(d, .25 - cover_solid(q.ab())); d = mx(d, 46.2 - r, RW + 3.2 - L(q.y - YA, q.z - ZA))
    for yy, zz in FENDER_SCREWS: d = cut(d, X(q, yy, zz, 1.25, 50, 83))
    return d

# ---------------------------------------------------------------- 7 wheel (local: x=0 is the inner face)
RIM = 39.                     # outer radius of the rim
def rim(q):
    r = L(q.y, q.z); a = np.arctan2(q.z, q.y); s = slab(q.x, 0, WW)
    d = np.maximum(np.abs(r - RIM + 2.3) - 2.3, s)
    u = ((a * 5 / (2 * np.pi)) % 1 - .5) * 2 * np.pi / 5; c, n = r * np.cos(u), r * np.sin(u)
    d = su(d, mx(np.abs(n) - (6.8 - .075 * r), slab(q.x, 3, WW - 2 - .09 * r), r - RIM + 3, -c), 2.)
    d = su(d, np.maximum(r - 13, s), 2.); d = np.maximum(d, s)
    d = U(d, np.maximum(np.abs(r - RIM + .5) - 1.3, np.abs(q.x - WW / 2) - 1.5))         # tyre ridge
    hx = mx(np.abs(q.y), np.abs(.5 * q.y + .8660254 * q.z), np.abs(.5 * q.y - .8660254 * q.z)) - 6.15
    return cut(d, np.maximum(r - 8.2, slab(q.x, -1, 10)), np.maximum(hx, slab(q.x, 9.9, 18.9)), np.maximum(r - 2.2, slab(q.x, 0, 30)), np.maximum(r - 4.6, q.x * -1 + 20.4))
LUGS = 20
def tire(q):   # two rows of deep lugs, half a pitch apart, so the wheel still runs quietly on a hard floor and its lugs bite into the edge of a sill
    r = L(q.y, q.z); a = np.arctan2(q.z, q.y); s = np.abs(q.x - WW / 2)
    d = rounded(r - RW, s - WW / 2, 2.); d = np.maximum(d, RIM + .05 - r)
    d = cut(d, np.maximum(r - RIM - .95, s - 1.65))
    u = (a * LUGS / (2 * np.pi) + np.where(q.x > WW / 2, .5, 0) + s * .02) % 1
    return cut(d, mx(np.abs(u - .5) * 2 * np.pi * RW / LUGS - 3.3, RW - LUG - r))

# ---------------------------------------------------------------- 8 small parts
def rear_fork(p):      # hangs under the main plate, prints upside down
    q = p.ab(); d = np.maximum(rrect(q.x, q.y - CY, 28, 17, 5), slab(q.z, 48, ZS))
    leg = np.maximum(cap(P(q.x * 0, q.y, q.z), (0, CY, CZ), (0, CY, 47), 8., 15.), slab(q.x, 14.2, 18.4)); d = np.maximum(su(d, leg, 3.), q.z - ZS)
    d = cut(d, X(q, CY, CZ, CR + 1.8, -1, 14.2), X(q, CY, CZ, 2.6, 10, 30))
    for x, y in FORK_SCREWS: d = cut(d, Z(q, x, y, 1.7, 40, 60), Z(q, x, y, 3.4, 20, 51))
    return d
def rear_bush(p):      # sleeve between the 12 mm bore of the omni wheel and its M5 axle bolt
    r = L(p.x, p.y); return cut(np.maximum(r - 5.9, slab(p.z, 0, 27.8)), r - 2.65)
SHOE = [(-4., -26.), (-8., -28.5), (-8.6, -31.), (-6.5, -FR + 1.), (0., -FR + .6), (5.5, -FR + 1.), (8.6, -FR + 4.)]
HUB = FS - 22.7 - 5.6 - .9     # face of the foot that lies on the servo horn
def charge_foot(p):    # left foot, hanging down, axis at the origin. Folded away, it points forwards. Prints on its side
    e = P(p.x * 0, p.y, p.z); d = np.maximum(cap(e, (0, 0, 0), (0, 0, -25), 8., 5.), slab(p.x, FX - 10, HUB))
    d = U(d, np.maximum(rrect(p.y, p.z + 25.5, 5.5, 2., 1.5), slab(p.x, FX - 10, FX + 10)))
    leaf = np.full_like(p.x, 1e3)
    for a, b in zip(SHOE, SHOE[1:]): leaf = np.minimum(leaf, cap(e, (0,) + a, (0,) + b, .6, .6))
    d = U(d, np.maximum(leaf, slab(p.x, FX - 10, FX + 10)))
    w = HUB - p.x                                                                                                       # the horn sinks 2.2 mm into the hub
    d = cut(d, mx(np.minimum(np.maximum(np.abs(p.z) - 9.8, np.abs(p.y) - 2.9), L(p.y, p.z) - 3.9), -1 - w, w - 2.2), X(p, 0, 0, 2.6, 0, 60), X(p, 0, 0, 5., 0, HUB - 5), X(p, 0, -15.5, 1.6, 0, 60))
    for x in (FX - 8.6, FX + 8.6): d = cut(d, B(p, x - .6, x + .6, -5, 5, -FR - 2, -FR + 5))                              # slots for the metal strip, 10 mm wide, across the pad
    return d
def foot_pod(p):       # left pod: carries the servo of the foot and closes the rear corner of the body
    e = P(p.x, p.y - FY, p.z - FZ); x0 = FS - 18.7
    d = mx(rounded(outline(p), 21. - p.z, 5.), slab(p.x, x0, HX), slab(p.y, 55, 95), p.z - ZS); d = si(d, 55. - p.y, 3.)
    d = cut(d, B(e, x0 - 1, FS + .3, -6.4, 6.4, -6.2, 17.2), B(e, FS - 8, FS + .3, -9.5, 0, -6.2, 23), B(e, FS - 9.5, FS + .3, -4, 4, 10, 23))      # servo; its cable, whichever end it comes out of
    for z in (19.4, -8.6): d = cut(d, X(e, 0, z, .8, x0 - 1, x0 + 9))
    for x, y in POD_SCREWS: d = cut(d, Z(p, x, y, 1.25, ZS - 9, ZS + 1))
    for x, y in SCREWS_REAR: d = cut(d, Z(p, x, y, 3.4, 0, ZS + 1))
    return d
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
    "wheel_rim": (rim, 2, (-1, 23, -40, 40, -40, 40), .4, (0, 90, 0), "metal"),
    "wheel_tire_TPU": (tire, 2, (-1, 23, -48, 48, -48, 48), .4, (0, 90, 0), "rubber"),
    "rear_fork": (rear_fork, 1, (-29, 29, 50, 90, 6, 55), .4, (180, 0, 0), "dark"),
    "rear_bush": (rear_bush, 1, (-7, 7, -7, 7, -1, 29), .25, (0, 0, 0), "dark"),
    "charge_foot_left": (charge_foot, 1, (28, 52, -11, 11, -37, 10), .25, (0, -90, 0), "dark"),
    "foot_pod_left": (foot_pod, 1, (49, 73, 54, 95, 20, 55), .35, (180, 0, 0), "accent"),
    "light_bar": (light_bar, 2, (-23, 23, -6, 6, -1, 5), .3, (180, 0, 0), "glow"),
    "chest_light": (chest_light, 1, (-15, 15, -15, 15, -1, 5), .3, (180, 0, 0), "glow"),
}

if __name__ == "__main__": export(PARTS, "base.pkl")
