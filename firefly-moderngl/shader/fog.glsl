// Shared linear fog header for 3D shaders.
// Expanded via the recursive #include preprocessor in utils/consts.py.
// Based on https://vicrucann.github.io/tutorials/osg-shader-fog/

uniform vec3 camera_eye;   // Camera eye position in world space
uniform vec3 fog_color;    // Fog color in sRGB (converted to linear by mesh.frag)

const float FOG_MIN = 10.0;
const float FOG_MAX = 30.0;

float get_fog_factor(float d)
{
    if (d >= FOG_MAX) return 1.0;
    if (d <= FOG_MIN) return 0.0;

    return 1.0 - (FOG_MAX - d) / (FOG_MAX - FOG_MIN);
}
