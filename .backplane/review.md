# Hyperplex purchase review for two assemblies

**Hold fabrication.** The 80 by 76 mm board in commit `ea8f0f7` has 44 open connections across 34 signal nets. Both KiCad and an independent check of the four plotted copper layers found the same count. The remaining connections include display resistor arrays and detector inputs.

KiCad reported zero other design-rule findings and zero schematic parity errors. The four copper plots showed zero shorts, including the filled zones. The power nets are connected. All seven schematic sheets passed electrical rules checks. All 1,647 electrical pads matched the schematic netlist in the placement audit. The outline is closed, and the smallest plated drill is 0.30 mm.

The [assembly BOM](../mfg/quad-nand/Hyperplex-BOM.csv) lists 17 part numbers. The [placement file](../mfg/quad-nand/Hyperplex-CPL.csv) lists all 247 fitted top-side parts per board. The previous assembly review checked land patterns, rotations, paste, solder-mask webs and silkscreen. The November 20 stock check covered both assemblies. The 120 quad NAND packages totaled $17.38 at the listed quantity price, and the remaining 16 lines totaled $9.35 before assembly fees.

The November 19 fabrication archive belongs to an earlier circuit revision. Release new Gerbers and drills after the saved design and its manufacturing plots both pass connectivity checks.

# Automated design checks

ok · scope save · 0 must change, 1 should, 11 notes

DRC: This KiCad build's DRC can miss a short inside a zone fill (fixed in Backplane KiCad bp.12.1); get a second opinion before ordering.

## Should

- **This KiCad build's DRC can miss a short inside a zone fill (fixed in Backplane KiCad bp.12.1); get a second opinion before ordering** (stockdrc) The check can leave real fill copper out, so a track of another net inside a filled zone passes it; the copper and Gerbers are right, only the check is wrong. Fix: Install stock KiCad 10.0 (its kicad-cli) for the review's second opinion, or update Backplane KiCad to bp.12.1 or later.

## Notes

- **Board setup minimum min_text_height is 0.8 mm, the fab's is 1.0 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-21. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **Board setup minimum min_text_thickness is 0.08 mm, the fab's is 0.15 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-21. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **The narrowest track, 0.0937 mm meets the fab's 0.09 mm, under the recommended 0.127 mm** (fab: Net-(RN5B-R2.1)) Not a must-change. Source of the fab's limit: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-21. Fix: Widen it where there is room.
- **Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q12, Q13, Q14, Q15, Q16, Q17, Q18, Q19, Q20, Q21, Q22, Q23, Q24, Q25, Q26, Q27, Q28, Q29, Q30 (MMDT3946-7-F) is an extended part of the fab's stock** (bom: Q1, Q2, Q3, Q4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **RN1, RN2, RN3, RN4, RN5, RN6, RN7, RN8, RN9, RN10, RN11, RN12, RN13, RN14, RN15, RN16, RN17 (4D02WGJ0102TCE) is an extended part of the fab's stock** (bom: RN1, RN2, RN3, RN4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **SW1 (SKRTLAE010) is an extended part of the fab's stock** (bom: SW1) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23, U24, U25, U26, U27, U28, U29, U30, U31, U32, U33, U34, U35, U36, U37, U38, U39, U40, U41, U42, U43, U44, U45, U46, U47, U48, U49, U50, U51, U52, U53, U54, U55, U56, U57, U58, U59, U60 (SN74HCS00DYYR): 260 in stock, under five builds' worth** (bom: U1, U2, U3, U4) 120 needed for this order. Checked 1795306659. Fix: Order soon, or choose an alternative with more stock.
- **U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23, U24, U25, U26, U27, U28, U29, U30, U31, U32, U33, U34, U35, U36, U37, U38, U39, U40, U41, U42, U43, U44, U45, U46, U47, U48, U49, U50, U51, U52, U53, U54, U55, U56, U57, U58, U59, U60 (SN74HCS00DYYR) is an extended part of the fab's stock** (bom: U1, U2, U3, U4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U121 (ATTINY1616-MNR) is an extended part of the fab's stock** (bom: U121) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U122 (AP2210N-3.3TRG1) is an extended part of the fab's stock** (bom: U122) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **Y1 (Q13FC13500002) is an extended part of the fab's stock** (bom: Y1) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).

## Not checked

- Outputs against the board: a fresh export compared with mfg/ (on demand and before an order, not on save)
- BOM stock: 2 lines not checked (no lookup key or no answer)
- DRC and ERC: run beside the design (the Checks panel); a full review waits for them fresh
- Stock DRC (second opinion): on demand and before an order
- Agent-judged checks (datasheets against footprints): on demand and before an order

## The reviewer's notes

Hold fabrication of both assemblies. KiCad and the four plotted copper layers agree on 44 remaining signal connections at ea8f0f7.
