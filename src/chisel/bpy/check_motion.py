"""Sweep joints through their ranges, alone and together, and report every collision and near miss."""

from itertools import product
from math import radians

from mathutils import Quaternion

joints = [dict(j, ob=obj(j["object"])) for j in ARGS["joints"]]
order = [j["object"] for j in joints]
margin, samples = ARGS.get("margin_mm", 0.5), max(2, ARGS.get("samples", 5))


def body(o):
    """The nearest joint above a part decides which rigid body it moves with."""
    while o is not None and o.name not in order:
        o = o.parent
    return o.name if o else "base"


def poses():
    yield "rest", {}
    for j in joints:  # each joint alone, through its range
        lo, hi = j["range_deg"]
        for a in (lo + (hi - lo) * i / (samples - 1) for i in range(samples)):
            yield f"{j['object']} {a:g}", {j["object"]: a}
    if ARGS.get("corners", True) and 1 < len(joints) <= 10:  # all joints at an end together
        for ends in product(*(j["range_deg"] for j in joints)):
            yield "corner " + " ".join(f"{a:g}" for a in ends), dict(zip(order, ends, strict=True))
    for p in ARGS.get("poses", []):
        yield p["name"], p["deg"]


parts = meshes(ARGS.get("objects"), ARGS.get("collection"))
group = {o.name: body(o) for o in parts}
rest = {j["object"]: j["ob"].matrix_basis.copy() for j in joints}
hits, near, checked = {}, {}, 0
with restored([j["ob"] for j in joints]):
    for label, deg in poses():
        for j in joints:
            q = Quaternion(axis_vector(j.get("axis", "Z")), radians(deg.get(j["object"], 0.0)))
            j["ob"].matrix_basis = rest[j["object"]] @ q.to_matrix().to_4x4()
        bpy.context.view_layer.update()
        solids = [Solid(o) for o in parts]
        for a, b in pairs(solids, ARGS.get("ignore", [])):
            same_body = group[a.name] == group[b.name]  # fixed together: only worth checking once, at rest
            if (same_body and label != "rest") or not a.near(b, margin / MM):
                continue
            key = f"{a.name} / {b.name}"
            if a.intersects(b):
                hits.setdefault(key, {"pair": key, "same_body": same_body, "poses": []})["poses"].append(label)
            elif (gap := a.gap_mm(b, margin)) is not None and gap < near.get(key, {}).get("gap_mm", margin):
                near[key] = {"pair": key, "gap_mm": round(gap, 3), "pose": label}
        checked += 1

emit(
    {
        "poses_checked": checked,
        "collisions": [dict(h, count=len(h["poses"]), poses=h["poses"][:8]) for h in hits.values()],
        "near_misses": sorted(near.values(), key=lambda n: n["gap_mm"]),
        "margin_mm": margin,
    }
)
