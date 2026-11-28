from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from chisel import blender, kicad
from chisel.env import find
from tests.conftest import edit_blend

pytestmark = pytest.mark.kicad

BOARD = """
import sys, pcbnew
board = pcbnew.BOARD()
fp = pcbnew.FootprintLoad(sys.argv[2], "PinHeader_2x03_P2.54mm_Vertical")
fp.SetReference("J1")
fp.SetPosition(pcbnew.VECTOR2I_MM(100, 100))
board.Add(fp)
corners = [(95, 95), (110, 95), (110, 110), (95, 110)]
for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
    s = pcbnew.PCB_SHAPE(board)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(pcbnew.VECTOR2I_MM(x0, y0))
    s.SetEnd(pcbnew.VECTOR2I_MM(x1, y1))
    board.Add(s)
board.Save(sys.argv[1])
"""
LIB = Path("/usr/share/kicad/footprints/Connector_PinHeader_2.54mm.pretty")


@pytest.fixture(scope="module")
def board(tmp_path_factory: pytest.TempPathFactory) -> Path:
    py = find("kicad-python")
    if not (find("kicad-cli") and py and LIB.is_dir()):
        pytest.skip("KiCad with its footprint library not found")
    pcb = tmp_path_factory.mktemp("pcb") / "test.kicad_pcb"
    subprocess.run([py, "-c", BOARD, str(pcb), str(LIB)], check=True, capture_output=True)
    return pcb


def test_project_files_from_folder_or_file(tmp_path: Path) -> None:
    (tmp_path / "bot.kicad_pro").touch()
    assert kicad.project_files(str(tmp_path)) == (tmp_path / "bot.kicad_sch", tmp_path / "bot.kicad_pcb")
    assert kicad.project_files(str(tmp_path / "bot.kicad_pcb"))[1] == tmp_path / "bot.kicad_pcb"


def test_summarize_counts_and_lists_errors_first() -> None:
    report = {
        "violations": [{"severity": "warning", "description": "silk"}, {"severity": "error", "description": "short"}]
    }
    assert kicad.summarize(report, "violations") == {"errors": 1, "warnings": 1, "first": ["error: short"]}


async def test_check_runs_drc(board: Path) -> None:
    result = await kicad.check(str(board))
    assert set(result) == {"drc", "ok"} and "unconnected" in result["drc"]


async def test_board_fit_places_board_and_catches_mirror(board: Path, scene: Path, tmp_path: Path) -> None:
    keys = ["J1.1", "J1.2", "J1.5", "J1.6"]
    pads = await kicad.pads(board, keys)
    assert pads["J1.1"] == pytest.approx([100.0, -100.0, 1.6])
    glb = await kicad.glb(board, tmp_path / "board.glb")
    turn = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])  # board turned 90° about Z

    async def fit(mirror: bool) -> dict[str, Any]:
        points = {k: turn @ (np.array(v) * [(-1 if mirror else 1), 1, 1]) + [10.0, 20.0, 30.0] for k, v in pads.items()}
        make = "".join(
            f"e = bpy.data.objects.new('t_{k}', None); bpy.context.scene.collection.objects.link(e);"
            f"e.location = {[float(c) / 1000 for c in p]}\n"
            for k, p in points.items()
        )
        targets = edit_blend(scene, make, tmp_path / f"targets_{mirror}.blend")

        async def no_live(code: str) -> str:
            raise AssertionError

        args = {"glb": str(glb), "pads": pads, "targets": {k: f"t_{k}" for k in keys}, "mate": ["base"]}
        return await blender.run("board_fit", args, str(targets), no_live)

    good, mirrored = await fit(False), await fit(True)
    assert good["rms_error_mm"] < 0.01 and good["mirrored"] is False
    assert mirrored["mirrored"] is True
