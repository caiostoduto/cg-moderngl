#version 400 core

uniform mat4 m;
uniform vec2 uv_offset;
uniform vec2 uv_scale;
in vec3 pos;
out vec2 uv;

void main() {
    gl_Position = m * vec4(pos, 1);
    uv = uv_offset + (pos.xy * 0.5 + 0.5) * uv_scale;
}
