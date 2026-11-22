# Hyperplex purchase review for two assemblies

**Hold fabrication.** The 80 by 76 mm board at `01199c5` has 12 open connections across 11 signal nets. KiCad and a fresh independent check of all four plotted copper layers agree. The plots showed zero shorts, including in the filled planes. KiCad reported zero other design-rule findings and zero schematic mismatches.

The remaining connections are on X2, X3, X6, L13, L14, L26, L34, L61 and the fourth resistors of RN4, RN11 and RN14. L26 has two opens. All power nets are connected. The remaining low-current lines use a 0.11 mm nominal trace, 0.11 mm clearance and the existing 0.45 mm via with a 0.30 mm drill.

All seven schematic sheets passed electrical rules checks. The assembly audit matched all 1,647 electrical pads to the schematic and checked the fitted land patterns, rotations, stencil, solder-mask webs and silkscreen. The outline is closed. All 247 fitted parts are on top.

The [assembly BOM](../mfg/quad-nand/Hyperplex-BOM.csv) lists 17 part numbers. The [placement file](../mfg/quad-nand/Hyperplex-CPL.csv) lists 247 placements per board. The fab's November 21 catalog showed enough of all 17 parts for two assemblies. A November 22 live check showed 260 quad NAND packages available for the 120 required. Listed component prices totaled $26.73 for both boards, including $17.38 for the NAND packages. Assembly, fabrication, shipping and taxes are additional.

The November 19 fabrication files are for a superseded circuit. The fabrication release for this board is pending connectivity verification.

The automated order report below lists 39 DRC findings from an earlier board revision. The fresh native DRC and plated-copper checks above apply to `01199c5`.

# Automated order checks

issues · scope order · 39 must change, 2 should, 12 notes

DRC: This KiCad build's DRC can miss a short inside a zone fill (fixed in Backplane KiCad bp.12.1); get a second opinion before ordering.

## Must change

- **Missing connection between items** (drc: /L23, Q7) Track [/L23] on In1.Cu, length 12.7213 mm; Pad 3 [/L23] of Q7 on F.Cu Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L12, /L12) Track [/L12] on F.Cu, length 0.8225 mm; Track [/L12] on F.Cu, length 0.2125 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /X1, /X1) Track [/X1] on F.Cu, length 0.2350 mm; Track [/X1] on F.Cu, length 0.9147 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /X3, /X3) Track [/X3] on F.Cu, length 0.2500 mm; Track [/X3] on F.Cu, length 0.7553 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L31, /L31) Track [/L31] on F.Cu, length 0.7794 mm; Track [/L31] on F.Cu, length 0.8225 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U35, /L31) Pad 1 [/L31] of U35 on F.Cu; Track [/L31] on F.Cu, length 0.3323 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: RN16, /X2) Pad 7 [/X2] of RN16 on F.Cu; Track [/X2] on F.Cu, length 0.5589 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: RN17, /X6) Pad 7 [/X6] of RN17 on F.Cu; Track [/X6] on F.Cu, length 2.9812 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L43, /L43) Track [/L43] on F.Cu, length 4.2000 mm; Track [/L43] on F.Cu, length 0.5933 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L43, /L43) Track [/L43] on F.Cu, length 0.1175 mm; Track [/L43] on F.Cu, length 4.9350 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U12, /L46) Pad 4 [/L46] of U12 on F.Cu; Track [/L46] on In2.Cu, length 0.8755 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L34, /L34) Track [/L34] on F.Cu, length 0.8225 mm; Track [/L34] on F.Cu, length 0.2616 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U4, /L64) Pad 5 [/L64] of U4 on F.Cu; Track [/L64] on F.Cu, length 8.2250 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U4, /L64) Pad 5 [/L64] of U4 on F.Cu; Track [/L64] on F.Cu, length 0.2800 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: Net-(RN4D-R4.1), Net-(RN4D-R4.1)) Track [Net-(RN4D-R4.1)] on F.Cu, length 0.6590 mm; Track [Net-(RN4D-R4.1)] on F.Cu, length 0.0560 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U34, /L26) Pad 4 [/L26] of U34 on F.Cu; Track [/L26] on In1.Cu, length 3.9881 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L26, U34) Track [/L26] on F.Cu, length 0.9263 mm; Pad 4 [/L26] of U34 on F.Cu Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L62, /L62) Track [/L62] on F.Cu, length 2.8249 mm; Track [/L62] on F.Cu, length 4.8189 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U31, /L62) Pad 5 [/L62] of U31 on F.Cu; Track [/L62] on F.Cu, length 0.7000 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U6, /L42) Pad 4 [/L42] of U6 on F.Cu; Track [/L42] on B.Cu, length 1.5275 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U6, /L24) Pad 1 [/L24] of U6 on F.Cu; Track [/L24] on F.Cu, length 0.6175 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U35, /L36) Pad 2 [/L36] of U35 on F.Cu; Track [/L36] on In2.Cu, length 2.3500 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U15, /L61) Pad 5 [/L61] of U15 on F.Cu; Track [/L61] on F.Cu, length 1.2925 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L61, /L61) Track [/L61] on F.Cu, length 1.2925 mm; Track [/L61] on F.Cu, length 0.1435 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U27, /L61) Pad 5 [/L61] of U27 on F.Cu; Track [/L61] on F.Cu, length 0.7000 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L13, /L13) Track [/L13] on F.Cu, length 4.2000 mm; Track [/L13] on F.Cu, length 0.5923 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L13, /L13) Track [/L13] on F.Cu, length 0.3967 mm; Track [/L13] on F.Cu, length 4.2000 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: RN9, Net-(RN9D-R4.1)) Pad 4 [Net-(RN9D-R4.1)] of RN9 on F.Cu; Track [Net-(RN9D-R4.1)] on F.Cu, length 0.0289 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: Net-(RN6D-R4.1), Net-(RN6D-R4.1)) Track [Net-(RN6D-R4.1)] on F.Cu, length 0.2943 mm; Track [Net-(RN6D-R4.1)] on F.Cu, length 0.6599 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U15, /L14) Pad 1 [/L14] of U15 on F.Cu; Track [/L14] on In1.Cu, length 0.1254 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: U15, /L16) Pad 2 [/L16] of U15 on F.Cu; Track [/L16] on F.Cu, length 0.5200 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L16, /L16) Track [/L16] on F.Cu, length 1.2162 mm; Track [/L16] on F.Cu, length 0.4819 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: /L16, /L16) Track [/L16] on F.Cu, length 0.8225 mm; Track [/L16] on F.Cu, length 0.7071 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: RN15, Net-(RN15D-R4.1)) Pad 4 [Net-(RN15D-R4.1)] of RN15 on F.Cu; Track [Net-(RN15D-R4.1)] on F.Cu, length 0.6688 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: RN14, Net-(RN14D-R4.1)) Pad 4 [Net-(RN14D-R4.1)] of RN14 on F.Cu; Track [Net-(RN14D-R4.1)] on F.Cu, length 0.0289 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: Net-(RN7D-R4.1), Net-(RN7D-R4.1)) Track [Net-(RN7D-R4.1)] on F.Cu, length 0.6366 mm; Track [Net-(RN7D-R4.1)] on F.Cu, length 0.0691 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: Net-(RN8D-R4.1), RN8) Track [Net-(RN8D-R4.1)] on F.Cu, length 0.6602 mm; Pad 4 [Net-(RN8D-R4.1)] of RN8 on F.Cu Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: RN11, Net-(RN11D-R4.1)) Pad 4 [Net-(RN11D-R4.1)] of RN11 on F.Cu; Track [Net-(RN11D-R4.1)] on F.Cu, length 0.6783 mm Fix: Route the missing connection (or refill the zones if a zone should join them).
- **Missing connection between items** (drc: RN10, Net-(RN10A-R1.1)) Pad 1 [Net-(RN10A-R1.1)] of RN10 on F.Cu; Track [Net-(RN10A-R1.1)] on F.Cu, length 1.9219 mm Fix: Route the missing connection (or refill the zones if a zone should join them).

