# Arms v0.4, real dimensions in mm, in the frame of the upper body (turret.py). Left arm; the right one is its mirror image.
# Local axes of a link: x along the link (a), y towards its underside (b), z = world x (away from the body).
# Joints: shoulder MG996R in the torso, elbow and hand MG90S. Run this file to write stl/arm_*.stl and arms.pkl.
from sdf import *
from base import slab, mx, cut, rrect, rounded
from turret import SY, SZ, SEAT, TOP, HORN_GAP
import numpy as np

HORN = SEAT + TOP + HORN_GAP            # outer face of the shoulder horn
X0, X1 = 110., 139.           # upper arm, inner and outer face
UL = 95.                      # shoulder to elbow
EAR = X0 + 22.                # underside of the elbow servo ears
P0, P1 = 104.5, 109.5         # inner elbow plate
Q0, Q1 = 142.5, 147.5         # outer elbow plate (separate part)
HX0, HX1 = 106., 149.         # hand housing
XC, PV, FA = 127., 13., 48.   # centre of the hand, half distance and position of the finger pivots
TIP, GRIP = 60., 42.          # finger length and gripping point, from the pivot
OPEN, SHUT = 20., -7.        # finger angles in degrees
HORN_TOP = 17.6               # upper face of the finger horn above the servo axis plane

def box3(p, a0, a1, b0, b1, z0, z1, r=0.):
    return box(p.t((a0 + a1) / 2, (b0 + b1) / 2, (z0 + z1) / 2), (a1 - a0) / 2, (b1 - b0) / 2, (z1 - z0) / 2, r)
def cylz(p, a, b, r, z0, z1): return np.maximum(L(p.x - a, p.y - b) - r, slab(p.z, z0, z1))
def cyly(p, a, z, r, b0, b1): return np.maximum(L(p.x - a, p.z - z) - r, slab(p.y, b0, b1))
def capz(p, A, C, r0, r1): return cap(P(p.x, p.y, p.z * 0), A + (0,), C + (0,), r0, r1)
def horn_pocket(u, v, w, lo, hi):   # two-arm MG90S horn: 19 x 5.6 mm, hub 7.4 mm
    return mx(np.minimum(np.maximum(np.abs(u) - 9.8, np.abs(v) - 2.9), L(u, v) - 3.9), lo - w, w - hi)

def upper_arm(p):
    d = su(box3(p, -17, UL + 14.4, -11, 11, X0, X1, 5.), rounded(L(p.x, p.y) - 16, np.abs(p.z - (X0 + X1) / 2) - (X1 - X0) / 2, 5.), 6.)
    d = np.maximum(d, L(np.maximum(p.x - (UL - 1), 0), p.y) - 16)
    d = np.maximum(d, L(np.minimum(p.x, 0), p.y) - 16)                                                         # stays above the deck in every pose
    d = su(d, cylz(p, 0, 0, 13, HORN, X0 + 4), 3.); d = np.maximum(d, HORN - p.z)
    d = ss(d, mx(np.abs(np.abs(p.y) - 7) - .8, slab(p.x, 24, 66), X1 - 1. - p.z), .6)                          # panel lines
    d = cut(d, cylz(p, 0, 0, 4.2, 60, 200), cylz(p, 0, 0, 10.4, HORN - 1, HORN + 2.4))                         # horn screw, 20.5 mm round horn
    for k in range(4):
        c, s = np.cos(k * np.pi / 2 + .785), np.sin(k * np.pi / 2 + .785)
        d = cut(d, np.maximum(capz(p, (6.6 * c, 6.6 * s), (8 * c, 8 * s), .9, .9), slab(p.z, HORN - 1, HORN + 14)))
    d = cut(d, box3(p, UL - 17.2, UL + 6.2, -6.4, 6.4, X0 + 3, 200), box3(p, UL - 22.2, UL + 11.2, -6.4, 6.4, EAR, 200))   # elbow servo
    for a in (UL - 19.4, UL + 8.6): d = cut(d, cylz(p, a, 0, .8, EAR - 12, EAR + 1))
    d = cut(d, cylz(p, UL, 0, 4.2, X0 - 1, X0 + 3.1))                                                          # trunnion of the forearm
    d = cut(d, box3(p, UL - 27, UL - 17, -2.8, 2.8, X0 + 4, X0 + 13), box3(p, UL - 27, UL - 21, 0, 20, X0 + 4, X0 + 13), box3(p, UL + 5.5, UL + 9.5, 0, 20, X0 + 4, X0 + 10))       # cable, whichever end it comes out of
    return cut(d, box3(p, UL - 18.6, UL + 7.6, -2.3, 2.3, X0 + 4, 200))                                        # room for the flat cable while the servo goes in

