#version 400 core

uniform vec3 colour;
uniform sampler2D sprite;
uniform bool use_sprite;
in vec2 uv;
out vec4 f;

void main() {
    f = use_sprite ? texture(sprite, uv) : vec4(colour, 1.0);
}
