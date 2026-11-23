# Hyperplex purchase review for two assembled boards

**Ready for fabrication and top-side assembly.** The release uses PCB revision `4f2603d` and the quad Schmitt NAND circuit. Select two assembled boards. The BOM and placements describe one board.

| Upload | Contents |
| --- | --- |
| [Gerbers and drills](../mfg/quad-nand/Hyperplex-Gerbers.zip) | Four copper layers, two mask layers, two paste layers, two silkscreen layers, routed profile, separate plated and non-plated drills and the Gerber job file |
| [Assembly BOM](../mfg/quad-nand/Hyperplex-BOM.csv) | 17 manufacturer part numbers with the fab’s stock codes |
| [Pick-and-place positions](../mfg/quad-nand/Hyperplex-CPL.csv) | 247 top-side placements per board, in millimetres and degrees |

The closed board outline measures **80 × 76 mm**. The build calls for four-layer FR-4, 1.6 mm thickness, 1 oz copper, green solder mask and standard tin-lead HASL. The smallest plated drill is 0.30 mm. The release job file takes the finish from the [fabrication settings](../Hyperplex.fab.json) and the dimensions from the profile centreline. A fresh raw KiCad export includes the outline stroke in its dimensions and leaves the finish unspecified.

## Verification

- KiCad reported zero design-rule violations, zero missing connections, zero schematic-to-board mismatches and zero electrical-rule violations on the seven schematic sheets.
- An independent geometry check of all four Gerber copper layers, including filled zones and plated vias, found zero shorts and zero opens across all 426 nets. Every one of the 1,647 electrical pads matched the schematic netlist.
- Each fitted pad had a stencil opening. The footprint and rotation checks matched all 247 placements to the fab’s part data. Both masks had at least 0.10 mm of web between openings. The printed legends used 0.15 mm strokes and cleared mask openings by at least 0.15 mm. The outline and plotted layers passed visual review. The bottom paste layer is empty for one-sided assembly.
- The 14 archived files matched the individual fabrication outputs byte for byte. The ZIP passed its integrity check. Its SHA-256 is `abe1fc2aa6404810a77ba045a3a337e542949fd575c4929ed0230fbffced22c6`.

## Parts and commissioning

The fab’s November 22 catalog had sufficient stock of all 17 BOM lines for 494 total placements. Live stock for the TI SN74HCS00DYYR was 260 against 120 required. At the two-board quantity, catalog components total **$26.73**, including **$17.38** for the NANDs. These estimates exclude fabrication, assembly, loading fees, shipping and tax. Eight extended part numbers remain. The earlier cost comparison estimated about $63 in direct component savings from using one quad Schmitt NAND per pixel. No further quality-equivalent substitution worth more than $10 across the two boards was verified.

The assembled MCU requires programming through J1. Clock addressing and display frames were checked in software. Brightness, crystal startup and timekeeping accuracy still require an assembled board. [Firmware image](../firmware/Hyperplex.hex) · [Programming and first power-up](../firmware/README.md) · [Functional review](functional-review.md)

The independent copper check above covers the filled-zone limitation flagged by the automated check. The 17-line catalog check also covers the three stock lookups the automated report skipped.

## Automated order checks

ok · scope order · 0 must change, 1 should, 11 notes

DRC: This KiCad build's DRC can miss a short inside a zone fill (fixed in Backplane KiCad bp.12.1); get a second opinion before ordering.

## Should

- **This KiCad build's DRC can miss a short inside a zone fill (fixed in Backplane KiCad bp.12.1); get a second opinion before ordering** (stockdrc) The check can leave real fill copper out, so a track of another net inside a filled zone passes it; the copper and Gerbers are right, only the check is wrong. Fix: Install stock KiCad 10.0 (its kicad-cli) for the review's second opinion, or update Backplane KiCad to bp.12.1 or later.

## Notes

