# Luna's Birthday

An interactive 2D Computer Graphics scene built with **Python**, **ModernGL**, **GLFW**, and **NumPy** targeting the **OpenGL 4.0 Core Profile** (with 4× MSAA). Created as a birthday tribute to **Luna**, a harlequin dachshund, the scene renders her through a hierarchical scene graph with a procedural quadruped walking animation, customizable birthday hats, a 2D confetti particle system, and day/dusk lighting attenuation.

<p align="center">
  <img src="./docs/fig/luna_standing_l_all_dawn.png" alt="Luna's Birthday Scene at Dusk with Hat and Confetti" width="320" />
</p>

---

## Setup & Run

**Prerequisites:** Python 3.11+ and an OpenGL 4.0+ capable GPU/driver.

```bash
cd scenery-moderngl
pip install -r requirements.txt
python src/main.py
```

### Helper Script

To convert a 6-digit hex colour into a normalized `(r, g, b)` tuple for palettes (located in the shared root [`scripts/`](../scripts/) folder):

```bash
python ../scripts/hex-to-rgb.py #8c61e0
```

---

## Controls

| Key | Action |
| :--- | :--- |
| **Left / Right Arrow** | Walk left or right (mirrors facing direction and plays gait animation) |
| **B** | Toggle Luna's birthday hat |
| **H** | Cycle through 8 birthday hat colour palettes |
| **C** | Toggle the confetti particle emitter |
| **D** | Toggle Day / Dusk sky and global brightness attenuation |
| **ESC** | Close the window |

---

## Computer Graphics Concepts

### 1. Hierarchical Scene Graph & Matrix Propagation

Luna is assembled as a tree of `Node` instances ([src/models/node.py](src/models/node.py)), where each node holds a pivot position `(pos_x, pos_y)`, a rotation `angle`, a list of static local shapes (`Body`), and two ordered child lists (`behind` and `front`):

```mermaid
graph TD
    Root["body (root transform: S(dir, 1) @ T(0.12, 0, 0))"]
    Root -->|behind| FF["far_front (leg)"]
    Root -->|behind| FB["far_back (leg)"]
    Root -->|behind| Tail["tail"]
    Root -->|front| NF["near_front (leg)"]
    Root -->|front| NB["near_back (leg)"]
    Root -->|front| Head["head"]
    Head -->|front| Ear["ear"]
    Head -->|front| Hat["hat (toggleable)"]
```

During traversal, each node composes its world matrix from its parent's transform using 4×4 homogeneous matrices ([src/utils/transformations.py](src/utils/transformations.py)):

$$M_{\text{world}} = M_{\text{parent}} \cdot T(x, y, 0) \cdot R(\theta)$$

Each attached `Body` ([src/utils/body.py](src/utils/body.py)) precomputes a local **Scale → Rotate → Translate** matrix $M_{\text{local}} = T \cdot R \cdot S$, so every shape is drawn with $M_{\text{world}} \cdot M_{\text{local}}$. Because NumPy stores matrices in **row-major** order while GLSL expects **column-major** `mat4` uniforms, `Shape.set_uniforms` transposes the matrix (`transformation.T`) before uploading it to the GPU.

**Depth Buffering + Painter's Order:** The renderer enables OpenGL depth testing with `ctx.depth_func = "<="` ([src/utils/renderer.py](src/utils/renderer.py)). Coplanar 2D geometry at $z = 0$ (Luna's body parts) resolves in deterministic back-to-front painter's order (`behind` → `bodies` → `front`), while distinct depth planes occlude naturally:
- Background grass strips: $z = 0.9$
- Far confetti particles: $z = +0.1$
- Luna: $z = 0.0$
- Near confetti particles: $z = -0.1$

---

### 2. Procedural 2D Primitives & Closed Catmull-Rom Splines

All geometry is generated procedurally on startup and uploaded to GPU Vertex Buffer Objects (VBOs) and Vertex Array Objects (VAOs):

- **`Circle`** ([src/shapes/circle.py](src/shapes/circle.py)): A 48-segment unit circle rendered as a centroid-anchored `GL_TRIANGLE_FAN`. A single shared VAO is reused for coat spots, eyes, nose, highlights, and hat details.
- **`Square`** ([src/shapes/square.py](src/shapes/square.py)): A 4-vertex quad rendered via indexed drawing (`VBO` + `EBO` with indices `[0, 1, 2, 2, 3, 0]`) to avoid duplicating shared vertices. Used as a shared unit quad for the meadow and confetti, and instantiated with custom trapezoid vertices for the birthday hat stripes.
- **`Triangle`** ([src/shapes/triangle.py](src/shapes/triangle.py)): A custom 3-vertex primitive used for the birthday hat cone.
- **`Blob`** ([src/shapes/blob.py](src/shapes/blob.py)): Converts an arbitrary closed control polygon into a smooth organic silhouette using a **uniform closed Catmull-Rom spline** (`smooth_closed`), then renders it as a centroid-anchored `GL_TRIANGLE_FAN`. For each segment between control points $P_1$ and $P_2$ with cyclic neighbours $P_0$ and $P_3$, the curve is evaluated for $t \in [0, 1)$ as:

$$C(t) = \frac{1}{2}\Bigl[2P_1 + (-P_0 + P_2)t + (2P_0 - 5P_1 + 4P_2 - P_3)t^2 + (-P_0 + 3P_1 - 3P_2 + P_3)t^3\Bigr]$$

This guarantees $C^1$ continuity around the entire closed contour for Luna's torso, skull, muzzle, ears, tail, and limbs.

