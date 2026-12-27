# Upper body v0.4, real dimensions in mm. It turns with the head and the arms.
# Local axes: the turning axis is x=y=0, -y front, z as in the world. Run this file to write stl/ and turret.pkl.
from sdf import *
from base import slab, mx, cut, B, Z, X, Y, rrect, rounded, convex, L, AX, ZC, ZR, ZBR, KEEP
import numpy as np

HX, HY, R = 72., 50., 26.     # half width, half depth, corner radius
ZF = ZC + 4.                  # top of the floor
ZT = 125.                     # roof, neck base
SY, SZ, SEAT = 0., 111., 67.  # shoulder shaft; the servo ears rest on the inside of the wall at x = SEAT
AZ = 183.                     # head tilt axis, straight above the turning axis
TOP = 7.7                     # MG996R: from the outer face of the ears to the front of the case. MEASURE YOURS, see docs/assembly.md
HORN_GAP = 4.3                # from the front of the case to the outside of the disc horn seat
EARS = ZC + TOP               # underside of the waist servo ears
XS = 15.                      # tilt servo: face the ears rest on
W = 3.
POSTS = [(50., -39.), (57., 33.)]              # M3x12 from below: floor + shell
NECK_SCREWS = [(23., -12.), (23., 18.)]        # M3x12 from above: neck + roof
WAIST_EARS = [(x, y) for x in (-5., 5.) for y in (-34.9, 14.6)]

def outline(q, off=0.): return rrect(q.x, q.y, HX, HY, R) + off
def floor(p):
    q = p.ab(); r = L(p.x, p.y); d = np.maximum(outline(q, W + .3), slab(p.z, ZC, ZF)); d = U(d, np.maximum(outline(q), slab(p.z, ZC, ZC + 2)))
    d = U(d, np.maximum(r - 27.2, slab(p.z, ZR + .02, ZC + 1)), np.maximum(r - 24.95, slab(p.z, ZBR + .5, ZC + 1)))      # rests on the inner race; hub through it
    d = U(d, B(q, -1, 9, -40, -31.4, ZF - .1, EARS), B(q, -1, 9, 11.4, 19, ZF - .1, EARS))                                # seats of the waist servo ears
    d = cut(d, B(q, -1, 10.3, -31.2, 10.9, ZC, 200), np.maximum(r - 18.5, slab(p.z, 60, ZF + 1)))
    for x, y in WAIST_EARS: d = cut(d, Z(p, x, y, 1.25, ZC + .8, 200))
    for x, y in KEEP: d = cut(d, Z(p, x, y, 1.05, ZBR - 1, ZC + 1))
    for x, y in POSTS: d = cut(d, Z(q, x, y, 1.7, 60, 200), Z(q, x, y, 3.2, 60, ZC + 2.4))
    for x, y in ((33, -20), (33, 5), (20, 32)): d = cut(d, np.maximum(rrect(q.x - x, q.y - y, 5, 1.3, 1.2), slab(p.z, 60, 200)))   # cable ties
    return d

def shell_solid(q, off=0.):
    d = rounded(outline(q, off), q.z - ZT + off, 14.)
    n = np.hypot(30, 8); return si(d, (-8 * (q.y + HY) + 30 * (q.z - 119.5)) / n + off, 5.)      # sloping chest, clears the phone
