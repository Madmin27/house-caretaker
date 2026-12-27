"""Films one uninterrupted run of the simulation. python film.py out.mp4 [tr] [still seconds...]   tr: Turkish captions
The route is scripted: the app cannot find toys by itself yet. Everything the robot does goes through the board's decision code."""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
from robot_sim import *
LANG = "tr" if "tr" in sys.argv else "en"; sys.argv = [a for a in sys.argv if a != "tr"]
OUT = sys.argv[1]; STILLS = [float(v) for v in sys.argv[2:]]; FPS, WW_, HH_ = 25, 1280, 720
TURKISH = {'Waking up': 'Uyanıyor', 'The servos start one group after the other': 'Motorlar sırayla devreye giriyor', 'Hello!': 'Merhaba!', 'Turns at the waist and waves': 'Belden dönüp el sallıyor', 'Driving to a toy': 'Oyuncağa gidiyor', '25 cm per second': 'Saniyede 25 cm', 'Picking up the ball': 'Yerden topu alıyor', 'Waist turned by 30°, left arm': 'Bel 30° dönük, sol kol', 'Carrying it to the box': 'Kutuya taşıyor', 'Slower with something in its hand': 'Elinde yük varken yavaş gidiyor', 'Dropping it into the box': 'Kutuya bırakıyor', 'Picking up the cube with the other arm': 'Küpü öbür koluyla alıyor', 'Waist turned to the right, right arm': 'Bel sağa dönük, sağ kol', 'Turning at the waist to the box': 'Belden dönüp kutuya bırakıyor', 'The wheels stay where they are': 'Tekerlekler yerinden oynamıyor', 'Driven towards the stairs': 'Merdivene doğru sürülüyor', 'Command: keep going forwards': 'Komut: hiç durmadan ilerle', 'Sees the stairs and stops by itself': 'Merdiveni gördü, kendisi durdu', 'The command keeps coming, the robot refuses': 'İlerle komutu hâlâ geliyor, robot uymuyor', 'Backing off and turning': 'Geri çekilip dönüyor', 'Approaching the sofa': 'Koltuğa yaklaşıyor', 'Slows down as it gets closer': 'Engel yaklaşınca yavaşlıyor', 'Stops 14 cm away': '14 cm kala durdu', 'Turning round': 'Dönüyor', 'All done': 'Görev tamam', 'What the phone sees': 'Telefonun gördüğü', 'Physics simulation · driven by the real firmware logic · 1.5× speed': 'Fizik simülasyonu · hareketleri gerçek kart yazılımı yönetiyor · 1,5× hız'}
TR = TURKISH if LANG == "tr" else {}; TEXT = lambda a: TR.get(a, a)
EDGE, SPEED = 2.05, 1.5
def drop_point(w, side=LEFT):
    y0, z0 = A.elbow(A.POSES["drop"][0]); g = np.radians(A.POSES["drop"][1]); r = A.FA + A.GRIP; k = 1 if side == LEFT else -1
    x, y = k * A.XC, y0 - r * np.cos(g); c, n = np.cos(np.radians(w)), np.sin(np.radians(w)); return np.array([c * x - n * y, n * x + c * y + B.AX]) / 1000
Y1, Y2 = -.50, -.82                                          # where it picks up, where it unloads
ball = grip_point(30) + (0, Y1); cube = grip_point(-35, RIGHT) + (0, Y2); bin_ = drop_point(14) + (0, Y2)
def wall(x, y, z, a, b_, c, rgba): return f'<geom type="box" pos="{x} {y} {z}" size="{a} {b_} {c}" rgba="{rgba}" group="0"/>'
bw = ".96 .93 .86 1"; h = .042; S = .046
scene = (f'<geom name="floor" type="box" size="4.5 {(EDGE + 1.4) / 2} .1" pos="0 {(1.4 - EDGE) / 2} -.1" material="floor" group="0"/>'
         + "".join(wall(0, -EDGE - .14 - .28 * i, -.17 * (i + 1) - .1, 4.5, .14, .1, ".62 .50 .38 1") for i in range(5))
         + wall(0, 1.42, .6, 4.5, .02, .9, ".90 .91 .90 1") + wall(0, 1.39, .04, 4.5, .012, .04, ".97 .97 .97 1")
         + wall(-1.15, -1.55, .11, .33, .36, .11, ".36 .43 .48 1") + wall(-1.42, -1.55, .27, .07, .36, .27, ".32 .39 .44 1") + wall(-1.12, -1.55, .245, .30, .34, .025, ".44 .52 .57 1")
         + wall(.55, .95, .0015, .75, .4, .0015, ".55 .62 .60 1")
         + "".join(wall(bin_[0] + sx * S, bin_[1] + sy * S, h, .003 if sx else S, .003 if sy else S, h, bw) for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1))) + wall(bin_[0], bin_[1], .003, S, S, .003, bw)
         + toy("ball", (*ball, .0185), .018, .02, ".93 .26 .10 1", "sphere") + toy("cube", (*cube, .0128), .0125, .015, ".98 .75 .10 1", yaw=-20)
         + toy("deco1", (.62, .75, .023), .02, .02, ".25 .65 .45 1", "sphere") + toy("deco2", (.78, .9, .025), .022, .02, ".85 .35 .55 1", yaw=30))
