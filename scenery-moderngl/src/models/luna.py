"""Hierarchical 2D model and procedural walking animation for Luna the dachshund."""

import math
from enum import Enum

import glfw

from models.model import Model
from models.node import Node
from utils.body import Body
from utils.renderer import Renderer
from utils.transformations import S, T

# Coat, feature, and accessory colour palettes (normalized RGB)
BLACK = (0.09, 0.09, 0.11)
FAR_BLACK = (0.05, 0.05, 0.07)
SPOT = (0.32, 0.33, 0.38)
WHITE = (0.96, 0.95, 0.92)
FAR_WHITE = (0.78, 0.77, 0.76)
TAN = (0.78, 0.45, 0.18)
FAR_TAN = (0.58, 0.33, 0.13)
EAR = (0.15, 0.15, 0.18)
NOSE = (0.02, 0.02, 0.03)
NOSE_SHINE = (0.40, 0.40, 0.45)
EYE = (0.15, 0.08, 0.04)

HATS = [
    # (base_cone, stripe_and_brim, pom_pom)
    ((0.55, 0.38, 0.88), (1.00, 0.82, 0.20), (0.98, 0.40, 0.62)),
    ((1.00, 0.31, 0.60), (1.00, 0.85, 0.24), (0.18, 0.77, 0.84)),
    ((1.00, 0.71, 0.85), (0.66, 0.90, 0.81), (1.00, 0.95, 0.69)),
    ((1.00, 0.35, 0.37), (1.00, 0.79, 0.23), (0.10, 0.51, 0.77)),
    ((1.00, 0.44, 0.38), (0.11, 0.60, 0.67), (1.00, 0.95, 0.82)),
    ((0.48, 0.18, 0.97), (0.71, 1.00, 0.23), (0.97, 0.15, 0.52)),
    ((0.10, 0.10, 0.10), (0.83, 0.69, 0.22), (0.96, 0.76, 0.76)),
    ((1.00, 0.55, 0.26), (0.08, 0.72, 0.48), (0.91, 0.25, 0.61)),
]


class WalkingState(Enum):
    """Walking direction state; non-zero values double as X-axis mirror factors."""

    NONE = 0
    LEFT = 1
    RIGHT = -1


