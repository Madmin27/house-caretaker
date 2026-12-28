"""Films the robot on sills, a carpet and the charging dock. python film_floor.py out.mp4 [still seconds...]
The route is scripted, and the start in front of the dock is exact: the robot cannot find or aim at the dock by itself yet."""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
from robot_sim import *
OUT = sys.argv[1]; STILLS = [float(v) for v in sys.argv[2:]]; FPS, WW_, HH_ = 25, 1280, 720
def wall(x, y, z, a, b_, c, rgba): return f'<geom type="box" pos="{x} {y} {z}" size="{a} {b_} {c}" rgba="{rgba}" group="0"/>'
def carpet(y, l, h=.012, crr=.004, sink=.004, x=0, w=.9, rgba=".52 .20 .20 1"): return f'<geom type="box" size="{w} {l} {h / 2}" pos="{x} {y} {h / 2}" rgba="{rgba}" group="0" friction=".9 .02 {crr}" condim="6" priority="1" solref=".03 1.2" solimp=".3 .95 {sink} .5 2"/>'
SILL, RUG, DY = -.55, -1.75, .50                             # DY: contacts of the dock
scene = (FLOOR + f'<geom type="box" size=".45 .025 .0075" pos="0 {SILL} .0075" rgba=".42 .30 .20 1" group="0" friction="1 .005 .0001"/>'
         + "".join(wall(s * 1.1, SILL, .035, .65, .05, .035, ".88 .87 .84 1") for s in (1, -1))
         + carpet(RUG, .62) + wall(0, RUG, .0121, .78, .5, .0002, ".70 .36 .30 1").replace("/>", ' contype="0" conaffinity="0"/>') + dock_scene(0, DY, 0))
s = Robot(scene=scene); s.start(0, -.02); s.max_tilt = 0
R = mujoco.Renderer(s.m, HH_, WW_); opt = mujoco.MjvOption(); opt.geomgroup[:] = [1, 1, 0, 0, 0, 0]; opt.sitegroup[:] = 0
FT = lambda z, b=True: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if b else ""), z); F1, F2, F3 = FT(30), FT(19, False), FT(15, False)
cam = dict(az=60., el=-12., d=.95, look=np.array([0, 0, .1])); now = {k: (v.copy() if hasattr(v, "copy") else v) for k, v in cam.items()}; note = ["", ""]; frames = [0]; stills = []; centre = [np.array(s.pos()[:2] + (0.,))]; speed = [1.]; clock = [s.t]
proc = None if STILLS else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WW_}x{HH_}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
def shot(az=None, el=None, d=None, look=None):
    for k, v in dict(az=az, el=el, d=d, look=None if look is None else np.array(look, float)).items():
        if v is not None: cam[k] = v
def say(a, b_=""): note[:] = [a, b_]; print(f"{frames[0] / FPS:5.1f} s", a, [round(float(v), 3) for v in s.pos()], round(s.joint("foot_l")), s.charging, flush=True)
def frame(q):
    if q.t < clock[0]: return
    clock[0] += speed[0] / FPS; frames[0] += 1; t = frames[0] / FPS
    for k in ("az", "el", "d", "look"): now[k] = now[k] + (cam[k] - now[k]) * .06
    centre[0] = centre[0] + (np.array(q.pos()[:2] + (0.,)) - centre[0]) * .12
    if STILLS and not any(abs(t - v) < .5 / FPS for v in STILLS): return
    c = mujoco.MjvCamera(); c.lookat = centre[0] + now["look"]; c.distance, c.azimuth, c.elevation = now["d"], now["az"], now["el"]
    R.update_scene(q.d, c, opt); im = Image.fromarray(R.render()); d = ImageDraw.Draw(im, "RGBA")
    if note[0]:
        w = max(d.textlength(note[0], font=F1), d.textlength(note[1], font=F2)) + 44; d.rounded_rectangle((28, HH_ - 118, 28 + w, HH_ - 28), 14, fill=(10, 16, 30, 190))
        d.text((50, HH_ - 108), note[0], font=F1, fill="white"); d.text((50, HH_ - 66), note[1], font=F2, fill=(170, 215, 255))
    d.text((28, 24), "Physics simulation · driven by the real firmware logic · scripted route" + (f" · {speed[0]:g}× speed" if speed[0] != 1 else ""), font=F3, fill=(30, 40, 60, 220))
    if STILLS: stills.append(im)
    else: proc.stdin.write(im.tobytes())
s.each = frame
say("Folded charging feet", "Nothing hangs below the body any more"); shot(az=-62, el=-3, d=.62, look=(0, .03, .05)); s.run(2.6); s.wake()
say("Door sill, 15 mm high", "Bigger wheels with deep lugs, larger rear wheel"); shot(az=12, el=-9, d=.80, look=(0, -.04, .06)); s.until(lambda q: q.pos()[1] < SILL - .28, 9, (240, 0)); over = s.pos()[1] < SILL - .25
say("Onto a 12 mm carpet"); shot(az=52, el=-16, d=.95, look=(0, 0, .07)); s.until(lambda q: q.pos()[1] < RUG + .02, 9, (240, 0)); s.send(2); s.run(.5)
speed[0] = 1.5; say("Turning on the carpet", "The gyro keeps count of the angle"); shot(az=70, el=-24, d=1.05); s.move(0, 90); s.move(0, 90); a = np.degrees(s.pos()[2]); print("turned", round(float(a), 1))
say("And back over the sill"); shot(az=150, el=-12, d=.95); s.until(lambda q: q.pos()[1] > SILL + .30, 14, (240, 0)); s.send(2); s.run(.4); back = s.pos()[1] > SILL + .2
s.move(0, 178); s.place(0, DY - B.FY / 1000 - .22, 0); s.d.qvel[:] = 0; mujoco.mj_forward(s.m, s.d); s.last = [s.wheel(n) for n in "lr"]; s.run(.2)
speed[0] = 1.; say("Backing onto the charging dock", "New scene, placed in front of the dock. The feet come down only now"); now.update(az=-24., el=-10., d=.75, look=np.array([0, .12, .06])); shot(az=-20, el=-7, d=.50, look=(0, .07, .035)); centre[0] = np.array(s.pos()[:2] + (0.,)); ok = s.dock_in(); say("Contact", "Whether this dock switches to 20 V is not solved yet"); s.run(2.5)
held = s.touch; say("Leaving", "The feet fold away before the wheels turn"); shot(d=.70, look=(0, .04, .07)); s.dock_out(); s.run(.6)
print("over the sill", over, "| back", back, "| on the dock", ok and held, "| length", round(frames[0] / FPS, 1), "s | tilt", round(s.max_tilt, 1), "| foot", round(s.joint("foot_l")))
if proc: proc.stdin.close(); proc.wait()
else:
    n = len(stills); W = Image.new("RGB", (640 * 3, 360 * -(-n // 3))); [W.paste(k.resize((640, 360)), (i % 3 * 640, i // 3 * 360)) for i, k in enumerate(stills)]; W.save(OUT)
