# PCB rules for robot boards (JLCPCB defaults)

## Fab and assembly (JLCPCB standard)

- Clearance / track ≥ 0.15 mm (0.127 possible), via drill ≥ 0.3 mm, annular ring ≥ 0.13 mm, board edge to copper
  ≥ 0.3 mm. 1.6 mm FR-4, 1 oz outer copper.
- Package: Gerbers (copper, mask, paste, silk, edge cuts) + Excellon drill + map, zipped; BOM with Comment,
  Designator, Footprint, LCSC Part #; CPL with Designator, Mid X, Mid Y, Rotation, Layer. `pcb_fab` writes them.
- Every BOM line needs an LCSC number; check stock and minimum order before committing (a chip-down IMU had zero
  stock - a breakout board on a cable was the fallback).
- Keep SMD parts on one side; through-hole parts mean hand soldering or costly THT assembly.
- Silk warnings are cosmetic (the fab clips silk); hide LCSC fields on silk.

## Stackup and power

- 4 layers once a switching regulator carries amps: F.Cu parts + power pours, In1 solid GND, In2 the main rail
  plane, B.Cu signals + GND.
- Buck regulator: input caps right at the IC (smallest hot loop), switch node short and narrow, thermal vias in
  the GND pad, stitching vias around power pours. Remove vias that connect on one layer only; find pour islands
  with no via.
- Size every rail for the stall current of everything on it (servos stall together when the robot falls).

## Protection (what a robot power board should have)

- Fuse right after the battery connector.
- TVS on the battery input and on the motor rail: a synchronous buck cannot absorb the energy motors push back.
- Reverse polarity and switching: a high-side P-FET load switch with soft start keeps the mechanical switch on
  signal current only.
- Under-voltage cut-off with hysteresis for Li-ion/LiPo (comparator + reference; check the reference's minimum
  bias current).
- Default-off enables: motor power and the motor bus are enabled by MCU pins with pull-downs - many MCUs print
  boot text on their UART at reset, which a servo bus will try to obey.
- Check every ADC input against its voltage tolerance and divide battery voltage accordingly.

## Layout

- Keep IMUs away from inductors, high-current traces and connectors, with no copper pour under them.
- Connectors at the board edge, oriented for the cable route in the robot; mark polarity on silk next to the pin.
- Mounting holes and mating headers come from the mechanical model, never from memory.

## KiCad setup notes

- kicad-cli needs the global `sym-lib-table` / `fp-lib-table` in the user's KiCad config; without them every
  stock symbol is a warning. `chisel setup` copies KiCad's defaults if they are missing.
- 3D models: if `kicad-packages3d` is not installed, fetch the few models a board needs and point
  `KICAD<version>_3DMODEL_DIR` at them; flag parts without a model as stand-ins.
- Freerouting needs Java (2.5+ needs Java 25); restrict it to the signal layers you intend.
