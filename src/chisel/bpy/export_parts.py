"""One binary STL per part, in millimetres. Refuses parts that are not one watertight shell unless forced."""

import struct
from pathlib import Path

out = Path(ARGS["out_dir"])
out.mkdir(parents=True, exist_ok=True)
written, refused = [], []
for o in meshes(ARGS.get("objects"), ARGS.get("collection")):
    bm = bmesh.new()
    bm.from_object(o, bpy.context.evaluated_depsgraph_get())
    bm.transform(Matrix.Scale(MM, 4) @ o.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    if not ARGS.get("force") and (any(not e.is_manifold for e in bm.edges) or bm.calc_volume(signed=True) <= 0):
        refused.append(o.name)
        bm.free()
        continue
    path = out / f"{o.name}.stl"
    with path.open("wb") as f:
        f.write(b"chisel".ljust(80, b" ") + struct.pack("<I", len(bm.faces)))
        for t in bm.faces:
            f.write(struct.pack("<12fH", *t.normal, *(c for v in t.verts for c in v.co), 0))
    written.append(str(path))
    bm.free()

emit({"written": written, "refused_not_watertight": refused})