## Should

- **This KiCad build's DRC can miss a short inside a zone fill (fixed in Backplane KiCad bp.12.1); get a second opinion before ordering** (stockdrc) The check can leave real fill copper out, so a track of another net inside a filled zone passes it; the copper and Gerbers are right, only the check is wrong. Fix: Install stock KiCad 10.0 (its kicad-cli) for the review's second opinion, or update Backplane KiCad to bp.12.1 or later.
- **The outputs in mfg\2026-11-19 are older than the board: B_Cu, B_Mask, Edge_Cuts, F_Cu, F_Mask, In1_Cu, In2_Cu differ** (outputs: mfg\2026-11-19) A fresh export of the saved board draws these layers differently. Fix: Export the Gerbers and drill files again from the saved board (a buy thread exports fresh ones when it orders).

## Notes

- **Board setup minimum min_text_height is 0.8 mm, the fab's is 1.0 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-21. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **Board setup minimum min_text_thickness is 0.08 mm, the fab's is 0.15 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-21. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **The narrowest track, 0.09 mm meets the fab's 0.09 mm, under the recommended 0.127 mm** (fab: /L23) Not a must-change. Source of the fab's limit: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-21. Fix: Widen it where there is room.
- **J2 (TYPE-C 6P) is an extended part of the fab's stock** (bom: J2) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q12, Q13, Q14, Q15, Q16, Q17, Q18, Q19, Q20, Q21, Q22, Q23, Q24, Q25, Q26, Q27, Q28, Q29, Q30 (MMDT3946-7-F) is an extended part of the fab's stock** (bom: Q1, Q2, Q3, Q4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **RN1, RN2, RN3, RN4, RN5, RN6, RN7, RN8, RN9, RN10, RN11, RN12, RN13, RN14, RN15, RN16, RN17 (4D02WGJ0102TCE) is an extended part of the fab's stock** (bom: RN1, RN2, RN3, RN4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **SW1 (SKRTLAE010) is an extended part of the fab's stock** (bom: SW1) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23, U24, U25, U26, U27, U28, U29, U30, U31, U32, U33, U34, U35, U36, U37, U38, U39, U40, U41, U42, U43, U44, U45, U46, U47, U48, U49, U50, U51, U52, U53, U54, U55, U56, U57, U58, U59, U60 (SN74HCS00DYYR): 260 in stock, under five builds' worth** (bom: U1, U2, U3, U4) 120 needed for this order. Checked 1795340362. Fix: Order soon, or choose an alternative with more stock.
- **U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23, U24, U25, U26, U27, U28, U29, U30, U31, U32, U33, U34, U35, U36, U37, U38, U39, U40, U41, U42, U43, U44, U45, U46, U47, U48, U49, U50, U51, U52, U53, U54, U55, U56, U57, U58, U59, U60 (SN74HCS00DYYR) is an extended part of the fab's stock** (bom: U1, U2, U3, U4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U121 (ATTINY1616-MNR) is an extended part of the fab's stock** (bom: U121) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U122 (AP2210N-3.3TRG1) is an extended part of the fab's stock** (bom: U122) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **Y1 (Q13FC13500002) is an extended part of the fab's stock** (bom: Y1) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).

## The reviewer's notes

Hold fabrication. KiCad and the four copper plots agree that revision 01199c5 has 12 open connections across 11 signal nets. The current checks found zero shorts, spacing violations, unused ends or schematic mismatches.
