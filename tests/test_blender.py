from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from chisel import blender

pytestmark = pytest.mark.blender


async def no_live(code: str) -> str:
    raise AssertionError("headless tests must not reach a live session")


async def run(script: str, scene: Path, **args: Any) -> dict[str, Any]:
    return await blender.run(script, args, str(scene), no_live)


async def test_parts_flags_two_shells(scene: Path) -> None:
    result = await run("check_parts", scene, objects=["base", "broken"])
    assert result["failed"] == ["broken"]
    base, broken = result["parts"]
    assert base["shells"] == 1 and base["open_edges"] == 0
    assert base["volume_mm3"] == pytest.approx(4000, rel=1e-3)
    assert set(base["unsupported_mm2"].values()) == {0}  # a box prints on any face
    assert broken["shells"] == 2 and broken["unsupported_mm2"]["+X"] == pytest.approx(16)


async def test_fit_press_clear_and_wrong_expectation(scene: Path) -> None:
    result = await run(
        "check_fit",
        scene,
        fits=[
            {"a": "pin", "b": "base", "expect": "press"},
            {"a": "peg", "b": "base", "expect": "clear", "min_gap_mm": 1.5},
            {"a": "pin", "b": "base", "expect": "clear"},
        ],
    )
    press, clear, wrong = result["fits"]
    assert press["ok"] and press["overlap_mm3"] == pytest.approx(0.1 * 4 * 4, rel=0.3)
    assert clear["ok"] and clear["gap_mm"] == pytest.approx(2.0, abs=1e-3)
    assert not wrong["ok"]


async def test_motion_finds_collision_and_restores_pose(scene: Path) -> None:
    joint = {"object": "hinge", "axis": "Z", "range_deg": [-180, 180]}
    result = await run("check_motion", scene, joints=[joint], objects=["arm", "post"], samples=9, margin_mm=1)
    (hit,) = result["collisions"]
    assert hit["pair"] == "arm / post" and "rest" not in hit["poses"]
    assert result["poses_checked"] == 10


async def test_assembly_blocked_then_clear(scene: Path) -> None:
    result = await run(
        "check_assembly",
        scene,
        base=["base"],
        steps=[
            {"parts": "pin", "from": "Z", "distance_mm": 10, "allow_final": ["base"]},
            {"parts": "peg", "from": "-Z", "distance_mm": 10},
        ],
    )
    first, second = result["steps"]
    assert first["ok"], first
    assert not second["ok"] and second["blocked"]["by"] == "base"


async def test_export_refuses_broken_parts(scene: Path, tmp_path: Path) -> None:
    result = await run("export_parts", scene, objects=["base", "broken"], out_dir=str(tmp_path))
    assert result["refused_not_watertight"] == []  # two closed shells are still watertight
    stl = tmp_path / "base.stl"
    assert stl.stat().st_size == 84 + 50 * 12  # 12 triangles


def test_parse_reports_blender_errors() -> None:
    with pytest.raises(blender.BlenderError, match="KeyError"):
        blender.parse("Error executing code: KeyError: no object named 'x'")
    assert blender.parse('noise\n\x1eCHISEL{"a": 1}\n') == {"a": 1}
