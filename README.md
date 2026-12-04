# Computer Graphics with ModernGL (`cg-moderngl`)

A collection of three progressively more advanced **Computer Graphics** projects written in **Python** using **OpenGL 4.0 Core**, **ModernGL**, **GLFW**, **NumPy**, and **PyGLM** — moving from 2D hierarchical animation to multi-window OpenGL context sharing and finally to a 3D infinite procedural forest with dynamic multi-light shading.

Each project is self-contained with its own `requirements.txt`, shaders, assets, and an in-depth educational `README.md` explaining the math and GPU techniques behind it.

---

## Projects Overview

| [*Luna's Birthday*](./scenery-moderngl) | [*Pac-Man Overflow*](./pacman-moderngl) | [*Firefly*](./firefly-moderngl) |
| :---: | :---: | :---: |
| <img src="./scenery-moderngl/docs/fig/luna_standing_l_all_dawn.png" alt="Luna's Birthday 2D Scene" width="260" /> | <img src="./pacman-moderngl/docs/fig/demo.png" alt="Pac-Man Overflow Multi-Window Demo" width="260" /> | <img src="./firefly-moderngl/docs/fig/demo.png" alt="Firefly Gameplay Demo" width="260" /> |
| **2D** — Scene graph, Catmull-Rom splines, gait animation, confetti particles & dusk lighting | **2D** — Multi-window shared OpenGL contexts, desktop-to-NDC culling, V-Sync & classic ghost AI | **3D** — Blinn-Phong + sRGB/linear pipeline, `std140` 60-light UBO, procedural forest & fog |

| # | Project | Dimension | Core Concept | Key Graphics & Engineering Highlights |
| :-: | :--- | :-: | :--- | :--- |
| 1 | [*Luna's Birthday*](./scenery-moderngl) | **2D** | Interactive animated 2D scene | Hierarchical scene graph (`Node` matrix stack), closed Catmull-Rom spline blobs, procedural quadruped gait animation, 2D confetti particle emitter, depth buffering + painter's order, day/dusk GLSL attenuation |
| 2 | [*Pac-Man Overflow*](./pacman-moderngl) | **2D** | Multi-window desktop Pac-Man | Shared OpenGL contexts (`anchor` window + shared VBOs/EBOs/textures + per-context VAOs), desktop-to-NDC camera mapping & per-window viewport culling, single-thread multi-window V-Sync, 60 Hz fixed-timestep loop & classic arcade ghost AI, incremental double-buffered scoreboard |
| 3 | [*Firefly*](./firefly-moderngl) | **3D** | First-person 3D forest minigame | Three-shader pipeline + custom recursive GLSL `#include` fog preprocessor, view-space Blinn-Phong & sRGB/linear pipeline, `std140` multi-light UBO (up to 60 lights) with `O(n)` `np.argpartition` culling, deterministic infinite procedural forest & light pooling, cylindrical radial-slide collision, `.off`/`.uv` UV seam splitting |

---

## Learning Progression

```mermaid
flowchart LR
    P1["1. scenery-moderngl<br/>2D Scene Graph, Splines,<br/>Particles & Basic GLSL"]
    P2["2. pacman-moderngl<br/>Multi-Window Contexts,<br/>Sprites, Culling & Fixed Timestep"]
    P3["3. firefly-moderngl<br/>3D Camera, Blinn-Phong, UBO Lights,<br/>Procedural World & Mesh Processing"]
    P1 --> P2 --> P3

    style P1 fill:#323F4E,stroke:#73ADE8,stroke-width:2px,color:#ffffff
    style P2 fill:#3F3136,stroke:#BE5046,stroke-width:2px,color:#ffffff
    style P3 fill:#3E3C3B,stroke:#BE956A,stroke-width:2px,color:#ffffff
```

1. **Foundations (`scenery-moderngl`)**: Introduces ModernGL/GLFW setup, 4×4 homogeneous transform matrices, reusable geometry buffers, hierarchical parent-child transforms, procedural curves, and simple fragment-shader lighting.
2. **Systems & Windowing (`pacman-moderngl`)**: Scales up to 2D texture/sprite-sheet UV mapping, event-driven input, fixed-timestep simulation, and advanced OpenGL context management across six synchronized OS windows.
3. **3D Rendering Pipeline (`firefly-moderngl`)**: Transitions to full 3D perspective rendering with custom mesh loading, normal matrices, sRGB/linear color management, multi-light Uniform Buffer Objects (`std140`), distance fog, procedural world generation, and 2D HUD overlays.

---

## Quick Start

All projects require **Python 3.10+** and an **OpenGL 4.0 Core Profile** capable GPU/driver.

Run any project from inside its own directory so relative shader and asset paths resolve properly:

```bash
# 1. Scenery ModernGL (2D interactive scene)
cd scenery-moderngl
pip install -r requirements.txt
python src/main.py
```

```bash
# 2. Pac-Man Overflow (2D multi-window game)
cd pacman-moderngl
pip install -r requirements.txt
python src/main.py
```

```bash
# 3. Firefly (3D procedural forest game)
cd firefly-moderngl
pip install -r requirements.txt
python src/main.py
```

---

## Shared Stack

- **[ModernGL](https://moderngl.readthedocs.io/)**: Pythonic bindings for OpenGL 4.0 Core Profile (VAOs, VBOs, EBOs, UBOs, textures, shaders).
- **[GLFW](https://www.glfw.org/)**: Cross-platform windowing, OpenGL context creation/sharing, V-Sync, and keyboard/mouse input.
- **[PyGLM](https://github.com/Zuzu-Typ/PyGLM)** & **[NumPy](https://numpy.org/)**: Vector/matrix math, geometry generation, and fast spatial queries.
- **[Pillow](https://python-pillow.org/)**: Texture loading (`pacman-moderngl`, `firefly-moderngl`) and runtime HUD text rasterization (`firefly-moderngl`).

---

## Shared Utility Scripts (`scripts/`)

Helper CLI tools shared across the projects live in the root [`scripts/`](./scripts/) directory:

- [`scripts/hex-to-rgb.py`](./scripts/hex-to-rgb.py) — Convert a `#RRGGBB` hex color into a normalized `(r, g, b)` float tuple (`python scripts/hex-to-rgb.py #8c61e0`).
- [`scripts/svg-to-png.py`](./scripts/svg-to-png.py) — Batch-rasterize SVG assets into PNGs preserving directory structure via CairoSVG (`python scripts/svg-to-png.py <svg_dir> <png_dir>`).
- [`scripts/export_off.py`](./scripts/export_off.py) — Blender Python script to export triangulated `.off` meshes with aligned `.uv` and `.nrm` sidecar files (`blender -b model.blend --python scripts/export_off.py`).

---

## Repository Structure

```text
cg-moderngl/
├── README.md                  # This overview
├── scripts/                   # Shared helper scripts (hex-to-rgb, svg-to-png, export_off)
├── scenery-moderngl/          # Project 1: 2D hierarchical scene & procedural animation
│   ├── README.md
│   ├── requirements.txt
│   ├── docs/fig/              # Screenshots & geometry figures
│   ├── shaders/
│   └── src/
├── pacman-moderngl/           # Project 2: Multi-window 2D Pac-Man
│   ├── README.md
│   ├── requirements.txt
│   ├── docs/fig/              # Screenshots & scoreboard figures
│   ├── shaders/
│   ├── sprites/
│   └── src/
└── firefly-moderngl/          # Project 3: 3D procedural forest & dynamic lighting
    ├── README.md
    ├── requirements.txt
    ├── docs/fig/              # Gameplay & overlay screenshots
    ├── shader/
    ├── off/
    ├── texture/
    └── src/
```

---

## Authors

Developed by [Caio Stoduto](https://github.com/caiostoduto) and [Lucas Guido](https://github.com/lucas-gcp) for the Computer Graphics course at [Universidade Federal do ABC](https://www.ufabc.edu.br/).
