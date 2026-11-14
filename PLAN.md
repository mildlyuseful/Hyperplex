# Hyperplex working plan and handoff

Living document. Whoever picks this up (a person or another agent) should be able to continue from here
without the chat history. Updated at every milestone; the "Status" section says where things stand.

Source of the design: the build plan PDF "Crossplex keychain: 20 × 5 LED panel (build plan)", 13 Nov 2026.
The person's brief on top of it: primarily a timepiece, with a way to program the MCU for other behaviours;
optimize for a compact board, Economic one-sided assembly and the cheapest board options.

## CHANGE IN PROGRESS (14 Nov 2026): 60-pixel redesign, branch `n6-detectors`

The person changed the design; everything below this box still describes the old 100-pixel / opto
design until the box is removed. Requested changes:

1. Display: four 3 x 5 digits of 0603 LEDs (60 pixels, no colon). n = 6: exactly 60 latches on PA1..PA6.
2. Optos replaced by 30 two-transistor detectors (NPN base-emitter junction in each string, PNP level
   shift to an active-high L line, no series diode). Pin resistors recalculated. VLOGIC switched on
   the high side by a P-FET (the logic ground is now plain GND).
3. Two 74LVC2G00HD4-7 (C842639, X2-DFN2010-8, 2 x 1 mm) per pixel instead of one 74HC00BQ.
4. LED resistors: 1 kOhm x4 arrays 4D02WGJ0102TCE (C25726).

Decisions already made for it (details go into the sections below when the work is done):
- Detector = one MMDT3946-7-F (C151354, SOT-363: NPN pins E 1, B 2, C 6; PNP pins E 4, B 5, C 3) plus
  one 10 kOhm x4 array 4D02WGJ0103TCE (C25725, fee-free): two elements in parallel (5 k) from the NPN
  collector to the PNP base, one from the PNP base to VLOGIC, one as the L line's pull-down.
- Pin resistors: 1 kOhm, taken from two more of the 1 k arrays (no separate part).
- Latch package: 1Y(7)-2B(6) and 2Y(3)-1B(2) are neighbouring pads, so the cross-coupling is two
  pad-to-pad bridges; the other package does the two decodes.
- VLOGIC switch: AO3401A (C15127, basic), gate driven active-low with the same soft start.

Order of work: `design.py` -> `gen_footprints.py` -> `gen_schematic.py` + check -> this file (doc,
parts, cost, board size). Each step is committed on `n6-detectors` and `main` is fast-forwarded.

## Resume here (handoff, 13 Nov 2026)

The schematic is generated, checked and on `main`. To continue in a new thread:

1. Read this file completely, then `.backplane/intent.md` and the build plan PDF:
   `C:/Users/dylan/AppData/Roaming/Backplane/hub/attachments/t1794616244-163/5a6d2650-Crossplex_keychain_20___5_LED_panel__build_plan_.pdf`
   (the other attachment there, the "4-digit 14-segment display" plan, is **not** the one being built).
2. Work in your own thread's worktree; first `git merge --ff-only main` if the branch is behind. Follow
   the rules in "How threads share work" below.
