"""KiCad through kicad-cli (the ground truth for ERC, DRC and fab outputs) and KiCad's own Python (pcbnew)."""

from __future__ import annotations

import asyncio
import csv
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from fastmcp.exceptions import ToolError

from chisel.env import find

JLCPCB_BOM = (
    "--fields", "Value,Reference,Footprint,LCSC", "--labels", "Comment,Designator,Footprint,LCSC Part #",
    "--group-by", "Value,Footprint,LCSC", "--ref-range-delimiter", "",
)  # fmt: skip
FAB_LAYERS = "*.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
PADS = """
import json, sys, pcbnew
board, wanted = pcbnew.LoadBoard(sys.argv[1]), set(json.loads(sys.argv[2]))
top = pcbnew.ToMM(board.GetDesignSettings().GetBoardThickness())
out = {}
for fp in board.GetFootprints():
    for pad in fp.Pads():
        if (key := f"{fp.GetReference()}.{pad.GetNumber()}") in wanted:
            p = pad.GetPosition()
            out[key] = [pcbnew.ToMM(p.x), -pcbnew.ToMM(p.y), 0.0 if fp.IsFlipped() else top]
print(json.dumps(out))
"""


class KicadError(ToolError):
    """An expected failure, reported to the agent without a server traceback."""


async def _run(*args: str, ok_codes: tuple[int, ...] = (0,)) -> str:
    proc = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    out = (await proc.communicate())[0].decode(errors="replace")
    if proc.returncode not in ok_codes:
        raise KicadError(f"{Path(args[0]).name} {args[1:4]} failed ({proc.returncode}):\n{out[-3000:]}")
    return out


async def cli(*args: str, ok_codes: tuple[int, ...] = (0,)) -> str:
    if not (exe := find("kicad-cli")):
        raise KicadError("kicad-cli not found: install KiCad 9+ or set CHISEL_KICAD_CLI (run `chisel doctor`).")
    return await _run(exe, *args, ok_codes=ok_codes)


def project_files(project: str) -> tuple[Path, Path]:
    """The .kicad_sch and .kicad_pcb of a project, from the project folder or any file in it."""
    p = Path(project).expanduser().resolve()
    if p.suffix.startswith(".kicad"):
        return p.with_suffix(".kicad_sch"), p.with_suffix(".kicad_pcb")
    stem = next((f.stem for f in p.glob("*.kicad_pro")), p.name)
    return p / f"{stem}.kicad_sch", p / f"{stem}.kicad_pcb"


def summarize(report: dict[str, Any], *keys: str) -> dict[str, Any]:
    """Counts by severity plus the first violations, from a kicad-cli JSON report."""
    items = [v for k in keys for v in report.get(k, [])] + [
        v for sheet in report.get("sheets", []) for v in sheet.get("violations", [])
    ]
    errors = [v for v in items if v.get("severity") == "error"]
    return {
        "errors": len(errors),
        "warnings": len(items) - len(errors),
        "first": [f"{v.get('severity')}: {v.get('description')}" for v in (errors or items)[:15]],
    }


async def check(project: str) -> dict[str, Any]:
    """ERC on the schematic, DRC (with zone refill and schematic parity) on the board."""
    sch, pcb = project_files(project)
    result: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="chisel-") as tmp:
        if sch.is_file():
            await cli("sch", "erc", "--format", "json", "-o", f"{tmp}/erc.json", str(sch))
            result["erc"] = summarize(json.loads(Path(tmp, "erc.json").read_text()))
        if pcb.is_file():
            flags = ["--schematic-parity"] if sch.is_file() else []
            await cli("pcb", "drc", "--format", "json", "--refill-zones", *flags, "-o", f"{tmp}/drc.json", str(pcb))
            drc = json.loads(Path(tmp, "drc.json").read_text())
            result["drc"] = summarize(drc, "violations", "schematic_parity")
            result["drc"]["unconnected"] = len(drc.get("unconnected_items", []))
    if not result:
        raise KicadError(f"no .kicad_sch or .kicad_pcb found for {project}")
    result["ok"] = all(r["errors"] == 0 for r in result.values()) and result.get("drc", {}).get("unconnected", 0) == 0
    return result


async def fab(project: str, out_dir: str, force: bool = False) -> dict[str, Any]:
    """JLCPCB package: gerbers + drill (zipped), BOM and CPL in JLCPCB's columns, STEP. Refuses if checks fail."""
    sch, pcb = project_files(project)
    status = await check(project)
    if not (status["ok"] or force):
        return {"refused": "ERC/DRC not clean; fix them or pass force=true", **status}
    out = Path(out_dir).expanduser().resolve()
    gerbers = out / "gerbers"
    gerbers.mkdir(parents=True, exist_ok=True)
    await cli("pcb", "export", "gerbers", "--no-protel-ext", "-l", FAB_LAYERS, "-o", f"{gerbers}/", str(pcb))
    await cli("pcb", "export", "drill", "--generate-map", "--map-format", "gerberx2", "-o", f"{gerbers}/", str(pcb))
    shutil.make_archive(str(out / f"{pcb.stem}_gerbers"), "zip", gerbers)
    await cli("sch", "export", "bom", *JLCPCB_BOM, "-o", str(out / f"{pcb.stem}_bom.csv"), str(sch))
    raw = out / "pos_kicad.csv"
    await cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "-o", str(raw), str(pcb))
    with raw.open() as f, (out / f"{pcb.stem}_cpl.csv").open("w", newline="") as g:
        rows = list(csv.DictReader(f))
        w = csv.writer(g)
        w.writerow(["Designator", "Mid X", "Mid Y", "Rotation", "Layer"])
        w.writerows([[r["Ref"], r["PosX"], r["PosY"], r["Rot"], r["Side"]] for r in rows])
    raw.unlink()
    await cli("pcb", "export", "step", "--subst-models", "-f", "-o", str(out / f"{pcb.stem}.step"), str(pcb))
    return {"out_dir": str(out), "files": sorted(p.name for p in out.iterdir()), **status}


async def glb(pcb: Path, out: Path) -> Path:
    """The board as GLB with KiCad's origin, so pad coordinates map straight onto it."""
    await cli("pcb", "export", "glb", "--subst-models", "--user-origin", "0x0mm", "-f", "-o", str(out), str(pcb))
    return out


async def pads(pcb: Path, keys: list[str]) -> dict[str, list[float]]:
    """Pad centres ("J1.1" → [x, y, z] mm) in the GLB export's frame: KiCad x, -y; z on the footprint's side."""
    if not (py := find("kicad-python")):
        raise KicadError("KiCad's Python (with pcbnew) not found: set CHISEL_KICAD_PYTHON.")
    found = json.loads(await _run(py, "-c", PADS, str(pcb), json.dumps(keys)))
    if missing := sorted(set(keys) - set(found)):
        raise KicadError(f"pads not on the board: {missing}")
    return found
