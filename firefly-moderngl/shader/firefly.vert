#version 400 core

layout(location = 0) in vec3 pos;

uniform mat4 model, view, projection;

out vec3 world_pos;     // World-space position for distance fog

void main() {
    vec4 world_position = model * vec4(pos, 1.0);
    world_pos = world_position.xyz;
    gl_Position = projection * view * world_position;
}
