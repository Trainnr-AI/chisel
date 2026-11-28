---
name: pcb-design
description: Design robot electronics in the user's KiCad with chisel - shields, power boards, servo/motor drivers, sensor boards - from spec to a checked JLCPCB order that physically fits the robot. Use for schematics, PCB layout, routing, DRC, fabrication files, or fitting a board into the mechanical design.
---

# PCB design in KiCad

The `kicad_*` tools (KiCad MCP server, core toolbox; open more with `kicad_open_toolbox`) edit the user's
schematic and board. chisel's `pcb_check` (ERC + DRC with kicad-cli, the ground truth), `board_fit` (the board on
its mating part in Blender) and `pcb_fab` (JLCPCB package) decide when it is done. Project files stay in the
user's project folder.

## Workflow

1. **Spec first, in a file next to the project** (`SPEC.md`): what the board does, block diagram, connector and
   pin map (with pin 1 and the mating cable), power budget per rail, every part with its LCSC number and stock
   checked, decisions made by the user with dates. This file is the design input and the design log.
2. **Schematic** with the KiCad tools. Every symbol carries `LCSC`; no-connects are explicit. `pcb_check` → ERC 0.
3. **Board setup:** outline from the mechanical design (mating board, mounting holes, keep-outs), stackup and
   JLCPCB rules (`references/rules.md`), net classes for power.
4. **Placement** relative to the mechanical frame: connectors and headers first (they are fixed by the mating
   part), then power, then the rest. **Before routing, run `board_fit`** - a placement script once produced a
   mirror image of the mating board that passed ERC, DRC and parity.
5. **Route:** power and critical loops by hand, the rest by autorouter if needed; then fix dead ends and
   unrouted nets. `pcb_check` → DRC 0 errors, 0 unconnected, schematic parity clean.
6. **Fit:** `board_fit` again with the mating part and the enclosure as `mate`: no collisions, `mirrored` false,
   pad error < 0.1 mm. Then `check_fit` / `check_motion` with the board and its cables in the robot.
7. **Fab:** `pcb_fab` into the user's project (refuses while checks fail). Review BOM lines without LCSC numbers,
   through-hole parts (hand-soldered or costly THT assembly), and parts with low stock before ordering.

## board_fit

`pairs` maps pads to Blender objects at the matching mating points, e.g. the header sockets on the controller:
`{"J1.1": "uno_D0", "J1.8": "uno_D7", "J2.1": "uno_A0"}` - at least 3 pads not in a line, far apart.
`top_faces` is the world direction the board's component side must face. Results: `rms_error_mm` (pads vs
targets), `mirrored` (the layout is a mirror image - fix the layout, never flip the board to make it fit),
`collisions` with `mate`. Footprints arrive as empties named by reference (J1, U2...) under the board root.

## Guardrails

- DRC cannot see a mirrored or misplaced board: always fit it on its mating part in 3D.
- Check connector pin 1 against the real cable or mating part; vendors number the same header differently.
- Hand-drawn footprints: compare with the datasheet land pattern and with the assembler's footprint.
- A DRC exclusion saved in the project may be ignored by kicad-cli: fix the geometry instead.
- Freerouting leaves dead-end stubs and unrouted nets; check every candidate track against all other nets
  before adding it, and re-run `pcb_check`.
