from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from fastmcp import FastMCP
from fastmcp.client import Client
from fastmcp.exceptions import ToolError

from chisel.server import HIDDEN_BLENDER_TOOLS, build

CHISEL_TOOLS = {
    "doctor", "check_parts", "check_fit", "check_motion", "check_assembly", "export_parts",
    "pcb_check", "pcb_fab", "board_fit",
}  # fmt: skip


@pytest.fixture(scope="module")
def server() -> FastMCP:
    if not shutil.which("uvx"):
        pytest.skip("uvx is needed to start mcp-for-blender")
    return build()


async def test_tools_are_chisel_plus_the_mounted_blender_server(server: FastMCP) -> None:
    async with Client(server) as client:
        names = {t.name for t in await client.list_tools()}
    assert names >= CHISEL_TOOLS | {"blender_execute_blender_code", "blender_look", "blender_get_scene_info"}
    assert not names & {f"blender_{t}" for t in HIDDEN_BLENDER_TOOLS}


async def test_skills_are_served(server: FastMCP) -> None:
    async with Client(server) as client:
        uris = {str(r.uri) for r in await client.list_resources()}
    assert {"skill://robot-design/SKILL.md", "skill://pcb-design/SKILL.md"} <= uris


async def test_live_check_without_blender_says_how_to_fix(server: FastMCP) -> None:
    async with Client(server) as client:
        with pytest.raises(ToolError, match=r"(?i)blender"):
            await client.call_tool("check_parts", {})


async def test_checks_run_through_the_server_headless(server: FastMCP, scene: Path) -> None:
    fits = [{"a": "pin", "b": "base", "expect": "press"}, {"a": "peg", "b": "base"}]
    steps = [{"parts": "peg", "from": "-Z", "distance_mm": 5}]
    async with Client(server) as client:
        fit = (await client.call_tool("check_fit", {"fits": fits, "blend": str(scene)})).structured_content
        asm = await client.call_tool("check_assembly", {"steps": steps, "base": ["base"], "blend": str(scene)})
    assert fit is not None and fit["failed"] == []
    assert asm.structured_content is not None and asm.structured_content["failed"] == [["peg"]]
