---
name: robot-design
description: Design robot mechanics in the user's Blender with chisel - links, joints, servo mounts, brackets, enclosures - from idea to print-ready, checked parts. Use for any 3D robot part, assembly, motion range, fit, or 3D-print question.
---

# Robot design in Blender

You drive the user's live Blender through `blender_execute_blender_code`, look with `blender_look`, read state
with `blender_get_scene_info`, and prove the design with chisel's checks. The user watches and can take over.

## Ground rules

- **The scene is the user's.** Never wipe it, never delete or rename what you did not create, never open or
  replace their .blend unless asked. Save (`bpy.ops.wm.save_mainfile()`) before risky edits.
- **Small steps, then look.** After each meaningful change: `blender_look` (several angles; wireframe or x-ray
  for insides) and read the numbers back (dimensions, locations, vertex bounds). Never claim a size you have not
  read from the scene.
- **Build with scripts, not by hand-editing meshes.** Every part comes from a builder script whose inputs are
  named constants (mm). Builders are idempotent: reuse-or-replace by name, never depend on selection or mode,
  never call `sys.exit()`. Keep builders and their argument files in the user's project so a part can be
  rebuilt after a measured tolerance changes.
- **Numbers over eyeballing; exact over coarse.** Bounding boxes, voxels and volume thresholds only shortlist
  candidates; decide with exact surface tests (chisel's checks). Report a margin only above the tool's accuracy.
- **Say what you did not check.** End each piece of work with: verified (tool + count), not verified, assumed.

## Conventions

- Metres in the scene (`unit_settings.scale_length = 1`), radians in code; chisel tool arguments are mm.
- Z up, X forward, right-handed (Blender = MuJoCo = ROS REP-103).
- One object per rigid part; name `<robot>_<part>`. A joint is an empty at the joint axis; the parts it moves
  are its children; its axis is one of its local axes (prefer Z). Apply scale before checks and export.
- Record joint data as custom properties on the joint empty: `joint_axis`, `range_deg`, `parent`.
- Bought parts (servos, bearings, boards, screws, connectors) are modelled accurately and tagged; see
  `references/components.md`. Exported files go into the user's project folder, never inside chisel.

## Workflow

1. **Brief.** Agree the robot's job, size, actuators, power, budget and printer before modelling. List what is
   decided and what is assumed.
2. **Bought parts first.** Model the actuators, bearings, boards and fasteners exactly (datasheet / vendor STEP),
   with every dimension tagged EXACT / NOMINAL / ASSUMED / MEASURED. Everything printed is designed around them.
3. **Kinematics.** Place joint empties and ranges; check motion envelopes with simple stand-in volumes.
4. **Parts.** Build each printed part around the bought parts using the joint patterns in `references/joints.md`
   and the print rules in `references/printing.md`.
5. **Prove it** (the order matters; stop and fix at the first failure):
   1. `check_parts` - every printed part one shell, watertight, sensible print orientation.
   2. `check_fit` - every mating pair against its *intended* fit (clear / press / touch).
   3. `check_assembly` - the build order works: every part slides in, every screw has driver access.
   4. `check_motion` - every joint over its full range **and all coupled joints together** (`corners`),
      both sides of the robot (never assume the right side mirrors the left), plus the named working poses.
6. **Calibrate.** Before printing the robot, export and print a tolerance coupon built by the *same* builder
   code (bearing seat, horn pocket, screw pilots and clearances, a bridge). Feed caliper results back into the
   named constants, rebuild, re-check.
7. **Export.** `export_parts` (refuses non-watertight parts). Hand over a parts list, assembly order, joint
   limits as data (JSON) for firmware, and the open "measure on arrival" list.

## Checks: how to read them

- `check_parts`: `ok` needs `shells == 1`, `open_edges == 0`, positive volume. `unsupported_mm2` per up-axis;
  pick the orientation with the least support on **fit surfaces** (bearing seats, pockets), not the least support.
- `check_fit`: `press` overlap is a sampled volume (mm³, with its step); `clear` gives the exact smallest gap.
- `check_motion`: `collisions` (pair, poses) are failures unless the user accepts them as limits; `near_misses`
  below `margin_mm` are where printing tolerance will bite. Parts fixed to one body are compared at rest only.
- `check_assembly`: `blocked` names the part in the way and how far out it hits. Add designed press fits to
  `allow_final`, nothing else.
- Joint limits come in three layers: per-joint ranges where every combination is clear (≥ 0.5 mm), software
  interlocks for combinations that are not (≥ 0.3 mm), then the actuator's own overload protection.

## Guardrails (each was a real failure)

- A crashed pose script left joints rotated and later checks treated it as rest: restore poses in `finally`
  (chisel's checks always do) and compare against stored rest values.
- A checker missed collisions it was never tested on: validate any new check against a case with a known
  collision before trusting a clean result.
- Re-running a non-idempotent builder cut a part twice and broke it into pieces: builders replace, never append.
- A stand-in without its lever / plug / raised ring passed every check and failed on the bench: model what
  sticks out (switch levers, connector bodies plus ~7 mm for the cable bend, horn hub rings).
- Checks silently stopped covering parts that were renamed: checks must fail on missing objects, never skip.
- Physical prints found what CAD could not (hole sizes, peg strength): print the coupon early.
