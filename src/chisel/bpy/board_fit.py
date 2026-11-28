"""Place a KiCad board (GLB) on its mating part by pad-to-target pairs, and catch a mirrored layout.

ARGS: glb, name, pads {pair_label: [x, y, z] mm in the board's 3D frame}, targets {pair_label: object},
top_faces [x, y, z] (world direction the board's top side must face), mate (objects to check collisions with).
"""

import numpy as np

name = ARGS.get("name", "board")
for o in [o for o in bpy.data.objects if o.get("chisel_board") == name]:
    bpy.data.objects.remove(o)  # re-running replaces the previous placement
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=ARGS["glb"])
imported = [o for o in bpy.data.objects if o not in before]
root = bpy.data.objects.new(name, None)
bpy.context.scene.collection.objects.link(root)
for o in [*imported, root]:
    o["chisel_board"] = name
for o in imported:
    if o.parent is None:
        o.parent = root

labels = sorted(ARGS["pads"])
src = np.array([ARGS["pads"][k] for k in labels]) / MM
dst = np.array([list(obj(ARGS["targets"][k]).matrix_world.translation) for k in labels])
lever = 20 / MM  # a point 20 mm along the board normal fixes which way up the board goes
src = np.vstack([src, src.mean(0) + np.array([0, 0, lever])])
dst = np.vstack([dst, dst.mean(0) + np.array(axis_vector(ARGS.get("top_faces", [0, 0, 1])).normalized()) * lever])
r, t, err = fit_rigid(src, dst)
_, _, err_mirror = fit_rigid(src, dst, allow_mirror=True)
root.matrix_world = Matrix([[*r[i], t[i]] for i in range(3)] + [[0, 0, 0, 1]])
bpy.context.view_layer.update()

rms, rms_mirror = float(np.sqrt((err**2).mean()) * MM), float(np.sqrt((err_mirror**2).mean()) * MM)
board = [Solid(o) for o in imported if o.type == "MESH"]
mate = [Solid(o) for o in meshes(ARGS.get("mate", []))] if ARGS.get("mate") else []
collisions = sorted({f"{b.name} / {m.name}" for b in board for m in mate if b.near(m, 0) and b.intersects(m)})
emit(
    {
        "board": name,
        "rms_error_mm": round(rms, 3),
        "max_error_mm": round(float(err.max()) * MM, 3),
        "mirrored": rms > 0.5 and rms_mirror < 0.5 * rms,
        "per_pair_error_mm": {k: round(float(e) * MM, 3) for k, e in zip(labels, err, strict=False)},
        "collisions": collisions,
    }
)
