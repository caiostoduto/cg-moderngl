"""2D confetti particle system with sinusoidal sway, pseudo-3D flip, and depth layering."""

import math
import random
from dataclasses import dataclass

import glfw

from models.model import Model
from models.scenery import GROUND
from utils.renderer import Renderer
from utils.transformations import R, S, T

# Confetti colour palette (normalized RGB)
CONFETTI_COLOURS = [
    (0.95, 0.35, 0.58),
    (1.00, 0.82, 0.20),
    (0.55, 0.38, 0.88),
    (0.25, 0.75, 0.95),
    (1.00, 0.55, 0.15),
    (0.35, 0.80, 0.40),
    (0.92, 0.25, 0.25),
]

# Emission rate in particles per second
RATE = 120


@dataclass
class ConfettiItem:
    """State of a single confetti particle."""

    x: float
    y: float
    z: float
    vy: float
    sway: float
    sway_f: float
    ph: float
    rot: float
    vrot: float
    flip_f: float
    w: float
    h: float
    colour: tuple[float, float, float]
    land_y: float
    landed: float


class Confetti(Model):
    """Toggleable particle emitter that spawns, simulates, and renders confetti."""

    active: bool
    __items: list[ConfettiItem]
    __acc: float
    __last_t: float

    def __init__(self) -> None:
        """Initialize an inactive confetti system with a frame-time clock."""
        self.active = False
        self.__items = []
        self.__acc = 0.0
        self.__last_t = glfw.get_time()

    def _spawn(self) -> None:
        """Spawn a new particle above the viewport with randomized motion parameters."""
        left, right, bottom, top = (-1.0, 1.0, -1.0, +1.0)
        self.__items.append(
            ConfettiItem(
                x=random.uniform(left - 0.05, right + 0.05),
                y=top + random.uniform(0.02, 0.12),
                # Place particles either in front of (-0.1) or behind (+0.1) Luna (z = 0)
                z=random.choice([-0.1, 0.1]),
                vy=-random.uniform(0.18, 0.40),
                sway=random.uniform(0.03, 0.12),
                sway_f=random.uniform(2.0, 5.0),
                ph=random.uniform(0, 6.28),
                rot=random.uniform(0, 6.28),
                vrot=random.uniform(-6, 6),
                flip_f=random.uniform(4.0, 9.0),
                w=random.uniform(0.010, 0.016),
                h=random.uniform(0.005, 0.009),
                colour=random.choice(CONFETTI_COLOURS),
                land_y=GROUND - random.uniform(0.01, 0.40),
                landed=0.0,
            )
        )

    def update(self) -> None:
        """Emit new particles using a rate accumulator and integrate particle physics."""
        t = glfw.get_time()
        dt = t - self.__last_t
        self.__last_t = t

        # Clamp delta time to prevent large integration jumps after frame stalls
        dt = min(dt, 0.05)
        if self.active:
            self.__acc += RATE * dt
            while self.__acc >= 1.0:
                self._spawn()
                self.__acc -= 1.0

        alive = []
        for c in self.__items:
            c.ph += dt

            # Once landed, keep particle resting for 4 seconds before discarding
            if c.landed > 0:
                c.landed += dt
                if c.landed < 4.0:
                    alive.append(c)
                continue

            # Integrate vertical fall, sinusoidal horizontal flutter, and Z rotation
            c.y += c.vy * dt
            c.x += math.cos(c.ph * c.sway_f) * c.sway * dt * 3.0
            c.rot += c.vrot * dt

            if c.y <= c.land_y:
                c.y = c.land_y
                c.landed = 1e-3

            alive.append(c)

        self.__items = alive

    def draw(self, renderer: Renderer) -> None:
        """Render every active particle using the shared unit square primitive."""
        for c in self.__items:
            # Simulate 3D tumbling paper by modulating width with |cos(phase)|
            flip = 1.0 if c.landed else abs(math.cos(c.ph * c.flip_f)) * 0.9 + 0.1
            # Smoothly shrink particles out during their final second on the ground
            fade = 1.0 if c.landed < 3.0 else max(0.0, 4.0 - c.landed)
            m = T(c.x, c.y, c.z) @ R(c.rot) @ S(c.w * flip * fade, c.h * fade)
            renderer.square.draw(m, c.colour)

    def destroy(self) -> None:
        """Shared square primitive is released by the Renderer."""
        pass
