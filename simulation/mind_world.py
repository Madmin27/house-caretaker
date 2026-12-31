"""A room for the mind of the robot. It offers the same tools as the phone app (android/.../assets/mind/tools.json) and answers with the
picture of the robot's own camera and the report of its senses. Whoever plays the mind sees nothing else.

  python mind_world.py serve 8765 out/       a small server: POST a tool call as JSON, get {"report": ..., "picture": file}
  python mind_world.py film out/ film.mp4    turns the recorded run into a film

The board logic is the real firmware, the geometry is the one of the app (Floor.kt). There is no speech and no object detector here."""
import base64, io, json, os, pickle, sys, time, urllib.request
os.environ.setdefault("MUJOCO_GL", "egl")
from PIL import Image
from robot_sim import *
ASSETS = os.path.join(DIR, "../android/app/src/main/assets/mind"); BODY = json.load(open(os.path.join(ASSETS, "body.json")))
FOVY = 54.; W_, H_ = 640, 480

# ---------------------------------------------------------------- the room
def box(x, y, z, a, b, c, rgba, extra=""): return f'<geom type="box" pos="{x} {y} {z}" size="{a} {b} {c}" rgba="{rgba}" group="0" {extra}/>'
def open_box(x, y, a=.15, b=.12, h=.045, rgba=".95 .75 .15 1"):
    t = .004; return box(x, y, .009, a, b, t, rgba) + "".join(box(x + s * a, y, h, t, b, h, rgba) + box(x, y + s * b, h, a, t, h, rgba) for s in (1, -1))
def room(seed, falling=False):
    """Walls and furniture stand still; the toys, the toy box and a puddle lie somewhere else for every seed. falling: the ball lies at the edge of the table."""
    r = np.random.default_rng(seed); wall, wood, cloth = ".90 .88 .82 1", ".45 .30 .18 1", ".35 .42 .55 1"
    g = FLOOR + "".join(box(x, y, .6, a, b, .6, wall) for x, y, a, b in ((2., -1., .03, 2.), (-2., -1., .03, 2.), (0, 1., 2., .03), (0, -3., 2., .03)))
    g += box(1.55, -1.2, .16, .38, .75, .10, cloth) + box(1.83, -1.2, .35, .1, .75, .28, cloth) + "".join(box(1.55, -1.2 + s * .8, .22, .38, .07, .2, cloth) for s in (1, -1))          # sofa
    g += box(-1.35, -2.2, .42, .45, .35, .02, wood) + "".join(box(-1.35 + i * .4, -2.2 + j * .3, .2, .025, .025, .2, wood) for i in (1, -1) for j in (1, -1))                               # table
    g += box(-1.7, .55, .43, .28, .30, .43, ".93 .94 .95 1") + '<geom type="cylinder" fromto="-1.43 .55 .45 -1.40 .55 .45" size=".17" rgba=".25 .28 .33 1" group="0"/>'                  # washing machine
    g += box(.2, -2.85, .45, .5, .12, .45, ".55 .38 .24 1") + "".join(box(.2, -2.73, z, .46, .005, .1, c) for z, c in ((.2, ".75 .3 .25 1"), (.5, ".25 .5 .45 1"), (.78, ".8 .7 .35 1")))   # book shelf
    g += f'<geom type="box" size=".62 .5 .004" pos="0 -1.35 .004" rgba=".62 .30 .28 1" group="0" friction=".9 .02 .003" condim="6"/>'
    free = lambda: np.array([r.uniform(-1.2, .95), r.uniform(-2.35, .2)]); far = lambda p, q, d: all(np.hypot(*(p - k)) > d for k in q); used = [np.zeros(2), np.array([-1.35, -2.2])]
    def spot(d):
        while True:
            p = free()
            if far(p, used, d) and not (abs(p[0] + 1.35) < .6 and abs(p[1] + 2.2) < .5): used.append(p); return p
    b, c, k = spot(.7), spot(.55), spot(.55); z = .012
    if falling: k = np.array([-1.0 + r.uniform(-.05, .05), -1.862]); high = .44
    else: high = z
    g += open_box(*b) + toy("cube", (*c, .014 + z), .014, .02, ".10 .35 .90 1", yaw=float(r.uniform(0, 90))) + toy("ball", (*k, .018 + high), .018, .015, ".90 .15 .15 1", "sphere", "1 .02 .0006")
    w = np.array([-1.25 + r.uniform(-.1, .1), .45 + r.uniform(-.15, .1)]); g += f'<geom type="ellipsoid" pos="{w[0]} {w[1]} .0005" size=".22 .16 .0012" rgba=".45 .65 .85 .75" group="0" contype="0" conaffinity="0"/>'
    return g, dict(box=b, cube=c, ball=k, puddle=w)

