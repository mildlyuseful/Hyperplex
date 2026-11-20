# Hyperplex working plan and handoff

Living document. Whoever picks this up (a person or another agent) should be able to continue from here
without the chat history. Updated at every milestone; the "Status" section says where things stand.

Source of the design: the build plan PDF "Crossplex keychain: 20 × 5 LED panel (build plan)", 13 Nov 2026,
changed by the person on 14 Nov 2026 (see "Design changes of 14 Nov 2026"). The person's brief: primarily
a timepiece, with a way to program the MCU for other behaviours; optimize for a compact board, Economic
one-sided assembly and the cheapest board options.

## Two-board assembly release, 19 Nov 2026

The release is ready for two front-side assemblies. The board passes DRC, ERC and schematic parity checks. The verified manufacturing files are in `mfg/2026-11-19/`. Program each assembled board through J1 and run the walking-pixel test on first power-up. The [purchase review](.backplane/review.md) records the stock, release evidence and outstanding hardware measurements. Earlier sections below describe previous revisions.

The detector bank drives 74AUP2G132 Schmitt-trigger inputs. The 60 output latches retain the original 74LVC2G00. The manufacturing data includes polarity-correct placement coordinates, revised USB and regulator lands, and printable orientation marks. The ATtiny1616 clock image, programming instructions and walking-pixel diagnostic are in `firmware/`.

## Design changes of 14 Nov 2026 (all applied to the data, footprints and schematic)

1. **Display:** four 3 × 5 digits of 0603 LEDs, 60 pixels, no colon. n = 6: 6 × C(5, 2) = 60 latches,
   exactly, none spare, on PA1..PA6 (PA7 is free).
2. **Detectors instead of optos:** 30 two-transistor detectors, one per ordered pin pair. An NPN's
   base-emitter junction sits in each string; a PNP level-shifts the NPN's collector into an active-high
   L line, so the NAND decode is unchanged. No series diode (the person accepts the smaller sneak-current
   margin). Pin resistors recalculated: 1 kΩ. VLOGIC is switched on the high side by a P-FET, because
   the detectors no longer isolate the logic from the MCU; the logic ground is plain GND.
3. **Gates:** two 74LVC2G00HD4-7 (C842639, X2-DFN2010-8, 2 × 1 mm) per pixel instead of one 74HC00BQ.
4. **LED resistors:** 1 kΩ ×4 arrays 4D02WGJ0102TCE (C25726).

The old 100-pixel / opto design, with its detailed board arrangement "S", is in git up to commit
`11f748a`.

## Resume here (USB-C revision, 17 Nov 2026)

Changes made after the HOLD review, keeping the crossplex/latch architecture unchanged:

1. **Power: USB-C instead of six SR44 cells.** J2 SHOU HAN TYPE-C 6P (C456012, footprint drawn in
   `gen_footprints.usb_c_6p`, checked against drawing 1006-FGBXXX and the fab's footprint), R4/R5 5.1 k CC
   pull-downs (5 V from any source, no PD), U122 AP2210N-3.3 LDO (C155508, SOT-23-3: 1 GND, 2 VOUT, 3 VIN;
   13.2 V input, reverse-current protected so a UPDI programmer may power the 3.3 V rail), C37/C38 10 uF.
   The regulated rail keeps the net name **VBAT** so the routed nets stay put. BT1-BT6 and their nets removed.
2. **Board:** 62 x 64 mm (bottom edge 2 mm lower than the original 62 mm); the keyring hole is gone and J2
   lies sideways in that corner at (4, 58.75) rot 90, mouth 0.6 mm proud of the LEFT edge; bottom-left
   corner radius 0.5 mm. R4/R5 beside J2; U122/C37/C38 in the bottom strip at x 50-56; VBUS runs along the
   bottom on F.Cu (0.25 mm); VBAT rerouted from the LDO at 0.25 mm. GND pour on In1, In2 and B.Cu ("GND pour", 0.2 mm clearance, thermal reliefs). All clip
   stubs removed. J1 legend now 1.0 mm / 0.15 mm; J1 marked DNP and out of BOM and position files.
3. **Detector edge rate:** at 3.3 V +-5 % the commanded PNPs saturate hard (forced gain 1.3-3.9). The slow
   10 k fall only reaches the one decoder whose two inputs were both high, i.e. the latch being written, so
   any glitch repeats the same command. Firmware rule: >= 5 us all-pins-input dead time between commands,
   write DIR in one store.

Verification at this point: DRC 0 violations / 0 unconnected / 0 parity (fab rules), ERC clean,
`check_schematic.py`: 426 nets, 308 components, MATCHES design.py. design_review (order): ok, 0 errors.
Still open: **no firmware**; crystal startup and the whole board are untested on hardware; the clock
loses time when unplugged; HASL kept (ENIG would be flatter for 120 DFN2010 + QFN-20, costs more).

## Earlier checkpoint (routing, 17 Nov 2026)

**Pre-order review, 17 Nov 2026: HOLD.** See `.backplane/review.md` and
`.backplane/functional-review.md`. Copper/ERC checks pass and the live board matches all 416
functional nets; all 120 ideal commands select the intended pixel. This does not qualify the
analog detector: its 10 kΩ pull-down and eight NAND inputs produce an estimated 153 ns/V fall
through the input threshold region, against a 10 ns/V recommendation at 3 V. Supply/return
qualification, minimum battery voltage, crystal startup, firmware and the assembly handoff remain
open. No board or schematic geometry was changed in the review. C35/C36 are now 6.8 pF in the
saved design; old 10 pF passages below are historical. The present 7 pF crystal is retained; the
MCU also specifies a 12.5 pF case with a tighter ESR limit, so load capacitance alone is not a
valid reason to reject or accept a replacement. The six hand-fitted clips are excluded from
placement but still present in the board BOM; explicitly omit them from the fab assembly BOM.

The canonical board is fully routed. Fresh verification: zero DRC errors, zero unconnected items,
zero schematic parity findings; ERC clean; all 426 schematic nets and 308 components match
`design.py`. The fab's current rules report 36 warnings: 18 silkscreen text heights and 18 text
thicknesses. Resolve these in the manufacturing pass (1.0 mm text height, 0.15 mm strokes).

`Hyperplex.fab.json` records the four-layer, 1.6 mm board. Its outline is measured through KiCad:
62 x 62 mm; KiCad's drill report gives a 0.3 mm smallest plated hole (821 vias, plus three 1 mm
programming holes). Quantity 5 is a manifest default, not an order. No manufacturing exports or
full manufacturing/datasheet/stock review have been completed. Assembly fiducials must be provided
on the board or panel rails before ordering. Firmware and enclosure remain.

