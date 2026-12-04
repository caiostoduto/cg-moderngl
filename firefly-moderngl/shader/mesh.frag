#version 400 core

#define MAX_LIGHTS 60

// Prevents division by zero when shading very close to a point light.
const float MIN_DISTANCE_SQ = 1e-4;

#include "fog.glsl"

// Point or directional light entry packed in std140 layout (32 bytes each).
struct Light {
    vec3 position;        // World-space position (point) or direction (directional)
    vec3 intensity;       // Linear RGB light intensity
    bool directional;     // true: directional light; false: point light
};

// Blinn-Phong lighting in view space.
// All lighting is accumulated in linear light space and manually encoded to sRGB.

in vec3 view_pos;
in vec3 view_normal;
in vec3 world_pos;
in vec2 uv;

uniform sampler2D base;    // Albedo texture stored as GL_SRGB8_ALPHA8 (hardware-decoded to linear)
uniform bool has_texture;  // When false, uses material kd without sampling the texture

// Material reflectance coefficients:
//   ka = ambient reflectance
//   kd = diffuse reflectance (used when has_texture is false)
//   ks = specular reflectance
//   ke = emissive color (independent of scene lights)
uniform vec3 ka, kd, ks, ke;

uniform vec3 ambient;      // Global ambient light intensity (Ia)

// Same view matrix as the vertex shader; transforms world-space lights to view space.
uniform mat4 view;

layout(std140) uniform Lights {
    Light lights[MAX_LIGHTS];
};
uniform int num_lights;

// Specular shininess exponent
uniform float alpha;

// Material opacity (1.0 = opaque; < 1.0 = translucent)
uniform float opacity;

out vec4 f;

// Linear-to-sRGB transfer function (IEC 61966-2-1).
vec3 to_srgb(vec3 linear) {
    vec3 low = 12.92 * linear;
    vec3 high = 1.055 * pow(max(linear, 0.0), vec3(1.0 / 2.4))
              - 0.055;
    return mix(low, high, step(vec3(0.0031308), linear));
}

// sRGB-to-linear transfer function (IEC 61966-2-1).
vec3 from_srgb(vec3 encoded) {
    vec3 low = encoded / 12.92;
    vec3 high = pow((max(encoded, 0.0) + 0.055) / 1.055, vec3(2.4));
    return mix(low, high, step(vec3(0.04045), encoded));
}

void main() {
    // Compute screen-space UV derivatives outside the branch for consistent mipmap selection.
    vec2 dx = dFdx(uv);
    vec2 dy = dFdy(uv);

    // Use the bound albedo texture when present; otherwise fall back to material kd.
    vec3 albedo = kd;
    if (has_texture) {
        // Sampled from GL_SRGB8_ALPHA8, so the returned RGB is already in linear space.
        albedo = textureGrad(base, uv, dx, dy).rgb;
    }

    vec3 n = normalize(view_normal);
    vec3 v = normalize(-view_pos);

    vec3 colour = ke + ka * ambient;
    for (int i = 0; i < num_lights; ++i) {
        Light light = lights[i];

        vec3 l;
        vec3 light_intensity = light.intensity;

        if (light.directional) {
            // Transform world-space light direction into view space.
            l = normalize(mat3(view) * light.position);
        } else {
            // Transform world-space point light position into view space.
            vec3 light_pos_view = (view * vec4(light.position, 1.0)).xyz;
            vec3 to_light = light_pos_view - view_pos;
            float d2 = max(dot(to_light, to_light), MIN_DISTANCE_SQ);

            l = normalize(to_light);

            // Inverse-square attenuation with smooth cutoff for point lights.
            light_intensity *= max(1.0 / d2 - 0.1 * inversesqrt(d2), 0.0);
        }

        float n_dot_l = max(dot(n, l), 0.0);

        float specular = 0.0;
        if (n_dot_l > 0.0) {
            vec3 h = normalize(l + v);
            specular = pow(max(dot(n, h), 0.0), alpha);
        }
        colour += albedo * light_intensity * n_dot_l + ks * light_intensity * specular;
    }

    float fog = get_fog_factor(distance(camera_eye, world_pos));
    vec3 fog_linear = from_srgb(fog_color);

    // Blend linear fog and encode final linear radiance to sRGB for the framebuffer.
    f = vec4(to_srgb(mix(colour, fog_linear, fog)), opacity);
}
