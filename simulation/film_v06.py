"""Cuts a recorded run of mind_world.py (started with "falling") into the film for the front page: square, close to the robot, large words.
python film_v06.py run_folder/ out.mp4 [still seconds of the run ...]"""
import subprocess, sys, textwrap
from mind_world import *
from PIL import ImageDraw, ImageFont
FPS, S, TOP = 30, 1080, 660
F = lambda z, b="Regular": ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{b}.otf", z)
CYAN, WHITE, GREY = (125, 232, 255), (245, 247, 250), (150, 162, 176)
# from, to (seconds of the run), speed, look at ("robot" or a place), azimuth, distance, elevation, seconds to hold at the end, and which step is meant when several share one moment
SHOTS = [(0, 2.0, .8, "robot", 118, .95, -14, 0), (2.7, 4.2, .75, (-1.0, -1.72, .24), 150, 1.75, -16, 0), (4.2, 9.3, 1.7, "robot", 118, .95, -14, .3),
         (9.3, 18.2, 2., "robot", 84, 1.5, -24, 0), (18.2, 27.2, 2., "robot", 18, 1.35, -28, 0), (27.2, 28.2, .5, "robot", 4, .84, -17, 0), (28.2, 41.2, 1.6, "robot", 4, .84, -17, 0),
         (41.2, 46.6, 1.7, "robot", 215, 1.5, -30, 0), (46.6, 55.3, 2.6, "robot", 215, 1.5, -34, 0), (55.3, 60.9, 1.8, "robot", 215, 1.5, -34, 0), (60.9, 73.2, 1.9, "robot", 215, 1.35, -38, 0), (73.2, 74.8, .8, "robot", 215, 1.35, -38, 1.2),
         (74.8, 82.1, 1.7, "robot", 300, 1.9, -28, 0), (82.1, 90.6, 2.6, "robot", 300, 1.9, -28, 0), (90.6, 95.3, 1.5, "robot", 326, 1.15, -22, 1.5), (95.29, 95.3, .3, "robot", 330, 1.1, -18, 1.8, "examine"), (95.29, 95.3, .3, "robot", 330, 1.1, -18, 4.2, "tell_owner"), (95.3, 96.3, .35, "robot", 330, 1.1, -18, 2.6, "rest")]
TEXT = {"asleep": ("Board", "The phone is asleep. A small board listens."), "heard": ("Board", "A bang on the right! Wake up the phone.")}