Routing changes include front-layer VLOGIC rails, detector escape patterns, MCU supply-cap and
crystal orientation fixes, wider-window routing, saved routing state, local rip-up and dangling-copper
cleanup. `scripts/view_route.py` inspects the router's diagnostic state. `.build/route_ckpt.pkl` and
`.build/route.pkl` are optional local caches, not committed; without them omit `--resume` and route
from scratch. The saved canonical board is the checkpoint; do not regenerate it to resume review.

The older instructions below are historical. Canonical KiCad files always live in the main project
folder, even when code lives in a thread worktree. Use live `kicad_edit` / `kicad_ipc` for design edits;
never run the generators against an open canonical document. A future generator experiment must
write an explicitly named staging board with `--out`, retaining the canonical checkpoint.

### Earlier schematic handoff (14 Nov 2026)

The schematic for the 60-pixel design is generated, checked and on `main`. To continue in a new thread:

1. Read this file completely, then `.backplane/intent.md`. The build plan PDF (for the parts that did
   not change: clock, button behaviour, firmware playlist, mechanics) is
   `C:/Users/dylan/AppData/Roaming/Backplane/hub/attachments/t1794616244-163/5a6d2650-Crossplex_keychain_20___5_LED_panel__build_plan_.pdf`
   (the other attachment there, the "4-digit 14-segment display" plan, is **not** the one being built).
2. Work in your own thread's worktree; first `git merge --ff-only main` if the branch is behind. Follow
   the rules in "How threads share work" below.
3. Check that the data and schematic still hold:
   `cd scripts && py -3.11 design.py && py -3.11 gen_schematic.py && py -3.11 check_schematic.py`.
   Expected: `nets: 416  pins: 1751` and the detector operating-point table, then
   `netlist: 426 nets, 308 components, MATCHES design.py` (426 = 416 + 10 deliberately open pins: six
   MCU pins and the two spare array elements) and `ERC: clean`. `py -3.11 gen_footprints.py` rebuilds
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
| `scripts/design.py` | The whole netlist as data: `PINS`, `PARTNERS`, `group_cells`, `PIXEL`, `LED_RES`, `PIN_RES`, `CHANNELS`, `DET_Q`, `DET_RN`, `MCU_PIN`, `group_caps`, `PARTS` (value, footprint `Hyperplex:<name>`, MPN, manufacturer, order code, description), `netlist()` → {net: [(ref, pin)]}, `unconnected_pins()`, `check()`, `operating_point(vbat, command)` (first-order detector currents). Runs and passes. |
| `scripts/gen_schematic.py` | Draws the schematic from `design.py`: writes `Hyperplex.kicad_sch` (root, A2), `pixels10.kicad_sch` (A2, six instances), `Hyperplex.kicad_sym`, `sym-lib-table`. A small `Sheet` class places symbols (rotation, top-to-bottom mirror, a different unit per sheet instance), splits wires at nodes and adds junctions itself. Deterministic UUIDs. |
| `scripts/gen_footprints.py` | Rebuilds `Hyperplex.pretty`, `Hyperplex.3dshapes` (both emptied first) and `fp-lib-table`: copies the stock footprints (and the 3D models that exist) and draws `BatteryClip_MY-LR44-02`, `UPDI_Pads_1x03_P2.54mm` and `X2-DFN2010-8_2x1mm_P0.5mm`. Asserts the library has exactly the footprints `design.PARTS` names. |
| `scripts/check_schematic.py` | Exports the netlist with kicad-cli and compares every pin set with `design.netlist()`, runs ERC; `--plot` writes SVGs to `.build/plot`. |
| `scripts/crop.py` | `<venv python> scripts/crop.py <svg> <png> x0 y0 x1 y1 zoom A2\|A3`: renders part of a plotted sheet (mm) to PNG to look at. |
| `.backplane/intent.md` | Goal, parts and notes for the project card. Committed. |
| `.build/` | Scratch, ignored by git and local to each checkout: rebuild it when needed. Venv: `py -3.11 -m venv .build/venv && .build/venv/Scripts/python -m pip install pymupdf` (one already exists at `.backplane/worktrees/backplane-6ddff801/.build/venv`). Datasheets: `curl -sL -o .build/ds/<code>.pdf https://pcbparts.dev/mcp/datasheet/<code>` for C842639, C151354, C110293, C2902345, C48615. |

