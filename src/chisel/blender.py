"""Run chisel's Blender scripts in the user's live session (through mcp-for-blender) or headless on a copy."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import tempfile
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from fastmcp.exceptions import ToolError

from chisel.env import find

SCRIPTS = Path(__file__).parent / "bpy"
MARK = "\x1eCHISEL"
TIMEOUT = float(os.environ.get("CHISEL_BLENDER_TIMEOUT", "900"))

LiveRunner = Callable[[str], Awaitable[str]]


class BlenderError(ToolError):
    """An expected failure, reported to the agent without a server traceback."""


def build(script: str, args: dict[str, Any]) -> str:
    """The script with its ARGS and the shared helpers in front, ready for exec inside Blender."""
    parts = [f"ARGS = json.loads({json.dumps(json.dumps(args))})"]
    parts += [(SCRIPTS / name).read_text() for name in ("_lib.py", "_math.py", f"{script}.py")]
    return "import json\n" + "\n".join(parts)


def parse(output: str) -> dict[str, Any]:
    """The script's marked JSON result; anything else it printed is an error report."""
    for line in reversed(output.split("\n")):  # not splitlines(): it splits on the marker
        if (i := line.find(MARK)) != -1:
            return json.loads(line[i + len(MARK) :])
    raise BlenderError(output.strip()[-4000:] or "Blender returned no output")


async def run(script: str, args: dict[str, Any], blend: str | None, live: LiveRunner) -> dict[str, Any]:
    """Run in the live session, or headless on a temporary copy of `blend` (the user's file is never written)."""
    code = build(script, args)
    if blend is None:
        return parse(await live(code))
    if not (exe := find("blender")):
        raise BlenderError("Blender not found: install it or set CHISEL_BLENDER (run `chisel doctor`).")
    with tempfile.TemporaryDirectory(prefix="chisel-") as tmp:
        copy, source = Path(tmp) / Path(blend).name, Path(tmp) / "run.py"
        shutil.copy2(blend, copy)
        source.write_text(code)
        proc = await asyncio.create_subprocess_exec(
            exe, "--background", "--factory-startup", str(copy), "--python-exit-code", "1",
            "--python", str(source),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        )  # fmt: skip
        out, _ = await asyncio.wait_for(proc.communicate(), TIMEOUT)
    return parse(out.decode(errors="replace"))
