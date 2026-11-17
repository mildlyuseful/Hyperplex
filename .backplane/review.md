# Design review

Routing checkpoint verified on 17 Nov 2026 with Backplane KiCad 10.99.0-bp.6:
`scripts/check_board.py --list 3` reports zero errors, zero unconnected items and zero schematic
parity findings. There are 36 warnings under the current fab rules: 18 text heights below 1.0 mm
and 18 text strokes below 0.15 mm. These remain for the manufacturing pass.
`scripts/check_schematic.py` reports all 426 nets and 308 components matching `design.py`, ERC clean.
Python compilation passes for the changed scripts. The canonical board shown in the viewer is
`C:/KiCadProjects/Hyperplex/Hyperplex.kicad_pcb`.

Measured through KiCad: Edge.Cuts spans 0..62 mm on both axes; exported drill report gives 821
plated 0.3 mm holes and three plated 1 mm holes. `Hyperplex.fab.json` records these dimensions;
its quantity 5 is a default, not an order. The save-scope findings below are not a manufacturing
approval. Before ordering, resolve silkscreen warnings, establish the required fiducials on the
board or panel rails, and complete stock, datasheet and manufacturing checks.

ok · scope save · 0 must change, 1 should, 12 notes

## Should

- **No fiducials, and the standard assembly service needs them** (assembly) Three or four 1 mm copper fiducials in a 2 mm mask opening, 3.35 mm or more from the edge (or on the panel's rails). Fix: Add fiducials (Fiducial footprints) or ask for them on the panel rails.

## Notes

- **Board setup minimum min_text_height is 0.8 mm, the fab's is 1.0 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-17. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **Board setup minimum min_text_thickness is 0.08 mm, the fab's is 0.15 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-17. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **The narrowest track, 0.125 mm meets the fab's 0.09 mm, under the recommended 0.127 mm** (fab: f139b105-6274-5928-b492-80888116081e) Not a must-change. Source of the fab's limit: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-17. Fix: Widen it where there is room.
- **No Gerber and drill files in mfg/ yet** (outputs) A buy thread exports them when it orders; nothing to check before. Fix: Export Gerbers and drill files into mfg/<date>/ (kicad-cli pcb export gerbers / drill).
- **Parts on both sides (301 on top, 6 on the bottom)** (assembly: BT1, BT2, BT3, BT4) Only the standard assembly service places both sides: it costs more and needs edge rails and fiducials. Fix: Move the bottom parts to the top where they fit, or order the standard service.
- **BT1, BT2, BT3, BT4, BT5, BT6 (MY-LR44-02) is an extended part of the fab's stock** (bom: BT1, BT2, BT3, BT4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q12, Q13, Q14, Q15, Q16, Q17, Q18, Q19, Q20, Q21, Q22, Q23, Q24, Q25, Q26, Q27, Q28, Q29, Q30 (MMDT3946-7-F) is an extended part of the fab's stock** (bom: Q1, Q2, Q3, Q4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **RN1, RN2, RN3, RN4, RN5, RN6, RN7, RN8, RN9, RN10, RN11, RN12, RN13, RN14, RN15, RN16, RN17 (4D02WGJ0102TCE) is an extended part of the fab's stock** (bom: RN1, RN2, RN3, RN4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **SW1 (SKRTLAE010) is an extended part of the fab's stock** (bom: SW1) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23, U24, U25, U26, U27, U28, U29, U30, U31, U32, U33, U34, U35, U36, U37, U38, U39, U40, U41, U42, U43, U44, U45, U46, U47, U48, U49, U50, U51, U52, U53, U54, U55, U56, U57, U58, U59, U60, U61, U62, U63, U64, U65, U66, U67, U68, U69, U70, U71, U72, U73, U74, U75, U76, U77, U78, U79, U80, U81, U82, U83, U84, U85, U86, U87, U88, U89, U90, U91, U92, U93, U94, U95, U96, U97, U98, U99, U100, U101, U102, U103, U104, U105, U106, U107, U108, U109, U110, U111, U112, U113, U114, U115, U116, U117, U118, U119, U120 (74LVC2G00HD4-7) is an extended part of the fab's stock** (bom: U1, U2, U3, U4) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U121 (ATTINY1616-MNR) is an extended part of the fab's stock** (bom: U121) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **Y1 (Q13FC13500002) is an extended part of the fab's stock** (bom: Y1) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).

## Not checked

- DRC and ERC: run beside the design (the Checks panel); a full review waits for them fresh
- Agent-judged checks (datasheets against footprints): on demand and before an order
