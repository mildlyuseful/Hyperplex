# Hyperplex quad NAND purchase review

**Hold the order for this revision.** The saved board measures 80 × 76 mm and uses one SN74HCS00DYYR per pixel. The pixel routing is being rebuilt on the larger layout. The Gerbers in `mfg/2026-11-19/` belong to the earlier two-chip design.

The schematic has 247 fitted components per board and passes ERC. All 120 firmware addresses match its physical pinout. The fab's stock on November 20 covered all 17 BOM lines for two assemblies. It showed 260 TI quad NANDs available for the 120 required, at $17.38 for both boards. The other 16 lines total $9.35 at the listed quantity breaks. The earlier comparison estimated about $62.56 in direct parts savings from the single-package pixel design. No further quality-equivalent substitutions saving over $10, including assembly loading fees, have been verified.


# Design review

ok · scope order · 0 must change, 2 should, 10 notes

DRC: This KiCad build's DRC can miss a short inside a zone fill (fixed in Backplane KiCad bp.12.1); get a second opinion before ordering.

## Should

- **This KiCad build's DRC can miss a short inside a zone fill (fixed in Backplane KiCad bp.12.1); get a second opinion before ordering** (stockdrc) The check can leave real fill copper out, so a track of another net inside a filled zone passes it; the copper and Gerbers are right, only the check is wrong. Fix: Install stock KiCad 10.0 (its kicad-cli) for the review's second opinion, or update Backplane KiCad to bp.12.1 or later.
- **The outputs in mfg\2026-11-19 are older than the board: B_Cu, B_Mask, F_Cu, F_Mask, In1_Cu, In2_Cu differ** (outputs: mfg\2026-11-19) A fresh export of the saved board draws these layers differently. Fix: Export the Gerbers and drill files again from the saved board (a buy thread exports fresh ones when it orders).

## Notes

- **Board setup minimum min_text_height is 0.8 mm, the fab's is 1.0 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-20. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **Board setup minimum min_text_thickness is 0.08 mm, the fab's is 0.15 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-20. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **The narrowest track, 0.125 mm meets the fab's 0.09 mm, under the recommended 0.127 mm** (fab: /VBUS) Not a must-change. Source of the fab's limit: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-20. Fix: Widen it where there is room.
- **J2 (TYPE-C 6P) is an extended part of the fab's stock** (bom: J2) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q12, Q13, Q14, Q15, Q16, Q17, Q18, Q19, Q20, Q21, Q22, Q23, Q24, Q25, Q26, Q27, Q28, Q29, Q30 (MMDT3946-7-F) is an extended part of the fab's stock** (bom: Q1, Q2, Q3, Q4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **RN1, RN2, RN3, RN4, RN5, RN6, RN7, RN8, RN9, RN10, RN11, RN12, RN13, RN14, RN15, RN16, RN17 (4D02WGJ0102TCE) is an extended part of the fab's stock** (bom: RN1, RN2, RN3, RN4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **SW1 (SKRTLAE010) is an extended part of the fab's stock** (bom: SW1) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U121 (ATTINY1616-MNR) is an extended part of the fab's stock** (bom: U121) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U122 (AP2210N-3.3TRG1) is an extended part of the fab's stock** (bom: U122) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **Y1 (Q13FC13500002) is an extended part of the fab's stock** (bom: Y1) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).

## Not checked

- BOM stock: lookup pending for U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23, U24, U25, U26, U27, U28, U29, U30, U31, U32, U33, U34, U35, U36, U37, U38, U39, U40, U41, U42, U43, U44, U45, U46, U47, U48, U49, U50, U51, U52, U53, U54, U55, U56, U57, U58, U59, U60

## The reviewer's notes

Quad NAND revision in progress for two assemblies. Routing and final manufacturing-file checks are pending.
