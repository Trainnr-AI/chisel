# FDM printing rules (PLA/PETG, 0.4 mm nozzle)

Starting values, settled on a real print (Bambu A1, slicer hole compensation 0, compensation lives in the
model). Always confirm with a printed gauge/coupon on the user's printer and feed the results back.

## Holes and screws

| Feature | Nominal | Model it as |
|---|---|---|
| M2 self-tap pilot | 1.6 | **2.0** |
| M2 clearance | 2.2 | **2.8** |
| M3 thread-forming pilot | 2.5 | **2.9** |
| M3 clearance | 3.2 | **3.7** |

- First guesses near nominal were too tight; start at nominal + 0.4 for clearance and print a hole gauge
  (each size ± 0.2) first.
- Thread engagement ≥ 2.5 mm. The pilot runs ≥ 0.3 mm past the screw tip, with ≥ 0.6 mm of skin beyond it.
  A screw tip stops ~0.5 mm short of anything it faces.
- Countersunk heads need a real 90° countersink. Parts that must self-centre use plain heads in clearance holes.
- Floor under a screw head ≥ 0.6 mm (3 layers at 0.2); wall around a head recess ≥ 2.2 mm; ≥ 1 mm between holes.
- Use one screw type wherever possible, driven from outside the assembly.
- Captive nuts: hex pocket on the side that the next part closes (it traps the nut, prints without support).
  M3 nut AF 5.5 × 2.4. Nuts go in before the part that covers them.

## Fits

- Printed slots and inner walls come out 0.1-0.2 mm small: slots 0.25 mm per side; a PCB in guide walls
  0.35 mm per side with 0.25 mm grooves; a 1.6 mm PCB edge in a wedge groove narrowing 1.9 → 1.55.
- Deep-groove bearing seat: OD + 0.1 (e.g. Ø21.1 for a 6702, Ø8.1 for a 693); boss through the bore ID − 0.1.
  Lip under the outer ring ≥ 0.8 mm (0.2 was too thin); ≥ 2 mm of material around the seat; shoulder on the inner
  ring with ~0.1 mm axial play. Press on the outer ring only, before any servo is installed.
- Servo body in a cradle: 0.25 mm per side; walls no deeper than needed (shallower walls insert easier).
- Crush ribs (tapered, 0.25 mm interference) turn a loose printed pocket into a zero-play press fit.
- Small pegs and thin protrusions snap: prefer grooves, ribs and wedge slots.

## Printability

- A face within 50° of facing straight down needs support (`check_parts` `support_angle_deg`); design
  undersides at ≥ 55° from horizontal down-facing, or as bridges.
- Bridges up to ~28 mm print with < 0.5 mm sag. Replace a round lip printed in air by a square opening (four
  straight bridges).
- Put bearing seats and precision faces on the bed side or facing up, never on support.
- A part with two bearing axes at right angles always prints one of them sideways: test both options on a
  coupon, or split the part.
- Keep lids flat; push overhangs to the outside of the part.
- PLA softens at 55-60 °C: PETG near regulators and motors.

## Orientation and slicing

- Score all six orientations. Rank by: support touching fit surfaces (bearing seats, servo pockets, horn
  pockets, nut traps, board grooves) → support on other mating faces → total support. Least support overall is
  NOT the best orientation (it put support into bearing seats).
- Hand a print service pre-oriented, on-bed STLs plus the exact process settings.
- Typical robot-grade settings: 0.12-0.2 mm layers, 3 walls, 5-7 top/bottom layers, 30-40 % gyroid, tree supports.
