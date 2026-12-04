#version 400 core

uniform vec3 colour;       // Solid RGB color used when no sprite texture is bound
uniform sampler2D sprite;  // Bound sprite-sheet texture on unit 0
uniform bool use_sprite;   // Toggle between textured sprite and flat color rendering

in vec2 uv;
out vec4 f;

void main() {
    f = use_sprite ? texture(sprite, uv) : vec4(colour, 1.0);
}