s = Robot(scene=scene); s.start(0, .15); s.max_tilt = 0
R = mujoco.Renderer(s.m, HH_, WW_); RP = mujoco.Renderer(s.m, 180, 320); opt = mujoco.MjvOption(); opt.geomgroup[:] = [1, 1, 0, 0, 0, 0]; opt.sitegroup[:] = 0
FT = lambda z, b=True: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if b else ""), z)
F1, F2, F3 = FT(30), FT(19, False), FT(15, False)
cam = dict(az=60., el=-14., d=.95, look=np.array([0, -.02, .13]), rel=True); now = {k: (v.copy() if hasattr(v, "copy") else v) for k, v in cam.items()}; note = ["", ""]; frames = [0]; stills = []
proc = None if STILLS else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WW_}x{HH_}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
def shot(az=None, el=None, d=None, look=None, cut=False):
    for k, v in dict(az=az, el=el, d=d, look=None if look is None else np.array(look, float)).items():
        if v is not None: cam[k] = v
    if cut: now.update({k: (v.copy() if hasattr(v, "copy") else v) for k, v in cam.items()}); snap[0] = True
def say(a, b_=""): note[:] = [TR.get(a, a), TR.get(b_, b_)]
snap = [True]; centre = [np.zeros(3)]
def frame(q):
    want = frames[0] / FPS * SPEED
    if q.t < want: return
    frames[0] += 1; t = frames[0] / FPS * SPEED
    e = .075
    for k in ("az", "el", "d", "look"): now[k] = now[k] + (cam[k] - now[k]) * e
    p = np.array(q.pos()[:2] + (0.,)); centre[0] = p if snap[0] else centre[0] + (p - centre[0]) * .12; snap[0] = False
    if STILLS and not any(abs(t - v) < .5 / FPS * SPEED for v in STILLS): return
    c = mujoco.MjvCamera(); c.lookat = centre[0] + now["look"]; c.distance, c.azimuth, c.elevation = now["d"], now["az"], now["el"]
    R.update_scene(q.d, c, opt); im = Image.fromarray(R.render()); RP.update_scene(q.d, "phone", opt); eye = Image.fromarray(RP.render())
    im.paste((255, 255, 255), (WW_ - 346, 24, WW_ - 22, 208)); im.paste(eye, (WW_ - 344, 26)); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle((WW_ - 344, 182, WW_ - 24, 206), fill=(0, 0, 0, 120)); d.text((WW_ - 334, 185), TEXT("What the phone sees"), font=F3, fill="white")
    if note[0]:
        w = max(d.textlength(note[0], font=F1), d.textlength(note[1], font=F2)) + 44; d.rounded_rectangle((28, HH_ - 118, 28 + w, HH_ - 28), 14, fill=(10, 16, 30, 190))
        d.text((50, HH_ - 108), note[0], font=F1, fill="white"); d.text((50, HH_ - 66), note[1], font=F2, fill=(170, 215, 255))
    d.text((28, 24), TEXT("Physics simulation · driven by the real firmware logic · 1.5× speed"), font=F3, fill=(30, 40, 60, 220))
    if STILLS: stills.append(im)
    else: proc.stdin.write(im.tobytes())
