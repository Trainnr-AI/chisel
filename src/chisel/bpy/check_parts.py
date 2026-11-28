"""Printability of each part: one shell, watertight, volume, and unsupported area per print orientation."""

from math import cos, radians

ORIENTATIONS = {"+Z": (0, 0, 1), "-Z": (0, 0, -1), "+X": (1, 0, 0), "-X": (-1, 0, 0), "+Y": (0, 1, 0), "-Y": (0, -1, 0)}
limit = cos(radians(ARGS.get("support_angle_deg", 50)))  # a face this close to facing straight down needs support


def shells(bm):
    seen, count = set(), 0
    for f in bm.faces:
        if f.index in seen:
            continue
        count, stack = count + 1, [f]
        while stack:
            g = stack.pop()
            if g.index not in seen:
                seen.add(g.index)
                stack.extend(h for e in g.edges for h in e.link_faces if h.index not in seen)
    return count


def report(o):
    bm = bmesh.new()
    bm.from_object(o, bpy.context.evaluated_depsgraph_get())
    bm.transform(o.matrix_world)
    bm.faces.ensure_lookup_table()
    open_edges = sum(not e.is_manifold for e in bm.edges)
    unsupported = {}
    for name, axis in ORIENTATIONS.items():
        up = Vector(axis)
        bed = min(v.co.dot(up) for v in bm.verts) + 0.05 / MM
        unsupported[name] = round(
            sum(f.calc_area() for f in bm.faces if -f.normal.dot(up) > limit and f.calc_center_median().dot(up) > bed)
            * MM**2,
            1,
        )
    volume = bm.calc_volume(signed=True) * MM**3
    n = shells(bm)
    bm.free()
    best = min(unsupported, key=unsupported.get)
    return {
        "part": o.name,
        "ok": n == 1 and open_edges == 0 and volume > 0,
        "shells": n,
        "open_edges": open_edges,
        "volume_mm3": round(volume, 1),
        "inside_out": volume < 0,
        "unsupported_mm2": unsupported,
        "best_up": best,
    }


parts = [report(o) for o in meshes(ARGS.get("objects"), ARGS.get("collection"))]
emit({"parts": parts, "failed": [p["part"] for p in parts if not p["ok"]]})
