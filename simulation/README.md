# Simulation

A physics model (MuJoCo) of the robot, built from the printable meshes and their masses. The wheels, the waist and the arms are
driven by the **unchanged decision code of the board** (`firmware/lib/core`), which gets the same Bluetooth messages as from the phone.

[![Physics simulation](../docs/images/simulation.webp)](../docs/images/simulation.mp4)

[Sharper video, 53 s](../docs/images/simulation.mp4)

| File | Purpose |
|---|---|
| `robot_model.py` | Bodies, joints, motors with their real torque, distance sensors, tilt |
| `core_api.cpp`, `robot_sim.py` | Connect the board's code and the physics; commands such as `waist`, `arm`, `hand`, `move` |
| `scenarios.py` | Household situations: stairs at every angle, door sills, carpets, the charging dock, lost link, blocked arm, a child pulling, low battery, picking up random toys |
| `film.py` | The video |
| `mind_world.py` | A room for the mind: the same tools as the app, answers with the picture of the robot's camera. Records a run and films it plainly |
| `film_v06.py` | Cuts such a run into the [film on the front page](../docs/images/mind.mp4) |
| `day.py` | Battery and money of an ordinary day, as plain sums |
| `film_floor.py` | [Sills, carpet and charging dock](../docs/images/floor.mp4), 39 s |

```sh
pip install mujoco numpy pillow trimesh manifold3d scikit-image pymeshfix networkx
cd ../hardware/v0.4 && python base.py && python turret.py && python arms.py && python head.py && cd ../../simulation
python scenarios.py
MUJOCO_GL=egl python film.py out.mp4
MUJOCO_GL=egl python film_floor.py out.mp4
```

The carpet is a simple soft, braking surface, not real pile.

What it does not show: servo play and speed under load, flexing plastic, sensor noise, dark or shiny floors, Bluetooth delays, cables.
The route in the video is scripted; the app cannot find toys by itself yet.
