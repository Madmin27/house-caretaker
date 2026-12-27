# Universal phone holder v0.4, real dimensions in mm. The phone lies on the front; four corner clamps hold its edges.
# Local axes: tilt axis at the origin, x right, -y front, z up. Run this file to write stl/ and head.pkl.
# One M3 hex bolt per corner: it slides up and down in the cradle and sideways in the clamp, so one bolt sets length and width.
# Its head sits in the foot of the clamp and cannot turn; a knurled nut at the back tightens it by hand.
from sdf import *
from base import slab, mx, cut, rrect, rounded, B, Z, X, Y, slot
import numpy as np

LEN, WID = (138., 174.), (66., 84.)   # phone sizes that fit, case included
THICK = {"slim": 10., "case": 13.5}   # two clamp sizes: up to 10 mm and up to 13.5 mm
YB, YC = -19., -25.                   # back and front of the cradle
FOOT, WEB = 3.8, 1.6                  # foot of the clamp, between cradle and phone; web under the bolt head
PAD = 1.                              # foam between phone and clamp feet
YP = YC - FOOT - PAD                         # back of the phone
SX = 61.                              # screw position across
EDGE = 21.                            # from the long edge of the phone to the screw
WALL, LIP = 2., 1.6                   # clamp thicknesses
LUG = 34.5

def cradle(p):
    q = p.ab(); d = rounded(rrect(p.x, p.z, 67.5, 31, 13), np.abs(p.y - (YB + YC) / 2) - (YB - YC) / 2, 2.)
    d = cut(d, rounded(rrect(p.x, p.z, 24, 19, 9), np.abs(p.y + 22) - 9, 1.))                                             # window for heat and cables
    k = np.maximum(cap(P(p.x * 0, p.y, p.z), (0, 0, 0), (0, -17, 0), 11.6, 17.), np.maximum(np.abs(q.x - LUG) - 2.5, YB - 1. - p.y))   # lugs of the tilt axis
    d = su(d, k, 3.)
    d = cut(d, X(p, 0, 0, 2.15, -LUG - 4, -LUG + 4), X(p, 0, 0, 4.2, LUG - 6, LUG + 6))
    for a in range(4):
        c, s = np.cos(a * np.pi / 2), np.sin(a * np.pi / 2)
        d = cut(d, np.maximum(cap(P(p.x * 0, p.y, p.z), (0, 6.6 * c, 6.6 * s), (0, 8 * c, 8 * s), .9), np.abs(p.x - LUG) - 3))
    lo, hi = WID[0] / 2 - EDGE, WID[1] / 2 - EDGE; m, h = (lo + hi) / 2, (hi - lo) / 2                                     # slots for the clamp screws
    d = cut(d, np.maximum(slot(np.abs(q.z) - m, q.x - SX, h, 1.7), slab(p.y, -40, 0)))
    for x in (30, 43): d = cut(d, np.maximum(slot(q.z, q.x - x, 9, 1.6), np.maximum(slab(p.y, -40, 0), 40 - q.x)))        # vents and cable ties
    return d

def clamp(p, th):     # upper right corner; the corner of the phone is at x = z = 0, the phone spreads to -x, -z
    y1 = YP - th; u, v = p.x, p.z; y0 = y1 - LIP
    phone = rrect(u + 40, v + 40, 40, 40, 9.); skin = rounded(phone - WALL, np.abs(p.y - (y0 + YC) / 2) - (YC - y0) / 2, 1.2)
    foot = np.maximum(su(rrect(u + 14.6, v + EDGE, 17.5, 5.8, 5.), rrect(u + 7.5, v + 12., 9.5, 15., 6.), 4.), slab(p.y, YC - FOOT, YC))
    wall = mx(-phone, slab(p.y, y0, YC), np.maximum(-u - 16., -v - 15.) if False else mx(-17. - u, -16. - v))
    lip = mx(-(phone + 2.6), slab(p.y, y0, y1), -(u + v) - 17.)
    d = np.maximum(U(foot, wall, lip), skin)
    d = cut(d, np.maximum(phone - .15, slab(p.y, y1 - .05, YC - FOOT)))
    a, b = SX - LEN[1] / 2, SX - LEN[0] / 2                                                                               # bolt, seen from the corner
    k = slot(u - (a + b) / 2, v + EDGE, (b - a) / 2, 1.7)
    head = rrect(u - (a + b) / 2, v + EDGE, (b - a) / 2 + 3.1, 2.85, .3)                                                  # hex head, 5.5 mm across the flats
    return cut(d, np.maximum(k, slab(p.y, -40, 0)), np.maximum(head, slab(p.y, -60, YC - WEB)))
def clamp_slim(p): return clamp(p, THICK["slim"])
def clamp_case(p): return clamp(p, THICK["case"])

CL = lambda th: (-34, 4, YP - th - LIP - 1, YC + 1, -31, 4)
PARTS = {
    "head_cradle": (cradle, 1, (-69, 69, -28, 19, -33, 33), .4, (90, 0, 0), "white"),
    "head_clamp_slim_right": (clamp_slim, 2, CL(THICK["slim"]), .3, (-90, 0, 0), "accent"),
    "head_clamp_case_right": (clamp_case, 2, CL(THICK["case"]), .3, (-90, 0, 0), "accent"),
}
def corners(m, l, w):     # the four clamps for a phone of l x w
    a = m.translate((l / 2, 0, w / 2)); b = a.mirror((1, 0, 0)); return a + b + a.mirror((0, 0, 1)) + b.mirror((0, 0, 1))
if __name__ == "__main__": export(PARTS, "head.pkl")
