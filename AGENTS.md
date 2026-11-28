# AGENTS.md

Guide for coding agents (and humans) working **on** chisel. How chisel itself guides agents that design robots
lives in `src/chisel/skills/` and in `INSTRUCTIONS` in `src/chisel/server.py`.

## What chisel is

One MCP server for designing robots end to end. It mounts the community servers (mcp-for-blender as
`blender_*`, KiCAD-MCP-Server as `kicad_*`), adds robotics checks that neither has, and serves design knowledge
as skills. The user's .blend and KiCad files never live in this repo or in chisel's install.

```
src/chisel/
  server.py     FastMCP app: mounts, chisel's tools, skills, the agent instructions
  blender.py    runs a bpy/ script live (through blender_execute_blender_code) or headless on a copy
  kicad.py      kicad-cli (ERC, DRC, fab, GLB) and pcbnew via KiCad's own Python
  setup.py      `chisel doctor` / `chisel setup`
  env.py        executable discovery and pinned upstream versions
  bpy/          scripts that run INSIDE Blender (never imported by the server)
    _lib.py     prepended to every script: Solid (BVH), inside/gap/overlap, restored(), emit()
    _math.py    numpy-only helpers, also unit-tested outside Blender
  skills/       Agent Skills (SKILL.md + references/) served as skill:// resources
```

## Commands

```bash
uv sync                          # dev environment (Python 3.12, see .python-version)
uv run ruff format && uv run ruff check --fix
uv run pyright                   # strict
uv run pytest                    # Blender/KiCad tests skip if those apps are missing
uv run chisel doctor             # what the server can reach on this machine
```

All four must pass before a commit. CI runs them on every push.

## Rules

- **Small is a feature.** Every line must earn its place. Prefer one general tool with good parameters over
  several specific ones; prefer knowledge in a skill over logic in code. Do not add a dependency for what the
  standard library, numpy (inside Blender) or kicad-cli already do.
- **Reuse upstream, don't fork it.** Modelling and schematic/board editing belong to the mounted servers. chisel
  adds only what they lack: checks, cross-domain steps (board_fit), gated exports, knowledge. Pin upstream
  versions in `env.py`; bump deliberately and re-run the tests.
- **Scripts in `bpy/`:** plain top-level code that reads `ARGS` and ends with one `emit(result)`. They must
  restore anything they move (`restored()`), never call `sys.exit()`, never take paths from `sys.argv` (inside a
  live Blender that is the Blender executable), and never write to the user's .blend. Arguments and results
  are millimetres; the scene is in Blender units (`MM` converts).
- **Exact over coarse.** Collision and fit answers come from BVH surface tests plus an inside test (ray parity
  confirmed by the nearest face normal). Coarse tests may only shortlist.
- **Tool design:** typed parameters (pydantic models for structured ones), a docstring that tells the agent when
  to use the tool and how to read the result, expected failures raised as `ToolError` subclasses
  (`BlenderError`, `KicadError`) with the fix in the message.
- **Tests:** each new check gets a headless test on the fixture scene in `tests/conftest.py` that includes a
  known failure it must catch. Tests needing Blender or KiCad skip cleanly when they are absent.
- **Skills:** write rules with their numbers and the reason (often a real failure). Keep `SKILL.md` short and
  move detail to `references/`. Never put one robot's data in a skill.

## Style

Python ≥ 3.11, `from __future__ import annotations`, full type hints outside `bpy/`, ruff line length 120,
docstrings say what and why in one or two sentences. Commits: imperative subject, body explains why.
