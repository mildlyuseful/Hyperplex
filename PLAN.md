# Hyperplex working plan and handoff

Living document. Whoever picks this up (a person or another agent) should be able to continue from here
without the chat history. Updated at every milestone; the "Status" section says where things stand.

Source of the design: the build plan PDF "Crossplex keychain: 20 × 5 LED panel (build plan)", 13 Nov 2026.
The person's brief on top of it: primarily a timepiece, with a way to program the MCU for other behaviours;
optimize for a compact board, Economic one-sided assembly and the cheapest board options.

## Resume here (handoff, 13 Nov 2026)

The schematic is generated, checked and on `main`. To continue in a new thread:

1. Read this file completely, then `.backplane/intent.md` and the build plan PDF:
   `C:/Users/dylan/AppData/Roaming/Backplane/hub/attachments/t1794616244-163/5a6d2650-Crossplex_keychain_20___5_LED_panel__build_plan_.pdf`
   (the other attachment there, the "4-digit 14-segment display" plan, is **not** the one being built).
2. Work in your own thread's worktree; first `git merge --ff-only main` if the branch is behind. Follow
   the rules in "How threads share work" below.
3. Check that the data and schematic still hold:
   `cd scripts && py -3.11 design.py && py -3.11 gen_schematic.py && py -3.11 check_schematic.py`.
   Expected: `nets: 570  pins: 2280`, then `netlist: 583 nets, 408 components, MATCHES design.py`
   (583 = 570 + 13 deliberately open pins) and `ERC: clean`. `py -3.11 gen_footprints.py` rebuilds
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

Last updated: 13 Nov 2026, schematic and footprint library done and verified; work merged to `main`.

| Step | State |
|---|---|
| Read build plan, check parts at the fab | done |
| `.backplane/intent.md` | done |
| `scripts/sexpr.py`, `scripts/kilib.py` (s-expression + library helpers) | done |
| `scripts/design.py` (netlist as data: mapping, parts, nets) | done, runs and passes its checks |
| `scripts/gen_schematic.py` (writes root + group sheets + project symbol library) | done |
| Verify schematic: netlist export vs `design.py`, ERC, look at plots | done: netlist matches pin for pin, ERC has no errors (only "footprint library missing" warnings until `Hyperplex.pretty` exists), every block looked at |
| Project footprint library `Hyperplex.pretty` | done: `scripts/gen_footprints.py`; 10 stock footprints copied, clip and UPDI pads drawn from datasheets and looked at |
| Board: outline, placement, routing (scripted, regular structure) | **next** |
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
- **Pixel** (one 74HC00BQ each): gate 1 (pins 1, 2 → 3) = S̅ = NAND(O_a, O_b); pin 3 ties to pin 4.
  Gate 2 (4, 5 → 6) = Q = NAND(S̅, Q̅). Gate 4 (12, 13 → 11) = R̅ = NAND(I_a, I_b); pin 11 ties to pin 10.
  Gate 3 (9, 10 → 8) = Q̅ = NAND(Q, R̅). Q → 1 kΩ → LED anode; cathode to LED_K. VCC = VBAT, GND and the
  exposed pad = LGND. For group X and partner pin p: O = Lxp (X drives p), I = Lpx.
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

## Board plan (not started)

Constraints: assembled parts on the front only; six clips, the UPDI holes and nothing else on the back;
4 layers, 1.6 mm; tracks and gaps 0.127 mm or more; vias 0.3 mm hole in 0.45 mm pad (no extra cost);
copper 0.3 mm from the edge; 4 mm keyring hole in a corner with 2 mm copper keep-out; target about
80 × 46 mm or smaller (plan estimate 86 × 48 mm).

Ideas worked out so far:

- **Panel**: 0402 LEDs on a 2.0 mm grid, all cathodes common. 100 anode nets enter from the long edges.
- **Each pair of pins {x, y} is a two-wire bus** (Lxy, Lyx) that must reach its opto half-package, group
  x and group y. A pixel sits where two buses that share a pin cross.
- **Cluster as a triangle**: put group X's cell (a, b), a < b, at row a, column b. Bus a runs along row a
  and bus b down column b, so every cell sees two wires horizontally (one inner layer) and two vertically
  (another layer), and bus k is an L: down column k, then along row k. Two triangles interlock into a
  6 × 5 rectangle of cells, so groups 1 to 6 make three rectangles; group 7 is a 4 × 4 triangle. One
  cluster's buses leave on the top and right, the other's on the bottom and left; partner order per group
  can be chosen so buses line up between neighbouring rectangles.
- **Cell**: gate package with the 1 kΩ at the Q end; inputs (pins 1, 2, 12, 13) and VCC (14) are all at
  the pin-1 end, the latch at the other end. Estimated cell about 3.4 × 4.8 mm.
- **Optos** can sit over the inter-cluster bus channel, since the buses run on inner layers.
- **Back**: clips in two rows of three with open sides facing the long edges.
- Generate placement and routing from `design.py` with a script (the structure is regular), then run
  DRC with the Backplane KiCad CLI. Save the canonical board at each milestone and show it in the viewer.

## Open questions for the person

- OK to use 0402 LEDs (+$3 fee) to keep the 2.0 mm pitch, or prefer basic 0603 LEDs on a larger panel?
- OK with 1.6 mm HASL green (cheapest) instead of the plan's 0.8 mm ENIG? Thickness goes from about 11.8
  to 12.6 mm.
- Reorganize the repository into `boards/hyperplex/`, `mech/`, `extra/`, `mfg/`?
- Optional: reverse-polarity protection (one more AO3400A in the ground return). Not added; a cell put in
  backwards in one string would still fight the other strings, so the silkscreen must mark polarity.
