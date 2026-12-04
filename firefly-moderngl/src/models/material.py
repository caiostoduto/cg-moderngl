from pyglm import glm


class Material:
    """Blinn-Phong surface reflectance parameters (ka, kd, ks, ke, shininess, opacity)."""

    def __init__(
        self,
        ka: tuple[float, float, float],
        kd: tuple[float, float, float],
        ks: tuple[float, float, float],
        alpha: float,
        ke: tuple[float, float, float] | None = None,
        opacity: float = 1.0,
    ):
        self.ka, self.kd, self.ks = glm.vec3(*ka), glm.vec3(*kd), glm.vec3(*ks)

        # Emissive component (https://www.science-and-fiction.org/rendering/glsl_4.html)
        self.ke = glm.vec3(0.0) if ke is None else glm.vec3(*ke)

        self.alpha = alpha
        self.opacity = opacity
