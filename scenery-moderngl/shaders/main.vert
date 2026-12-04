#version 400 core

// 4x4 homogeneous model transformation matrix (column-major in GLSL).
uniform mat4 m;

// Vertex position in local space.
in vec3 pos;

void main() {
    gl_Position = m * vec4(pos, 1.0);
}
