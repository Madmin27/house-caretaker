"""MuJoCo model of the robot, built from the printable meshes and the masses in hardware/v0.4/model.py. Units: metres, kg.
World axes: x to the robot's left, y back, z up; the robot looks towards -y."""
import os, sys, numpy as np, mujoco
HW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "v0.4"); sys.path.insert(0, HW)
import model as M, arms as A, head as H, turret as T, base as B
KG = .0980665                                   # kgf.cm in N.m
MG996R, MG90S = 9. * KG, 1.8 * KG               # usable torque at 6 V
STALL, FREE = 6. * KG, 13.6                     # wheel motor at 12 V: stall torque, no-load speed in rad/s
GRIP, ROLLER = 1.0, .6                          # friction of the tyre and of the rollers
RGBA = {"accent": ".05 .27 .78 1", "white": ".88 .89 .91 1", "dark": ".07 .075 .09 1", "rubber": ".045 .045 .05 1", "glow": ".55 .95 1 1", "metal": ".5 .52 .56 1", "glass": ".01 .012 .018 1", "black": ".04 .04 .045 1"}

class Builder:
    def __init__(s): s.assets = []; s.meshes = {}
    def mesh(s, name, m, origin=(0, 0, 0)):
        k = m.translate(tuple(-np.array(origin, float))).to_mesh()
        s.meshes[name + ".obj"] = ("\n".join(["v %.5f %.5f %.5f" % tuple(v * .001) for v in np.array(k.vert_properties[:, :3])] + ["f %d %d %d" % tuple(t + 1) for t in np.array(k.tri_verts)])).encode()
        s.assets.append(f'<mesh name="{name}" file="{name}.obj" inertia="shell"/>')
        return name
    def part(s, name, m, mat, origin=(0, 0, 0), fill=.75):   # drawn, has mass, does not collide
        s.mesh(name, m, origin); return f'<geom class="v" type="mesh" mesh="{name}" rgba="{RGBA[mat]}" mass="{max(m.volume() / 1e6 * 1.27 * fill, 1e-5):.5f}"/>'
def p(v): return " ".join("%.5f" % (k * .001) for k in v)
def lugs(n=B.LUGS):         # the tread: two rows of blocks, half a pitch apart
    o = ""; h = B.LUG / 2 + .5; w = np.pi * B.RW / n - 3.3
    for row in (0, 1):
        for k in range(n):
            a = (k + row / 2) * 2 * np.pi / n; o += f'<geom class="c" type="box" size="{p((B.WW / 4, w, h))}" pos="{p(((row - .5) * B.WW / 2, -(B.RW - h) * np.sin(a), (B.RW - h) * np.cos(a)))}" euler="{np.degrees(a):.3f} 0 0" friction="{GRIP} .01 .0002"/>'
    return o
def lump(g, c): return f'<geom class="m" type="sphere" size=".012" pos="{p(c)}" mass="{g / 1000:.4f}"/>'

