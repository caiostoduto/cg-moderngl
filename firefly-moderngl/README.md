# Firefly

**Firefly** is a relaxing 3D minigame built from scratch in Python with **OpenGL 4.0 Core**, **ModernGL**, and **GLFW**. Explore an infinite, moonlit procedural forest and catch glowing fireflies with your butterfly net: capture **5 fireflies** to win, while swinging and missing costs one of your **3 hearts**.

<p align="center">
  <img src="./docs/fig/demo.png" alt="Firefly Gameplay Demo" width="460" />
</p>

---

## Quick Start

### Prerequisites

- Python 3.10+
- An OpenGL 4.0 Core capable GPU/driver

### Installation & Running

Run from the `firefly-moderngl/` directory so relative texture and asset paths resolve cleanly:

```bash
pip install -r requirements.txt
python src/main.py
```

---

## Controls

| Input | Action |
| :--- | :--- |
| `W` `A` `S` `D` | Move forward / left / backward / right |
| **Mouse Move** | Look around (first-person mode) |
| **Left Click** | Swing the butterfly net |
| `T` | Toggle **First-Person** / **Top-Down** camera |
| `P` | Pause / resume |
| `R` | Restart the game |
| `V` | Toggle V-Sync (FPS shown in window title) |
| `ESC` | Quit |

> **Tip:** The centered crosshair brightens when a firefly is within the net's capture cylinder.

---

## Graphics & Architecture Highlights

### 1. Three-Shader Pipeline & Custom GLSL `#include` Preprocessor

Rather than branching inside a single uber-shader, rendering is split across three focused shader programs compiled at startup (`src/utils/window.py`):

- **`mesh` (`shader/mesh.vert`, `shader/mesh.frag`)**: Full view-space Blinn-Phong lighting for trees, rocks, ground, net, and the translucent player mesh.
- **`firefly` (`shader/firefly.vert`, `shader/firefly.frag`)**: Lightweight unlit emissive shader with distance fog for the glowing firefly spheres, avoiding per-light loops and branching.
- **`sprite` (`shader/sprite.vert`, `shader/sprite.frag`)**: 2D Normalized Device Coordinate (NDC) shader for HUD elements, the crosshair indicator, parametric hearts, Pillow-rendered score text, and full-screen overlays.

Because GLSL does not provide a native `#include` directive, `src/utils/consts.py` implements a recursive `#include "file"` preprocessor with cycle detection. Both 3D fragment shaders share `shader/fog.glsl`, which computes linear distance fog between `FOG_MIN = 10.0` and `FOG_MAX = 30.0`:

$$f(d) = \operatorname{clamp}\!\left(1 - \frac{F_{\max} - d}{F_{\max} - F_{\min}},\; 0,\; 1\right)$$

### 2. Blinn-Phong Lighting & Physically Correct sRGB/Linear Pipeline

All lighting in `shader/mesh.frag` is evaluated in **view space** and **linear light space**:

- **Textures**: Loaded with internal format `GL_SRGB8_ALPHA8`, mipmaps (`LINEAR_MIPMAP_LINEAR`), and up to `8x` anisotropic filtering (`src/models/model.py`), so the GPU decodes sRGB albedo textures to linear automatically on sample.
- **Normals**: Transformed with the inverse-transpose normal matrix $\mathbf{N} = (\mathbf{M}_{3\times 3}^{-1})^T$ before rotating into view space, preserving orthogonality under non-uniform scaling.
- **Light sources**: Combines global ambient light, a directional moonlight source, and inverse-square attenuated point lights from nearby fireflies.
- **Output encoding**: Fog color (specified in sRGB) is converted to linear via `from_srgb`, blended with the accumulated linear radiance, and manually encoded back to sRGB via `to_srgb` (IEC 61966-2-1).

### 3. Dynamic `std140` Multi-Light UBO & `O(n)` Nearest-Light Culling

The mesh shader supports up to `MAX_LIGHTS = 60` simultaneous lights stored in a dynamic Uniform Buffer Object (`Lights`, binding point `0`) with a 32-byte `std140` stride per light (`src/models/light.py`):

| Offset | Size | Field |
| :--- | :--- | :--- |
| `0` | 12 B | `vec3 position` (world-space position or direction) |
| `12` | 4 B | `std140` alignment padding |
| `16` | 12 B | `vec3 intensity` (linear RGB) |
| `28` | 4 B | `uint directional` (`1` = directional, `0` = point) |

Each frame, `select_lights()` preserves all directional lights and selects the $k$ nearest point lights to the player in **$O(n)$** time using `np.argpartition` on squared Euclidean distances (avoiding both square roots and full sorting). Fireflies recycle `Light` objects through a pool as cells stream in and out of the visible fog radius, pulsing smoothly with:

$$I(t) \propto 0.5 + 0.5 \sin(2t + \phi)$$

### 4. Infinite Procedural Forest & Deterministic Spatial Hashing

