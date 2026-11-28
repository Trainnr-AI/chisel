"""Where things are on the user's machine, and the upstream versions chisel is pinned to."""

from __future__ import annotations

import os
import platform
import shutil
from pathlib import Path

MCP_FOR_BLENDER = "mcp-for-blender==2.3.4"
KICAD_MCP_REPO = "https://github.com/mixelpixx/KiCAD-MCP-Server"
KICAD_MCP_TAG = "v2.9.0"

BLENDER_PORT = os.environ.get("BLENDER_PORT", "9876")
DATA_DIR = Path(os.environ.get("CHISEL_HOME", Path.home() / ".chisel"))
KICAD_MCP_DIR = DATA_DIR / "kicad-mcp"

_SYSTEM = platform.system()
_CANDIDATES: dict[str, list[str]] = {
    "blender": [
        "/Applications/Blender.app/Contents/MacOS/Blender",
        str(Path.home() / "Applications/Blender.app/Contents/MacOS/Blender"),
        *sorted(map(str, Path("C:/Program Files/Blender Foundation").glob("Blender*/blender.exe")), reverse=True),
    ],
    "kicad-cli": [
        "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
        *sorted(map(str, Path("C:/Program Files/KiCad").glob("*/bin/kicad-cli.exe")), reverse=True),
    ],
    "kicad-python": [
        "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3",
        *sorted(map(str, Path("C:/Program Files/KiCad").glob("*/bin/python.exe")), reverse=True),
        "/usr/bin/python3",
    ],
}


def find(tool: str) -> str | None:
    """Path of `tool` from $CHISEL_<TOOL>, then PATH, then the usual install folders."""
    if override := os.environ.get(f"CHISEL_{tool.upper().replace('-', '_')}"):
        return override
    if tool != "kicad-python" and (on_path := shutil.which(tool)):
        return on_path
    return next((p for p in _CANDIDATES.get(tool, []) if Path(p).is_file()), None)


def kicad_mcp_entry() -> Path | None:
    """The built KiCad MCP server, if `chisel setup` has installed it."""
    entry = KICAD_MCP_DIR / "dist" / "index.js"
    return entry if entry.is_file() else None
