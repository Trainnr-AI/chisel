# Changelog

## 0.1.0 (unreleased)

First version: one MCP server for robot design.

- Mounts mcp-for-blender 2.3.4 (`blender_*`) and KiCAD-MCP-Server v2.9.0 core toolbox (`kicad_*`).
- Checks: `check_parts`, `check_fit`, `check_motion`, `check_assembly` - live or headless on a copy of a .blend.
- `export_parts` (watertight-gated STL), `pcb_check` (ERC/DRC), `pcb_fab` (JLCPCB package, gated),
  `board_fit` (KiCad board onto its mating part in Blender, with mirror detection).
- Skills: `robot-design` (printing rules, joint patterns, bought parts) and `pcb-design` (workflow, rules).
- `chisel doctor`, `chisel setup`.