def shell(p):
    q = p.ab(); o = su(shell_solid(q), box(P(q.x - 62, q.y + 10, q.z - 109), 10, 32, 16, 6.), 6.); o = mx(o, ZC + 2.2 - q.z, q.x - HX, q.z - ZT)
    d = cut(o, shell_solid(q, W)); d = U(d, np.maximum(rrect(p.x, p.y - 2, 36, 21, 7), slab(p.z, ZT - 4, ZT)))
    add = [B(q, SEAT, HX, -41, 21, ZC + 2.2, 124)]
    for x, y in POSTS: add += [np.maximum(U(L(q.x - x, q.y - y) - 5., np.maximum(L(q.x - x, 0) - 1.5, slab(q.y, y, 52) if y > 0 else slab(q.y, -52, y))), ZF + .2 - q.z)]
    for x, y in NECK_SCREWS: add += [Z(q, x, y, 5., ZT - 8, ZT)]
    d = U(d, np.maximum(U(*add), o))
    d = cut(d, np.maximum(outline(q, W), slab(p.z, 0, ZF + .2)))                                                         # the floor slips in here
    for x, y in POSTS: d = cut(d, Z(q, x, y, 1.25, 60, ZF + 11))
    for x, y in NECK_SCREWS: d = cut(d, Z(q, x, y, 1.25, ZT - 9, ZT + 5))
    d = cut(d, B(q, SEAT - 31, 90, SY - 31, SY + 10.7, SZ - 10.4, SZ + 10.4), B(q, SEAT - 9, SEAT, SY - 38, SY + 17.8, SZ - 10.4, SZ + 10.4))   # shoulder servo
    for y in (SY - 34.9, SY + 14.6):
        for z in (SZ - 5, SZ + 5): d = cut(d, X(q, y, z, 1.7, 55, 90))
    d = cut(d, B(q, -1, 10.6, -31.3, 11, 100, 200), B(q, -1, 9, 10, 13, 100, 200), B(q, -1, 4, -36, -30, 100, 200), np.maximum(rrect(q.x, p.y - 15.5, 10, 4, 3), slab(p.z, 100, 200)), X(q, 27, 107, 4.6, 55, 90))    # waist servo, head cable, arm cable
    for k in range(4): d = cut(d, np.maximum(L(np.maximum(np.abs(p.x) - (16 - 0 * k), 0), p.z - (104 + k * 4.5)) - 1.1, 43 - p.y) if k < 3 else p.x * 0 + 9)    # vents at the back
    return d

def neck(p):              # MG996R lying across, shaft to the left
    q = p.ab(); y = p.y
    f = convex(p.y, p.z, [(-12.5, ZT), (20, ZT), (20, ZT + 16), (13, AZ + 8), (9, AZ + 19.5), (-9, AZ + 19.5), (-12.5, AZ + 8)])
    d = U(np.maximum(rrect(p.x, p.y - 2, 34, 19, 6), slab(p.z, ZT, ZT + 4)), np.maximum(f, slab(p.x, XS - 4, XS)), np.maximum(f, slab(p.x, -31, -27)),
          B(p, -29, XS - 1, 11.6, 14.6, ZT, AZ - 6))
    for x0, x1 in ((XS - .5, XS + 3), (-34, -30.5)): d = U(d, np.maximum(convex(p.y, p.z, [(11, ZT), (20, ZT), (20, ZT + 14), (13, AZ - 14), (11, AZ - 14)]), slab(p.x, x0, x1)))
    d = U(d, np.maximum(rounded(rrect(p.x, p.y + 12.8, 12.6, 25., 4.), np.abs(p.z - 119.4) - 14, 2.), ZT - p.z))    # hood over the waist servo
    d = cut(d, B(p, XS - 5, XS + 1, -10.3, 10.3, AZ - 30.9, AZ + 10.6), B(p, -10.6, 10.6, -31.3, 11.1, 100, 132.1), B(p, -9, 9, 10, 15, 100, 132.1), B(p, -4, 4, -36, -30, 100, 132.1), B(p, XS - 5, XS + 1, -3, 3, AZ - 36.5, AZ - 30), B(p, XS - 5, XS + 1, -3, 3, AZ + 10, AZ + 16.5))    # servos and their cables
    for dy in (-5, 5):
        for dz in (14.6, -34.9): d = cut(d, X(p, dy, AZ + dz, 1.7, XS - 5, XS + 1))
    d = cut(d, X(p, 0, AZ, 2.15, -35, -26), np.maximum(rrect(q.x, p.y - 15.5, 9, 3.6, 2.5), slab(p.z, 100, ZT + 5)))
    for x, y in NECK_SCREWS: d = cut(d, Z(q, x, y, 1.7, 100, ZT + 6), Z(q, x, y, 3.2, ZT + 4, ZT + 30))
    return cut(np.maximum(d, ZT + .06 - p.z), B(p, -21, 4, 10, 16, ZT + 9, ZT + 32))

PARTS = {
    "turret_floor": (floor, 1, (-73, 73, -51, 51, 83, 103), .4, (0, 0, 0), "dark"),
    "turret_shell": (shell, 1, (-73, 73, -51, 51, 95, 126), .4, (180, 0, 0), "accent"),
    "neck": (neck, 1, (-36, 36, -39, 23, 124, 204), .4, (0, 0, 0), "dark"),
}
if __name__ == "__main__": export(PARTS, "turret.pkl")