class Luna(Model):
    """Articulated harlequin dachshund built from a hierarchical Node tree."""

    body: Node
    head: Node
    ear: Node
    hat: Node
    tail: Node
    far_front: Node
    far_back: Node
    near_front: Node
    near_back: Node

    __walking_state: WalkingState
    __walking_direction = 1
    __hat_index: int = 0

    def __init__(self, renderer: Renderer) -> None:
        """Assemble Luna's geometry and scene-graph hierarchy."""
        B = renderer.create_blob

        # Torso blobs
        torso = B(
            pts=[
                (-0.34, 0.145),
                (-0.10, 0.160),
                (0.20, 0.150),
                (0.44, 0.125),
                (0.545, 0.040),
                (0.510, -0.075),
                (0.30, -0.135),
                (0.00, -0.150),
                (-0.25, -0.140),
                (-0.43, -0.085),
                (-0.46, 0.030),
                (-0.43, 0.115),
            ],
            smooth=True,
        )
        thigh = B(
            pts=[
                (0.25, 0.10),
                (0.46, 0.08),
                (0.52, -0.04),
                (0.42, -0.13),
                (0.28, -0.11),
                (0.22, 0.00),
            ],
            smooth=True,
        )
        neck = B(
            pts=[
                (-0.27, 0.14),
                (-0.35, 0.23),
                (-0.46, 0.21),
                (-0.49, 0.10),
                (-0.41, 0.00),
                (-0.29, 0.04),
            ],
            smooth=True,
        )
        chest = B(
            pts=[
                (-0.465, 0.11),
                (-0.39, 0.12),
                (-0.28, 0.03),
                (-0.28, -0.07),
                (-0.34, -0.125),
                (-0.42, -0.10),
                (-0.47, 0.00),
            ],
            smooth=True,
        )

        self.body = Node()
        self.body.add(
            Body(thigh, FAR_BLACK),
            Body(torso, BLACK),
            Body(neck, BLACK),
            # Harlequin coat spots on the torso
            Body(renderer.circle, SPOT, -0.02, 0.08, 0.055, 0.032, 0.2),
            Body(renderer.circle, SPOT, 0.15, 0.03, 0.045, 0.040),
            Body(renderer.circle, SPOT, 0.30, 0.09, 0.040, 0.026, -0.3),
            Body(renderer.circle, SPOT, 0.08, -0.07, 0.040, 0.026),
            Body(renderer.circle, SPOT, 0.37, 0.04, 0.030, 0.028),
            Body(renderer.circle, SPOT, -0.14, -0.02, 0.028, 0.028),
            Body(renderer.circle, SPOT, 0.46, 0.07, 0.022, 0.018),
            Body(renderer.circle, SPOT, 0.22, -0.10, 0.025, 0.018),
            Body(chest, WHITE),
        )

        # Build the four articulated legs (far limbs use darker tones for depth cues)
        self.far_front = self.build_leg(renderer, -0.31, -0.03, FAR_WHITE, FAR_WHITE)
        self.far_back = self.build_leg(renderer, 0.31, -0.03, FAR_BLACK, FAR_TAN)
        self.near_front = self.build_leg(renderer, -0.37, -0.03, WHITE, WHITE)
        self.near_back = self.build_leg(renderer, 0.42, -0.03, BLACK, TAN)

        # Tail geometry
        tail_body = B(
            pts=[
                (-0.026, 0.00),
                (0.026, 0.00),
                (0.022, 0.10),
                (0.022, 0.18),
                (-0.005, 0.245),
                (-0.032, 0.20),
                (-0.022, 0.10),
            ],
            smooth=True,
        )
        self.tail = Node(0.53, 0.07, angle=-0.75)
        self.tail.add(
            Body(tail_body, BLACK),
            Body(renderer.circle, WHITE, -0.006, 0.222, 0.026, 0.030, -0.3),
        )

        # Head geometry
        skull = B(
            pts=[
                (0.010, 0.200),
                (-0.080, 0.270),
                (-0.170, 0.270),
                (-0.230, 0.225),
                (-0.310, 0.195),
                (-0.375, 0.178),
                (-0.408, 0.150),
                (-0.408, 0.115),
                (-0.372, 0.085),
                (-0.290, 0.065),
                (-0.190, 0.050),
                (-0.090, 0.045),
                (0.000, 0.070),
                (0.030, 0.140),
            ],
            smooth=True,
        )
        muzzle_tan = B(
            pts=[
                (-0.388, 0.118),
                (-0.372, 0.150),
                (-0.310, 0.166),
                (-0.240, 0.156),
                (-0.170, 0.130),
                (-0.118, 0.100),
                (-0.130, 0.064),
                (-0.200, 0.056),
                (-0.290, 0.072),
                (-0.366, 0.092),
            ],
            smooth=True,
        )
        blaze = B(
            [
                (-0.150, 0.265),
                (-0.190, 0.274),
                (-0.240, 0.232),
                (-0.310, 0.202),
                (-0.378, 0.182),
                (-0.402, 0.156),
                (-0.386, 0.150),
                (-0.330, 0.168),
                (-0.260, 0.188),
                (-0.200, 0.224),
            ],
            smooth=True,
        )
        self.head = Node(-0.42, 0.10)
        self.head.add(
            Body(skull, BLACK),  # Skull silhouette
            Body(muzzle_tan, TAN),
            Body(blaze, WHITE),
            Body(renderer.circle, NOSE, -0.392, 0.134, 0.031, 0.030),  # Nose
            Body(
                renderer.circle, NOSE_SHINE, -0.400, 0.146, 0.010, 0.007, 0.5
            ),  # Nose specular highlight
            Body(renderer.circle, TAN, -0.172, 0.250, 0.028, 0.014, 0.2),  # Eyebrow
            Body(renderer.circle, EYE, -0.190, 0.205, 0.027, 0.028),  # Eye
            Body(renderer.circle, WHITE, -0.199, 0.216, 0.010, 0.010),  # Eye catchlight
            Body(renderer.circle, WHITE, -0.178, 0.194, 0.004, 0.004),
        )

        # Articulated ear child of head
        ear_body = B(
            [
                (0.000, 0.000),
                (0.070, -0.010),
                (0.105, -0.090),
                (0.080, -0.190),
                (0.010, -0.215),
                (-0.045, -0.110),
                (-0.045, -0.030),
            ],
            True,
        )
        self.ear = Node(-0.07, 0.258, angle=0.0)
        self.ear.add(Body(ear_body, EAR))
        self.head.front.append(self.ear)

        # Toggleable birthday hat child of head
        hw, hh = 0.065, 0.24

        def band(y0: float, y1: float):
            """Build a trapezoidal stripe conforming to the hat cone between y0 and y1."""
            w0 = hw * (1 - y0 / hh)
            w1 = hw * (1 - y1 / hh)
            return renderer.create_square(
                pts=[(-w0, y0), (w0, y0), (w1, y1), (-w1, y1)]
            )

        self.hat = Node(-0.115, 0.262, angle=-0.2)
        self.hat.visible = False
        self.hat.add(
            Body(
                renderer.create_triangle([(-hw, 0), (hw, 0), (0, hh)]),
                HATS[0][0],
            ),
            Body(band(0.05, 0.085), HATS[0][1]),
            Body(band(0.125, 0.155), HATS[0][1]),
            Body(renderer.circle, HATS[0][2], 0, hh + 0.005, 0.026, 0.026),
            Body(renderer.circle, HATS[0][1], 0, 0.0, hw + 0.006, 0.010),
        )
        self.head.front.append(self.hat)

        # Attach limbs, tail, and head in back-to-front painter's order
        self.body.behind += [self.far_front, self.far_back, self.tail]
        self.body.front += [self.near_front, self.near_back, self.head]

        self.__walking_state = WalkingState.NONE

    def build_leg(
        self,
        renderer: Renderer,
        hip_x: float,
        hip_y: float,
        fur: tuple[float, float, float],
        paw: tuple[float, float, float],
    ) -> Node:
        """Create an articulated leg node pivoted at (hip_x, hip_y)."""
        limb = renderer.create_blob(
            pts=[
                (-0.040, 0.00),
                (0.048, 0.00),
                (0.044, -0.09),
                (0.032, -0.16),
                (-0.030, -0.16),
                (-0.040, -0.09),
            ],
            smooth=True,
        )
        foot = renderer.create_blob(
            pts=[
                (0.036, -0.15),
                (0.042, -0.222),
                (-0.02, -0.235),
                (-0.085, -0.228),
                (-0.090, -0.200),
                (-0.045, -0.15),
            ],
            smooth=True,
        )
        leg = Node(hip_x, hip_y)
        leg.add(Body(limb, fur), Body(foot, paw))
        return leg

    def set_walking(self, walking_state: WalkingState) -> None:
        """Update walking state and remember the last non-idle facing direction."""
        self.__walking_state = walking_state
        if self.__walking_state != WalkingState.NONE:
            self.__walking_direction = self.__walking_state.value

    def cycle_hat(self) -> None:
        """Advance the birthday hat to the next colour palette in HATS."""
        self.__hat_index = (self.__hat_index + 1) % len(HATS)

        self.hat.bodies[0].colour = HATS[self.__hat_index][0]
        self.hat.bodies[1].colour = HATS[self.__hat_index][1]
        self.hat.bodies[2].colour = HATS[self.__hat_index][1]
        self.hat.bodies[3].colour = HATS[self.__hat_index][2]
        self.hat.bodies[4].colour = HATS[self.__hat_index][1]

    def update(self) -> None:
        """Animate the diagonal quadruped walk cycle or reset to the idle pose."""
        if self.__walking_state != WalkingState.NONE:
            t = glfw.get_time()
            sw = 0.5 * math.sin(t * 6.0)

            # Diagonal leg pairs swing in phase; opposing pairs swing out of phase
            self.near_front.angle = sw
            self.far_back.angle = sw
            self.far_front.angle = -sw
            self.near_back.angle = -sw

            # Secondary motion: tail wag, head nod, phase-lagged ear flop, and body bounce
            self.tail.angle = -0.75 + 0.25 * math.sin(t * 9.0)
            self.head.angle = 0.03 * math.sin(t * 6.0)
            self.ear.angle = 0.15 * math.sin(t * 6.0 + 1.0)
            self.body.pos_y = 0.008 * abs(math.sin(t * 6.0))
        else:
            for k in (
                "near_front",
                "far_back",
                "far_front",
                "near_back",
                "head",
                "ear",
            ):
                self.__getattribute__(k).angle = 0.0
            self.tail.angle = -0.75
            self.body.pos_y = 0.0

    def draw(self, renderer: Renderer) -> None:
        """Draw the hierarchy, mirroring across the X axis to face left or right."""
        self.body.draw(renderer, S(self.__walking_direction, 1) @ T(0.12, 0, 0))

    def destroy(self) -> None:
        """Release all GPU resources owned by Luna's scene-graph nodes."""
        self.body.destroy()
