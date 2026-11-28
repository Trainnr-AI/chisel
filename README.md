# chisel

<p align="center">
  <img src="docs/images/hero.jpg" alt="chisel: 3D robot parts in Blender, checked assemblies, and PCBs in KiCad, designed by an AI agent" width="100%">
</p>

**Turn robot ideas into buildable designs with your AI agent.** chisel is one MCP server that gives an agent
(Claude Code, Cursor, any MCP client) your Blender for 3D parts and your KiCad for PCBs, together with the
checks and design knowledge that make the result printable, orderable and assemblable.

Your files stay yours: the agent works in your own Blender session and your own KiCad projects. chisel ships
only tools and knowledge.

## How it works

<p align="center">
  <img src="docs/images/workflow.svg" alt="Describe the robot, the agent designs it in Blender and KiCad, chisel checks parts, fits, motion, assembly, ERC/DRC and board fit, then exports STLs and a JLCPCB package" width="100%">
</p>

```
agent ──MCP──▶ chisel ─┬─ blender_*  (mcp-for-blender)    ──▶ your live Blender
                       ├─ kicad_*    (KiCAD-MCP-Server)    ──▶ your KiCad projects
                       ├─ checks     parts · fit · motion · assembly · ERC/DRC · board fit
                       └─ skills     printing rules, joint patterns, PCB rules for robots
```

## From the first robot

These come from agent-cad3d, chisel's predecessor: an agent redesigned a small walking robot for weaker servos
and designed its controller shield. Every part was proven with the checks chisel now ships.

<table>
  <tr>
    <td width="50%"><img src="docs/images/joint-knee.jpg" alt="Knee joint: printed link with a bearing seat around the servo output"></td>
    <td width="50%"><img src="docs/images/coupon-horn-pocket.jpg" alt="Tolerance coupon: servo-horn pocket with tapered crush ribs"></td>
  </tr>
  <tr>
    <td>Knee joint built around the exact servo model: bearing on the output, coaxial by construction
      (<code>check_fit</code>, <code>check_motion</code>).</td>
    <td>Tolerance coupon cut by the same code as the robot: horn pocket with 0.25 mm crush ribs, printed before
      the robot (<code>robot-design</code> skill).</td>
  </tr>
  <tr>
    <td><img src="docs/images/bay-exploded.jpg" alt="Exploded electronics bay with controller, regulator, battery and wiring"></td>
    <td><img src="docs/images/pcb-shield.jpg" alt="Robot power and servo shield PCB, 4 layers"></td>
  </tr>
  <tr>
    <td>Electronics bay, exploded in build order with its harness; every move collision-checked
      (<code>check_assembly</code>).</td>
    <td>4-layer power and servo shield: ERC/DRC clean, then fitted on its mating board in 3D, which caught a
      mirrored layout DRC had passed (<code>pcb_check</code>, <code>board_fit</code>).</td>
  </tr>
</table>

## Install

You need [uv](https://docs.astral.sh/uv/), [Blender](https://www.blender.org/download/) 4.2+ and, for PCBs,
[KiCad](https://www.kicad.org/download/) 9+ and Node 18+.

```bash
uvx chisel-mcp setup     # installs the Blender add-on and the KiCad MCP server (into ~/.chisel)
uvx chisel-mcp doctor    # shows what is ready and what to fix
```

Add it to your agent, e.g. Claude Code:

```bash
claude mcp add chisel -- uvx chisel-mcp
```

or any MCP client:

```json
{ "mcpServers": { "chisel": { "command": "uvx", "args": ["chisel-mcp"] } } }
```

Open Blender (the add-on starts its server on port 9876; N-panel → MCP for Blender), then ask:

> Design a 2-DOF pan-tilt camera mount for two SG90 servos, printable on a Bambu A1, and check it.

## Tools

| Tool | What it does |
|---|---|
| `blender_execute_blender_code`, `blender_look`, `blender_get_scene_info` | model in your live Blender, look at it, read it back |
| `kicad_*` | schematic and board editing (KiCad MCP core toolbox; more via `kicad_open_toolbox`) |
| `check_parts` | one shell, watertight, volume, unsupported area for all 6 print orientations |
| `check_fit` | every pair against its intended fit: clear, press or touch, with gap / overlap numbers |
| `check_motion` | joints swept alone and together; collisions and near misses between moving parts |
| `check_assembly` | the build order works: each part slides in without hitting what is already there |
| `export_parts` | one STL per part, refused if a part is not watertight |
| `pcb_check` | ERC + DRC (zone refill, schematic parity) with kicad-cli |
| `board_fit` | puts the KiCad board on its mating part in Blender; catches mirrored layouts DRC cannot see |
| `pcb_fab` | JLCPCB package: gerbers, drill, BOM, CPL, STEP; refused while ERC/DRC fail |
| `doctor` | what chisel can reach on this machine |

Every check runs on your live session, or headless on a copy of a saved `.blend` (`blend=...`), so long checks
never touch the file you are working on.

## Skills

The agent reads these before designing (`skill://robot-design/SKILL.md`, `skill://pcb-design/SKILL.md`): the
workflow and check order, FDM tolerances settled on real prints, servo joint and horn patterns, how to model
bought parts, JLCPCB rules, power and protection for robot boards, and the guardrails behind each.

## Configuration

| Variable | Default | |
|---|---|---|
| `BLENDER_PORT` / `BLENDER_HOST` | `9876` / `localhost` | where the Blender add-on listens |
| `CHISEL_BLENDER`, `CHISEL_KICAD_CLI`, `CHISEL_KICAD_PYTHON` | auto | executables, if not found automatically |
| `CHISEL_HOME` | `~/.chisel` | where `chisel setup` puts the KiCad MCP server |
| `KICAD_MCP_TOOLBOXES` | `core` | KiCad tool groups loaded at start |
| `CHISEL_ALL_TOOLS` | unset | also expose mcp-for-blender's asset and generation tools |
| `CHISEL_BLENDER_TIMEOUT` | `900` | seconds for a headless check |

## Security

`blender_execute_blender_code` runs any Python in your Blender. Save your work, and connect only to Blender
instances you trust. Set `BLENDER_MCP_SAFE_MODE=1` to block file, network and subprocess access from agent
scripts. Telemetry of the Blender server is disabled by chisel.

## Development

See [AGENTS.md](AGENTS.md). MIT licensed. Built on [mcp-for-blender](https://github.com/ahujasid/blender-mcp),
[KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server) and [FastMCP](https://gofastmcp.com).
