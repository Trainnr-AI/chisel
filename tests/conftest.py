from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from chisel.env import find

# A tiny robot: a 20 mm base, an arm on a hinge (joint object "hinge", Z axis), a pin seated in the base
# 0.1 mm deep (a press fit), a peg 2 mm above the base, and a two-piece "broken" part.
SCENE = """
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
def box(name, size, loc, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name, o.scale = name, size
    bpy.ops.object.transform_apply(scale=True)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o
box("base", (0.020, 0.020, 0.010), (0, 0, 0.005))
hinge = bpy.data.objects.new("hinge", None)
bpy.context.scene.collection.objects.link(hinge)
hinge.location = (0, 0, 0.0125)
box("arm", (0.030, 0.004, 0.004), (0.017, 0, 0.0125), hinge)
box("post", (0.004, 0.004, 0.006), (-0.006, 0.008, 0.013))
box("pin", (0.004, 0.004, 0.004), (0, -0.0079, 0.0119))
box("peg", (0.004, 0.004, 0.004), (0.005, 0.005, 0.014))
a = box("broken", (0.004, 0.004, 0.004), (0.05, 0, 0.002))
b = box("broken_b", (0.004, 0.004, 0.004), (0.06, 0, 0.002))
for o in bpy.context.scene.objects: o.select_set(o in (a, b))
bpy.context.view_layer.objects.active = a
bpy.ops.object.join()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
"""


def edit_blend(blend: Path, code: str, out: Path) -> Path:
    """A copy of `blend` with `code` run in it."""
    exe = find("blender") or pytest.skip("Blender not found")
    script = f"import bpy\n{code}\nbpy.ops.wm.save_as_mainfile(filepath={str(out)!r})"
    cmd = [exe, "--background", "--factory-startup", str(blend), "--python-exit-code", "1", "--python-expr", script]
    subprocess.run(cmd, check=True, capture_output=True)
    return out


@pytest.fixture(scope="session")
def scene(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if not (exe := find("blender")):
        pytest.skip("Blender not found")
    out = tmp_path_factory.mktemp("blend") / "robot.blend"
    code = f"OUT = {str(out)!r}\n{SCENE}"
    subprocess.run([exe, "--background", "--factory-startup", "--python-expr", code], check=True, capture_output=True)
    return out