def build(phone=(147.7, 68.7, 8.5), scene="", friction_floor="1.0 .005 .0001"):
    b = Builder(); AX = (0, B.AX, 0); col = lambda t, size, pos, extra="": f'<geom class="c" type="{t}" size="{p(size)}" pos="{p(pos)}" {extra}/>'
    MAT = {"tub": "dark", "battery_door": "dark", "main_plate": "dark", "waist_ring": "dark", "light_bars": "glow", "chest_light": "glow"}
    base = "".join(b.part("b_" + n, m, MAT.get(n, "accent")) for n, m in M.base.items() if n != "wheels")
    base += "".join(lump(g, c) for g, c in ((200, (0, B.YA, B.ZA)), (420, (0, -5.5, 55)), (28, (0, B.FY, B.FZ + 5)), (110, (0, -40, 72)), (40, (0, 10, 60)), (50, (0, B.AX, 87.5))))
    base += col("box", (72, 86, 34), (0, 5, 58)) + col("box", (67, 21, 1.4), (0, -5, 18.9)) + col("box", (18, 8, 12), (0, B.CY, B.CZ + 4.5), 'name="fork"') + "".join(col("box", (10, 17, 13), (s * 61, B.FY + 2, 34)) for s in (1, -1)) + "".join(col("box", (14, 45, 4), (s * 88, B.YA, 86)) for s in (1, -1))
    wheels = ""
    for s, n in ((1, "l"), (-1, "r")):
        o = (s * (B.WX + B.WW / 2), B.YA, B.ZA); rim, tire = (M.B0[k].translate((B.WX, B.YA, B.ZA)) for k in ("wheel_rim", "wheel_tire_TPU"))
        if s < 0: rim, tire = M.mir(rim), M.mir(tire)
        wheels += f'<body name="wheel_{n}" pos="{p(o)}"><joint name="wheel_{n}" axis="1 0 0" damping=".002" armature=".0004"/>{b.part("rim_" + n, rim, "metal", o)}{b.part("tire_" + n, tire, "rubber", o)}<geom class="c" type="cylinder" size="{p((B.RW - B.LUG, 11))}" zaxis="1 0 0" friction="{GRIP} .01 .0002"/>{lugs()}</body>'
    # omni wheel: two rows of five barrel-shaped rollers on a hub
    rr, rc = B.CW / 4, B.CR - B.CW / 4; t3 = lambda a: (0, np.cos(a), np.sin(a)); hub = M.cylx(0, 0, 21, -B.CW / 2 + 1, B.CW / 2 - 1)
    caster = f'<body name="caster" pos="{p((0, B.CY, B.CZ))}"><joint name="caster" axis="1 0 0" damping=".0003"/>{b.part("caster", hub, "dark", fill=.001)}<geom class="m" type="cylinder" size=".02 .012" zaxis="1 0 0" mass=".047"/>'
    for row in (0, 1):
        for k in range(5):
            a = (k + row / 2) * 2 * np.pi / 5; u = t3(a); caster += f'<body name="roller_{row}{k}" pos="{p(((row - .5) * B.CW / 2, rc * u[1], rc * u[2]))}"><joint axis="0 {-u[2]:.5f} {u[1]:.5f}" damping="2e-6" armature="3e-7"/><geom class="c" name="roller_{row}{k}" type="ellipsoid" size="{p((rr, np.sqrt(rr * B.CR), rr))}" euler="{np.degrees(a) + 90:.3f} 0 0" rgba="{RGBA["rubber"]}" group="1" contype="2" mass=".003" friction="{ROLLER} .005 .0001"/></body>'
    caster += "</body>"
    # charging feet: 0 hanging down, 90 folded away
    feet = ""
    for s, n in ((1, "l"), (-1, "r")):
        f = M.B0["charge_foot_left"] if s > 0 else M.mir(M.B0["charge_foot_left"]); shoe = ""
        for k, (q0, q1) in enumerate(zip(B.SHOE[2:], B.SHOE[3:])):
            d_ = np.subtract(q1, q0); shoe += f'<geom name="shoe_{n}{k}" class="c" type="box" size="{p((10, np.hypot(*d_) / 2 + .3, .6))}" pos="{p((s * B.FX, *np.add(q0, q1) / 2))}" euler="{np.degrees(np.arctan2(d_[1], d_[0])):.2f} 0 0" friction=".3 .005 .0001"/>'
        feet += f'<body name="foot_{n}" pos="{p((0, B.FY, B.FZ))}"><joint name="foot_{n}" axis="-1 0 0" range="-8 95" damping=".002" armature=".0008" frictionloss=".02"/>{b.part("foot_" + n, f, "dark")}{shoe}</body>'
    # upper body
    up = "".join(b.part("u_" + n, m, "accent" if n == "shell" else "dark") for n, m in M.upper.items())
    up += "".join(b.part("s_" + n, m, "black", fill=.001) for n, m in (("shoulders", M.ucomp["shoulder servos"]), ("waist", M.waist_servo), ("tilt", M.tilt_servo)))
    up += "".join(lump(g, c) for g, c in ((55, (0, 0, T.AZ - 10)), (55, (0, -10, 112)), (110, (0, T.SY - 10, T.SZ)), (60, (0, -5, 106)), (30, (0, 30, 105)))) + col("box", (72, 47, 15), (0, 0, 110))
    hd = M.head(0, *phone); o = (0, 0, T.AZ); L, W, th = phone
    head = b.part("h_cradle", hd["cradle"], "white", o) + b.part("h_clamps", hd["clamps"], "accent", o) + b.part("h_nuts", hd["clamp_nuts"], "metal", o) + b.part("h_phone", hd["phone"], "glass", o, .001)
    head += f'<geom class="c" type="box" size="{p((L / 2, th / 2, W / 2))}" pos="{p((0, H.YP - th / 2, 0))}" mass=".19"/>'
    fy = H.YP - th - .4
    head += "".join(f'<geom class="v" type="ellipsoid" size=".011 .0006 .0155" pos="{p((s * 30, fy, 5))}" rgba=".55 .95 1 1" mass="1e-5"/>' for s in (1, -1))
    head += "".join(f'<geom class="v" type="capsule" size=".0014" fromto="{p((13 * np.cos(a), fy, -13 + 9 * np.sin(a)))} {p((13 * np.cos(a2), fy, -13 + 9 * np.sin(a2)))}" rgba=".55 .95 1 1" mass="1e-5"/>' for a, a2 in zip(np.linspace(3.7, 5.72, 9)[:-1], np.linspace(3.7, 5.72, 9)[1:]))
    head += f'<camera name="phone" pos="{p((-L / 2 + 5, fy - 2, 8))}" xyaxes="-1 0 0 0 0 1" fovy="54"/>'
    arms = ""; mir = M.mir; flip = lambda m: m.mirror((0, 1, 0)); A0 = M.A0; soft = A0["arm_pad_TPU"].translate((0, -2.5, 0))
    for s, n in ((1, "l"), (-1, "r")):
        sgn = lambda m: m if s > 0 else mir(m)
        up0 = A.link(A0["arm_upper_left"], 0, T.SY, T.SZ); ey, ez = A.elbow(0); hnd = lambda m: A.link(m, 0, ey, ez); sv = M.arm_servos(0, 0)
        so, eo = (0, T.SY, T.SZ), (0, ey, ez); fz = lambda k: (s * (A.XC + k * A.PV), ey - A.FA, ez)
        fing = ""
        for k, part, q in ((1, "arm_finger_driven_left", True), (-1, "arm_finger_follower_left", False)):
            g = A0[part] if q else flip(A0[part]); pd = soft if q else flip(soft); nm = f"{n}{'o' if q else 'i'}"; o3 = fz(k)
            fing += (f'<body name="finger_{nm}" pos="{p(np.array(o3) - eo)}"><joint name="finger_{nm}" axis="0 0 {s * k}" range="-10 24" damping=".003" armature=".0002"/>'
                     + b.part("f_" + nm, sgn(hnd(A.in_hand(g, q, 0))), "dark", o3) + b.part("p_" + nm, sgn(hnd(A.in_hand(pd, q, 0))), "rubber", o3)
                     + f'<geom name="pad_{nm}" class="c" type="box" size=".0043 .0195 .0145" pos="{p((-s * k * .8, -40, 5))}" friction="1.1 .02 .001" condim="6" solref=".008 1" priority="1"/></body>')
        arms += (f'<body name="upper_{n}" pos="{p(so)}"><joint name="shoulder_{n}" axis="-1 0 0" range="-60 90" damping=".03" armature=".004"/>' + b.part("a_upper_" + n, sgn(up0), "accent", so)
                 + f'<geom class="m" type="sphere" size=".008" pos="{p((s * 124, ey + 6 - T.SY, 0))}" mass=".014"/><geom class="c" type="capsule" size=".012" fromto="{p((s * 124.5, 0, 0))} {p((s * 124.5, ey + 12 - T.SY, 0))}"/>'
                 + f'<body name="hand_{n}" pos="{p(np.array(eo) - so)}"><joint name="elbow_{n}" axis="-1 0 0" range="-75 115" damping=".01" armature=".001"/>' + b.part("a_hand_" + n, sgn(hnd(A0["arm_hand_left"])), "white", eo) + b.part("a_plate_" + n, sgn(hnd(A0["arm_elbow_plate_left"])), "accent", eo)
                 + f'<geom class="m" type="sphere" size=".008" pos="{p((s * 140, -44, 0))}" mass=".014"/><geom class="c" type="box" size=".021 .021 .0125" pos="{p((s * 127.5, -40, -2.7))}"/>' + fing + "</body></body>")
    act = "".join(f'<motor name="wheel_{n}" joint="wheel_{n}"/><position name="foot_{n}" joint="foot_{n}" kp="4" kv=".05" forcerange="{-MG90S:.3f} {MG90S:.3f}"/>' for n in "lr") + f'<position name="waist" joint="waist" kp="14" kv=".45" forcerange="{-MG996R:.3f} {MG996R:.3f}"/><position name="tilt" joint="tilt" kp="10" kv=".25" forcerange="{-MG996R:.3f} {MG996R:.3f}"/>'
    for n in "rl":
        act += f'<position name="shoulder_{n}" joint="shoulder_{n}" kp="16" kv=".5" forcerange="{-MG996R:.3f} {MG996R:.3f}"/><position name="elbow_{n}" joint="elbow_{n}" kp="5" kv=".08" forcerange="{-MG90S:.3f} {MG90S:.3f}"/><position name="finger_{n}" joint="finger_{n}o" kp="1.6" kv=".012" forcerange="-.1 .1"/>'
    eq = "".join(f'<joint joint1="finger_{n}i" joint2="finger_{n}o" polycoef="0 1 0 0 0" solref=".004 1"/>' for n in "rl")
    ex = "".join(f'<exclude body1="{a}" body2="{c}"/>' for a, c in [("robot", f"roller_{i}{k}") for i in (0, 1) for k in range(5)] + [("robot", "wheel_r"), ("robot", "wheel_l"), ("robot", "caster"), ("robot", "foot_l"), ("robot", "foot_r"), ("robot", "turret"), ("turret", "head")] + [("turret", "upper_" + n) for n in "rl"] + [("upper_" + n, "hand_" + n) for n in "rl"] + [(f"hand_{n}", f"finger_{n}{k}") for n in "rl" for k in "io"])
    xml = f'''<mujoco><compiler angle="degree" autolimits="true"/><option timestep=".002" integrator="implicitfast" cone="elliptic" impratio="10"/><size memory="64M"/>
<visual><global offwidth="1280" offheight="720" fovy="38"/><quality shadowsize="4096" offsamples="8"/><headlight ambient=".32 .32 .34" diffuse=".28 .28 .28" specular=".1 .1 .1"/><map znear=".01" zfar="30"/></visual>
<default><default class="v"><geom contype="0" conaffinity="0" group="1"/></default><default class="m"><geom contype="0" conaffinity="0" group="4"/></default><default class="c"><geom group="3" mass="1e-6" contype="1" conaffinity="1"/></default></default>
<asset><texture name="wood" type="2d" builtin="checker" rgb1=".73 .60 .46" rgb2=".69 .56 .42" width="256" height="256" mark="edge" markrgb=".60 .47 .34"/><material name="floor" texture="wood" texrepeat="9 9" texuniform="false" reflectance=".08"/><texture type="skybox" builtin="gradient" rgb1=".86 .89 .93" rgb2=".62 .67 .74" width="64" height="512"/>{"".join(b.assets)}</asset>
<worldbody><light pos="-1.2 -1.6 2.6" dir=".45 .55 -1" diffuse=".62 .60 .56" castshadow="true" directional="false" cutoff="70"/><light pos="-.2 -2.6 2.3" dir="0 .5 -1" diffuse=".34 .33 .31" castshadow="false" cutoff="80"/><light pos="1.8 .6 2.4" dir="-.6 -.2 -1" diffuse=".25 .27 .3" castshadow="false"/>
{scene}
<body name="robot"><freejoint name="root"/>{base}{wheels}{caster}{feet}<site name="front" pos="{p((0, -84.5, 48.5))}"/><site name="cliff_r" pos="{p((-B.NOSE[0], B.NOSE[1], B.NOSE[2] - 4))}"/><site name="cliff_l" pos="{p((B.NOSE[0], B.NOSE[1], B.NOSE[2] - 4))}"/>
<body name="turret" pos="{p(AX)}"><joint name="waist" axis="0 0 1" range="-95 95" damping=".02" armature=".006"/>{up}<body name="head" pos="{p(o)}"><joint name="tilt" axis="-1 0 0" range="-12 32" damping=".02" armature=".004"/>{head}</body>{arms}</body></body></worldbody>
<contact>{ex}{'<exclude body1="dock" body2="contact_a"/><exclude body1="dock" body2="contact_b"/>' if 'name="dock"' in scene else ''}</contact><equality>{eq}</equality><actuator>{act}</actuator></mujoco>'''
    return mujoco.MjModel.from_xml_string(xml, b.meshes)

