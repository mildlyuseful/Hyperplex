# Goal
Hyperplex: a keychain clock with a 20 × 5 red LED panel (100 latched pixels on a 7-pin crossplex). It shows 24-hour time and can be reprogrammed to show other frames and behaviours.

# Parts
- Main board, project root (`Hyperplex.kicad_pro`): the keychain PCB with the ATtiny1616, 100 latch + LED pixels, 11 quad optos and six coin cells on the back. To be ordered, assembled on one side.

# Notes
- Primarily a timepiece; behaviours are reprogrammed over UPDI (three pads on the board).
- Optimize for a compact board, Economic one-sided assembly and the cheapest board options.
- Follows the "Crossplex keychain: 20 × 5 LED panel" build plan (13 Nov 2026).
- The schematic is generated: edit `scripts/design.py` and run `scripts/gen_schematic.py`, not the sheets by hand.