- **Board setup minimum min_text_height is 0.8 mm, the fab's is 1.0 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-22. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **Board setup minimum min_text_thickness is 0.08 mm, the fab's is 0.15 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-22. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **The narrowest track, 0.09 mm meets the fab's 0.09 mm, under the recommended 0.127 mm** (fab: /L23) Not a must-change. Source of the fab's limit: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-22. Fix: Widen it where there is room.
- **Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q12, Q13, Q14, Q15, Q16, Q17, Q18, Q19, Q20, Q21, Q22, Q23, Q24, Q25, Q26, Q27, Q28, Q29, Q30 (MMDT3946-7-F) is an extended part of the fab's stock** (bom: Q1, Q2, Q3, Q4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **RN1, RN2, RN3, RN4, RN5, RN6, RN7, RN8, RN9, RN10, RN11, RN12, RN13, RN14, RN15, RN16, RN17 (4D02WGJ0102TCE) is an extended part of the fab's stock** (bom: RN1, RN2, RN3, RN4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **SW1 (SKRTLAE010) is an extended part of the fab's stock** (bom: SW1) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23, U24, U25, U26, U27, U28, U29, U30, U31, U32, U33, U34, U35, U36, U37, U38, U39, U40, U41, U42, U43, U44, U45, U46, U47, U48, U49, U50, U51, U52, U53, U54, U55, U56, U57, U58, U59, U60 (SN74HCS00DYYR): 260 in stock, under five builds' worth** (bom: U1, U2, U3, U4) 120 needed for this order. Checked 1795392852. Fix: Order soon, or choose an alternative with more stock.
- **U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23, U24, U25, U26, U27, U28, U29, U30, U31, U32, U33, U34, U35, U36, U37, U38, U39, U40, U41, U42, U43, U44, U45, U46, U47, U48, U49, U50, U51, U52, U53, U54, U55, U56, U57, U58, U59, U60 (SN74HCS00DYYR) is an extended part of the fab's stock** (bom: U1, U2, U3, U4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U121 (ATTINY1616-MNR) is an extended part of the fab's stock** (bom: U121) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U122 (AP2210N-3.3TRG1) is an extended part of the fab's stock** (bom: U122) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **Y1 (Q13FC13500002) is an extended part of the fab's stock** (bom: Y1) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).

## Agent-judged (datasheets)

Checked: C1, C2, C3, C4, C5, C6, C7, C8, C9, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C30, C31, C32, C33, C34, C35, C36, C37, C38, D1, D2, D3, D4, D5, D6, D7, D8, D9, D10, D11, D12, D13, D14, D15, D16, D17, D18, D19, D20, D21, D22, D23, D24, D25, D26, D27, D28, D29, D30, D31, D32, D33, D34, D35, D36, D37, D38, D39, D40, D41, D42, D43, D44, D45, D46, D47, D48, D49, D50, D51, D52, D53, D54, D55, D56, D57, D58, D59, D60, J2, Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q12, Q13, Q14, Q15, Q16, Q17, Q18, Q19, Q20, Q21, Q22, Q23, Q24, Q25, Q26, Q27, Q28, Q29, Q30, Q31, Q32, R1, R2, R3, R4, R5, RN1, RN2, RN3, RN4, RN5, RN6, RN7, RN8, RN9, RN10, RN11, RN12, RN13, RN14, RN15, RN16, RN17, RN18, RN19, RN20, RN21, RN22, RN23, RN24, RN25, RN26, RN27, RN28, RN29, RN30, RN31, RN32, RN33, RN34, RN35, RN36, RN37, RN38, RN39, RN40, RN41, RN42, RN43, RN44, RN45, RN46, RN47, SW1, U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23, U24, U25, U26, U27, U28, U29, U30, U31, U32, U33, U34, U35, U36, U37, U38, U39, U40, U41, U42, U43, U44, U45, U46, U47, U48, U49, U50, U51, U52, U53, U54, U55, U56, U57, U58, U59, U60, U121, U122, Y1. Not checked: none.


## Not checked

- BOM stock: 3 lines not checked (no lookup key or no answer)

## The reviewer's notes

Ready for two top-side assemblies. PCB 4f2603d passed DRC, ERC and schematic parity. The final four-layer Gerbers have zero opens and zero shorts on 426 nets. All 247 placements and 17 BOM lines were verified.