def dock_scene(x, y, yaw, rgba=".035 .035 .045 1"):
    """Roborock S5 Max dock. (x, y): middle of the line between its contacts; yaw 0: the robot backs in along +y. Returns the bodies for the scene."""
    D = M.DOCK; g = lambda t, size, pos, ex="", c=rgba: f'<geom type="{t}" size="{p(size)}" pos="{p(pos)}" rgba="{c}" group="0" friction=".5 .005 .0001" {ex}/>'
    hw, fc, bk, dz = D["width"] / 2, D["face"], D["back"], D["deck"]; r = (bk - fc) / 2; yc = fc + r; w = hw - D["channel"] - 4; xm = hw - w / 2; run = 20.; a = np.degrees(np.arctan2(dz - 1.5, run)); L_ = np.hypot(run, dz - 1.5)
    o = g("box", (hw, (fc - D["tip"]) / 2 - 8, 1.25), (0, (fc + D["tip"]) / 2 + 8, 1.25)) + g("cylinder", (52, 1.25, 0), (0, -2, 1.25)).replace(f'size="{p((52, 1.25, 0))}"', f'size="{p((50, 1.25))}"')
    for s in (1, -1):
        o += g("box", (w / 2, (fc + 14) / 2, dz / 2), (s * xm, (fc - 14) / 2, dz / 2)) + g("box", (w / 2, L_ / 2, .75), (s * xm, -14 - run / 2, 1.5 + (dz - 1.5) / 2 - .75), f'euler="{a:.2f} 0 0"')
        o += g("cylinder", (r, D["height"] / 2, 0), (s * (D["body_w"] / 2 - r), yc, D["height"] / 2)).replace(f'size="{p((r, D["height"] / 2, 0))}"', f'size="{p((r, D["height"] / 2))}"')
    o += g("box", (hw, (fc - D["channel_end"]) / 2, dz / 2), (0, (fc + D["channel_end"]) / 2, dz / 2)) + g("box", (D["body_w"] / 2 - r, r, D["height"] / 2), (0, yc, D["height"] / 2)) + g("box", (45, .4, 30), (0, fc - .4, 55), 'contype="0" conaffinity="0"', ".09 .02 .05 1")
    k = "".join(f'<body name="contact_{n}" pos="{p((s * D["contact_x"], 0, D["contact_z"] - 3))}"><joint name="contact_{n}" type="slide" axis="0 0 1" range="-.0045 0" stiffness="350" springref=".0015" damping=".4"/><geom name="contact_{n}" type="cylinder" zaxis="1 0 0" size=".003 .0024" mass=".002" rgba=".85 .85 .88 1" friction=".2 .005 .0001" group="0"/></body>' for s, n in ((1, "a"), (-1, "b")))
    return f'<body name="dock" pos="{x} {y} 0" euler="0 0 {yaw}">{o}{k}</body>'