# ---------------------------------------------------------------- what the phone computes: from a point in the picture to a point on the floor (Floor.kt)
def floor_point(x, y, pan, tilt, height=0., pitch=None, roll=0., k=BODY, fovy=FOVY, aspect=W_ / H_):
    """Forward and left of the middle between the wheels, in mm; None above the horizon. pitch and roll of the camera come from the
    phone's gravity sensor, so a robot that leans on the edge of a rug still aims well. Roll: left side up is positive."""
    p, t, e, f = np.radians(pan), np.radians(tilt), np.radians(tilt if pitch is None else pitch), np.radians(roll); v = np.tan(np.radians(fovy / 2)); r, u = (x - .5) * 2 * v * aspect, (.5 - y) * 2 * v
    left, u = -r * np.cos(f) - u * np.sin(f), -r * np.sin(f) + u * np.cos(f); ahead, up = np.cos(e) - u * np.sin(e), np.sin(e) + u * np.cos(e)
    if up > -.03: return None
    d = (k["tiltHeight"] + k["cameraForward"] * np.sin(t) + k["cameraUp"] * np.cos(t) - height) / -up; a, b = k["cameraForward"] * np.cos(t) - k["cameraUp"] * np.sin(t) + d * ahead, -k["cameraSide"] + d * left
    return float(a * np.cos(p) - b * np.sin(p) - k["waistBehind"]), float(a * np.sin(p) + b * np.cos(p))