The canonical `Hyperplex.kicad_sch` is the generated schematic (never edit it by hand: change
`design.py` or `gen_schematic.py` and regenerate). `Hyperplex.kicad_pcb` is still the blank board from the
first commit. No firmware exists yet.

## How threads share work (historical; canonical-file guidance above takes precedence)

Backplane gives every thread its own git worktree under `.backplane/worktrees/<name>`, on a branch
`backplane/<name>` made from `main`. A thread sees only what is on `main` when it starts, plus its own
commits. So:

- **`main` is the shared state.** At every milestone (and before running out of quota), commit in your
  worktree and bring `main` up to it: `git -C C:/KiCadProjects/Hyperplex merge --ff-only <your branch>`
  (the main checkout must be clean; if `main` has moved on, rebase your branch onto `main` first).
  From a branch checked out in the main folder itself, `git fetch . HEAD:main` does the same.
- **Starting a thread on an old branch:** run `git merge main` (or rebase) before you work, so you have
  the latest state.
- **One writer at a time** for `Hyperplex.kicad_sch` and `Hyperplex.kicad_pcb`. Generated files come from
  `scripts/`, so a conflict is fixed by running the generator again, never by hand-merging s-expressions.
- `.backplane/intent.md` is tracked. Only `.backplane/worktrees/` is excluded, through the local
  `.git/info/exclude`, because Backplane stores the worktrees inside the repository folder.
- Never commit `.build/`, `*.kicad_prl` or backups (see `.gitignore`).

## Status

**Routing checkpoint complete (17 Nov 2026, branch `board`, shared to `main`).** The saved 62 x 62 mm
board has all connections routed. DRC has zero errors and 36 silkscreen warnings with the fab's
current rules; schematic parity and ERC pass. See the current handoff above for verification and
remaining work. The historical design estimates below do not describe the final placement.

Last updated: 14 Nov 2026. The 60-pixel redesign is applied to `design.py`, the footprint library and
the schematic, and verified (netlist matches pin for pin, ERC clean, drawing looked at). Parts, cost and
board size are re-estimated below. Board: nothing generated yet; `Hyperplex.kicad_pcb` is still blank and
`scripts/gen_board.py` does not exist. The 60-pixel work was done on branch `n6-detectors` in the main
folder (no worktree) and `main` was fast-forwarded to it.

| Step | State |
|---|---|
| Read build plan, check parts at the fab | done (re-checked for the new parts 14 Nov 2026) |
| `.backplane/intent.md` | done |
| `scripts/sexpr.py`, `scripts/kilib.py` (s-expression + library helpers) | done |
| `scripts/design.py` (netlist as data: mapping, parts, nets) | done for the 60-pixel design, runs and passes its checks |
| `scripts/gen_schematic.py` (writes root + group sheet + project symbol library) | done for the 60-pixel design |
| Verify schematic: netlist export vs `design.py`, ERC, look at plots | done: netlist matches pin for pin, ERC clean, every block looked at |
| Project footprint library `Hyperplex.pretty` | done: 10 stock footprints copied; clip, UPDI pads and X2-DFN2010-8 drawn from datasheets. The X2-DFN2010-8 has not been looked at in a render yet |
| Board: outline, placement, routing (scripted, regular structure) | done: 62 x 62 mm, 308 footprints, no open connections or DRC errors |
| DRC against the fab's limits, fab file `Hyperplex.fab.json` | current fab rules and measured fab file saved; 36 silkscreen warnings remain; full manufacturing review still due |
| Firmware (playlist, clock, crossplex driver, pixel table) | todo, not started |
| Mechanical (window, grid mask, back shell in `mech/`) | todo, not started |

## Environment facts (this machine)

- Project root: `C:/KiCadProjects/Hyperplex`. Canonical files: `Hyperplex.kicad_pro`,
  `Hyperplex.kicad_sch`, `Hyperplex.kicad_pcb` at the root. Threads may also work in a worktree under
  `.backplane/worktrees/`. The project is not in the `boards/<name>/` layout; offered to the person once,
  do not move files without their OK.
- Backplane's headless KiCad 10.99.0-bp.6 is on disk and its CLI works, even though the session notes say
  no KiCad is selected: `C:/Users/dylan/AppData/Local/Backplane/kicad/10.99.0-bp.6/bin/kicad-cli.exe`
  (used by `check_schematic.py`, last run 14 Nov 2026). It ships no symbol or footprint libraries.