def hand(p):   # forearm and hand housing in one
    d = box3(p, 18, 61, -11, 16.5, HX0, HX1, 6.)
    d = cut(d, box3(p, 0, 26, -30, 30, Q0 - .15, 200))                                                         # seat of the outer plate
    d = U(d, np.maximum(capz(p, (0, 0), (22, 2.5), 11.5, 13), slab(p.z, P0, P1)), cylz(p, 0, 0, 3.9, P1 - .5, P1 + 3.2))
    zs = XC + PV                                                                                               # finger servo, shaft up
    d = cut(d, box3(p, FA - 17.2, FA + 6.2, -20, 14.2, zs - 6.4, zs + 6.4), box3(p, FA - 22.2, FA + 11.2, -20, -4.5, zs - 6.4, zs + 6.4))
    for a in (FA - 19.4, FA + 8.6): d = cut(d, cyly(p, a, zs, .8, -5, 7))
    d = U(d, cyly(p, FA, XC - PV, 4.8, -12.6, 0)); d = cut(d, cyly(p, FA, XC - PV, 1.25, -20, 6))              # pivot of the other finger
    for b in (-6.5, 11): d = cut(d, cylz(p, 21.5, b, 1.25, Q0 - 12, 200))
    d = cut(d, box3(p, 10, FA - 15, 5.2, 10.8, zs - 4.5, zs + 4.5), box3(p, FA + 5, FA + 20, 7.5, 13.5, zs - 3, zs + 3), box3(p, FA - 18.6, FA + 7.6, -20, 13.5, zs - 2.3, zs + 2.3))                                                    # cable
    return ss(d, mx(np.abs(np.abs(p.z - XC) - 14) - .8, slab(p.x, 30, 56), 15.5 - p.y), .6)

def elbow_plate(p):
    d = mx(capz(p, (0, 0), (17, 2.3), 11.5, 13.), slab(p.z, Q0, Q1), p.x - 25.7)
    d = cut(d, horn_pocket(p.x, p.y, p.z, Q0 - 1, Q0 + 2.2), cylz(p, 0, 0, 2.6, 100, 200))
    for u in (-7, 7): d = cut(d, cylz(p, u, 0, .9, 100, 200))
    for b in (-6.5, 11): d = cut(d, cylz(p, 21.5, b, 1.7, 100, 200), cylz(p, 21.5, b, 3.2, Q1 - 1.8, 200))
    return d

TEETH = 20
def gear(u, v, phase):        # rounded trapezoid teeth, module 1.3, pitch radius 13
    r, t = L(u, v), np.arctan2(v, u); w = np.abs(((t * TEETH / (2 * np.pi) + phase) % 1) - .5) * 2       # 1 on a tooth, 0 in a gap
    return (r - (PV + np.clip((w - .56) * 4.6, -1.35, 1.0))) * .6
def finger(p, driven):        # local: u along, v outwards, w up
    u, v, w = p.x, p.y, p.z
    d = np.maximum(gear(u, v, .25 if driven else .75), slab(w, 13, 20))
    if not driven: d = np.minimum(np.maximum(d, v + 2.), np.maximum(L(u, v) - 8.5, slab(w, 13, 20)))         # teeth only where they mesh, clear of the fender and the head
    neck = mx(np.abs(v) - 5.5, slab(u, 6, 27), slab(w, 13, 20), 15.2 - L(u, v + 2 * PV))
    d = np.maximum(U(d, su(neck, box3(p, 20, TIP, -2.5, 3.5, -10, 20, 1.4), 3.)), slab(w, -10, 20))
    for uu in (31, 52):
        for ww in (-4, 6): d = cut(d, np.maximum(L(u - uu, w - ww) - 1.6, slab(v, -9, 9)))                    # buttons of the soft pad
    if not driven: return cut(d, L(u, v) - 1.65, np.maximum(L(u, v) - 3.4, 17 - w))
    d = cut(d, horn_pocket(u, v, w, 0, HORN_TOP), np.maximum(L(u, v) - 6.6, w - 14.9), L(u, v) - 1.6)
    for k in (-7, 7): d = cut(d, L(u - k, v) - .8)
    return d