class Sim:
    """Physics plus the sensors the board really has. set_servos takes degrees; wheels take motor duty."""
    def __init__(s, battery=13.1, **kw):
        s.m = build(**kw); s.d = mujoco.MjData(s.m); s.battery = battery; s.duty = [0., 0.]; s.dir = [0., 0.]
        s.J = lambda n: s.m.joint(n).qposadr[0]; s.V = lambda n: s.m.joint(n).dofadr[0]; s.bid = s.m.body("robot").id
        s.robot_bodies = [i for i in range(s.m.nbody) if s.m.body_rootid[i] == s.bid]
    def place(s, x=0., y=0., yaw=0., z=.0005 - B.FLOOR / 1000):
        k = s.J("root"); s.d.qpos[k:k + 7] = [x, y, z, np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
    def pose(s, waist=0., tilt=0., right=(4., 82., -7.), left=(4., 82., -7.), snap=False):
        v = {"waist": waist, "tilt": tilt, "foot_l": 90., "foot_r": 90.}
        for n, (u, f, o) in (("r", right), ("l", left)): v |= {f"shoulder_{n}": u, f"elbow_{n}": f - u, f"finger_{n}": o}
        for k, a in v.items():
            s.d.actuator(k).ctrl = np.radians(a)
            if snap:
                for j in ([k] if "finger" not in k else [k + "o", k + "i"]): s.d.qpos[s.J(j)] = np.radians(a)
        if snap: mujoco.mj_forward(s.m, s.d)
    def step(s, dt=.02):
        for _ in range(round(dt / s.m.opt.timestep)):
            for i, n in enumerate("lr"):                      # brushed motor: torque falls with speed; dead band from the gearbox
                w = -s.d.qvel[s.V("wheel_" + n)] if False else s.d.qvel[s.V("wheel_" + n)]
                s.d.actuator("wheel_" + n).ctrl = STALL * (s.duty[i] * s.battery / 12. - w / FREE) - .04 * np.tanh(w / .3)
            mujoco.mj_step(s.m, s.d)
    def ray(s, site, axis):
        o = s.d.site(site).xpos.copy(); R = s.d.body("robot").xmat.reshape(3, 3); v = R @ np.array(axis, float); g = np.zeros(1, np.int32); off = 0.
        for _ in range(12):                                   # skip the invisible mass spheres
            r = mujoco.mj_ray(s.m, s.d, o + v * off, v, None, 1, s.bid, g)
            if r < 0: return 8190
            if s.m.geom_group[g[0]] in (3, 4): off += r + 1e-4; continue
            return min(8190, int(round((off + r) * 1000)))
        return 8190
    def sensors(s):
        t = np.radians(B.NOSE_TILT); c = (0, -np.sin(t), -np.cos(t)); front = min(s.ray("front", (np.sin(a), -np.cos(a) * np.cos(e), np.sin(e))) for a in np.radians((-10, 0, 10)) for e in np.radians((0, 8)))
        return front, s.ray("cliff_l", c), s.ray("cliff_r", c)
    def on_contacts(s):                                       # both pads on the two contacts of the dock; force in N
        f = {}; t = np.zeros(6)
        for i in range(s.d.ncon):
            a, b_ = (s.m.geom(k).name for k in s.d.contact[i].geom); w = (a, b_) if a.startswith("contact") else (b_, a)
            if w[0].startswith("contact"):
                q = w[1]                   # the end of the foot carries the metal strip
                if q.startswith("shoe_"): mujoco.mj_contactForce(s.m, s.d, i, t); f[(w[0], q[:6])] = f.get((w[0], q[:6]), 0) + t[0]
        return {k: v for k, v in f.items() if v > .1}
    def tilt(s): return float(np.degrees(np.arccos(np.clip(s.d.body("robot").xmat[8], -1, 1))))
    def pos(s): x, y, z = s.d.body("robot").xpos; R = s.d.body("robot").xmat; return x, y, float(np.arctan2(R[3], R[0]))
    def wheel(s, n): return float(s.d.qpos[s.J("wheel_" + n)])
