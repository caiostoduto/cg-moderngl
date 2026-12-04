#version 400 core

uniform vec3 colour;
uniform float attenuation;  // Global brightness multiplier (1.0 at day, lower at dusk/night).
out vec4 f;

void main() {
    f = vec4(colour * attenuation, 1.0);
}
