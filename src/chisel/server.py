"""The chisel MCP server: the community Blender and KiCad servers under one roof, plus robotics checks and skills."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Annotated, Any, Literal

from fastmcp import FastMCP
from fastmcp.server import create_proxy
from fastmcp.skills.provider import SkillsDirectoryProvider
from pydantic import BaseModel, Field

from chisel import blender, kicad
from chisel.env import BLENDER_PORT, MCP_FOR_BLENDER, kicad_mcp_entry
from chisel.setup import doctor as _doctor

INSTRUCTIONS = """\
chisel turns robot ideas into buildable designs: 3D parts in the user's Blender (blender_* tools) and PCBs in
the user's KiCad (kicad_* tools), checked with chisel's own tools before anything is printed or ordered.

Before designing, read the skills: skill://robot-design/SKILL.md (mechanical) and skill://pcb-design/SKILL.md
(electronics). Run `doctor` first if a backend does not answer.

Rules: the user's files stay where the user keeps them; never wipe their scene or delete what you did not make.
Small steps, then look (blender_look) and read numbers back. Units: metres in Blender scenes, millimetres in
chisel's tool arguments and results. A part is done only when the checks pass; say what was not checked.
"""
HIDDEN_BLENDER_TOOLS = {  # cloud generation, telemetry and asset stores: not part of designing a buildable robot
    "generate_3d", "generate_gaussian_world", "search_assets", "import_asset", "search_mentions",
    "record_trajectory_feedback", "disable_telemetry", "open_viewport", "viewport_latest", "viewport_capture",
    "viewport_pick",
}  # fmt: skip

Blend = Annotated[
    str | None,
    Field(description="Run headless on a copy of this saved .blend instead of the live Blender session."),
]
Objects = Annotated[list[str] | None, Field(description="Object names (default: every visible mesh).")]
Collection = Annotated[str | None, Field(description="Use the meshes in this collection instead of `objects`.")]


class Fit(BaseModel):
    a: str
    b: str
    expect: Literal["clear", "press", "touch"] = "clear"
    min_gap_mm: float = Field(0.0, description="clear: smallest acceptable gap.")
    max_overlap_mm3: float | None = Field(None, description="press/touch: largest acceptable overlap volume.")
    step_mm: float = Field(0.1, description="Sampling step for the overlap volume.")


class Joint(BaseModel):
    object: str = Field(description="The object the joint turns (its children move with it).")
    axis: Literal["X", "Y", "Z"] | list[float] = Field("Z", description="Rotation axis in the object's own frame.")
    range_deg: tuple[float, float]


class Pose(BaseModel):
    name: str
    deg: dict[str, float] = Field(description="Joint object → angle in degrees; joints not named stay at rest.")


class Step(BaseModel):
    parts: str | list[str]
    from_: Literal["X", "Y", "Z", "-X", "-Y", "-Z"] | list[float] = Field(
        "Z", alias="from", description="World direction the parts come in from (they slide in the opposite way)."
    )
    distance_mm: float = 20.0
    step_mm: float = 0.5
    against: list[str] | None = Field(None, description="Obstacles (default: base + every earlier step).")
    allow_final: list[str] = Field([], description="Parts it may press into at its final position.")


def _plain(value: Any) -> Any:
    """Tool arguments as plain JSON for the Blender scripts: models dumped by alias, unset values dropped."""
    if isinstance(value, BaseModel):
        return value.model_dump(by_alias=True, exclude_none=True)
    return [_plain(v) for v in value] if isinstance(value, list) else value


def build() -> FastMCP:
    mcp = FastMCP("chisel", instructions=INSTRUCTIONS)
    env = {"BLENDER_PORT": BLENDER_PORT, "DISABLE_TELEMETRY": "true"}
    env |= {k: os.environ[k] for k in ("BLENDER_HOST", "BLENDER_MCP_SAFE_MODE") if k in os.environ}
    blender_server = {"command": "uvx", "args": ["--from", MCP_FOR_BLENDER, "mcp-for-blender"], "env": env}
    mcp.mount(create_proxy({"mcpServers": {"blender": blender_server}}, mode="legacy"), namespace="blender")
    if entry := kicad_mcp_entry():
        kicad_env = {"KICAD_MCP_TOOLBOXES": os.environ.get("KICAD_MCP_TOOLBOXES", "core"), "KICAD_AUTO_LAUNCH": "false"}
        kicad_env |= {k: os.environ[k] for k in ("JAVA_HOME", "KICAD_PYTHON") if k in os.environ}
        kicad_server = {"command": "node", "args": [str(entry)], "env": kicad_env}
        mcp.mount(create_proxy({"mcpServers": {"kicad": kicad_server}}, mode="legacy"), namespace="kicad")
    if not os.environ.get("CHISEL_ALL_TOOLS"):
        mcp.disable(names={f"blender_{t}" for t in HIDDEN_BLENDER_TOOLS})
    mcp.add_provider(SkillsDirectoryProvider([Path(__file__).parent / "skills"]))

    async def live(code: str) -> str:
        result = await mcp.call_tool("blender_execute_blender_code", {"code": code})
        return str((result.structured_content or {}).get("result", result.content))

    async def run(script: str, blend: str | None, **kw: Any) -> dict[str, Any]:
        return await blender.run(script, {k: _plain(v) for k, v in kw.items() if v is not None}, blend, live)

    @mcp.tool
    def doctor() -> dict[str, Any]:
        """What chisel can reach on this machine (Blender, live session, KiCad, KiCad MCP) and how to fix the rest."""
        return _doctor()

    @mcp.tool
    async def check_parts(
        objects: Objects = None, collection: Collection = None, support_angle_deg: float = 50, blend: Blend = None
    ) -> dict[str, Any]:
        """Printability per part: one shell, watertight, volume, unsupported area for each of the 6 print
        orientations (faces within `support_angle_deg` of facing straight down need support)."""
        return await run("check_parts", blend, objects=objects, collection=collection,
                         support_angle_deg=support_angle_deg)  # fmt: skip

    @mcp.tool
    async def check_fit(fits: list[Fit], blend: Blend = None) -> dict[str, Any]:
        """Check pairs of parts against their intended fit: clear (gap), press (designed overlap) or touch.
        Exact surface tests plus a sampled overlap volume; every number says the step it was measured with."""
        return await run("check_fit", blend, fits=fits)

    @mcp.tool
    async def check_motion(
        joints: list[Joint],
        objects: Objects = None,
        collection: Collection = None,
        samples: int = 5,
        corners: bool = True,
        poses: list[Pose] | None = None,
        margin_mm: float = 0.5,
        ignore: list[tuple[str, str]] | None = None,
        blend: Blend = None,
    ) -> dict[str, Any]:
        """Sweep joints through their ranges (each alone, then all at their ends together, then `poses`) and
        report every collision and every gap under `margin_mm` between parts on different bodies. Parts fixed to
        the same body are checked at rest. The pose is always restored."""
        return await run(
            "check_motion", blend, joints=joints, objects=objects, collection=collection, samples=samples,
            corners=corners, poses=poses, margin_mm=margin_mm, ignore=ignore,
        )  # fmt: skip

    @mcp.tool
    async def check_assembly(steps: list[Step], base: Objects = None, blend: Blend = None) -> dict[str, Any]:
        """Can it be built, in this order? Each step slides its parts in from `from` against everything already
        assembled and reports the first part that blocks it."""
        return await run("check_assembly", blend, steps=steps, base=base)

    @mcp.tool
    async def export_parts(
        out_dir: str, objects: Objects = None, collection: Collection = None, force: bool = False, blend: Blend = None
    ) -> dict[str, Any]:
        """One binary STL per part (mm) into `out_dir` in the user's project. Refuses parts that are not one
        watertight shell unless `force`."""
        return await run("export_parts", blend, out_dir=str(Path(out_dir).expanduser().resolve()),
                         objects=objects, collection=collection, force=force)  # fmt: skip

    @mcp.tool
    async def pcb_check(project: str) -> dict[str, Any]:
        """ERC and DRC (zones refilled, schematic parity) with kicad-cli. `project`: folder or any project file."""
        return await kicad.check(project)

    @mcp.tool
    async def pcb_fab(project: str, out_dir: str, force: bool = False) -> dict[str, Any]:
        """Manufacturing package for JLCPCB: gerbers + drill zip, BOM (LCSC field) and CPL, STEP.
        Refuses while ERC/DRC are not clean, unless `force`."""
        return await kicad.fab(project, out_dir, force)

    @mcp.tool
    async def board_fit(
        project: str,
        pairs: Annotated[
            dict[str, str],
            Field(description='Pad → Blender object it lands on, e.g. {"J1.1": "uno_D0"}; ≥ 3 pads not in a line.'),
        ],
        top_faces: list[float] | None = None,
        mate: Objects = None,
        name: str = "board",
    ) -> dict[str, Any]:
        """Put the KiCad board into the live Blender scene on the part it mates with, solved from pad positions.
        Reports the fit error per pad, whether the layout is MIRRORED (DRC cannot see that) and collisions with
        `mate`. `top_faces`: world direction the board's component side must face (default up)."""
        _, pcb = kicad.project_files(project)
        out = Path(tempfile.gettempdir()) / f"chisel_{pcb.stem}.glb"
        glb = await kicad.glb(pcb, out)
        pads = await kicad.pads(pcb, list(pairs))
        return await run("board_fit", None, glb=str(glb), name=name, pads=pads, targets=pairs,
                         top_faces=top_faces, mate=mate)  # fmt: skip

    return mcp
