#version 400 core

uniform mat4 m;          // Combined model-to-NDC transformation matrix
uniform vec2 uv_offset;  // Sprite-sheet UV origin for the active animation frame
uniform vec2 uv_scale;   // Sprite-sheet UV size for a single column

in vec3 pos;             // Vertex position in local [-1, 1] space
out vec2 uv;             // Interpolated texture coordinates for the fragment shader

void main() {
    gl_Position = m * vec4(pos, 1.0);
    // Map local quad coordinates from [-1, 1]^2 to [0, 1]^2, then slice into the sprite sheet
    uv = uv_offset + (pos.xy * 0.5 + 0.5) * uv_scale;
}
