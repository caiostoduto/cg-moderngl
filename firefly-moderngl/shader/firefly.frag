#version 400 core

uniform vec3 colour;

#include "fog.glsl"

in vec3 world_pos;

out vec4 f;

void main() {
    float fog = get_fog_factor(distance(camera_eye, world_pos));
    f = vec4(mix(colour, fog_color, fog), 1.0);
}