class World:
    def __init__(w, out, seed=0, language="English", request=None, falling=False):
        w.out = out; os.makedirs(out, exist_ok=True); w.falling = falling; g, w.truth = room(seed, falling); w.s = s = Robot(scene=g); s.start(0, 0); falling or s.wake(); w.cam = None; w.n = 0; w.pan = w.tilt = 0
        w.notes = []; w.next_note = 1; w.x = w.y = 0.; w.yaw = 0.; w.log = []; w.track = []; w.language = language; w.last = s.pos(); w.wheels = [s.wheel(n) for n in "lr"]; w.request = request; w.seed = seed; w.done = False; w.holding = {}
        s.each = w.record; w.opt = mujoco.MjvOption(); w.opt.geomgroup[:] = [1, 1, 0, 0, 0, 0]; w.opt.sitegroup[:] = 0; w.rng = np.random.default_rng(seed + 100)
    def night_watch(w):
        """The phone sleeps, the board listens. The ball rolls off the table; the board reports the direction of the bang, and the app turns the waist there
        (Thinker.kt, BoardSound.SOUND). Which direction the microphones would give is worked out from the place of the bang, with an error of a few degrees."""
        s = w.s; s.alive = False; s.send(13); s.run(3.); j = s.m.body("ball").jntadr[0]; v, q = s.m.jnt_dofadr[j], s.m.jnt_qposadr[j]
        t0 = s.t; w.log.append(dict(t=0., thought="", name="asleep", input={})); s.d.qvel[v + 1] = .28; s.d.qvel[v] = .06
        s.until(lambda k: k.d.qpos[q + 2] < .03, 4); w.log[-1].update(result="", picture=None, end=s.t); x, y, yaw = s.pos(); b = s.d.qpos[q:q + 2]
        turn = np.degrees(np.angle(np.exp(1j * (np.arctan2(b[1] - y, b[0] - x) + np.pi / 2 - yaw)))) + w.rng.normal(0, 4); bearing = int(np.clip(turn, -80, 80))
        t = s.t; w.log.append(dict(t=t, thought="", name="heard", input=dict(bearing=bearing))); s.run(.7); s.alive = True; s.run(.3); s.wake(); s.waist(bearing); w.pan = bearing; s.run(.4); pic = w.picture()
        w.log[-1].update(result="", picture=pic, end=s.t); w.save()
        return f"You heard a sudden sound {'on your left' if bearing > 15 else 'on your right' if bearing < -15 else 'in front of you'} ({bearing} deg). Your waist has turned there if it could. A sound from behind can seem to come from in front.", pic
    def record(w, q):
        if q.ticks % 2 == 0: w.track.append((q.t, q.d.qpos.astype(np.float32).copy()))
        p = q.pos(); turned = float(np.angle(np.exp(1j * (p[2] - w.last[2])))) * 1.004; w.last = p; wh = [q.wheel(n) for n in "lr"]; way = sum(a - b for a, b in zip(wh, w.wheels)) / 2 * B.RW / 1000; w.wheels = wh
        w.yaw += turned; w.x += way * np.cos(w.yaw); w.y += way * np.sin(w.yaw)       # wheels and gyro: slip on a carpet goes unnoticed here
    def picture(w, big=False):
        w.n += 1; f = os.path.join(w.out, f"{w.n:03d}{'_large' if big else ''}.jpg"); size = (960, 1280) if big else (H_, W_)
        if big: w.s.m.vis.global_.offheight = 960; r = mujoco.Renderer(w.s.m, 960, 1280)
        else: w.cam = r = w.cam or mujoco.Renderer(w.s.m, H_, W_)
        r.update_scene(w.s.d, "phone", w.opt); im = Image.fromarray(r.render()); im.save(f, quality=80)
        if big: r.close()
        return f
    def report(w):
        s = w.s; front = s.sensors()[0]; p = lambda v: int(round(v)); near = [n for n in w.notes if n[2]]
        out = [f"where: {w.x:.2f} m ahead and {w.y:.2f} m left of where you started, heading {p(np.degrees(np.angle(np.exp(1j * w.yaw))))} deg (estimated)", f"looking: pan {w.pan}, tilt {w.tilt}",
               "ahead: " + (f"something {p(front / 10)} cm in front of your wheels" if 0 < front < 1200 else "nothing within 1.2 m"), "wheels: allowed" + (", stopped by a drop ahead" if s.flag("Cliff") else ", stopped by an obstacle" if s.flag("ObstacleStop") else "")
               + (f", FAULT {s.st[2]}" if s.st[2] else ""), "hands: " + ", ".join(f"{n} {'closed on something?' if n in w.holding else 'empty'}" for n in ("left", "right")) + ". Your eye is at your right end: you can see your right hand when it is folded, not the left one", "battery: 78 %", f"language: {w.language}"]
        if w.notes: out.append("you remember: " + "; ".join(f"[{a}] {b}" + (f" (at {c[0]:.1f} m ahead, {c[1]:.1f} m left)" if c else "") for a, b, c in w.notes))
        return "\n".join(out)
    def lean(w):                                                   # pitch and roll of the camera as the phone measures them, with an error
        C = w.s.d.camera("phone").xmat.reshape(3, 3); return np.degrees([np.arcsin(-C[2, 2]), np.arcsin(-C[2, 0])]) + w.rng.normal(0, .2, 2)
    def drive(w, turn, mm):
        s = w.s; msg = []
        if abs(w.pan) > 0: s.waist(0); w.pan = 0
        if abs(turn) >= 1:
            a = s.pos()[2]; s.move(0, turn); s.run(.2); got = np.degrees(np.angle(np.exp(1j * (s.pos()[2] - a - np.radians(turn))))) + turn; msg.append(f"turned {got:.0f} of {turn:.0f} deg")
            if abs(got - turn) > 5: return msg[0] + ", then something held a wheel, so you did not drive. There may be a thing right beside you: back off first"      # never drive in a direction nobody chose
        if abs(mm) >= 5:
            x, y, _ = s.pos(); done = 0; ok = True
            ok = s.move(int(round(mm))); s.run(.15); x2, y2, _ = s.pos(); got = np.hypot(x2 - x, y2 - y) * 1000; msg.append(f"drove {got / 10:.0f} of {abs(mm) / 10:.0f} cm" + (" backwards" if mm < 0 else "") + ("" if ok else ", then the board stopped you: " + ("a drop ahead" if s.flag("Cliff") else "an obstacle" if s.flag("ObstacleStop") else f"fault {s.st[2]}" if s.st[2] else "you may not drive further back without having seen the way" if s.flag("ReverseLimit") else "something held the wheels")))
        return ", ".join(msg) or "stayed where you are"
    def reach(w, p, up, sg, side, a):
        """The thing lies at p. Drives beside it, aims with the waist and uses the hand."""
        s = w.s; S = BODY["gripSide"]; fw = BODY["gripForward" if up else "dropForward"]; hand = lambda pan: (fw * np.cos(np.radians(pan)) - S * np.sin(np.radians(pan)) - BODY["waistBehind"], fw * np.sin(np.radians(pan)) + S * np.cos(np.radians(pan)))
        want = hand(BODY["reachPan"]) if up else (hand(50)[0], max(hand(50)[1], 112 + a.get("across", 30) * 5))      # a box stays clear of the wheel, the hand comes over its near half
        d2 = p[0] ** 2 + p[1] ** 2; b = sg * want[1]
        if d2 < b * b + 1: return "too close: drive back a little and point at it again"
        way = np.sqrt(d2 - b * b); turn = float(np.degrees(np.arctan2(p[1], p[0]) - np.arctan2(b, way))); way = float(way - want[0])
        if way < -290: return "too close: drive back a little and point at it again"
        x0, y0, h0 = w.x, w.y, w.yaw; r = w.drive(turn, way)
        if "held a wheel" in r: return r
        def rest():                                                # where the thing is now, from what wheels and gyro say
            c, n = np.cos(h0), np.sin(h0); X, Y = (w.x - x0) * 1000, (w.y - y0) * 1000; gx, gy = c * p[0] - n * p[1] - X, n * p[0] + c * p[1] - Y; c, n = np.cos(w.yaw), np.sin(w.yaw); return c * gx + n * gy, sg * (-n * gx + c * gy)
        for _ in range(3):
            q = rest(); reach_ = np.hypot(fw, S); a0 = np.degrees(np.arctan2(fw, S)); pan = float(np.clip(a0 - np.degrees(np.arccos(np.clip(q[1] / reach_, -1, 1))), 8, a0)) if up else 50.; more = float(q[0] - hand(pan)[0])
            if abs(more) > 5 and s.st[2] == 0 and _ < 2: s.move(int(round(more))); s.run(.15)      # the app waits as well: a rolling wheel has not been counted yet
        if abs(more) > (25 if up else 45): return r + "; did not get there, so the arm stayed as it is"
        if up and abs(q[1] - hand(pan)[1]) > 15: return r + "; you came past too far to the side, so the arm stayed as it is: drive back a little and point at it again"
        w.pan = int(round(sg * pan)); name = a.get("side", "left"); ok = s.waist(w.pan) and s.arm(side, LIFT) and (not up or s.hand(side, 100)) and s.arm(side, REACH if up else DROP)
        if not ok: return r + "; the board refused the arm"
        if up: s.hand(side, percent(a.get("width", 3) * 10)); s.arm(side, LIFT); w.holding[name] = 1; w.tilt = -10; s.head(-10); s.run(.4); return r + "; lowered the hand, closed it and lifted it"
        s.hand(side, 100); s.run(.6); s.arm(side, LIFT); s.arm(side, REST); w.holding.pop(name, 0); return r + "; opened the hand over the box"
    def tool(w, name, a):
        s = w.s; side = {"left": LEFT, "right": RIGHT}.get(a.get("side"), LEFT); sg = 1 if side == LEFT else -1; big = False; r = ""
        if name == "look": w.pan = int(np.clip(a["pan"], -88, 88)); w.tilt = int(np.clip(a["tilt"], -10, 30)); s.head(w.tilt); r = "" if s.waist(w.pan) else "refused by the board"; s.run(.4)
        elif name == "go": r = w.drive(np.clip(a["turn"], -180, 180), np.clip(a["forward"], -30, 60) * 10)
        elif name == "go_to":
            p = floor_point(a["x"], a["y"], w.pan, w.tilt, 0, *w.lean())
            if p is None: r = "that point is not on the floor, or it is too far away: point at where the thing touches the floor"
            else:
                d = np.hypot(*p); way = d - BODY["front"] - a.get("stop_before", 15) * 10; r = f"that point is about {d / 10:.0f} cm away, {np.degrees(np.arctan2(p[1], p[0])):.0f} deg to your left; " + w.drive(np.degrees(np.arctan2(p[1], p[0])), np.clip(way, -300, 1000))
        elif name in ("pick_up", "put_down"):
            up = name == "pick_up"; p = floor_point(a["x"], a["y"], w.pan, w.tilt, min(a.get("width", 3), 4) * 5 if up else a.get("height", 0) * 10, *w.lean())
            if p is None: r = "that point is not on the floor: point at the thing itself"
            else:
                d = np.hypot(*p); near = 440 if up else 620
                if d > near:
                    turn = np.degrees(np.arctan2(p[1], p[0])); r = f"too far for a good aim ({d / 10:.0f} cm); " + w.drive(turn, d - (330 if up else 480)) + ". Point at it again"
                else: r = w.reach(p, up, sg, side, a)
        elif name == "arm": r = "" if s.arm(side, "rest lift reach drop raise".split().index(a["pose"])) else "refused by the board"
        elif name == "hand": r = "" if s.hand(side, a["open"]) else "refused by the board"; a["open"] > 50 and w.holding.pop(a["side"], 0)
        elif name == "examine": big = True
        elif name == "say": s.run(1.5); r = "said"
        elif name == "ask": s.run(2.5); r = "nobody answered"
        elif name == "tell_owner": r = "sent"
        elif name == "remember": w.notes.append((w.next_note, a["text"], (w.x, w.y) if a.get("here") else None)); w.next_note += 1; r = "remembered"
        elif name == "forget": w.notes = [n for n in w.notes if n[0] != a["number"]]; r = "forgotten"
        elif name == "think_harder": r = "the stronger mind takes over"
        elif name == "rest": w.done = True; s.run(1.); r = "resting"
        else: r = "no such tool"
        still = name in ("say", "tell_owner", "remember", "forget", "think_harder", "rest", "ask"); return r or "done", None if still else w.picture(big)
    def step(w, name, a, thought=""):
        t = w.s.t; w.log.append(dict(t=t, thought=thought, name=name, input=a)); r, pic = w.tool(name, a); w.log[-1].update(result=r, picture=pic, end=w.s.t); w.save(); return r, pic
    def save(w): pickle.dump(dict(seed=w.seed, falling=w.falling, log=w.log, track=w.track, request=w.request, truth=w.truth), open(os.path.join(w.out, "run.pkl"), "wb"))

