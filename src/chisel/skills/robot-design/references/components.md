# Modelling bought parts accurately

Every printed part is designed around bought parts, so their models decide whether the robot fits.

## Sources, best first

1. **Vendor STEP.** Convert it to meshes and measure its features (cylinders: axis, radius, span; planes:
   height) - e.g. with cadquery: `uv run --with cadquery python convert.py part.step`. Record the file's URL and
   sha256 so the model can be regenerated.
2. **Datasheet drawing.** Enter dimensions as named constants.
3. **Photo scaled from a known dimension** (pin pitch 2.54 mm, a horn's measured length): state the ± error.
4. **Caliper measurement** of the user's actual part - overrides everything above for the features measured.

KiCad boards: `board_fit` brings the real board (with its 3D models) into the scene on its mating part.

## Rules

- Tag every dimension: **EXACT** (from vendor CAD), **NOMINAL** (datasheet), **ASSUMED** (guessed),
  **MEASURED** (caliper, with date). Grep the ASSUMED ones in every review; keep them on a "measure on arrival"
  list for the user.
- Give each part a canonical frame - for a servo: origin on the output axis at the horn seat, +Z out of the
  shaft, +X toward the connector - and generate all mating features (pockets, ribs, seats, screw holes) from
  the same constants, so a measured correction moves every feature at once.
- Model what sticks out and what moves: switch levers, connector bodies with their mating plug, cable exits,
  raised rings and bosses, screw heads. Missing ones passed every check and failed on the bench.
- Store named anchors on the part (custom properties or child empties): mounting holes, connector mouths,
  header pins. Cables, boards and checks attach to anchors, never to guessed coordinates.
- Never trust a bounding-box fit: a servo "fitted" by its box stuck out 3-4.5 mm. Check with `check_fit`.
- Check the actual product, not the listing text: a listing said one socket, the photo showed two.
