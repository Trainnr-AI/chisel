# Joint and mounting patterns for hobby-servo robots

## Servo joints

- **The servo is a cartridge in a cradle; the printed part is the link.** Mount by the servo's own ears or case
  screws; pads touch only where the servo is flat (many ears have a recessed underside inside a rim).
- **Bearing on every joint, coaxial by construction.** The boss or pin that carries the bearing is printed in
  the same part as the cradle, so the axis cannot drift between parts.
- **One-sided joint:** a bearing around the output side, its outer ring in the cap of the part that holds the
  servo; the moving part hangs on the horn.
- **Two-sided joint, servo without a rear shaft:** a pin on the holding part plus a separate bolt-on bearing
  plate on the far side (e.g. a 693ZZ on an M3 axle). A one-piece U or fork usually cannot be assembled - its far
  arm would pass through the servo. Prove it with `check_assembly`.
- Far-side holes are clearance holes so a two-sided support self-aligns before the screws are tightened.

## Horns

- Form-fit pocket with tapered crush ribs (0.25 mm interference) plus one machine screw into the shaft; a plain
  printed pocket leaves 2-3° of play.
- Gaps that worked: 0.2 mm sides (trimmed horn) to 0.3 mm (full horn); +0.2 mm at the arm ends; ~0.13 mm on top.
- **Recess the horn's raised hub ring** (e.g. Ø5.2 × 0.35): otherwise the part sits on the ring and the screw no
  longer reaches the shaft. Check the screw length: head seat to shaft must leave ≥ 1.5 mm of thread.
- Wall around a horn pocket ≥ 1.3 mm. Thread-locker on horn screws; pull-test the first printed joint.
- If a cap will not fit, trim the horn (with a printed trim jig) rather than thinning the walls.

## Cables

- A plug needs its body length plus ~4 mm for the wire to bend: keep ~7 mm free beyond every socket mouth.
- Dupont housings stand ~14 mm above the header; a full 3-way servo hub occupies ~31 × 34 × 9 mm.
- Cable length budget: route length + 15 mm per joint crossed + 12 mm for the ends.
- Give fixed leads ≥ 8 mm of straight run out of the servo; round body edges (r ≥ 1.5) where cables wrap
  under motion; sleeve cables that rub.
- Draw the harness in the model and collision-check it like a part; a harness drawn afterwards finds problems late.

## Motion and limits

- Sweep every joint over its full range, then all coupled joints at their ends together, then the working poses
  (stand, sit, gait extremes). Sweep both sides: robots are rarely exact mirrors once cables and boards are in.
- Limits as data: a JSON of per-joint ranges and interlocks that the firmware imports, so CAD and firmware
  cannot drift apart.
- Torque: track each joint's static load as % of stall at the actual supply voltage (stall torque drops with
  voltage); > 50 % in a static pose leaves no margin for walking.

## Power (mechanical side)

- Check the pack voltage against the actuators' range when full (2S Li-ion = 8.4 V, too much for 7.4 V servos).
- Size regulators by their continuous rating without a heatsink, not the peak; switches by their current rating.
- Keep plug-in power connectors keyed or marked where a one-pin shift destroys the controller.