def serve(port, out, seed, falling=False):
    from http.server import BaseHTTPRequestHandler, HTTPServer
    w = World(out, seed, falling=falling)
    class H(BaseHTTPRequestHandler):
        def do_POST(h):
            q = json.loads(h.rfile.read(int(h.headers["Content-Length"]))); 
            if q["name"] == "start": w.request = q["input"].get("request"); r, pic = w.night_watch() if falling else ("", w.picture())
            else: r, pic = w.step(q["name"], q.get("input", {}), q.get("thought", ""))
            b = json.dumps(dict(result=r, picture=pic, report=w.report() if pic else None)).encode(); h.send_response(200); h.end_headers(); h.wfile.write(b)
        def log_message(h, *a): pass
    print("ready", flush=True); HTTPServer(("127.0.0.1", port), H).serve_forever()

def film(out, name, stills=(), part=0, parts=1):
    """The room from outside, what the robot's camera sees, and what the mind says before each step."""
    import subprocess, textwrap; from PIL import ImageDraw, ImageFont
    q = pickle.load(open(os.path.join(out, "run.pkl"), "rb")); g, _ = room(q["seed"]); r = Robot(scene=g); m, d = r.m, r.d; T = np.array([t for t, _ in q["track"]]); Q = [k for _, k in q["track"]]
    FPS, W, H = 25, 1280, 720; m.vis.global_.offwidth, m.vis.global_.offheight = W, H; big, eye = mujoco.Renderer(m, H, W), mujoco.Renderer(m, 288, 384); opt = mujoco.MjvOption(); opt.geomgroup[:] = [1, 1, 0, 0, 0, 0]; opt.sitegroup[:] = 0
    F = lambda z, b="": ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf", z); f1, f2, f3 = F(23), F(17, "-Bold"), F(15)
    out_ = None if stills else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-threads", "1", "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", name], stdin=subprocess.PIPE)
    look = None; n = 0; kept = []; last = ""
    def frame(t, thought, act):
        nonlocal look, n
        n += 1
        if stills and not any(abs(n / FPS - v) < .5 / FPS for v in stills): return
        d.qpos[:] = Q[min(int(np.searchsorted(T, t)), len(Q) - 1)]; mujoco.mj_forward(m, d); p = np.array([*r.pos()[:2], .1]); look = p if look is None or stills else look + (p - look) * .05
        if parts > 1 and not part * total <= n * parts < (part + 1) * total: return
        c = mujoco.MjvCamera(); c.lookat, c.distance, c.azimuth, c.elevation = look * [.75, .75, 1] + [0, -.25, 0], 2.7, 62, -42; big.update_scene(d, c, opt); im = Image.fromarray(big.render()); eye.update_scene(d, "phone", opt); im.paste(Image.fromarray(eye.render()), (W - 404, 20))
        k = ImageDraw.Draw(im, "RGBA"); k.rectangle((W - 406, 18, W - 19, 309), outline=(125, 232, 255), width=2); k.text((W - 398, 284), "what the robot sees", font=f3, fill="white", stroke_width=2, stroke_fill=(0, 0, 0))
        k.rounded_rectangle((14, 12, 700, 62), 10, fill=(10, 16, 30, 150)); k.text((26, 17), "Simulation, no real robot yet. Claude Opus 5.6 chooses every step from the robot's own picture.\nThe route is not scripted. Earlier tries of this room led to repairs of the tools.", font=F(13), fill="white")
        lines = textwrap.wrap(thought, 82)[:3]; h = 30 * len(lines) + (34 if act else 8) + 20; k.rounded_rectangle((28, H - 24 - h, 1140, H - 24), 14, fill=(10, 16, 30, 205))
        for i, l in enumerate(lines): k.text((48, H - 14 - h + 30 * i), l, font=f1, fill="white")
        if act: k.text((48, H - 52), act, font=f2, fill=(125, 232, 255))
        if stills: kept.append(im)
        else: out_.stdin.write(im.tobytes())
    plan = []
    for e in q["log"]:
        a = e["input"]; a = a if isinstance(a, dict) else {}; new = e["thought"]; last = new or last; name_ = e["name"]
        say = {"say": "says: ", "tell_owner": "message to the owner: "}.get(name_); act = name_.replace("_", " ") + "  " + ", ".join(f"{k} {v}" for k, v in a.items() if k not in ("text", "summary", "here"))
        if say: last = say + a.get("text", "")
        if name_ in ("remember", "rest"): last = new or (("remembers: " + a["text"]) if name_ == "remember" else a.get("summary", ""))
        span = e["end"] - e["t"]; read = len(last) / 26 + .6 if (new or say or name_ in ("remember", "rest")) else .3; k = max(1, int(FPS * max(read, span / 4)))
        plan += [(e["t"] + span * i / k, last, act) for i in range(k)]
    total = len(plan) + 1
    for f in plan: frame(*f)
    if stills: w = Image.new("RGB", (W, 360 * -(-len(kept) // 2))); [w.paste(i.resize((640, 360)), (j % 2 * 640, j // 2 * 360)) for j, i in enumerate(kept)]; w.save(name)
    else: out_.stdin.close(); out_.wait()
    print(f"{n / FPS:.0f} s")

if __name__ == "__main__":
    if sys.argv[1] == "film" and len(sys.argv) > 4: film(sys.argv[2], sys.argv[3], [float(v) for v in sys.argv[4:]])
    elif sys.argv[1] == "film":                                  # one process per processor, then joined
        import subprocess
        n = os.cpu_count(); p = [f"{sys.argv[3]}.{i}.mp4" for i in range(n)]; k = [subprocess.Popen([sys.executable, __file__, "part", sys.argv[2], f, str(i), str(n)]) for i, f in enumerate(p)]; assert not any(j.wait() for j in k)
        open(p[0] + ".txt", "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in p)); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", p[0] + ".txt", "-c", "copy", "-movflags", "+faststart", sys.argv[3]], check=True); [os.remove(f) for f in p + [p[0] + ".txt"]]
    elif sys.argv[1] == "part": film(sys.argv[2], sys.argv[3], (), int(sys.argv[4]), int(sys.argv[5]))
    if sys.argv[1] == "serve": serve(int(sys.argv[2]), sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 0, "falling" in sys.argv)
