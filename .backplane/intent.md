# Goal
Hyperplex: a USB-C powered clock with four 3 × 5 digits of red 0603 LEDs (60 latched pixels on a 6-pin crossplex). It shows 24-hour time (HHMM, no colon) and can be reprogrammed to show other frames and behaviours.

# Parts
- The main board (`Hyperplex.kicad_pro`) measures 62 × 64 mm. It has an ATtiny1616, a 32.768 kHz crystal, 60 latched LED pixels and 30 two-transistor current detectors. The USB-C port opens on the left edge near the bottom and supplies a 3.3 V regulator from 5 V. Order two boards with all components fitted on the front.

# Notes
- Deliver a programmable clock image and resolve purchase-review findings for two assembled boards.
- Preserve the six-pin crossplex multiplexing concept and per-pixel latches: this is a conceptual demonstration. Reliability changes are authorized within that architecture.
- First-build functionality is the priority: the user has no time for a second PCB iteration and wants the board ready for the fab; routing changes are authorized.
- Powered from a USB-C port on the front side (17 Nov 2026), replacing the SR44 cells; the keyring hole was dropped for it. 5 V only (5.1 k CC pull-downs), no PD negotiation; time is lost when unplugged.
- Primarily a timepiece; behaviours are reprogrammed over UPDI (three holes on the board).
- Prefer a compact board. Enlarge it if the 62 × 64 mm layout cannot be fully routed. Keep Economic one-sided assembly and the lowest-cost suitable board options.
- Apply additional savings over $10 across the two assembled boards when they preserve quality.
- Started from the "Crossplex keychain: 20 × 5 LED panel" build plan (13 Nov 2026). Changed on 14 Nov 2026: four 3 × 5 digits instead of 20 × 5 (n = 6 on PA1–PA6, exactly 60 latches, none spare).
- The optos are replaced by NPN + PNP detectors with no series diode (the smaller sneak-current margin is accepted); VLOGIC is switched on the high side by a P-FET.
- Use one TI SN74HCS00DYYR per pixel for its two decoder gates and cross-coupled latch to reduce the cost of two boards. LED resistors are 1 kΩ ×4 arrays.
- Digits are evenly spaced: one empty column between every pair of digits, no extra gap between hours and minutes. Pixel pitch 3.0 mm (chosen by the agent).
- No extended-part fees are dropped: the selected 7 pF crystal stays; substitutions must meet both the MCU's crystal-load and ESR limits.
- The design originated in `scripts/design.py`; the routed canonical board is now edited live through KiCad. Do not regenerate over it.
