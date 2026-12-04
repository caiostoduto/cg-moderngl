"""Export Blender mesh objects to triangulated OFF files with UV and normal sidecars.

Run this inside Blender (Scripting tab -> Open -> Run Script), or headless:

    blender -b tree.blend --python export_off.py

Writes, per material slot, into an "off_export" folder next to the .blend file:

    <name>.off   plain triangulated OFF (positions + faces only)
    <name>.uv    one "u v" line per OFF vertex, matching the OFF vertex order
    <name>.nrm   (optional) one "nx ny nz" line per OFF vertex

Vertices are split wherever UV (or normal) differs between faces, so the exported
OFF has more vertices than the Blender mesh, but line i of every sidecar file
always corresponds to vertex i of the OFF.
"""

import os
import re

import bpy
import numpy as np

# ---------------------------------------------------------------- settings --
Y_UP = True  # Blender is Z-up. True converts to Y-up: (x, y, z) -> (x, z, -y)
APPLY_WORLD_MATRIX = True  # bake the object's transform into the vertices
DECIMALS = 6
WRITE_NORMALS = True  # also write a .nrm sidecar (splits vertices on hard edges too)
# -----------------------------------------------------------------------------


def safe(name):
    return re.sub(r"[^A-Za-z0-9_]+", "_", name).strip("_") or "unnamed"


def corner_normals(mesh):
    """Per-corner (split) normals as an (n_loops, 3) array."""
    n = len(mesh.loops)
    out = np.empty(n * 3, dtype=np.float32)
    if hasattr(mesh, "corner_normals"):  # Blender 4.1+
        mesh.corner_normals.foreach_get("vector", out)
    else:  # older Blender
        mesh.calc_normals_split()
        mesh.loops.foreach_get("normal", out)
    return out.reshape(n, 3)


def corner_uvs(mesh):
    layer = mesh.uv_layers.active
    if layer is None:
        return np.zeros((len(mesh.loops), 2), dtype=np.float32)
    out = np.empty(len(mesh.loops) * 2, dtype=np.float32)
    try:
        layer.uv.foreach_get("vector", out)  # Blender 3.5+
    except Exception:
        layer.data.foreach_get("uv", out)  # older Blender
    return out.reshape(-1, 2)


def report_textures(obj):
    print(f"\nTextures used by {obj.name}:")
    for i, slot in enumerate(obj.material_slots):
        mat = slot.material
        if mat is None or not mat.use_nodes:
            print(f"  slot {i}: {mat.name if mat else '(empty)'}")
            continue
        images = [
            n.image.name
            for n in mat.node_tree.nodes
            if n.type == "TEX_IMAGE" and n.image
        ]
        print(f"  slot {i}: {mat.name}  ->  {', '.join(images) or 'no image'}")


def export_object(obj, out_dir):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mesh.calc_loop_triangles()

    # --- raw arrays ----------------------------------------------------------
    nv = len(mesh.vertices)
    co = np.empty(nv * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(nv, 3).astype(np.float64)

    loop_vert = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", loop_vert)

    nrm = corner_normals(mesh).astype(np.float64)
    uv = corner_uvs(mesh).astype(np.float64)

    tris = mesh.loop_triangles
    tri_loops = np.empty(len(tris) * 3, dtype=np.int32)
    tris.foreach_get("loops", tri_loops)
    tri_loops = tri_loops.reshape(-1, 3)
    tri_mat = np.empty(len(tris), dtype=np.int32)
    tris.foreach_get("material_index", tri_mat)

    # --- transform -----------------------------------------------------------
    flip_winding = False
    if APPLY_WORLD_MATRIX:
        m = np.array(obj.matrix_world, dtype=np.float64)
        co = co @ m[:3, :3].T + m[:3, 3]
        nrm = nrm @ np.linalg.inv(m[:3, :3])  # inverse-transpose, row-vector form
        flip_winding = np.linalg.det(m[:3, :3]) < 0
    if Y_UP:
        swap = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], axis=1)
        co, nrm = swap(co), swap(nrm)
    length = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = nrm / np.where(length > 1e-12, length, 1.0)

    # --- one file per material slot -----------------------------------------
    for slot_index in np.unique(tri_mat):
        mat = (
            obj.material_slots[slot_index].material
            if slot_index < len(obj.material_slots)
            else None
        )
        mat_name = safe(mat.name) if mat else f"slot{slot_index}"

        corners = tri_loops[tri_mat == slot_index]  # (T, 3) loop indices
        if flip_winding:
            corners = corners[:, ::-1]
        flat = corners.reshape(-1)  # (3T,)

        # De-duplicate (position, normal, uv) so each vertex is fully consistent.
        key_parts = [loop_vert[flat, None].astype(np.float64), np.round(uv[flat], 5)]
        if WRITE_NORMALS:
            key_parts.append(np.round(nrm[flat], 4))
        key = np.concatenate(key_parts, axis=1)
        _, first, inverse = np.unique(
            key, axis=0, return_index=True, return_inverse=True
        )
        inverse = inverse.reshape(-1)
        src = flat[first]  # a representative loop per vertex

        positions = co[loop_vert[src]]
        faces = inverse.reshape(-1, 3)

        base = os.path.join(out_dir, f"{safe(obj.name)}_{mat_name}")
        f6 = f"%.{DECIMALS}f"
        with open(base + ".off", "w", newline="\n") as f:
            f.write("OFF\n")
            f.write(f"{len(positions)} {len(faces)} 0\n")
            for p in positions:
                f.write(" ".join([f6] * 3) % tuple(p) + "\n")
            for a, b, c in faces:
                f.write(f"3 {a} {b} {c}\n")
        np.savetxt(base + ".uv", uv[src], fmt=f6)
        if WRITE_NORMALS:
            np.savetxt(base + ".nrm", nrm[src], fmt=f6)
        print(
            f"  wrote {base}.off/.uv  ({len(positions)} vertices, {len(faces)} triangles)"
        )

    eval_obj.to_mesh_clear()


def main():
    blend_dir = os.path.dirname(bpy.data.filepath) or os.getcwd()
    out_dir = os.path.join(blend_dir, "off_export")
    os.makedirs(out_dir, exist_ok=True)

    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    print(f"Exporting {len(objs)} mesh object(s) to {out_dir}")
    for obj in objs:
        export_object(obj, out_dir)
        report_textures(obj)
    print("\nDone. Remember to copy the texture PNGs next to the OFF files.")


main()
