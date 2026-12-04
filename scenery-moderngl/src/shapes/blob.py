"""Organic 2D polygon primitive with optional closed Catmull-Rom smoothing."""

import moderngl
import numpy as np
from numpy.typing import NDArray

from shapes.shape import Shape


class Blob(Shape):
    """Closed 2D polygon rendered as a centroid-anchored triangle fan."""

    __vbo: moderngl.Buffer
    __vao: moderngl.VertexArray

    def __init__(
        self,
        ctx: moderngl.Context,
        prog: moderngl.Program,
        pts: list[tuple[float, float]],
        smooth: bool,
    ) -> None:
        """Build a polygon from control points, optionally smoothing with Catmull-Rom."""
        super().__init__(prog)

        if smooth:
            poly = self.smooth_closed(pts)
        else:
            poly = np.asarray(pts, dtype="f4")

        # Anchor a triangle fan at the centroid and repeat poly[0] to close the contour
        c = poly.mean(axis=0)
        vertexes = np.insert(np.vstack([c, poly, poly[0]]).astype("f4"), 2, 0, axis=1)

        self.__vbo = ctx.buffer(vertexes.tobytes())
        self.__vao = ctx.simple_vertex_array(prog, self.__vbo, "pos")

    def draw(self, model: NDArray, colour: tuple[float, float, float]) -> None:
        """Draw the blob with the given model matrix and RGB colour."""
        self.set_uniforms(model, colour)
        self.__vao.render(moderngl.TRIANGLE_FAN)

    def smooth_closed(
        self, pts: list[tuple[float, float]], steps: int = 10
    ) -> NDArray:
        """Subdivide a closed control polygon using a uniform Catmull-Rom spline.

        Each segment between control points p1 and p2 is evaluated at `steps`
        uniformly spaced parameter values t in [0, 1) using its cyclic neighbors
        p0 and p3 to preserve C1 continuity around the loop.
        """
        P = np.asarray(pts, dtype="f4")
        n = len(P)
        out = []

        for i in range(n):
            p0, p1, p2, p3 = P[(i - 1) % n], P[i], P[(i + 1) % n], P[(i + 2) % n]

            for k in range(steps):
                t = k / steps
                out.append(
                    0.5
                    * (
                        2 * p1
                        + (-p0 + p2) * t
                        + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                        + (-p0 + 3 * p1 - 3 * p2 + p3) * t**3
                    )
                )

        return np.array(out, dtype="f4")

    def destroy(self) -> None:
        """Release the vertex array and vertex buffer."""
        self.__vao.release()
        self.__vbo.release()