- Stock KiCad 9.0 libraries (read-only source for symbols and footprints):
  `C:/Program Files/KiCad/9.0/share/kicad/{symbols,footprints}`. Everything used is copied into the project
  libraries so the project is self-contained.
- Python: `py -3.11`. PyMuPDF (for turning SVG/PDF into PNG to look at) lives in a venv, see `.build/` above.
- Write files with the editor tool, not shell heredocs (heredocs mangle backslashes here). The scripts
  have CRLF line endings.

## Findings

1. **0603 LEDs need a pitch of about 3 mm.** The stock 0603 land pattern is 2.45 mm long with a 2.96 ×
   1.46 mm courtyard. With the LEDs standing upright the rows need 3.0 mm; a square 3.0 mm pitch gives
   digits of natural proportions (3 : 5). See "Board plan" for the panel size and the narrower option.
2. **Order options, cheapest first:** 1.6 mm thick (not the plan's 0.8 mm; adds 0.8 mm to the keychain),
   green, HASL (not ENIG), 4 layers. Flag to the person: 120 leadless 0.5 mm-pitch packages with 0.2 mm
   between lands are the kind of part ENIG's flat finish is meant for.
3. **Power-up dip.** Switching VLOGIC on connects the logic domain's uncharged capacitance (10 µF +
   30 × 100 nF) to VBAT, which only has 10 µF beside the cells. Soft start: nPWR_EN → 100 kΩ (R3) → gate
   of the P-FET, 100 nF (C31) from gate to VBAT: about 10 ms.
4. **Gate resistors.** 100 kΩ from nPWR_EN up to VBAT (R1) and from LED_EN down to GND (R2), so both
   FETs are off while the MCU is in reset or being programmed.
5. **Crystal load caps:** 10 pF C0G basic (C32949); gives about 7.5 pF load with 2.5 pF stray. 9 pF is not
   a basic value.
6. **74LVC2G00HD4-7** (Diodes DS37926): pads 1 = 1A, 2 = 1B, 3 = 2Y, 4 = GND, 5 = 2A, 6 = 2B, 7 = 1Y,
   8 = VCC; 1..4 along one long side, 8..5 along the other. 1.65 to 5.5 V; inputs tolerate 5.5 V and are
   high-impedance with VCC off (IOFF), so nothing back-powers the logic through the gates. Supply
   current 0.1 µA typical, 10 µA maximum per package. Recommended input edge rate 10 to 20 ns/V maximum,
   with "Schmitt trigger action" on all inputs (100 mV hysteresis typical at 3 V): see risk 3.
   Suggested lands 0.3 × 0.6 mm, 0.5 mm pitch, rows 0.2 mm apart: **nothing can route under the
   package**. No stock KiCad footprint, so `gen_footprints.py` draws it.
7. **MMDT3946-7-F** (Diodes DS30123), SOT-363: NPN (3904 type) emitter 1, base 2, collector 6; PNP (3906
   type) emitter 4, base 5, collector 3. The datasheet calls the NPN "2" and the PNP "1"; KiCad's stock
   symbol numbers them the other way round. Pad numbers agree; the project symbol names pins E, B, C.
8. **Resistor arrays** 4D02 (0402 × 4, 2.0 × 1.0 mm, convex): element e lies between pads e and 9 − e.
   The 1 kΩ one (C25726) is an **extended** part (one $3 fee); the 10 kΩ one (C25725) is fee-free.
9. **Battery clip MY-LR44-02** is surface-mount: three legs (pads 2.2 × 0.8 mm at 6.45 mm from the cell
   centre: top, bottom and one side), the fourth side is open and the cell slides in from there. The cell's
   negative face presses on a bare 6 × 6 mm board pad. Clip body 12.5 mm, 5.4 mm high. Each clip needs its
   open side facing a board edge. Land pattern (drawn in `gen_footprints.py`): origin at the cell centre,
   legs at −Y, +Y and −X (pads 2.6 × 1.4 mm centred 6.55 mm out, enlarged for hand soldering), open side
   +X, 6 mm round centre pad. Courtyard 14.3 × 15 mm.
10. **Switch SKRTLAE010:** the stock KiCad footprint `SW_Push_1P1T-MP_NO_Horizontal_Alps_SKRTLAE010` is
   used as is. Its pads: `1` (both outer terminals, common), `2` (centre terminal, the contact), `MP`
   (both frame tabs); two 0.9 mm unplated guide-boss holes on the footprint's X axis; no copper allowed in
   the 2 × 1.2 mm area under the body (x ±1.0, y +0.3..+1.5 in footprint coordinates). The plunger points
   to footprint +Y and its tip is 2.05 mm from the hole line; the frame pads end at +1.5. So the board
   edge belongs at about +1.8 from the hole line (copper 0.3 mm from the edge), leaving the plunger
   0.25 mm proud; an enclosure button has to press it.
11. **3D models:** the installed KiCad library has no STEP for the VQFN-20 or the switch, and the drawn
   X2-DFN2010-8 has none, so those show without bodies in 3D until models are added to
   `Hyperplex.3dshapes`.

## Electrical design (what the schematic contains)