def finger_driven(p): return finger(p, True)
def finger_follower(p): return finger(p, False)
def pad(p):                   # TPU, pushed onto the finger; v = 0 lies on the finger face
    u, v, w = p.x, p.y, p.z
    d = np.maximum(box3(p, 22, TIP - 1, -2.6, 1, -9, 19, 1.), v)
    d = cut(d, np.maximum(np.abs((u % 5) - 2.5) - .7, v + 1.8))
    for uu in (31, 52):
        for ww in (-4, 6): d = U(d, np.maximum(L(u - uu, w - ww) - 1.45, slab(v, -.5, 7.4)), np.maximum(L(u - uu, w - ww) - 2.1, slab(v, 6.2, 7.4)))
    return d

# name: (function, bounds, resolution, print rotation, material for the pictures)
PARTS = {
    "arm_upper": (upper_arm, (-19, 111, -19, 19, HORN - 1, X1 + 1), .4, (180, 0, 0), "accent"),
    "arm_hand": (hand, (-13, 62, -15, 18, P0 - 1, HX1 + 1), .4, (-90, 0, 0), "white"),
    "arm_elbow_plate": (elbow_plate, (-13, 27, -13, 18, Q0 - 1, Q1 + 1), .4, (180, 0, 0), "accent"),
    "arm_finger_driven": (finger_driven, (-15, 61, -16, 16, -11, 21), .35, (180, 0, 0), "dark"),
    "arm_finger_follower": (finger_follower, (-15, 61, -16, 16, -11, 21), .35, (180, 0, 0), "dark"),
}
SHARED = {"arm_pad_TPU": (pad, (21, 60, -4, 9, -10, 20), .35, (-90, 0, 0), "rubber")}

# ---------------------------------------------------------------- the left arm in the world; angles in degrees, 0 = forwards, 90 = up
def link(m, ang, y, z):
    c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    return m.transform(np.array([[0, 0, 1, 0], [-c, -s, 0, y], [s, -c, 0, z]]))
def elbow(up): return SY - UL * np.cos(np.radians(up)), SZ + UL * np.sin(np.radians(up))
def in_hand(m, driven, f):    # finger frame (u, v, w) to hand frame (a, b, z), finger opened by f degrees
    c, s = np.cos(np.radians(f)), np.sin(np.radians(f)); k = 1 if driven else -1
    return m.transform(np.array([[c, -s * k, 0, 0], [s * k, c, 0, 0], [0, 0, 1, 0]])).transform(np.array([[1, 0, 0, FA], [0, 0, -1, 0], [0, 1, 0, XC + k * PV]]))
def arm(M, up, fore, f):      # M: solids by name. The follower is modelled with v outwards, so it is flipped here.
    y, z = elbow(up); H = lambda m: link(m, fore, y, z); flip = lambda m: m.mirror((0, 1, 0)); soft = M["arm_pad_TPU"].translate((0, -2.5, 0))
    return {"upper_arm": link(M["arm_upper_left"], up, SY, SZ), "hand": H(M["arm_hand_left"]), "elbow_plate": H(M["arm_elbow_plate_left"]),
            "finger_out": H(in_hand(M["arm_finger_driven_left"], True, f)), "finger_in": H(in_hand(flip(M["arm_finger_follower_left"]), False, f)),
            "pads": H(in_hand(soft, True, f)) + H(in_hand(flip(soft), False, f))}
# (shoulder, forearm, finger opening); big: a 40 mm toy
POSES = {"rest": (4., 82., SHUT), "reach": (-33., -34., OPEN), "grab": (-33., -34., 6.), "lift": (20., 15., 6.), "drop": (32., -12., OPEN),
         "raise": (48., 100., SHUT), "wave": (48., 100., OPEN), "grab_big": (-33., -34., 17.), "lift_big": (20., 15., 17.), "drop_big": (32., -12., 17.)}

if __name__ == "__main__":
    P2 = {}
    for n, (f, bb, h, rot, mt) in PARTS.items(): P2[n + "_left"] = (f, 1, bb, h, rot, mt)
    for n, (f, bb, h, rot, mt) in SHARED.items(): P2[n] = (f, 4, bb, h, rot, mt)
    export(P2, "arms.pkl")
