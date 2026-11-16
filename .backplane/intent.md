# Goal
Hyperplex: a keychain clock with four 3 × 5 digits of red 0603 LEDs (60 latched pixels on a 6-pin crossplex). It shows 24-hour time (HHMM, no colon) and can be reprogrammed to show other frames and behaviours.

# Parts
- Main board, project root (`Hyperplex.kicad_pro`): the keychain PCB with the ATtiny1616 and 32.768 kHz crystal, 60 latch + LED pixels (two 74LVC2G00 each), 30 two-transistor current detectors and six SR44 cells (2S3P) in clips on the back. To be ordered, assembled on one side; the clips are hand-soldered.

# Notes
- Primarily a timepiece; behaviours are reprogrammed over UPDI (three holes on the board).
- Optimize for a compact board, Economic one-sided assembly and the cheapest board options.
- Started from the "Crossplex keychain: 20 × 5 LED panel" build plan (13 Nov 2026). Changed on 14 Nov 2026: four 3 × 5 digits instead of 20 × 5 (n = 6 on PA1–PA6, exactly 60 latches, none spare).
- The optos are replaced by NPN + PNP detectors with no series diode (the smaller sneak-current margin is accepted); VLOGIC is switched on the high side by a P-FET.
- Each pixel uses two 74LVC2G00HD4-7 (2 × 1 mm); LED resistors are 1 kΩ ×4 arrays.
- Digits are evenly spaced: one empty column between every pair of digits, no extra gap between hours and minutes. Pixel pitch 3.0 mm (chosen by the agent).
- No extended-part fees are dropped: the 7 pF crystal stays, because the fee-free 12.5 pF one is outside the MCU's crystal limits.
- The schematic and board are generated: edit `scripts/design.py` and run `scripts/gen_schematic.py` and `scripts/gen_board.py`, not the files by hand.
