"""`chisel doctor` and `chisel setup`: find Blender and KiCad, install the community MCP servers chisel mounts."""

from __future__ import annotations

import platform
import re
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any

from chisel.env import (
    BLENDER_PORT,
    KICAD_MCP_DIR,
    KICAD_MCP_REPO,
    KICAD_MCP_TAG,
    MCP_FOR_BLENDER,
    find,
    kicad_mcp_entry,
)

INSTALL_HINTS = {
    "blender": {
        "Darwin": "brew install --cask blender",
        "Linux": "sudo snap install blender --classic   (or the tarball from blender.org)",
        "Windows": "winget install BlenderFoundation.Blender",
    },
    "kicad-cli": {
        "Darwin": "brew install --cask kicad",
        "Linux": "sudo add-apt-repository ppa:kicad/kicad-10.0-releases && sudo apt install kicad",
        "Windows": "winget install KiCad.KiCad",
    },
}
ENABLE_ADDON = (
    "import addon_utils, bpy; addon_utils.modules_refresh();"
    "assert addon_utils.enable('blender_mcp', default_set=True, persistent=True);"
    "bpy.ops.wm.save_userpref()"
)


def _out(*cmd: str, cwd: Path | None = None) -> str:
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def _version(exe: str | None, *args: str) -> str | None:
    try:
        return _out(exe, *args).splitlines()[0] if exe else None
    except (OSError, subprocess.CalledProcessError, IndexError):
        return None


def _listening(port: str) -> bool:
    try:
        socket.create_connection(("localhost", int(port)), timeout=0.5).close()
        return True
    except OSError:
        return False


def _lib_tables() -> tuple[Path, Path] | None:
    """KiCad's template lib tables and the user config folder they belong in (kicad-cli needs them there)."""
    version = re.search(r"(\d+)\.", _version(find("kicad-cli"), "version") or "")
    template = {
        "Linux": Path("/usr/share/kicad/template"),
        "Darwin": Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/template"),
    }.get(platform.system())
    config = {"Linux": Path.home() / ".config/kicad", "Darwin": Path.home() / "Library/Preferences/kicad"}
    if not (version and template and template.is_dir()):
        return None
    return template, config[platform.system()] / f"{version[1]}.0"


def doctor() -> dict[str, Any]:
    """What chisel can use on this machine, and what to do about anything missing."""
    system = platform.system()
    blender, kicad, kicad_py = find("blender"), find("kicad-cli"), find("kicad-python")
    pcbnew = kicad_py and _version(kicad_py, "-c", "import pcbnew; print(pcbnew.Version())")
    tables = _lib_tables()
    report: dict[str, Any] = {
        "blender": _version(blender, "--version"),
        "blender_live_session": _listening(BLENDER_PORT),
        "kicad_cli": _version(kicad, "version"),
        "kicad_pcbnew": pcbnew,
        "kicad_mcp": str(kicad_mcp_entry() or "") or None,
        "kicad_lib_tables": bool(tables and (tables[1] / "sym-lib-table").is_file()),
        "node": _version(shutil.which("node"), "--version"),
        "uvx": shutil.which("uvx"),
    }
    todo = [
        f"install {k}: {INSTALL_HINTS[k][system]}" for k, v in (("blender", blender), ("kicad-cli", kicad)) if not v
    ]
    if blender and not report["blender_live_session"]:
        todo.append(f"open Blender; the MCP add-on listens on port {BLENDER_PORT} (N-panel > MCP for Blender)")
    if not report["kicad_mcp"] or not report["kicad_lib_tables"]:
        todo.append("run `chisel setup` (installs the Blender add-on, the KiCad MCP server and KiCad lib tables)")
    report["todo"] = todo
    return report


def setup(step: str = "all") -> None:
    """Install the Blender add-on, the KiCad MCP server (pinned) and KiCad's default lib tables. Idempotent."""
    if step in ("all", "blender"):
        if not (blender := find("blender")):
            raise SystemExit(f"Blender not found: {INSTALL_HINTS['blender'][platform.system()]}")
        print(_out("uvx", "--from", MCP_FOR_BLENDER, "mcp-for-blender", "install-addon"))
        _out(blender, "--background", "--python-exit-code", "1", "--python-expr", ENABLE_ADDON)
        print("Blender add-on enabled.")
    if step in ("all", "kicad"):
        if not (kicad_py := find("kicad-python")):
            raise SystemExit(f"KiCad not found: {INSTALL_HINTS['kicad-cli'][platform.system()]}")
        if not KICAD_MCP_DIR.is_dir():
            KICAD_MCP_DIR.parent.mkdir(parents=True, exist_ok=True)
            _out("git", "clone", "-q", "--depth", "1", "--branch", KICAD_MCP_TAG, KICAD_MCP_REPO, str(KICAD_MCP_DIR))
        _out("npm", "ci", "--no-audit", "--no-fund", cwd=KICAD_MCP_DIR)
        _out(kicad_py, "-m", "venv", "--system-site-packages", "venv", cwd=KICAD_MCP_DIR)
        venv_py = KICAD_MCP_DIR / ("venv/Scripts/python.exe" if platform.system() == "Windows" else "venv/bin/python")
        _out(str(venv_py), "-m", "pip", "install", "-q", "-r", "requirements.txt",
             cwd=KICAD_MCP_DIR)  # fmt: skip
        print(f"KiCad MCP server {KICAD_MCP_TAG} ready in {KICAD_MCP_DIR}")
        if tables := _lib_tables():
            template, config = tables
            config.mkdir(parents=True, exist_ok=True)
            for name in ("sym-lib-table", "fp-lib-table"):
                if not (config / name).exists():
                    shutil.copy(template / name, config / name)
            print(f"KiCad lib tables in {config}")