Nets: `VBAT` (cell +, MCU supply), `GND` (cell −, the only ground), `VLOGIC` (VBAT switched by Q31: gates,
detectors), `LED_K` (all LED cathodes, switched to GND by Q32), `PA1`..`PA6` (MCU pins), `X1`..`X6`
(crossplex nodes behind the 1 kΩ pin resistors), `Lxy` (active-high detector output for current from Xx
to Xy, 30 nets), `nPWR_EN` (low = logic on), `LED_EN`, `UPDI`, `BTN`, `TOSC1`, `TOSC2`.

- **MCU** U121 ATtiny1616-MNR (QFN-20): pin 19 PA0 = UPDI; pins 20, 1, 2, 5, 6, 7 = PA1..PA6; pin 14 PB0
  = LED_EN (TCA0 PWM); pin 13 PB1 = nPWR_EN; pin 12 PB2 = TOSC2; pin 11 PB3 = TOSC1; pin 17 PC2 = button;
  PA7, PB4, PB5, PC0, PC1, PC3 unconnected; pin 4 VDD; pins 3 and 21 (pad) GND. 100 nF (C32) + 10 µF
  (C33) on VDD.
- **Crystal** Y1 Q13FC13500002 (C48615, 7 pF) between TOSC1 and TOSC2, 10 pF (C35, C36) from each to GND.
- **Button** SW1: terminal 2 to PC2; terminals 1 and both frame pads to GND. Internal pull-up.
- **Programming** J1: three plated holes on a 2.54 mm pitch, 1 = UPDI, 2 = GND, 3 = VBAT (ground in the
  middle so a reversed plug cannot reverse the supply). Works with pogo pins, a held or soldered header and
  any serial-UPDI adapter (USB-serial + one resistor). Not populated.
- **Crossplex**: PAn → 1 kΩ (an element of RN16 / RN17) → Xn. Addressing as in the build plan: element
  (X; p, q) is set by X = H, p = L, q = L and cleared by X = L, p = H, q = H, the other pins Z.
- **Detector**, one per ordered pair (x, y): Q<i> (MMDT3946) + RN<i+17> (10 kΩ ×4), i = 1..30 in the
  order (1,2), (1,3) .. (6,5).
  NPN base on Xx, emitter on Xy. NPN collector → 5 kΩ (array elements 1 and 2 in parallel) → PNP base;
  PNP base → 10 kΩ (element 3) → VLOGIC; PNP emitter on VLOGIC; PNP collector = Lxy with 10 kΩ
  (element 4) to GND. See "Detector design" for the values.
- **Pixel n** (1..60): decoder U<n> and latch U<60+n>, both 74LVC2G00.
  Decoder: gate 1 (1, 2 → 7) = nS = NAND of the two lines that light the pixel; gate 2 (5, 6 → 3) = nR =
  NAND of the two lines that clear it. Latch: gate 1 (1 = nS, 2 = nQ → 7 = Q), gate 2 (5 = nR, 6 = Q →
  3 = nQ). Q (pads 7 + 6) → 1 kΩ array element → LED D<n> anode; cathode to LED_K. VCC = VLOGIC, pad 4 =
  GND. For group X and partner p: O = Lxp (X drives p), I = Lpx. O lines light, I lines clear
  (`design.swapped()` can turn a cell round; no cell uses it now).
- **Groups**: group X (1..6) holds the 10 elements (X; a, b) over its five partner pins. All six groups
  share one sheet file, instantiated six times. Which partner sits at which index, which pixel each cell
  drives and which array element each LED uses are tables in `scripts/design.py`, free to permute for
  routing. Every L line feeds 8 gate inputs. The firmware table is to be generated from the same file.