def main(out, name, stills):
    q = pickle.load(open(os.path.join(out, "run.pkl"), "rb")); g, _ = room(q["seed"], q["falling"]); r = Robot(scene=g); m, d = r.m, r.d; T = np.array([t for t, _ in q["track"]]); Q = [k for _, k in q["track"]]
    m.vis.global_.offwidth, m.vis.global_.offheight = S, S; big, eye = mujoco.Renderer(m, TOP, S), mujoco.Renderer(m, 384, 512); opt = mujoco.MjvOption(); opt.geomgroup[:] = [1, 1, 0, 0, 0, 0]; opt.sitegroup[:] = 0
    glow = [i for i in range(m.ngeom) if np.allclose(m.geom_rgba[i][:3], (.55, .95, 1), atol=.01)]; head = m.body("head").id; face = [i for i in glow if m.geom_bodyid[i] == head]; bars = [i for i in glow if i not in face]
    woke = [e for e in q["log"] if e["name"] == "heard"][0]["t"] + .7; slept = [e for e in q["log"] if e["name"] == "rest"][0]["t"] + .5
    def words(t, only):
        who, text = "", ""
        for e in q["log"]:
            if only and e["name"] != only: continue
            if e["t"] > t + 1e-6 and not only: break
            if e["name"] in TEXT: who, text = TEXT[e["name"]]
            elif e["name"] == "tell_owner": who, text = "Message to the owner", e["input"]["text"]
            elif e["name"] == "rest": who, text = "Claude", e["input"]["summary"]
            elif e["thought"]: who, text = "Claude", e["thought"]
        return who, text
    def frame(t, shot, look, wall):
        _, _, speed, at, az, dist, el, _, *only = shot; d.qpos[:] = Q[min(int(np.searchsorted(T, t)), len(Q) - 1)]; mujoco.mj_forward(m, d); awake = woke < t < slept
        for i in face: m.geom_rgba[i][3] = 1. if awake else 0.
        for i in bars: m.geom_rgba[i][:3] = np.array((.55, .95, 1)) * (1. if awake else .3 + .3 * (.5 + .5 * np.sin(wall * 2.2)))
        p = np.array([*r.pos()[:2], .13]) if at == "robot" else np.array(at); look = p if look is None else look + (p - look) * .12
        c = mujoco.MjvCamera(); c.lookat, c.distance, c.azimuth, c.elevation = look, dist, az, el; big.update_scene(d, c, opt); im = Image.new("RGB", (S, S), (14, 19, 27)); im.paste(Image.fromarray(big.render()), (0, 0))
        k = ImageDraw.Draw(im); box_ = (20, TOP + 18, 532, TOP + 402)
        if awake: eye.update_scene(d, "phone", opt); im.paste(Image.fromarray(eye.render()), box_[:2]); k.rectangle((20, TOP + 366, 196, TOP + 402), fill=(14, 19, 27)); k.text((30, TOP + 370), "robot's camera", font=F(22, "Medium"), fill=WHITE)
        else: k.rectangle(box_, fill=(4, 6, 10)); k.text((276, TOP + 210), "camera off", font=F(28, "Medium"), fill=(84, 96, 110), anchor="mm")
        who, text = words(t, only[0] if only else None); k.text((562, TOP + 20), who, font=F(25, "SemiBold"), fill=CYAN if who != "Message to the owner" else (255, 190, 90)); f = F(35, "Medium"); lines, l = [], ""
        for w in text.split():
            if k.textlength(l + " " + w, font=f) > 492: lines.append(l); l = w
            else: l = (l + " " + w).strip()
        for i, l in enumerate(lines + [l]): k.text((562, TOP + 60 + 45 * i), l, font=f, fill=WHITE)
        k.text((562, S - 60), "Physics simulation, real robot in the works.", font=F(20), fill=GREY); k.text((562, S - 34), "Claude picks each step from this camera." + (f"  {speed:.1f}×".replace(".0×", "×") if speed > 1 else ""), font=F(20), fill=GREY)
        return im, look
    if stills:
        ims = []
        for v in stills: s = [k for k in SHOTS if k[0] <= v <= k[1]][0]; ims.append(frame(v, s, None, 0)[0].resize((540, 540)))
        w = Image.new("RGB", (540 * 4, 540 * -(-len(ims) // 4))); [w.paste(i, (j % 4 * 540, j // 4 * 540)) for j, i in enumerate(ims)]; w.save(name); return
    part, parts = [int(v) for v in os.environ.get("PART", "0/1").split("/")]
    for n, s in enumerate(SHOTS):
        if n % parts != part: continue
        tmp = f"{name}.{n:02d}.tmp.mp4"; p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S}x{S}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
        look = None; k = round((s[1] - s[0]) / s[2] * FPS); im = None
        for i in range(k): im, look = frame(s[0] + i * s[2] / FPS, s, look, i / FPS); p.stdin.write(im.tobytes())
        for i in range(round(s[7] * FPS)): p.stdin.write(im.tobytes())
        p.stdin.close(); assert p.wait() == 0; os.replace(tmp, f"{name}.{n:02d}.mp4")

if __name__ == "__main__":
    out, name = sys.argv[1:3]
    if len(sys.argv) > 3 or "PART" in os.environ: main(out, name, [float(v) for v in sys.argv[3:]])
    else:
        n = os.cpu_count(); k = [subprocess.Popen([sys.executable, __file__, out, name], env={**os.environ, "PART": f"{i}/{n}"}) for i in range(n)]; assert not any(j.wait() for j in k)
        p = [f"{name}.{i:02d}.mp4" for i in range(len(SHOTS))]; open(name + ".txt", "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in p))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", name + ".txt", "-c", "copy", "-movflags", "+faststart", name], check=True); [os.remove(f) for f in p + [name + ".txt"]]