3. Check that the data and schematic still hold:
   `cd scripts && py -3.11 design.py && py -3.11 gen_schematic.py && py -3.11 check_schematic.py`.
   Expected: `nets: 570  pins: 2180`, then `netlist: 683 nets, 408 components, MATCHES design.py`
   (683 = 570 + 113 deliberately open pins, 100 of them the gates' floating exposed pads) and `ERC: clean`. `py -3.11 gen_footprints.py` rebuilds
   `Hyperplex.pretty` if it is ever missing.
4. Next job: see the first "todo" row of the Status table.
5. Load the KiStack skills before each stage: `kistack:schematic` for the schematic, `kistack:footprint`
   for `Hyperplex.pretty`, `kistack:layout-placement` / `kistack:layout` for the board, `kistack:pcb` and
   `kistack:export` for DRC and outputs.
6. Keep this file current at every milestone (the person asked for that explicitly).

What exists on disk:

| File | What it is |
|---|---|
| `scripts/sexpr.py` | Minimal KiCad s-expression parser/writer (`parse`, `dump`, `find`, `findall`, `Sym` for bare tokens). |
| `scripts/kilib.py` | Loads symbols from the stock KiCad 9 libraries (`get_symbol(lib, name, newname)` flattens `extends`). `py -3.11 kilib.py Lib:Name ...` prints a symbol's pins. |
| `scripts/design.py` | The whole netlist as data: `PARTNERS`, `group_cells`, `PIXEL`, `CHANNELS`, `OPTO`, `OPTO_PINS`, `MCU_PIN`, `group_caps`, `PARTS` (value, footprint `Hyperplex:<name>`, MPN, manufacturer, order code, description), `netlist()` → {net: [(ref, pin)]}, `unconnected_pins()`, `check()`. Runs and passes. |
| `scripts/gen_schematic.py` | Draws the schematic from `design.py`: writes `Hyperplex.kicad_sch` (root, A2), `pixels15.kicad_sch` (six instances), `pixels10.kicad_sch`, `Hyperplex.kicad_sym`, `sym-lib-table`. A small `Sheet` class places symbols, splits wires at nodes and adds junctions itself. Deterministic UUIDs. |
| `scripts/gen_footprints.py` | Builds `Hyperplex.pretty`, `Hyperplex.3dshapes` and `fp-lib-table`: copies the stock footprints (and the 3D models that exist) and draws `BatteryClip_MY-LR44-02` and `UPDI_Pads_1x03_P2.54mm`. Asserts the library has exactly the footprints `design.PARTS` names. |
| `scripts/check_schematic.py` | Exports the netlist with kicad-cli and compares every pin set with `design.netlist()`, runs ERC; `--plot` writes SVGs to `.build/plot`. |
| `scripts/crop.py` | `.build/venv/Scripts/python scripts/crop.py <svg> <png> x0 y0 x1 y1 zoom A2\|A3`: renders part of a plotted sheet (mm) to PNG to look at. |
| `.backplane/intent.md` | Goal, parts and notes for the project card. Committed. |
| `.build/` | Scratch, ignored by git and local to each worktree: rebuild it when needed. Venv: `py -3.11 -m venv .build/venv && .build/venv/Scripts/python -m pip install pymupdf`. Datasheets: `curl -sL -o .build/ds/<code>.pdf https://pcbparts.dev/mcp/datasheet/<code>` for C110293, C2902345, C295467, C3010981, C48615, C25503345. |

The canonical `Hyperplex.kicad_sch` is the generated schematic (never edit it by hand: change
`design.py` or `gen_schematic.py` and regenerate). `Hyperplex.kicad_pcb` is still the blank board from the
first commit. No firmware exists yet.

## How threads share work

Backplane gives every thread its own git worktree under `.backplane/worktrees/<name>`, on a branch
`backplane/<name>` made from `main`. A thread sees only what is on `main` when it starts, plus its own
commits. So:

- **`main` is the shared state.** At every milestone (and before running out of quota), commit in your
  worktree and bring `main` up to it: `git -C C:/KiCadProjects/Hyperplex merge --ff-only <your branch>`
  (the main checkout must be clean; if `main` has moved on, rebase your branch onto `main` first).
- **Starting a thread on an old branch:** run `git merge main` (or rebase) before you work, so you have
  the latest state.
- **One writer at a time** for `Hyperplex.kicad_sch` and `Hyperplex.kicad_pcb`. Generated files come from
  `scripts/`, so a conflict is fixed by running the generator again, never by hand-merging s-expressions.
- `.backplane/intent.md` is tracked. Only `.backplane/worktrees/` is excluded, through the local
  `.git/info/exclude`, because Backplane stores the worktrees inside the repository folder.
- Never commit `.build/`, `*.kicad_prl` or backups (see `.gitignore`).

## Status

Last updated: 14 Nov 2026. Schematic and footprints done and verified. Board: architecture written down (see "Board plan"), nothing generated yet: `Hyperplex.kicad_pcb` is still blank and `scripts/gen_board.py` does not exist. Waiting on the person's answer about board size before building it. Work merged to `main`.

| Step | State |
|---|---|
| Read build plan, check parts at the fab | done |
| `.backplane/intent.md` | done |
| `scripts/sexpr.py`, `scripts/kilib.py` (s-expression + library helpers) | done |
| `scripts/design.py` (netlist as data: mapping, parts, nets) | done, runs and passes its checks |
| `scripts/gen_schematic.py` (writes root + group sheets + project symbol library) | done |
| Verify schematic: netlist export vs `design.py`, ERC, look at plots | done: netlist matches pin for pin, ERC has no errors (only "footprint library missing" warnings until `Hyperplex.pretty` exists), every block looked at |
| Project footprint library `Hyperplex.pretty` | done: `scripts/gen_footprints.py`; 10 stock footprints copied, clip and UPDI pads drawn from datasheets and looked at |
| Board: outline, placement, routing (scripted, regular structure) | **next, blocked on the size question**: then write `scripts/gen_board.py` and `scripts/check_board.py` per "Board plan", stage 1 first. Also still to do there: set the project's design rules and net class (clearance 0.125, track 0.127, via 0.45 / 0.3, copper to edge 0.3) in `Hyperplex.kicad_pro`, which still has KiCad's defaults |
| DRC against the fab's limits, fab file `Hyperplex.fab.json` | todo |
| Firmware (playlist, clock, crossplex driver, pixel table) | todo, not started |
| Mechanical (window, grid mask, back shell in `mech/`) | todo, not started |

## Environment facts (this machine)

- Project root: `C:/KiCadProjects/Hyperplex/.backplane/worktrees/backplane-6ddff801` (git worktree, branch `backplane/6ddff801`).
  Canonical files: `Hyperplex.kicad_pro`, `Hyperplex.kicad_sch`, `Hyperplex.kicad_pcb` at the root.
  The project is not in the `boards/<name>/` layout; offered to the person once, do not move files without their OK.
- Backplane's headless KiCad is 10.99.0-bp.6 and works through the `kicad_ipc` tool, even though the session
  notes say no KiCad is selected. Its CLI is at
  `C:/Users/dylan/AppData/Local/Backplane/kicad/10.99.0-bp.6/bin/kicad-cli.exe`. It ships no symbol or
  footprint libraries.
- Stock KiCad 9.0 libraries (read-only source for symbols and footprints):
  `C:/Program Files/KiCad/9.0/share/kicad/{symbols,footprints}`. Everything used is copied into the project
  libraries so the project is self-contained.
- Python: `py -3.11`. A venv with PyMuPDF (for turning SVG/PDF into PNG to look at) is at `.build/venv`
  (`.build/` is scratch: datasheets in `.build/ds`, renders, not committed).
- Write files with the editor tool, not shell heredocs (heredocs mangle backslashes here).

## Findings that change the build plan

1. **0603 LEDs do not fit a 2.0 mm pitch.** A 0603 land pattern is about 2.45 mm long, so neighbours would
   touch. Decision: 0402 red LEDs (XL-1005SURC, C25503345, extended, about $0.008, 930k in stock) on the
   plan's 2.0 mm pitch. The panel stays 40 × 10 mm and a 0402 land (1.56 × 0.64 mm) fits the mask's
   1.6 mm cells. Costs one extra $3 extended-part fee. Alternative if the person prefers: keep basic 0603
   LEDs on a pitch of about 2.9 mm (panel 58 × 14.5 mm, no fee).
2. **Order options, cheapest first:** 1.6 mm thick (not the plan's 0.8 mm; adds 0.8 mm to the keychain),
   green, HASL (not ENIG). Layers: 4, because 42 opto nets × 10 loads on 0.5 mm-pitch QFNs is not practical
   on 2. Flag all three to the person.
3. **Power-up dip.** Turning Q1 on connects the logic domain's uncharged capacitance (10 µF + 27 × 100 nF)
   across VBAT, which only has 10 µF: the rail would drop by about half and could reset the MCU. Added a
   soft start: PWR_EN → 100 kΩ series → Q1 gate, 100 nF gate to GND (no new BOM lines).
4. **Gate pull-downs.** 100 kΩ from PWR_EN and LED_EN to GND so both FETs are off while the MCU is in reset
   or being programmed.
5. **Crystal load caps:** 10 pF C0G basic (C32949); gives about 7.5 pF load with 2.5 pF stray. 9 pF is not
   a basic value.
6. **Gate alternatives** (same 2.5 × 3 mm footprint): 74LVC00ABQ (C548029, $0.24, 2,825 in stock, 1.65 to
   3.6 V) is a drop-in second source. SN74HCS00BQAR (Schmitt inputs, would retire the plan's "non-Schmitt
   gates" risk) is out of stock; the Q1 automotive version has only 165. Staying with 74HC00BQ,115
   (C295467, 2,709 in stock).
7. **Battery clip MY-LR44-02** is surface-mount: three legs (pads 2.2 × 0.8 mm at 6.45 mm from the cell
   centre: top, bottom and one side), the fourth side is open and the cell slides in from there. The cell's
   negative face presses on a bare 6 × 6 mm board pad. Clip body 12.5 mm, 5.4 mm high. Each clip needs its
   open side facing a board edge. Datasheet render: `.build/ds/C2902345_p1.png`.
8. **Switch SKRTLAE010:** the stock KiCad footprint `SW_Push_1P1T-MP_NO_Horizontal_Alps_SKRTLAE010` is
   used as is. Its pads: `1` (both outer terminals, common), `2` (centre terminal, the contact), `MP`
   (both frame tabs); two 0.9 mm unplated guide-boss holes on the footprint's X axis; no copper allowed in
   the 2 x 1.2 mm area under the body (x +-1.0, y +0.3..+1.5 in footprint coordinates). The plunger points
   to footprint +Y and its tip is 2.05 mm from the hole line; the frame pads end at +1.5. So the board
   edge belongs at about +1.8 from the hole line (copper 0.3 mm from the edge), leaving the plunger
   0.25 mm proud; an enclosure button has to press it.
10. **Battery clip land pattern** (drawn in `gen_footprints.py`): origin at the cell centre, legs at -Y, +Y
   and -X (pads 2.6 x 1.4 mm centred 6.55 mm out, enlarged from the datasheet's 2.2 x 0.8 at 6.45 for hand
   soldering), open side +X, 6 mm round centre pad for the cell's negative face. Before the footprint is
   flipped to the back.
11. **3D models:** the installed KiCad library has no STEP for the DHVQFN-14, the VQFN-20 or the switch, so
   those three show without bodies in 3D until models are added to `Hyperplex.3dshapes`.
9. **Latch crossing.** With the 74HC00 pinout the two cross-coupling nets (Q and Q̅) always cross on the
   top layer, so each pixel needs one net to change layer (two vias) or to pass under the package.

## Electrical design (what the schematic contains)

Nets: `VBAT` (cell +, also the logic supply; the plan's "VLOGIC" is the same node), `GND` (cell −, MCU
ground), `LGND` (logic ground, switched to GND by Q1), `LED_K` (all LED cathodes, switched to GND by Q2),
`PA1`..`PA7` (MCU pins), `X1`..`X7` (crossplex nodes after the 220 Ω resistors), `Lxy` (opto output for the
emitter with anode on Xx and cathode on Xy, 42 nets), `PWR_EN`, `LED_EN`, `UPDI`, `BTN`, `TOSC1`, `TOSC2`.

- **MCU** U112 ATtiny1616-MNR (QFN-20): pin 19 PA0 = UPDI; pins 20, 1, 2, 5, 6, 7, 8 = PA1..PA7; pin 14 PB0
  = LED_EN (TCA0 PWM); pin 13 PB1 = PWR_EN; pin 12 PB2 = TOSC2; pin 11 PB3 = TOSC1; pin 17 PC2 = button;
  PB4, PB5, PC0, PC1, PC3 unconnected; pin 4 VDD; pins 3 and 21 (pad) GND. 100 nF + 10 µF on VDD.
- **Crystal** Y1 Q13FC13500002 (C48615, 7 pF) between TOSC1 and TOSC2, 10 pF from each to GND.
- **Button** SW1: terminal 2 to PC2; terminals 1, 3 and both frame pads to GND. Internal pull-up.
- **Programming** J1: three plated holes on a 2.54 mm pitch, 1 = UPDI, 2 = GND, 3 = VBAT (ground in the
  middle so a reversed plug cannot reverse the supply). Works with pogo pins, a held or soldered header and
  any serial-UPDI adapter (USB-serial + one resistor). Not populated.
- **Crossplex**: PAn → 220 Ω → Xn. One opto emitter per ordered pair (x, y): anode Xx, cathode Xy. Its
  phototransistor has the collector on VBAT and the emitter on Lxy with 10 kΩ to LGND. 11 × LTV-247-G
  (U101..U111), 44 channels, 2 spare (U111 units C and D, unconnected). Channels xy and yx share a
  package half (pins A, K, A, K come out as X, Y, Y, X, which routes as a simple U).
- **Pixel** (one 74HC00BQ each): gate 2 (4, 5 -> 6) = nS, gate 1 (1, 2 -> 3) = nR, gate 3 (9, 10 -> 8) =
  Q = NAND(nS, nQ), gate 4 (12, 13 -> 11) = nQ = NAND(Q, nR). Q -> 1 kOhm -> LED anode; cathode to LED_K.
  VCC = VBAT, pin 7 = LGND, exposed pad (15) not connected. For group X and partner p: O = Lxp (X drives
  p), I = Lpx. Normal cells: O lines on pins 4, 5 (light the LED), I lines on 1, 2. Swapped cells (second
  half of each group's cells): I lines on 4, 5, O lines on 1, 2. See "Board plan" for why.
- **Groups**: group X (X = 1..7) holds the elements (X; a, b) over its partner pins. Groups 1 to 6 have 15
  pixels (all pairs of 6 partners) and share one sheet file instantiated six times. Group 7 has 10 pixels:
  the pairs among five partners (one partner dropped; the five unused addresses are the spares). Which
  partner sits at which index, and which pixel each cell drives, are tables in `scripts/design.py`, free
  to permute for routing. The firmware table is generated from the same file.
- **Power**: six LR44/SR44 cells, three strings of two (BT1+BT2, BT3+BT4, BT5+BT6), no diodes.
  Q1 AO3400A: gate from PWR_EN through the soft start, source GND, drain LGND. Q2 AO3400A: gate LED_EN,
  source GND, drain LED_K. 10 µF across VBAT–LGND. One 100 nF per four gate packages (4 per 15-pixel group,
  3 for group 7).

Reference designators: pixel n (1..100, row-major, D1 top-left) uses U n, R n, D n. Optos U101..U111, MCU
U112. Opto pull-downs R101..R142, pin resistors R143..R149, gate pull-downs R150 (PWR_EN) and R151
(LED_EN), soft-start series R152. C1..C27 gate decoupling, C28 soft-start, C29 100 nF MCU, C30 10 µF VBAT,
C31 10 µF logic, C32/C33 crystal. Y1, SW1, Q1, Q2, BT1..BT6, J1.

## Parts (all checked in stock 13 Nov 2026)

| Part | Fab # | Type | Qty |
|---|---|---|---|
| 74HC00BQ,115 quad NAND DHVQFN-14 | C295467 | extended | 100 |
| LTV-247-G quad opto SOP-16 | C3010981 | extended | 11 |
| ATTINY1616-MNR QFN-20 | C507118 | extended | 1 |
| Q13FC13500002 32.768 kHz 7 pF | C48615 | extended | 1 |
| SKRTLAE010 side-push switch | C110293 | extended | 1 |
| XL-1005SURC red LED 0402 | C25503345 | extended | 100 |
| 0402WGF1001TCE 1 kΩ | C11702 | basic | 100 |
| 0402WGF1002TCE 10 kΩ | C25744 | basic | 42 |
| 0402WGF2200TCE 220 Ω | C25091 | basic | 7 |
| 0402WGF1003TCE 100 kΩ | C25741 | basic | 3 |
| CL05B104KO5NNNC 100 nF 0402 | C1525 | basic | 29 |
| CL10A106KP8NNNC 10 µF 0603 | C19702 | basic | 2 |
| CL05C100JB5NNNC 10 pF C0G 0402 | C32949 | basic | 2 |
| AO3400A SOT-23 | C20917 | basic | 2 |
| MY-LR44-02 battery clip (back, hand-soldered, bought separately) | C2902345 | extended | 6 |

Six extended types on the assembled side (gates, optos, MCU, crystal, switch, LEDs): $18 in fees.
Symbol fields carry `MPN`, `Manufacturer` and `LCSC`.

## Schematic generation

`scripts/design.py` is the single source of truth (pure data and small functions, no drawing).
`scripts/gen_schematic.py` draws from it and writes:

- `Hyperplex.kicad_sch` (root, A3): boxes "MCU, clock, button, UPDI", "Power", "Crossplex opto network"
  (7 rows by anode × 6 columns), "Pixel groups" (seven sheet symbols), spare opto channels.
- `pixels15.kicad_sch` (15 cells, six instances) and `pixels10.kicad_sch` (10 cells, one instance).
  Sheet pins O1..O6 and I1..I6 (O1..O5, I1..I5 for group 7).
- `Hyperplex.kicad_sym` (every symbol used, copied from the stock libraries, plus 74HC00BQ with its exposed
  pad as pin 15, the VBAT and LGND power symbols and the switch) and `sym-lib-table`.

Stock symbols to copy (via `kilib.get_symbol`): `MCU_Microchip_ATtiny:ATtiny1616-M`, `74xx:74HC00`
(add pin 15 = exposed pad, GND), `Isolator:LTV-247`, `Device:R_Small_US`, `Device:C_Small`,
`Device:LED_Small`, `Device:Crystal_Small`, `Device:Battery_Cell`, `Transistor_FET:AO3400A`,
`Switch:SW_Push` (extend to the SKRTLAE010's 3 terminals + 2 frame pads), `power:GND`, `power:VDD`
(renamed to VBAT), `power:PWR_FLAG`, plus an LGND power symbol. Check each pin number against
`design.netlist()` before drawing.

Conventions: 1.27 mm grid, labels 1.27 mm, power symbols for VBAT/GND/LGND, passives use the small
symbols, values written with units (1kR, 100nF). Deterministic UUIDs so regenerating gives small diffs.

Verification (do all three after every regeneration):
1. `kicad-cli sch export netlist` and compare every net's pin set with the netlist `design.py` computes
   independently of the drawing.
2. `kicad-cli sch erc`.
3. `kicad-cli sch export svg`, convert to PNG with PyMuPDF, look at each block for overlaps.
Then `viewer_show` the root schematic.

## Board plan (architecture revised 14 Nov 2026; generator not started)

Constraints: assembled parts on the front only; six clips, the UPDI holes and nothing else on the back;
4 layers, 1.6 mm; tracks and gaps 0.127 mm; vias 0.3 mm hole in 0.45 mm pad (no extra cost); copper
0.3 mm from the edge; 4 mm keyring hole in a corner with 2 mm copper keep-out.

### Size: the 80 x 46 mm target is not reachable (tell the person, ask before a second attempt)

What sets the size is vias, not parts. Each latch needs 4 bus taps + VBAT + LGND + its LED feed = 7
through vias; a via on a track needs the neighbouring tracks 0.42 mm away (0.225 + 0.127 + 0.064), so a
bundle of 12 bus tracks with taps is 5.3 mm wide instead of 3 mm. On top of that the 100 LED feeds and
the 42 bus nets between groups need corridors that the vias do not block. Area budget, best case:
cells 2,100 to 2,700 mm2, eleven SOP-16 optos 1,020, panel + 100 resistors 700, bus spine 500 to 900,
MCU and power 200: 4,500 to 5,500 mm2 before packing losses (80 x 46 = 3,680).

Arrangements worked through:

| Arrangement | Size | Verdict |
|---|---|---|
| **S: seven vertical strips** (chosen, below) | about 96 x 70 mm | regular, every track position is a formula, can be generated and checked |
| T: triangle clusters (the earlier idea: 2 H + 2 V bus tracks per cell, cell 4.4 x 4.6 mm) | maybe 97 x 50 mm | densest cell field, but each bus is an L whose corner falls on the other triangle's cell, the joins and the K7 wiring between rectangles are irregular, and LED feeds get only 3 to 5 lanes per column. Not worked out to the end |
| Horizontal 2-row blocks either side of a central spine | 88 x 57 mm on paper | the 90 LED feeds have no way through the spine (through vias) |
| Blocks above and below the panel | 53 x 92 or 67 x 70 mm | wrong shape, optos do not fit |

What would shrink it (all cost money or change the parts; the person decides): 0.15/0.25 mm vias
(zone 3.9 instead of 5.3 mm, about -10 %), 6 layers (feeds and spine on their own layers, about -20 %),
parts on both sides (optos and MCU on the back, about -25 %), resistor arrays instead of 100 0402s.

### Gate pin assignment and latch cell (done in design.py, schematic and footprint)

Gate 2 (4, 5 -> 6) = nS, gate 1 (1, 2 -> 3) = nR, gate 3 (9, 10 -> 8) = Q = NAND(nS, nQ),
gate 4 (12, 13 -> 11) = nQ = NAND(Q, nR). So nS = 6-9, nR = 3-13, Q = 8-12-R, nQ = 10-11.
Why: all four inputs (1, 2, 4, 5) sit on one side; 10-11 are neighbours; 6-9 and 3-13 cross under the
package in the 0.44 mm channels between the end pads and the exposed-pad land, which is shortened to
1.0 x 1.15 mm (`DHVQFN-14-1EP_2.5x3mm_P0.5mm_EP1x1.15mm`, made by `gen_footprints.py`); Q loops round the
outside from pad 8 to pad 12. No vias inside the latch. The exposed pad sits on a floating land
(Nexperia: "no electrical or mechanical requirement to solder this pad ... if it is soldered, the solder
land should remain floating or be connected to GND"); pin 15 is a no-connect in the schematic.

Cell geometry, footprint at 90 degrees (KiCad angle 90, so pad (x, y) lands at (y, -x)); u along the
row, v towards the bus bundle, origin at the package centre:

- pads: bottom row v = +1.19: 2 (u -1.0), 3 (-0.5), 4 (0), 5 (0.5), 6 (1.0); top row v = -1.19: 13 (-1.0),
  12 (-0.5), 11 (0), 10 (0.5), 9 (1.0); left end u = -1.44: 14 (v -0.25), 1 (v +0.25); right end u = +1.44:
  8 (v -0.25), 7 (v +0.25). Pad ends reach +-1.6 in v and +-1.85 in u.
- under the package (F.Cu): nS (1.0, 0.775) - (0.79, 0.55) - (0.79, -0.55) - (1.0, -0.775);
  nR (-0.5, 0.775) - (-0.79, 0.485) - (-0.79, -0.55) - (-1.0, -0.775). nQ: straight between pads 11 and 10.
- Q: pad 8 - via at (1.55, -0.8) - up u = 1.55 to v = -1.80 - left to u = -0.5 - down into pad 12.
- VBAT via at (-1.55, -1.3) from pad 14; LGND via at (1.55, 0.75) from pad 7.
- inputs: straight F.Cu stubs towards +v from pad 1 (at u = -1.6), pad 2 (-1.0), pad 4 (0), pad 5 (0.5),
  each ending in a via on its bundle track.
- cell pitch along the row 3.9 mm.

### Arrangement S, revised 14 Nov 2026 (this replaces the first version; read all of it)

The first version left two things without a place: the six battery clips (each needs a 6 mm pad and
three leg pads on B.Cu with no foreign via in them) and the 42 pull-downs. Working those in changed the
layers and the floorplan. Board is about **96 x 70 mm**. Units mm, origin at the board's top-left
corner, y down.

**Layers.** F.Cu: parts, latch-internal tracks, input stubs, LED wiring in the panel, opto escapes.
In1.Cu: the bus bundles and the VBAT / LGND rail of every row. In2.Cu: LED feeds (strip lanes and
fan-in) and the spine rows. B.Cu: battery clips and their wiring (top band), power buses along the strip
tops, the X1..X7 bus. No zones are required.

**Rules.** Clearance 0.125, tracks 0.127 (0.12 only inside the panel and the resistor block), vias
0.3 / 0.45 through. A via next to a track on the neighbouring lane needs 0.42 centre to centre.

**Strips.** As before: a group block is two facing rows of cells with the group's 12 bus tracks between
them on In1 (six O tracks next to the first row from v = 1.96 at 0.42 pitch, 0.58 gap, six I tracks;
second row at v = 8.70, turned 180 degrees, shifted 0.1 along the row). Changes:
- cell pitch along the row is **4.0** (not 3.9): 0.3 mm between the pads of neighbouring packages. The
  gate footprint's courtyard is redrawn 0.1 mm outside the pads (IPC least-density), so courtyards do
  not overlap.
- LED feeds run on **In2** (same lanes as planned: v = -0.254, 0, 0.254, 1.2, 1.45 and -1.75, -2.0,
  -2.26), so B.Cu stays free.
- the 7-cell row leaves one cell position free in every 15-pixel strip: it holds the strip's
  **pull-downs** (one per O track, wired to the bundle like the cell inputs; strip 6 also carries the
  one for L76) with their LGND side on the row's LGND rail. Strip 7 (5 + 5 cells) is 12 mm shorter and
  is aligned to the bottom; its pull-downs and the MCU group go in the space above it.
- strip pitch 13.6, seven strips side by side, group X in strip X, rows vertical, feeds leave upwards.
- 100 nF caps (four per strip) on F.Cu in the 2 mm zone above the strip tops, across the row rails.
  VBAT and LGND buses run horizontally on B.Cu in the same zone, one via per row rail.

**Panel and resistor block** (centred, x 28..68): LEDs vertical on the 2.0 grid, cathode up, rows at
y = 2, 4, 6, 8, 10. No vias in the panel: every column gap (1.36 mm between lands) carries, on F.Cu,
up to four anode feeds for the column on its right (coming up from the resistors, the one that ends
lowest nearest that column) and the cathode trunk of the column on its left, which comes down from a
cathode bus running through the top row's cathode pads. Five tracks only fit at 0.12 wide on a
0.2467 pitch. Under the panel the 100 resistors stand in five rows (R row 1 straight under LED row 5,
row pitch 2.26, y = 11.76 .. 20.80), each with its feed via directly below its lower pad; a resistor's
upper pad track steps left into the gap and climbs to its LED, moving one lane outwards each time a
resistor above adds a track. Resistor row k drives LED row 6 - k.
- Feeds from strips 3, 4, 5 arrive from below on In2 (columns 1, 3, 5, 8, 10, 12, 14, 16, 18, shifts
  of a few mm in the 2 mm zone above the strips). Feeds from strips 1, 2 (left) and 6, 7 (right) climb
  through the side areas, run sideways **under the panel** on In2 (y 2.5 .. 10.1) and drop into the
  other columns (left: 0, 2, 4, 6, 7, 9; right: 11, 13, 15, 17, 19) from above. In a column slot the
  vias sit at x = column, the passing In2 tracks at +-0.42 and +-0.67.
- `design.PIXEL` gets assigned from this routing (no feed ever crosses another).

**Battery clips** on B.Cu behind the panel band: six in a row, 15 mm pitch (x = 10.1 + 15 k), centre
at y = 7.45, open side towards the top edge (cells slide in from the top). The third leg lands at
y = 14.0, between the via rows of resistor rows 1 and 2. Nothing else on B.Cu above y = 15; no via may
sit inside a clip pad, which constrains vias in the side areas (centre circle radius 3.43, legs).
Clips pair up left to right (BT1 BT2, BT3 BT4, BT5 BT6); VBAT and GND buses on B.Cu at y 15 .. 21.

**Optos.** A pair's two channels need the same two bundles, so an opto is wired either to one bundle
end (both its pairs share a strip) or to spine rows passing under it.
- Top left, upright side by side at y 1.5 .. 12.4: A, B on bundle 1 (pairs 1-2, 1-3, 1-4, 1-5), C on
  bundle 2 (2-3, 2-4). Top right: D, E on bundle 6 (6-7, 6-5, 6-4, 6-3). Bundle tracks continue up on
  In1 above the strip; each has a via in a staircase (0.42 rows) and a horizontal F.Cu track to its
  emitter. Collectors: comb on the outside to a VBAT via.
- Bottom band: six optos, one in each gap between bundle via columns (pad span 8.0 in an 8.37 gap):
  gap 1: 1-6, 1-7; gap 2: 2-5, 2-6; gap 3: 3-4, 3-5; gap 4: 4-5, 2-7; gap 5: 3-7, 4-7; gap 6: 5-7 and
  the spare half. Under each body: a VBAT trunk fed from the row rail above (In1, 1.15 mm from the gap
  centre) joins the four collector pads; each emitter has its via between pad and trunk, which must sit
  within 0.79 mm of the pad's y: the spine row of that net has to pass there (a constraint for the row
  assignment; the opto may shift along y and its pairs may swap). Anode / cathode pins escape inwards
  and down to vias on the X rows.
- `design.OPTO` changes to this assignment (then regenerate and re-check the schematic).

**Spine** (bottom band, 13 mm): one horizontal In2 row per L net between its two bundles, rows 0.42
apart, 24 rows after left-edge packing; below them seven X rows on B.Cu (X1..X7 across the board).
Bundle tracks come down on In1 and end in a via on their row. 31 rows = 13.0 mm.

**MCU group** above strip 7 at the right edge (x 82 .. 95.6, y about 12.6 .. 35): MCU, crystal, button
on the right edge, FETs, UPDI holes. X1..X7 go down strip 7's outer row on B.Cu lanes to the X rows,
up to D and E directly, and to A, B, C on In1 under the panel.

**Heights:** panel rows 2 .. 10; resistor rows to 20.8, vias to 21.9; fan and cap zone to 24.3; cells
at y = 26.3 + 4 k (k 0..7), pads to 56.2; bottom band 56.4 .. 69.4; edge about 70.

Ways to shrink later (not done): share levels between X rows and free spine levels (-2.9 mm), the
options in the table above.

### How it is built

`scripts/gen_board.py` writes `Hyperplex.kicad_pcb` from `design.py` (footprints from `Hyperplex.pretty`,
nets from `design.netlist()`), in stages that each save the canonical board: 1 outline + placement,
2 cell-internal routing, bundles, rails, pull-downs, 3 panel, resistor block and feeds, 4 spine and
bottom optos, 5 top optos, MCU group, power, clips. `scripts/check_board.py` runs
`kicad-cli pcb drc --schematic-parity` and renders layers to PNG. After every stage: DRC, look at the
renders, commit.

## Open questions for the person

- **Board size.** Arrangement S comes out near 96 x 70 mm (with room for the clips and pull-downs), not 80 x 46. Accept that, or pay for one of
  the shrinking options (smaller vias, 6 layers, parts on both sides), or spend more design time on the
  triangle arrangement (maybe 97 x 50)?
- OK to use 0402 LEDs (+$3 fee) to keep the 2.0 mm pitch, or prefer basic 0603 LEDs on a larger panel?
- OK with 1.6 mm HASL green (cheapest) instead of the plan's 0.8 mm ENIG? Thickness goes from about 11.8
  to 12.6 mm.
- Reorganize the repository into `boards/hyperplex/`, `mech/`, `extra/`, `mfg/`?
- Optional: reverse-polarity protection (one more AO3400A in the ground return). Not added; a cell put in
  backwards in one string would still fight the other strings, so the silkscreen must mark polarity.
