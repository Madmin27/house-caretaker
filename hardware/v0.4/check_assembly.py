"""Can it be put together, and does it rest on what it should rest on? check.py only looks for collisions. Run after base.py, turret.py, arms.py, head.py."""
import heapq, sys
from model import *
bad = 0
def say(name, ok, note=""):
    global bad; bad += not ok; print(("ok    " if ok else "FAIL  ") + f"{name:70s} {note}", flush=True)

def way_out(part, walls, centre, goal, reach, first=0., h=.5, limit=60000):
    """Searches small steps and tilts (1 degree) that take the part out of the walls without touching. goal: axis, sign, distance in mm. first: how far to go along -x before that."""
    p0 = part.translate(tuple(-np.array(centre, float))); ax, sg, dist = goal
    put = lambda s: p0.rotate(tuple(float(k) for k in s[3:])).translate(tuple(c + k * h for c, k in zip(centre, s)))
    moves = [tuple(k * (i == j) for j in range(6)) for i in range(6) for k in (1, -1)]
    moves += [tuple((a * (i == j) + sg * b * (j == ax)) for j in range(6)) for i in range(6) if i != ax for a in (1, -1) for b in (1,)]
    seen = {(0,) * 6}; Q = [(0., (0,) * 6)]
    while Q and len(seen) < limit:
        f, s = heapq.heappop(Q)
        if s[ax] * sg * h >= dist: return True
        for m in moves:
            u = tuple(a + b for a, b in zip(s, m))
            if u in seen or any(not lo <= k * h <= hi for k, (lo, hi) in zip(u, reach)) or max(map(abs, u[3:])) > 20: continue
            seen.add(u)
            if vol(put(u), walls) < .5: heapq.heappush(Q, (-1.5 * sg * u[ax] * h + .2 * sum(abs(k) for i, k in enumerate(u) if i != ax) + 2. * max(0, first + u[0] * h), u))
    return False

# --- contact: lower a part by 0.3 mm and see what it touches
low = turn(upper["floor"].translate((0, 0, -.3)), 0); a, b = vol(low, bcomp["bearing"]), vol(low, base["cover"] + base["waist_ring"])
say("upper body rests on the inner race, not on the deck", a > 20 and b < 1, f"lowered 0.3 mm: bearing {a:.0f}, deck {b:.0f} mm3")
k = turn(upper["keeper"].translate((0, 0, .3)), 0); a, b = vol(k, bcomp["bearing"]), vol(k, turn(upper["floor"], 0)); say("keeper clamps the race before it meets the hub", a > 20 and b < 1, f"raised 0.3 mm: race {a:.0f}, hub {b:.0f} mm3")
w = waist_servo.translate((0, 0, -.3)); say("waist servo stands on its ears", vol(w, upper["floor"]) > 5, f"{vol(w, upper['floor']):.0f} mm3")

# --- insertion
near = upper["shell"] ^ bx(0, 75, -52, 52, 90, 130)
for top in (tu.TOP, tu.TOP + 2.5):
    s = bx(SEAT + top - 38, SEAT + top, -29.95, 9.9, SZ - 9.85, SZ + 9.85) + bx(SEAT - 2.5, SEAT, -37, 16.8, SZ - 9.4, SZ + 9.4) + cylx(0, SZ, 2.9, SEAT + top - .1, SEAT + top + 5)
    say(f"shoulder servo goes into the shell (case {top:.1f} mm above the ears)", way_out(s, near, (SEAT, -10, SZ), (2, -1, 24), ((-34, .5), (-12, 12), (-60, 3)), 16.))
for e_, cable in (("rear", bx(-3.5, 3.5, 10, 14.8, 119, 131.5)), ("front", bx(-3.5, 3.5, -34.8, -30, 119, 131.5))):
  for n in ("shell", "neck"): say(f"{n} goes over the waist servo, cable at the {e_}", all(vol((waist_servo + cable).translate((0, 0, -d)), upper[n]) < 1 for d in np.arange(0, 45, 1.)))
t = bx(XS - 27.5, XS + 10.5, -9.95, 9.95, AZ - 30.4, AZ + 10.1) + bx(XS, XS + 2.5, -9.8, 9.8, AZ - 37.4, AZ + 17.2) + bx(XS - 27, XS - 20, -2.6, 2.6, AZ + 10, AZ + 14.8)
say("tilt servo with its cable goes through the neck", all(vol(t.translate((d, 0, 0)), upper["neck"]) < 1 for d in np.arange(0, 45, .5)))
e = bx(arms.UL - 16.9, arms.UL + 5.9, -6.1, 6.1, arms.X0 + 3.3, arms.X0 + 26) + bx(arms.UL - 21.9, arms.UL + 10.9, -6.1, 6.1, arms.EAR, arms.EAR + 2.5); f = arms.FA; z = arms.XC + arms.PV
hs = bx(f - 16.9, f + 5.9, -8.8, 13.9, z - 6.1, z + 6.1) + bx(f - 21.9, f + 10.9, -7.1, -4.6, z - 6.1, z + 6.1)
for n, x0, x1 in (("cable at the far end", -18.1, -16.9), ("cable at the shaft end", 5.9, 7.1)):      # the flat cable lies along the case while the servo goes in
    say(f"elbow servo, {n}", all(vol((e + bx(arms.UL + x0, arms.UL + x1, -2, 2, arms.X0 + 5, arms.X0 + 21)).translate((0, 0, d)), A0["arm_upper_left"]) < 1 for d in np.arange(0, 40, 1.)))
    say(f"hand servo, {n}", all(vol((hs + bx(f + x0, f + x1, -4, 12.5, z - 2, z + 2)).translate((0, -d, 0)), A0["arm_hand_left"]) < 1 for d in np.arange(0, 40, 1.)))

# --- tools: a 6 mm screwdriver from above onto every neck screw, from below onto the horn and keeper screws
free = upper["neck"]; say("screwdriver reaches the neck screws", max(vol(cylz(sx * x, y, 3.1, tu.ZT + 4.2, 230), free) for sx in (1, -1) for x, y in tu.NECK_SCREWS) < 1)
say("screwdriver reaches the horn screw and the keeper", vol(cylz(0, AX, 3.1, 20, HORN_Z - 8), base["cover"]) < 1 or vol(cylz(0, AX, 4., 20, HORN_Z - 3), base["cover"]) < 1 and max(vol(cylz(x, y + AX, 3., 20, ZBR - 2.7), base["cover"]) for x, y in KEEP) < 1)
print("RESULT:", "all clear" if not bad else f"{bad} problems"); sys.exit(bool(bad))
