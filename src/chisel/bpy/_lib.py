"""Helpers prepended to every chisel script that runs inside Blender (never imported by the server).

Lengths in ARGS and in results are millimetres; the scene is in Blender units (metres by convention).
"""

import json
from contextlib import contextmanager
from itertools import combinations

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

MM = (bpy.context.scene.unit_settings.scale_length or 1.0) * 1000.0  # millimetres per Blender unit


def emit(result):
    """Hand the result back to the server (one marked JSON line on stdout)."""
    print("\x1eCHISEL" + json.dumps(result, default=float))


def obj(name):
    if (o := bpy.data.objects.get(name)) is None:
        raise KeyError(f"no object named {name!r}")
    return o


def meshes(names=None, collection=None):
    """Mesh objects by name, by collection (recursive), or every visible mesh in the scene."""
    if collection:
        if (c := bpy.data.collections.get(collection)) is None:
            raise KeyError(f"no collection named {collection!r}")
        found = c.all_objects
    elif names:
        found = [obj(n) for n in names]
    else:
        found = [o for o in bpy.context.scene.objects if o.visible_get()]
    return [o for o in found if o.type == "MESH"]


class Solid:
    """A mesh object frozen in world space (modifiers applied), with a BVH for exact queries."""

    def __init__(self, o, offset=None):
        bm = bmesh.new()
        bm.from_object(o, bpy.context.evaluated_depsgraph_get())
        bm.transform(Matrix.Translation(offset or Vector()) @ o.matrix_world)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        self.name, self.verts = o.name, [v.co.copy() for v in bm.verts]
        self.tree = BVHTree.FromBMesh(bm)
        self.lo = Vector(min(v[i] for v in self.verts) for i in range(3))
        self.hi = Vector(max(v[i] for v in self.verts) for i in range(3))
        bm.free()

    def near(self, other, margin):
        return all(self.lo[i] - margin <= other.hi[i] and other.lo[i] - margin <= self.hi[i] for i in range(3))

    def inside(self, p):
        """Ray parity, confirmed by the nearest face facing away (parity alone gives false hits)."""
        loc, normal, _, _ = self.tree.find_nearest(p)
        if loc is None or (p - loc).dot(normal) > 0:
            return False
        hits, origin, d = 0, p.copy(), Vector((0.5773, 0.5774, 0.5775))
        while (hit := self.tree.ray_cast(origin, d))[0] is not None:
            hits, origin = hits + 1, hit[0] + d * 1e-7
        return hits % 2 == 1

    def intersects(self, other):
        """True if the surfaces cross or one solid sits wholly inside the other."""
        return bool(self.tree.overlap(other.tree)) or self.inside(other.verts[0]) or other.inside(self.verts[0])

    def gap_mm(self, other, limit_mm):
        """Smallest vertex-to-surface distance in mm, or None if more than limit_mm apart."""
        found = [
            (v - loc).length
            for a, b in ((self, other), (other, self))
            for v in a.verts
            if (loc := b.tree.find_nearest(v, limit_mm / MM)[0]) is not None
        ]
        return min(found) * MM if found else None


def overlap_mm3(a, b, step_mm=0.1, max_points=400_000):
    """Volume inside both solids, by point sampling; the step grows if the box would need too many points."""
    lo = Vector(max(a.lo[i], b.lo[i]) for i in range(3))
    hi = Vector(min(a.hi[i], b.hi[i]) for i in range(3))
    size = (hi - lo) * MM
    if min(size) <= 0:
        return 0.0, step_mm
    step = max(step_mm, (size.x * size.y * size.z / max_points) ** (1 / 3))
    n = [max(1, int(s / step)) for s in size]
    cell = Vector((hi - lo)[i] / n[i] for i in range(3))
    count = sum(
        1
        for i in range(n[0])
        for j in range(n[1])
        for k in range(n[2])
        if a.inside(p := lo + Vector(((i + 0.5) * cell.x, (j + 0.5) * cell.y, (k + 0.5) * cell.z))) and b.inside(p)
    )
    return count * cell.x * cell.y * cell.z * MM**3, step


@contextmanager
def restored(objects):
    """Put every object's local transform back afterwards, even if the script fails."""
    saved = [(o, o.matrix_basis.copy()) for o in objects]
    try:
        yield
    finally:
        for o, m in saved:
            o.matrix_basis = m
        bpy.context.view_layer.update()


def axis_vector(axis):
    """ "X", "-Z" or [x, y, z] as a Vector."""
    if not isinstance(axis, str):
        return Vector(axis)
    v = Vector({"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[axis[-1].upper()])
    return -v if axis.startswith("-") else v


def pairs(solids, skip=()):
    skip = {frozenset(p) for p in skip}
    return [(a, b) for a, b in combinations(solids, 2) if frozenset((a.name, b.name)) not in skip]