**Birthday Hat Stripes via Similar Triangles:** Each decorative band on Luna's conical birthday hat is computed analytically from triangle similarity ($w(y) = w_{\text{base}}(1 - y / h)$), producing exact trapezoids sliced between heights $y_0$ and $y_1$:

<p align="center">
  <img src="./docs/fig/triangulo.svg" alt="Similar triangles diagram for hat bands" width="180" />
</p>

<p align="center">
  <img src="./docs/fig/luna_standing_l_hat.png" alt="Luna wearing birthday hat palette 1" width="240" />
  <img src="./docs/fig/luna_standing_l_hat_alt.png" alt="Luna wearing birthday hat palette 7" width="240" />
</p>

---

### 3. Procedural Quadruped Walking Animation

When an arrow key is held, `Luna.update()` ([src/models/luna.py](src/models/luna.py)) drives joint angles directly from continuous trigonometric functions of elapsed time $t$:

- **Diagonal gait coupling:** Opposite diagonal leg pairs swing together ($\theta_{\text{swing}} = 0.5\sin(6t)$ for `near_front` and `far_back`; $-\theta_{\text{swing}}$ for `far_front` and `near_back`).
- **Secondary motion:** The tail wags at a higher frequency ($-0.75 + 0.25\sin(9t)$), the head nods gently ($0.03\sin(6t)$), the ear lags behind with a phase offset ($0.15\sin(6t + 1.0)$), and the torso bounces vertically using a rectified sine wave ($y = 0.008|\sin(6t)|$).
- **Facing direction:** Mirroring between left and right is achieved without duplicating geometry by applying a horizontal reflection scale $S(\pm 1, 1)$ at the root of the hierarchy.

<p align="center">
  <img src="./docs/fig/luna_standing_l.png" alt="Luna standing facing left" width="240" />
  <img src="./docs/fig/luna_standing_r.png" alt="Luna mirrored facing right via S(-1, 1)" width="240" />
  <img src="./docs/fig/luna_walking_r.png" alt="Luna walking right with procedural gait" width="240" />
</p>

---

### 4. 2D Confetti Particle System

`Confetti` ([src/models/confetti.py](src/models/confetti.py)) simulates falling paper confetti using the shared unit `Square` VAO:

- **Fixed-rate emission:** A delta-time accumulator (`acc += RATE * dt` with `RATE = 120` particles/s and `dt` clamped to `0.05` s) keeps spawn density independent of frame rate.
- **Motion & pseudo-3D tumble:** Each particle integrates downward velocity, sinusoidal horizontal flutter, and 2D Z-axis rotation. A pseudo-3D paper-flipping illusion is achieved by modulating the particle's horizontal scale with $|\cos(\phi \cdot f_{\text{flip}})| \cdot 0.9 + 0.1$.
- **Depth & lifecycle:** Particles spawn at $z \in \{-0.1, +0.1\}$ so confetti falls both in front of and behind Luna, settle at randomized ground depths `land_y`, and smoothly shrink out during their final second on the grass.

---

### 5. Programmable Pipeline & Day/Dusk Lighting Attenuation

The shader pipeline consists of a minimal vertex shader ([shaders/main.vert](shaders/main.vert)) and fragment shader ([shaders/main.frag](shaders/main.frag)):

- **Vertex shader:** Transforms local positions by the uniform `mat4 m`: `gl_Position = m * vec4(pos, 1.0);`.
- **Fragment shader:** Multiplies each primitive's flat RGB `colour` by a global scalar `attenuation` uniform (`1.0` during daytime, `0.5` at dusk), paired with switching the framebuffer clear colour between `SKY_DAY` and `SKY_DUSK` in [src/main.py](src/main.py).

<p align="center">
  <img src="./docs/fig/luna_standing_l_confetti.png" alt="Luna with 2D confetti particles" width="280" />
  <img src="./docs/fig/luna_standing_l_dawn.png" alt="Luna with dusk sky and 0.5 shader attenuation" width="280" />
</p>

---

## Project Structure

```text
scenery-moderngl/
├── requirements.txt             # Python dependencies (glfw, moderngl, numpy)
├── docs/fig/                    # Scene screenshots & geometry diagrams
├── shaders/
│   ├── main.vert                # GLSL 400 core vertex shader (mat4 transform)
│   └── main.frag                # GLSL 400 core fragment shader (colour * attenuation)
└── src/
    ├── main.py                  # Entry point, GLFW input handling, render loop
    ├── consts/
    │   └── shaders.py           # Shader source file loader
    ├── models/
    │   ├── model.py             # Abstract Model lifecycle interface
    │   ├── node.py              # Hierarchical 2D scene-graph node
    │   ├── luna.py              # Luna's articulated model & walk animation
    │   ├── scenery.py           # Sky colour constants & layered grass ground
    │   └── confetti.py          # 2D confetti particle system
    ├── shapes/
    │   ├── shape.py             # Abstract GPU Shape base class
    │   ├── blob.py              # Catmull-Rom smoothed polygon (TRIANGLE_FAN)
    │   ├── circle.py            # 48-segment unit circle (TRIANGLE_FAN)
    │   ├── square.py            # Indexed quad with VBO + EBO (TRIANGLES)
    │   └── triangle.py          # 3-vertex triangle primitive (TRIANGLES)
    └── utils/
        ├── body.py              # Shape + RGB colour + local TRS matrix
        ├── renderer.py          # ModernGL context setup, shader program, shape factories
        ├── transformations.py   # 4x4 homogeneous R, S, T matrix builders
        └── window.py            # GLFW window & OpenGL 4.0 Core Profile hints
```