s.each = frame; T = lambda: print(f"{s.t:6.2f}", note[0], [round(v, 3) for v in s.pos()], [n for n in ("Cliff", "ObstacleStop", "UpperRefused") if s.flag(n)], flush=True)

say("Waking up", "The servos start one group after the other"); s.run(.6); s.wake(); T()
say("Hello!", "Turns at the waist and waves"); shot(az=74, d=.9); s.head(12); s.waist(-22); s.arm(RIGHT, RAISE)
for _ in range(3): s.hand(RIGHT, 100); s.hand(RIGHT, 10)
T(); s.park(); s.head(-6)
say("Driving to a toy", "25 cm per second"); shot(az=48, el=-18, d=1.0); s.move(int((.15 - Y1) * 1000)); T()
say("Picking up the ball", "Waist turned by 30°, left arm"); shot(az=68, el=-20, d=.72, look=(.08, -.08, .08)); s.waist(30); s.arm(LEFT, LIFT); s.hand(LEFT, 100); s.arm(LEFT, REACH); s.hand(LEFT, percent(36)); s.arm(LEFT, LIFT); T()
say("Carrying it to the box", "Slower with something in its hand"); shot(az=52, el=-20, d=.95, look=(.04, -.04, .1)); s.waist(0); s.move(int(round((-s.pos()[1] * 1 + Y2 * 1) * -1000))) ; T()
say("Dropping it into the box"); shot(az=70, el=-26, d=.75, look=(.1, -.08, .1)); s.waist(14); s.arm(LEFT, DROP); s.hand(LEFT, 100); s.run(.5); T(); s.arm(LEFT, REST)
say("Picking up the cube with the other arm", "Waist turned to the right, right arm"); shot(az=112, el=-20, d=.75, look=(-.08, -.08, .08)); s.waist(-35); s.arm(RIGHT, LIFT); s.hand(RIGHT, 100); s.arm(RIGHT, REACH); s.hand(RIGHT, percent(25)); s.arm(RIGHT, LIFT); T()
say("Turning at the waist to the box", "The wheels stay where they are"); shot(az=78, el=-28, d=.9, look=(.05, -.05, .1)); s.waist(88); s.arm(RIGHT, DROP); s.hand(RIGHT, 100); s.run(.6); T(); s.park()
say("Driven towards the stairs", "Command: keep going forwards"); shot(az=20, el=-14, d=1.15, look=(0, -.1, .1)); s.until(lambda q: q.flag("Cliff"), 9, (250, 0)); say("Sees the stairs and stops by itself", "The command keeps coming, the robot refuses"); s.run(2.2, (250, 0)); T()
say("Backing off and turning"); shot(az=30, el=-22, d=1.15, look=(-.05, 0, .1)); s.move(-150); s.move(0, -118); T()
say("Approaching the sofa", "Slows down as it gets closer"); shot(az=128, el=-20, d=1.15, look=(-.1, 0, .08)); s.until(lambda q: q.flag("ObstacleStop"), 9, (250, 0)); say("Stops 14 cm away"); s.run(1.6, (250, 0)); T()
say("Turning round"); s.move(-120); s.move(0, 160); say("All done"); a = np.degrees(s.pos()[2]); shot(az=a + 72, el=-12, d=.9, look=(0, 0, .14), cut=True); s.head(14); s.waist(20)
s.send(7, "BB", LEFT, RAISE); s.send(7, "BB", RIGHT, RAISE); s.run(.05); s.still()
for _ in range(2): [s.send(8, "BB", k, 100) for k in (0, 1)]; s.run(.05); s.still(); [s.send(8, "BB", k, 5) for k in (0, 1)]; s.run(.05); s.still()
s.run(.6); T()
inside = lambda n: all(abs(s.d.body(n).xpos[i] - bin_[i]) < S for i in (0, 1)) and s.d.body(n).xpos[2] < .08
print("ball in the box", inside("ball"), "| cube in the box", inside("cube"), "| length", round(frames[0] / FPS, 1), "s | tilt", round(s.max_tilt, 1))
if proc: proc.stdin.close(); proc.wait()
else:
    n = len(stills); W = Image.new("RGB", (640 * min(3, n), 360 * -(-n // 3))); [W.paste(k.resize((640, 360)), (i % 3 * 640, i // 3 * 360)) for i, k in enumerate(stills)]; W.save(OUT)
