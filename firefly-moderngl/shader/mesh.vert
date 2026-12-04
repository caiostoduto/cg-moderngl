#version 400 core

// Transforms vertex positions and normals to view space for Blinn-Phong
// lighting, and passes world position (for fog) and UVs to the fragment shader.

layout(location = 0) in vec3 pos;
layout(location = 1) in vec3 normal;
layout(location = 2) in vec2 tex_coord;

uniform mat4 model, view, projection;
uniform mat3 normal_matrix;

out vec3 view_pos;      // Position in camera (view) space
out vec3 view_normal;   // Normal in camera (view) space
out vec3 world_pos;     // Position in world space (for distance fog)
out vec2 uv;

void main() {
    vec4 world_position = model * vec4(pos, 1.0);
    vec4 camera_pos = view * world_position;
    gl_Position = projection * camera_pos;
    view_pos = camera_pos.xyz;
    world_pos = world_position.xyz;
    view_normal = mat3(view) * normal_matrix * normal;
    uv = tex_coord;
}
