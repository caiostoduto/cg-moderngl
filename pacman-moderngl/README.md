# Pac-Man Overflow

A multi-window 2D **Pac-Man** adaptation built with **Python**, **ModernGL**, **GLFW**, and **PyGLM**, inspired by Daniel Linssen's [*windowframe*](https://managore.itch.io/windowframe).

Instead of rendering the entire maze inside a single fullscreen canvas, every character — **Pac-Man** and all four ghosts (**Blinky**, **Pinky**, **Inky**, and **Clyde**) — lives inside its own OS window moving freely across the desktop. Each window acts as a physical peephole into the same shared maze, revealing only the slice of the world beneath its current desktop position.

<p align="center">
  <img src="./docs/fig/demo.png" alt="Pac-Man Overflow running across multiple OS windows" width="720" />
</p>

---

## Quick Start

### Prerequisites

- Python 3.10+
- OpenGL 4.0 Core Profile capable GPU/driver (tested on macOS and Windows)

### Install & Run

```bash
cd pacman-moderngl
pip install -r requirements.txt
python3 src/main.py
```

---

## Controls

| Key | Action |
| :--- | :--- |
| `↑` `↓` `←` `→` | Queue Pac-Man's next movement direction |
| `P` | Pause / resume simulation *(tip: while paused, you can freely drag Pac-Man's window around the desktop to scout the maze and queue your next turn!)* |
| `R` | Reset the current round without clearing the persistent win scoreboard |
| `V` | Toggle V-Sync (current score, V-Sync state, and FPS are shown in Pac-Man's title bar) |
| `ESC` | Close all windows and quit |

---

## Technical Highlights

### 1. Multi-Window Architecture & Shared OpenGL Contexts

OpenGL separates GPU resources into **shareable objects** (VBOs, EBOs, textures) and **non-shareable container objects** (VAOs). To run six simultaneous windows (Pac-Man, 4 borderless ghost windows, and the scoreboard) efficiently and portably across macOS and Windows drivers:

- `WindowManager` (`src/utils/window.py`) creates a hidden `1×1` **anchor window** first.
- Every visible window passes `share=self.anchor.window` to `glfw.create_window(...)`.
- `SharedResources` (`src/utils/resources.py`) allocates all VBOs, EBOs, and sprite-sheet textures once inside the anchor context.
- Each window owns its own `Renderer` (`src/utils/renderer.py`), which adopts the shared buffers/textures via `ctx.external_buffer(...)` / `ctx.external_texture(...)` and constructs **per-context VAOs** (`Square`, `Circle`).

### 2. Desktop-to-OpenGL Coordinate Mapping & Viewport Culling

Each `Window` maps its physical desktop position into the shared global maze canvas in OpenGL Normalized Device Coordinates (`[-1, 1]`):

- **Usable Square Canvas (`__canvas_bounds`)**: Computes the largest `1:1` square fitting inside `glfw.get_monitor_workarea(...)` minus OS window frame decorations (`glfw.get_window_frame_size(...)`), keeping windows out of the taskbar and menu bar.
- **Camera Matrix (`__calc_local`)**: Translates and scales global canvas NDC into the window's local viewport while flipping the Y axis (GLFW is top-left Y-down; OpenGL NDC is center Y-up):

  $$\text{local} = T\!\left(\frac{s - 2\,\Delta x - w}{w},\; \frac{2\,\Delta y + h - s}{h},\; 0\right) \cdot S\!\left(\frac{s}{w},\; \frac{s}{h}\right)$$

  where $s$ is the square canvas side length, $(w, h)$ are the window dimensions, and $(\Delta x, \Delta y)$ is the window's top-left offset from the canvas origin.
- **Deferred Positioning (`apply_pending_pos`)**: Programmatic window moves are queued in `__pending_pos` and executed right before `glfw.swap_buffers(...)`, keeping OS window motion synchronized with the rendered frame and eliminating visual tearing.
- **Per-Window Viewport Culling (`canvas_view`)**: `Scenery.draw` (`src/models/scenery.py`) queries each window's visible NDC rectangle `(min_x, min_y, max_x, max_y)` and skips off-screen walls, biscuits, and pills instead of issuing draw calls for all 374 tiles on every window every frame.

<p align="center">
  <img src="./docs/fig/map.png" alt="Full 19x22 tile maze layout" height="260" />
  <img src="./docs/fig/pause.png" alt="Dragging Pac-Man's window freely while paused to scout the maze" height="260" />
</p>

### 3. Single-Thread Multi-Window V-Sync

On a single render thread, enabling `glfw.swap_interval(1)` on all $N$ windows forces `glfw.swap_buffers` to block for one display refresh per window, multiplying frame time by $N$. To avoid this, `src/main.py` sets `glfw.swap_interval(0)` on all secondary windows and enables V-Sync **only on the first window**, which is always swapped **last** in the frame loop so all windows present together on the same vblank.

### 4. Fixed Timestep, Grid Alignment & Classic Ghost AI

- **Fixed Timestep**: Pac-Man and ghosts advance at a fixed `60` ticks/second using a *Fix Your Timestep!* accumulator (`dt` clamped to `0.05s` so dragging or pausing windows never causes simulation jumps).
- **Exact Tile Centering**: Discrete per-tick speeds divide the full tile width (`2 * Map.tile_size`) cleanly (`1/10` tile for Pac-Man, `1/12` for normal ghosts, `1/16` for frightened ghosts), ensuring characters pass through exact tile centers for crisp 90° turns.
- **Tunneling-Free AABB Collision**: Axis-aligned bounding-box overlap (`|dx| < 2 * scale` and `|dy| < 2 * scale`) cannot miss head-on encounters because the combined per-tick displacement satisfies $v_{\text{Pac-Man}} + v_{\text{Ghost}} \le 2 \cdot \text{scale}$.
- **Classic Arcade Ghost Targeting (`src/models/ghost.py`)**: At each intersection, ghosts pick the walkable non-reversing neighbor minimizing squared Euclidean distance to their personality target tile (or scatter corner when frightened):
  - **Blinky** (Red): Targets Pac-Man's current tile directly.
  - **Pinky** (Pink): Targets 4 tiles ahead of Pac-Man's heading.
  - **Inky** (Cyan): Doubles the vector from Blinky to 2 tiles ahead of Pac-Man.
  - **Clyde** (Orange): Chases Pac-Man when more than 8 tiles away; otherwise retreats to the bottom-left corner.

<p align="center">
  <img src="./docs/fig/win.jpg" alt="Victory cutscene overlay" width="350" />
  <img src="./docs/fig/lose.jpg" alt="Defeat cutscene overlay" width="350" />
</p>

### 5. Incremental Double-Buffered Scoreboard

`Scoreboard` (`src/utils/scoreboard.py`) opens a dedicated `300×100` window in the top-left corner that **never clears its framebuffer** after initialization. Whenever the player clears all biscuits and wins a round, `update_score()` draws only the newest white tally bar into the back buffer, calls `glfw.swap_buffers`, and draws the same bar again so both front and back swapchain buffers stay identical without redrawing previous tallies.

<p align="center">
  <img src="./docs/fig/placar-vazio.png" alt="Empty scoreboard" width="220" />
  <img src="./docs/fig/placar-pontuado.png" alt="Scoreboard with several wins" width="220" />
  <img src="./docs/fig/placar-cheio.png" alt="Multi-row scoreboard grid" width="220" />
</p>

### 6. UV Sprite-Sheet Shaders

A single shader pair (`shaders/main.vert` and `shaders/main.frag`) renders both solid-colored geometry (maze walls, biscuits, pills, scoreboard bars, win/loss markers) and animated sprite sheets:

- **Vertex shader** converts unit quad coordinates `pos.xy` from `[-1, 1]^2` to `[0, 1]^2` and slices out the active column using `uv = uv_offset + (pos.xy * 0.5 + 0.5) * uv_scale`.
- **Fragment shader** toggles between `texture(sprite, uv)` and `vec4(colour, 1.0)` via the `use_sprite` uniform.
- Uniform locations are cached once in `Shape.__init__` (`src/shapes/shape.py`) to avoid repeated dictionary lookups per draw call.

---

## Project Structure

```text
pacman-moderngl/
├── requirements.txt          # Python dependencies (glfw, moderngl, numpy, pillow, pyglm)
├── docs/fig/                 # Gameplay, map, cutscene & scoreboard screenshots
├── shaders/
│   ├── main.vert             # 2D transform + sprite-sheet UV slicing vertex shader
│   └── main.frag             # Textured sprite / solid color fragment shader
├── sprites/
│   ├── svg/                  # Source vector sprites
│   └── png/                  # Rasterized sprite sheets (Pac-Man, ghosts, frightened, arrow)
└── src/
    ├── main.py               # Main loop, single-window V-Sync, FPS counter, global shortcuts
    ├── models/
    │   ├── model.py          # Singleton ABC base class for game models
    │   ├── scenery.py        # Maze matrix, cached tile transforms, per-window culling
    │   ├── character.py      # Grid-aligned movement, tile centering, sprite frame cycling
    │   ├── pacman.py         # Player controls, tunnel wrap, pellet/pill collection, win/loss FX
    │   └── ghost.py          # Ghost AI base + Blinky, Pinky, Inky, Clyde personalities
    ├── shapes/
    │   ├── shape.py          # Abstract primitive with cached shader uniform handles
    │   ├── square.py         # Shared quad VBO/EBO + per-context VAO & sprite-sheet slicing
    │   └── circle.py         # Triangle-fan circle primitive for power pills
    └── utils/
        ├── consts.py         # Maze map, movement tables, shader/sprite loaders
        ├── interaction.py    # Multi-window GLFW keyboard event dispatcher
        ├── renderer.py       # Per-context VAOs, adopted textures, alpha blending
        ├── resources.py      # Shared VBOs, EBOs, and textures in the anchor context
        ├── scoreboard.py     # Persistent incremental double-buffered win tally window
        ├── state.py          # Global pause/reset/win/loss/cutscene flags
        ├── transformations.py# 2D affine matrix helpers (T, R, S)
        └── window.py         # Anchor context, OS window tracking, NDC mapping & culling
```