- **Display numbering**: pixels 1..60 row-major over the 12 LED columns (pixel 1 = top-left of the
  hours-tens digit, digit = column // 3); the gaps between digits are not columns.
- **Power**: six SR44 cells, three strings of two (BT1+BT2, BT3+BT4, BT5+BT6), no diodes.
  Q31 AO3401A (P-FET): source VBAT, drain VLOGIC, gate from nPWR_EN through R3 (100 kΩ) with C31 (100 nF)
  to VBAT; R1 (100 kΩ) pulls nPWR_EN up. 10 µF (C34) on VLOGIC. Q32 AO3400A: gate LED_EN with R2 (100 kΩ)
  to GND, source GND, drain LED_K. One 100 nF per four gate packages (C1..C30, five per group).

Reference designators: U1..U60 decoders, U61..U120 latches, U121 MCU; D1..D60; RN1..RN15 LED resistors
(pixel n uses RN((n−1)//4 + 1), element (n−1) % 4 + 1), RN16 (X1..X4) and RN17 (X5, X6; elements 3 and 4
spare) pin resistors, RN18..RN47 detector arrays; Q1..Q30 detector pairs, Q31 logic switch, Q32 LED
switch; R1..R3 100 kΩ; C1..C30 gate decoupling, C31 soft start, C32 100 nF MCU, C33 10 µF VBAT, C34 10 µF
VLOGIC, C35 / C36 crystal; Y1, SW1, BT1..BT6, J1.

### Detector design (first-order numbers from `design.operating_point`, to be confirmed on the bench)

- **Why a string is one junction.** A command drives X one way and two partners the other, through
  1 kΩ each. The driven junctions clamp the voltage between the driven nodes to one base-emitter drop,
  about 0.7 V at these currents.
- **Pin resistors: 1 kΩ.** String current I ≈ (VBAT − 0.7 V − drop of the collector current in the pin
  resistor) / (3 × 1 kΩ): 0.50 mA at 2.4 V, 0.68 mA at 3.0 V; the shared pin carries about 1.2 to 1.6 mA.
  The opto design needed 1.8 mA per emitter for its transfer ratio; a transistor needs only enough base
  current to saturate at 0.1 to 0.3 mA of collector current, so the resistor does not have to follow the
  old current (that would be 330 Ω). 1 kΩ comes from the LED resistor array, so it adds no part type.
- **Clear commands set the values.** In a set command the NPN's emitter is on a partner node, one third
  of the way up: 0.70 V at VBAT = 2.4 V. In a clear command the emitter is on X, which carries both
  strings: two thirds of the way up, 1.20 V at 2.4 V. That leaves only VBAT − 1.2 − 0.1 (NPN saturated)
  − 0.62 (PNP base-emitter) ≈ 0.5 V for the resistor between collector and base. With equal 10 kΩ
  resistors the PNP would not turn on at all below about 2.7 V. Hence 5 kΩ to the base (two elements in
  parallel) against 10 kΩ from base to VLOGIC:

  | VBAT | command | string mA | PNP base µA | PNP forced gain (10 kΩ load) |
  |---|---|---|---|---|
  | 3.0 | set / clear | 0.68 | 205 / 70 | 1.4 / 4.2 |
  | 2.4 | set / clear | 0.50 | 134 / 34 | 1.7 / 6.7 |
  | 2.2 | set / clear | 0.44 | 111 / 23 | 1.9 / 9.2 |
  | 2.0 | set / clear | 0.38 | 87 / 11 | 2.2 / 17 |

  The 3906's gain is 60 or more at these currents, so it works down to about 2.0 V on paper.
- **Sneak currents (no series diode).** A floating pin sits between the driven nodes, so each junction
  of a two-junction sneak path sees about half of 0.7 V. A 3904 at 0.35 V conducts about 10 nA of
  collector current at 25 °C and about 0.5 µA at 85 °C (estimated from a saturation current of 1e-14 A,
  not measured). The PNP needs about 60 µA through the 10 kΩ base resistor before it turns on. So the
  base-to-VLOGIC resistor is what makes the margin: over 100 times at 85 °C. A series diode would have
  roughly squared that; it is left out as the person decided.
- **Timing.** Hold a command about 100 µs as before. Between commands drive **all six pins low** for the
  dead time instead of leaving them floating: that discharges the saturated junctions through the pin
  resistors, so no L line is still high when the next command starts (a lingering L line plus a new one
  could address a third pixel). Tune on the bench. A full write of 60 elements takes about 12 ms.
- **Power sequencing.** Pins low before nPWR_EN goes high (logic off): a pin held high with VLOGIC off
  feeds VLOGIC through the NPN's base-collector junction and 15 kΩ. After switching VLOGIC on, write all
  60 latches before enabling LED_EN: they wake up in a random state.

## Parts (extended and unusual parts checked in stock 14 Nov 2026)

| Part | Fab # | Type | Qty | In stock | Unit | Line |
|---|---|---|---|---|---|---|
| 74LVC2G00HD4-7 dual NAND, X2-DFN2010-8 | C842639 | extended | 120 | 889 | $0.139 | $16.63 |
| MMDT3946-7-F NPN + PNP, SOT-363 | C151354 | extended | 30 | 9,514 | $0.078 | $2.33 |
| ATTINY1616-MNR QFN-20 | C507118 | extended | 1 | 10,135 | $1.245 | $1.25 |
| Q13FC13500002 32.768 kHz 7 pF | C48615 | extended | 1 | 26,416 | $0.197 | $0.20 |
| SKRTLAE010 side-push switch | C110293 | extended | 1 | 43,559 | $0.144 | $0.14 |
| 4D02WGJ0102TCE 1 kΩ ×4 array | C25726 | extended | 17 | 91,731 | $0.005 | $0.09 |
| 4D02WGJ0103TCE 10 kΩ ×4 array | C25725 | preferred, no fee | 30 | 83,489 | $0.006 | $0.19 |
| KT-0603R red LED 0603 | C2286 | basic | 60 | | $0.008 | $0.46 |
| 0402WGF1003TCE 100 kΩ | C25741 | basic | 3 | | < $0.01 | $0.01 |
| CL05B104KO5NNNC 100 nF 0402 | C1525 | basic | 32 | | < $0.01 | $0.07 |
| CL10A106KP8NNNC 10 µF 0603 | C19702 | basic | 2 | | $0.01 | $0.02 |
| CL05C100JB5NNNC 10 pF C0G 0402 | C32949 | basic | 2 | | < $0.01 | $0.01 |
| AO3400A N-FET SOT-23 | C20917 | basic | 1 | | $0.079 | $0.08 |
| AO3401A P-FET SOT-23 | C15127 | basic | 1 | | $0.081 | $0.08 |
| MY-LR44-02 battery clip (back, hand-soldered, bought separately) | C2902345 | extended, not assembled | 6 | 8,415 | $0.144 | $0.86 |

**Cost per board:** assembled parts about **$21.6** (one board's quantities; the gates drop to $0.12 at 150
pieces), clips $0.86, extended-part fees **$18** (six types on the assembled side at $3: gates, transistor
pairs, MCU, crystal, switch, 1 kΩ arrays), plus the assembly setup fee (about $8 in the build plan), the
bare boards and the placement charges, which the order quote gives. 301 parts are placed (14 lines).
The 100-pixel opto design was about $35 in parts with the same $18 in fees and 401 placements.

Ways to drop a fee, each −$3:
- 1 kΩ arrays → 66 basic 0402 1 kΩ (C11702): more placements and about 100 mm² more board.
- Transistor pairs → 30 basic MMBT3904 (C20526) + 30 basic MMBT3906 in SOT-23: about 350 mm² more board.
- Crystal → the basic 12.5 pF Q13FC13500004 (C32346), if it passes the start-up test (build plan).

Notes: the gate has 889 in stock, seven boards' worth: order before it runs low, or it becomes the
blocker. A cheaper second source for the pair is MMDT3946DW (CBI, C2828436, $0.026, 26,325 in stock,
also extended); its datasheet has not been checked for the pinout. Symbol fields carry `MPN`,
`Manufacturer` and `LCSC`.

## Schematic generation

`scripts/design.py` is the single source of truth (pure data and small functions, no drawing).
`scripts/gen_schematic.py` draws from it and writes:

- `Hyperplex.kicad_sch` (root, A2): boxes "MCU, clock, button, UPDI", "Power", "Crossplex detectors"
  (6 rows by base pin × 5 columns), "Pixel groups" (six sheet symbols).
- `pixels10.kicad_sch` (A2, 10 cells, six instances). Sheet pins O1..O5 and I1..I5. An LED resistor is
  one element of an array, and the same cell uses a different element in each group: the symbol's unit
  is set per sheet instance.
- `Hyperplex.kicad_sym` (every symbol used, copied from the stock libraries: 74LVC2G00, MMDT3946 with
  pins renamed E / B / C, R_Pack04_Split, AO3400A, AO3401A, the passives, the VBAT and VLOGIC power
  symbols, plus the MCU, switch and UPDI pads drawn as boxes) and `sym-lib-table`.

Conventions: 1.27 mm grid, labels 1.27 mm, power symbols for VBAT / VLOGIC / GND, passives use the small
symbols, values written with units (1kR, 100nF). Deterministic UUIDs so regenerating gives small diffs.

Verification (do all three after every regeneration):
1. `kicad-cli sch export netlist` and compare every net's pin set with the netlist `design.py` computes
   independently of the drawing.
2. `kicad-cli sch erc`.
3. `kicad-cli sch export svg`, convert to PNG with PyMuPDF, look at each block for overlaps.
Then `viewer_show` the root schematic.

## Board plan (60-pixel design: estimate only, nothing generated)

Constraints: assembled parts on the front only; six clips, the UPDI holes and nothing else on the back;
4 layers, 1.6 mm; tracks and gaps 0.127 mm; vias 0.3 mm hole in 0.45 mm pad (no extra cost); copper
0.3 mm from the edge; 4 mm keyring hole in a corner with 2 mm copper keep-out.

### Size estimate: about 50 × 68 mm (3,400 mm²)

The 100-pixel opto board came out near 96 × 70 mm (6,720 mm²); the build plan had hoped for 86 × 48.
This is an estimate from part areas and a floorplan sketch, not from a placed board. The last estimate
grew by about 60 % when it was worked out in detail, so treat ±10 mm in height as open until
`gen_board.py` has placed it.

| Block | Each, with its routing | Qty | Area |
|---|---|---|---|
| LED panel, 3.0 mm pitch, 2-column gap between hours and minutes | | | 46 × 14.5 = 670 mm² |
| Latch cell: decoder + latch (2.2 × 1.6 mm courtyards), about 8 vias | 3.2 × 5.0 mm | 60 | 960 mm² |
| Bus bundle between two rows of five cells: 10 L tracks with vias on a 0.42 mm pitch | 16 × 4.8 mm | 6 | 460 mm² |
| Detector: SOT-363 + array + 5 vias | about 17 mm² | 30 | 510 mm² |
| LED and pin resistor arrays | about 5 mm² | 17 | 85 mm² |
| 100 nF caps | 1.5 mm² | 32 | 50 mm² |
| MCU, crystal, FETs, switch, 10 µF, UPDI holes | | | 150 mm² |
| Keyring hole and keep-out | | | 60 mm² |
| L and X lines between detectors and groups | | | 200 to 350 mm² |
| Sum | | | 3,150 to 3,300 mm² |

Floorplan sketch (front, 50 mm wide, top to bottom): margin 1; panel 14.5; LED resistor arrays and feed
fan-in 4; three group blocks side by side (each 16 × 14.8: two rows of five cells facing a 10-track
bundle) 14.8; detector band 11; three more group blocks 14.8; MCU, FETs, button and UPDI band 5;
margin 1: about 66 mm, 68 with the keyring corner.

What sets each dimension:
- **Width 50 mm:** the panel (46 mm) and, on the back, three clips side by side (3 × 15 mm courtyards).
  The six clips sit in a 3 × 2 grid of about 45 × 30 mm, each row's open side facing its long edge.
- **Height:** the logic. Vias, not packages, set the latch cell: 4 bus taps, supply and ground for two
  packages, and the LED feed.
- **Narrower panel option:** LEDs upright on a 2.0 mm column pitch and 3.0 mm row pitch make the panel
  31 × 14.5 mm with tall, narrow digits. It would not shrink the board, because the clips and the group
  blocks hold the width at about 48 mm.

Thickness: the 3 mm grid mask was sized to clear the SOP-16 optos (about 2 mm). The tallest logic
part is now about 1.1 mm (SOT-23, SOT-363); check the switch's height, then the mask can probably be
about 1 mm thinner. With 1.6 mm board: about 11.6 mm instead of 12.6.

### Facts for the cell layout

- 74LVC2G00 lands: 0.3 × 0.6 mm at x = ±0.25, ±0.75, y = ±0.4 (pad 1 at −0.75, +0.4; pad 8 at −0.75,
  −0.4). Courtyard ±1.1 × ±0.8. Nothing routes between the rows.
- Latch package: Q joins pads 7 and 6, nQ joins pads 3 and 2: two bridges between neighbouring pads on
  F.Cu, no vias. nS enters on pad 1, nR on pad 5 (opposite corners).
- Decoder package: inputs on pads 1, 2 (one side) and 5, 6 (other side), outputs 7 (nS) and 3 (nR).
  Turning the latch 180° beside the decoder puts its pad 5 next to the decoder's pad 3 side.
- Detector: pads 6 (NPN collector), 5 (PNP base) and 4 (PNP emitter, VLOGIC) are on one side of the
  SOT-363, in that order, so the array sits along that side; pads 1 (to Xy), 2 (from Xx) and 3 (L out)
  are on the other.
- The array element assignments (`DET_RC`, `DET_RBE`, `DET_RPD`, `LED_RES`, `PIN_RES`) and the L-line
  order on the decoder inputs are free to permute in `design.py` for routing; regenerate and re-check
  the schematic after any change.

### Carried over from the 100-pixel board plan (still valid)

- A via beside a track on the neighbouring lane needs 0.42 mm centre to centre (0.225 + 0.127 + 0.064).
- Layers: F.Cu parts, cell-internal tracks and stubs; In1.Cu bus bundles and supply rails; In2.Cu LED
  feeds and the lines between blocks; B.Cu clips, their wiring and the X lines. No zones required.
- No via may sit inside a clip pad (centre pad radius 3.43 mm with clearance, and the three legs).
- Group block structure: two facing rows of cells with the group's bus bundle between them on In1, one
  via per tap; LED feeds leave on In2 lanes over the cells.

### How it is built

`scripts/gen_board.py` writes `Hyperplex.kicad_pcb` from `design.py` (footprints from `Hyperplex.pretty`,
nets from `design.netlist()`), in stages that each save the canonical board: 1 outline + placement,
2 cell-internal routing, bundles, rails, 3 panel, resistor arrays and feeds, 4 detectors and the lines
between blocks, 5 MCU group, power, clips. `scripts/check_board.py` runs
`kicad-cli pcb drc --schematic-parity` and renders layers to PNG. After every stage: DRC, look at the
renders, commit. Then measure the outline and smallest hole and write `Hyperplex.fab.json`.

## Risks to check on the first board

1. **Sneak margin without series diodes**: confirm no wrong pixel changes over the whole battery range
   and when warm (see "Detector design").
2. **Clear commands at low battery**: confirm every L line reaches a solid high at 2.4 V and below.
3. **Slow L-line edges into LVC gates.** An L line falls through its 10 kΩ pull-down and about 50 pF:
   around 0.5 µs, far slower than the 10 to 20 ns/V the datasheet recommends. The part has
   Schmitt-action inputs, and a decoder that chatters only repeats a command that was really sent, so
   the latch still lands right; watch for extra supply current or oscillation while writing.
4. **Dead time**: find the shortest all-low time between commands that never leaves an L line high.
5. **Crystal start-up** (build plan): AN2648's negative-resistance test with the 7 pF crystal.
6. **Parallel cell strings** (build plan): swap all six cells together.

## Open questions for the person

- **Pixel pitch.** 3.0 mm square (panel 46 × 14.5 mm, one empty column between digits and two between
  hours and minutes), or the narrow 2.0 × 3.0 mm option?
- **Board size.** About 50 × 68 mm is the estimate. Go ahead and build the board generator on that?
- **Fees.** Six extended types, $18. Drop any of them (list under "Parts")?
- OK with 1.6 mm HASL green (cheapest) instead of the plan's 0.8 mm ENIG? ENIG is the safer finish for
  120 leadless 0.5 mm-pitch packages.
- Reorganize the repository into `boards/hyperplex/`, `mech/`, `extra/`, `mfg/`?
- Optional: reverse-polarity protection. Not added; a cell put in backwards in one string would still
  fight the other strings, so the silkscreen must mark polarity.