- **Seamless Infinite Ground (`src/models/scenery/floor.py`)**: A single large XZ quad snaps its translation in multiples of `TILE_SIZE = 4` to stay centered under the player. Because its UVs scale with `TILE_SIZE` and wrap via `GL_REPEAT`, the grass texture stays locked in world space while the quad's edges remain hidden behind the fog.
- **Deterministic Forest (`src/models/scenery/scenery.py`)**: Trees (12 low-poly variants) and rocks are generated per grid cell `(cx, cz)` within `RADIUS_CELLS` using a stateless 32-bit `lowbias32` spatial hash `hash(cx, cz, seed)`. Disjoint hash intervals decide whether a cell contains a tree, a rock, or open space, and separate seeds determine sub-cell jitter, yaw rotation, scale, and tree variant—so revisiting any region reproduces the exact same forest.

### 5. Cylindrical XZ Collision with Radial Push-Out

`Scenery.move_character()` models the player, tree trunks, and rocks as vertical cylinders in the XZ plane:

- Overlap is tested against squared distances (`dx*dx + dz*dz < combined_radius**2`) to avoid unnecessary square roots on non-colliding obstacles.
- When penetrating an obstacle, the player is projected radially onto its boundary over 3 solver iterations, producing smooth sliding around trunks and rocks without tunneling or getting stuck in corners.

### 6. Custom `.off` / `.uv` Mesh Pipeline & UV Seam Splitting

`src/utils/mesh.py` and `src/utils/geometry.py` handle geometry loading and preprocessing:

- Parses triangulated `.off` meshes and optional `.uv` sidecar files (exportable from Blender via the shared [`../scripts/export_off.py`](../scripts/export_off.py)).
- Computes a **framing matrix** $S(F/r)\,T(-c)$ that normalizes each mesh's bounding sphere to unit radius at the origin.
- Computes area-weighted smooth vertex normals with vectorized `np.add.at` accumulation.
- **UV Seam Fixing (`Mesh.fix_seam`)**: Detects triangles straddling the $u \in [0, 1]$ wraparound seam ($\max(u) - \min(u) > 0.5$), duplicates vertices on the $u < 0.5$ side with $u + 1$, and re-indexes those triangles to eliminate texture-stretching artifacts.

### 7. 2D HUD & Event-Driven Overlay System

- **Parametric Hearts (`src/models/component/scoreboard.py`)**: Sampled from the classic parametric heart curve and rendered as a `TRIANGLE_FAN` in NDC with resolution-independent pixel sizing.
- **Lazy Score Texture**: Rendered on-demand via Pillow into an RGBA texture only when the `__dirty` flag is set on score/reset changes.
- **Overlay Queue (`OverlayManager` in `src/utils/game_manager.py`)**: Manages `TitleScreen`, `PauseScreen`, `WinScreen`, and `LostScreen` with aspect-preserving letterboxing, automatically toggling GLFW cursor capture (`CURSOR_NORMAL` vs. `CURSOR_DISABLED`) and pausing/resuming simulation updates as appropriate.

<p align="center">
  <img src="./docs/fig/titlescreen.png" alt="Title Screen" width="180" />
  <img src="./docs/fig/pausescreen.png" alt="Pause Screen" width="180" />
  <img src="./docs/fig/wonscreen.png" alt="Victory Screen" width="180" />
  <img src="./docs/fig/lostscreen.png" alt="Defeat Screen" width="180" />
</p>

---

## Project Structure

```text
firefly-moderngl/
├── requirements.txt        # Python dependencies (glfw, moderngl, numpy, pillow, pyglm)
├── docs/fig/               # Gameplay & overlay screenshots
├── shader/
│   ├── fog.glsl            # Shared linear fog header (#include'd by 3D fragment shaders)
│   ├── mesh.vert / .frag   # Blinn-Phong 3D mesh shaders (UBO multi-light + sRGB/linear)
│   ├── firefly.vert / .frag# Lightweight unlit emissive shader with fog
│   └── sprite.vert / .frag # 2D NDC shader for HUD and overlays
├── off/                    # Triangulated 3D meshes (.off, .uv, .nrm)
├── texture/                # Nature textures and 2D screen overlays
└── src/
    ├── main.py             # Entry point, main loop, FPS counter, global keybindings
    ├── shapes/             # Reusable 2D NDC quad (Shape, Square)
    ├── utils/              # Window, Camera, Mesh/Geometry, GameManager, InteractionHandler
    └── models/
        ├── light.py        # std140 Light struct & O(n) select_lights()
        ├── material.py     # Blinn-Phong material coefficients
        ├── model.py        # Singleton Model & MeshModel base classes
        ├── character/      # Player Character & pooled Fireflies swarm
        ├── component/      # Net (swing + capture + crosshair) & Scoreboard HUD
        ├── scenery/        # Infinite Floor, Rock, Tree variants, deterministic Scenery
        └── screen/         # Title, Pause, Win, and Lost overlays
```

---

## Asset Credits

- **Low-Poly Trees**: [Low-poly trees on Sketchfab](https://sketchfab.com/3d-models/low-poly-trees-51cae4a194344e8bbfbd0a4cff205f76)
- **Grass Texture**: [Grass 05 on FreeStylized](https://freestylized.com/material/grass_05/)
- **Butterfly Net**: [Butterfly net on Sketchfab](https://sketchfab.com/3d-models/butterfly-net-c86ab32e2e5748c2bc6d70d9dcf016b4)
