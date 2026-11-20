# Quad NAND revision, 20 November 2026

Each of the 60 pixels now uses one SN74HCS00DYYR. Gates A and B decode the two detector pairs. Gates C and D form the latch and Q drives the existing 1 kΩ LED resistor. The 426-net schematic export matches the design model. All 120 addresses in the compiled 3,578-byte flash image were traced through the physical MCU, transistor, quad-gate and resistor-array pins to their intended LED and state. The 1,440 display frames and the button and standby tests passed.

TI's SCLM150B IBIS output model was checked against a 950 Ω load, the low end of a 1 kΩ ±5% resistor. With a 1.8 V LED assumption the nominal 3.3 V model gives Q = 3.24 V and 1.52 mA. Even with zero LED forward voltage, the weak 3.0 V, 150 °C model gives Q = 2.82 V, above the input model's 2.3 V high criterion. These are modeled results. Actual brightness and timekeeping still require assembled hardware. [TI datasheet](https://www.ti.com/lit/ds/symlink/sn74hcs00.pdf) · [TI IBIS model](https://www.ti.com/lit/zip/sclm150)

## Earlier two-chip release, 19 November 2026

The current release verdict is in [the purchase review](review.md). The clock firmware is in [firmware](../firmware/README.md). Its 120 emitted commands have been traced through the schematic to their LED anodes. The display test covers all 1,440 times. A host test exercises the normal wake, edit and standby paths and the midnight and RTC-overflow cases.

The transistor vendor's SPICE model reproduced the original receiver problem. With the 3.3 V circuit, 10 kΩ pull-downs and 25 pF assumed load, falling edges at 25 °C averaged 231–235 ns/V across 2.0 to 0.8 V. The original 74LVC2G00 specifies 10 ns/V. The two-board schematic uses 74AUP2G132 Schmitt receivers on all 30 detector lines. Physical crystal startup, accuracy and pixel behavior still require an assembled unit. [Transistor model](https://www.diodes.com/spice/download/2880/MMDT3946.spice.txt) · [Schmitt receiver datasheet](https://assets.nexperia.com/documents/data-sheet/74AUP2G132.pdf)

The 60 Schmitt decoders are fitted as 42 GT and 18 GX packages per board. All decoder pads are routed. The final 3,578-byte firmware image and both fuses passed an AVRDUDE simulated write and verify. J1 exposes UPDI, ground and the regulated 3.3 V reference. With a board powered through USB, the walking-pixel test is available by holding the side button during power-up. [Programming instructions](../firmware/README.md)

## Historical update, 17 Nov 2026

The person asked for suitable changes within the crossplex concept, and for USB-C power. Done:
the SR44 cells are replaced by a USB-C input (J2, 5.1 k CC pull-downs, AP2210N-3.3 LDO), which closes
the supply-range, low-battery, P-FET drive and parallel-cell findings; GND pours on In1/In2/B.Cu address
the power-integrity finding; the detector edge-rate finding is argued benign by construction (see
`scripts/design.py`, detector operating point) given a firmware dead time; the assembly findings are
closed (no hand-fitted parts, J1 DNP, legends at 1.0/0.15 mm). Fresh DRC/ERC/parity clean.
**Still open:** firmware does not exist yet; no hardware validation; the clock loses time when unplugged.

---

# Hyperplex pre-order review — 17 November 2026

**Verdict: hold the order.** The board is routed and passes the deterministic electrical/copper checks, but the evidence does not meet the requested first-build reliability standard. There is a detector input-slew concern, unclosed power-integrity and operating-range questions, and no application firmware in this repository. This review did not change board or schematic geometry. Routing changes alone cannot resolve the detector interface or supply operating-range requirements.

## What was verified

- Canonical files: `C:/KiCadProjects/Hyperplex/Hyperplex.kicad_pcb`, `Hyperplex.kicad_sch`, and its repeated pixel sheet. Backplane's viewer was opened on that exact board.
- Fresh Backplane order review: **0 errors, 37 warnings, 13 notes**. ERC has no findings; the 36 DRC warnings concern silkscreen text, and the remaining warning concerns fiducials for Standard assembly. No excluded findings were reported. Fab rules are current, dated 2026-11-17, with no conflicting weaker custom rules.
- Read all 308 footprints, 6,155 tracks and 821 vias through live KiCad IPC. There are no copper zones. The current fab manifest records a 62 × 62 mm, four-layer, 1.6 mm, 1 oz, green HASL board and a minimum plated drill of 0.3 mm; quantity five is not an order.
- Independently compared every physical pad/net set against `scripts/design.py`: **all 416 functional nets match**. Deliberately unconnected pins are excluded from this count. Repeated battery contact pads are treated as the same electrical pin.
- Exhaustively checked the actual wiring for **all 120 ideal commands**: every set/clear command selects exactly its intended pixel; decoder outputs and both latch feedback connections match. This is a settled Boolean check, **not** a transistor simulation or a hardware timing test.
- Checked the component families against the datasheets listed below. All repeated instances have identical pad geometry after undoing placement rotation/mirroring. MCU power, UPDI and crystal pins, transistor emitter/base/collector mapping, MOSFET gate/source/drain, NAND pinout, resistor-array pairing, LED polarity, crystal and switch geometry match their intended functions. No hard pinout/package mismatch was found. Custom MCU corner pads include copper polygons: the small anchor size reported by the abbreviated API is not their actual copper extent.
- All 15 populated-part MPNs, including the separately fitted clips, have stock in the fab's catalog. All 14 top-side MPNs are listed for Economic assembly. Stock is an observation, not a reservation or a lifecycle certification.

## Must resolve before a first-build approval

### 1. Detector-to-NAND input slew — functional interface issue

Q1–Q30 and RN18–RN47 drive L12…L65 into U1–U60. Every L line drives eight inputs and falls through 10 kΩ. The [Diodes 74LVC2G00 datasheet](https://www.diodes.com/datasheet/download/74LVC2G00.pdf), DS37926 rev. 1-2, p. 3, recommends at most **10 ns/V above 2.7 V**, or 20 ns/V at lower specified supplies. Page 4 gives **2.5 pF typical per input**.

Using that typical capacitance alone gives C = 20 pF and RC = 200 ns. A passive fall from 2.0 V to 0.8 V takes about **183 ns**, or **153 ns/V**, roughly 15 times the recommendation at 3 V. Board and transistor capacitance are omitted; this is an estimate, not a measurement or a guaranteed lower bound. Page 1 describes typically 100 mV of Schmitt action, but does not waive the recommended edge-rate limit.

**Required resolution:** use an input stage/decoder explicitly specified for slow inputs, or obtain manufacturer confirmation and validate the existing interface over the intended supply, temperature and component variation. Simply reducing all the array resistors is not a justified fix: it also changes detector bias and load. Bench evidence is still needed for false selections, clear commands at low battery, transistor storage and dead time. The existing operating-point function uses assumed junction voltages; it is not a worst-case full-network model.

### 2. Supply range and power integrity — qualification gap

All GND, VBAT, VLOGIC and LED_K tracks are **0.125 mm wide**. Their aggregate lengths are 788, 168, 840 and 233 mm respectively. These are totals across branches, not one series path, and must not be used directly to claim a voltage drop. There is no ground plane; C1–C30 provide one 100 nF capacitor per four NAND packages.

**Required resolution:** establish the allowed battery voltage and display load, then verify supply drop and transient margin at the farthest latches, MCU and detectors. For this first-build requirement, improve the shared supply/return paths and local bypass return geometry, preferably with a continuous ground reference where practical. Recheck the detector margins with the resulting local VLOGIC/GND voltages. A 0.125 mm track is manufacturable; its width alone is not proof of electrical failure.

Q31 AO3401A and Q32 AO3400A have specified on-resistance at |VGS| = 2.5 V, not a guaranteed on-resistance at 2.0 V. The project notes discuss detector operation down to 2.0 V; that does not qualify the entire board there. Specify an appropriate low-battery cutoff or use switches qualified at the required lower drive. LED brightness/current also falls with battery voltage. No firm minimum operating voltage, cell model, duty cycle or temperature requirement has been supplied for this review.

### 3. Firmware and programming — required for a functioning clock

No firmware source or programmed image was found in this repository; PLAN.md also says firmware is not started. The board cannot operate as a clock merely by being assembled. Before calling it functionally ready, provide a buildable clock image, fuse/clock configuration and a programming method. Verify the full address table, safe reset state, all-low dead time, disabled pull-ups on floating address pins, logic-rail startup delay, clearing every latch before LED enable, brownout handling, button behavior and RTC operation.

J1 is correctly connected: pin 1 UPDI, pin 2 GND, pin 3 VBAT. It is an unpopulated programming interface. An externally powered programmer connects directly to the primary-cell supply: document a battery-removed/external-power programming procedure or a target-powered adapter configuration that cannot feed the cells.

### 4. Assembly handoff and legend

BT1–BT6 are excluded from placement files, but are **not excluded from the board BOM**. Preserve their purchasing information while explicitly omitting them from the fab assembly BOM. The intended order is **301 components on the front**, six clips fitted by hand and no J1 component. The deterministic review counted the clips as a second side and therefore warned about Standard assembly. Per the current fab profile, Economic assembly does not require rails/fiducials; Standard assembly does, and its 70 mm minimum side would require a panel/rails for this 62 mm board. Do not treat the automated Standard warning as an unconditional Economic blocker.

BT1–BT6 and J1 have 18 text items at 0.8 mm height and 0.12 mm stroke; the current fab profile specifies 1.0 mm and 0.15 mm. Additional footprint graphics contain 120 strokes at 0.10 mm and 714 at 0.12 mm. These graphics are not included in the 36 text warnings. Enlarge critical polarity and connector legends and bring printable artwork to the profile's 0.15 mm line limit, checking clearance after editing. This is primarily an assembly/readability issue, not a copper defect. [Fab capability source](https://jlcpcb.com/capabilities/pcb-capabilities), retrieved by fab_profile on 2026-11-17.

Gerbers, drills, assembly BOM and placement outputs are not present in `mfg/`; final export and inspection have therefore not been signed off. The buy flow can generate them after design corrections. Confirm actual supplier placement orientation against cathode/pin-1 markings in that final assembly preview. In particular, the LED datasheet numbers its anode 1, while the KiCad footprint numbers cathode 1; this is a library convention, not a wiring error. Compare physical polarity, not the numeral alone.

## Other findings and limitations

- **Crystal:** Y1 is the 7 pF FC-135 variant, 70 kΩ maximum ESR. C35/C36 are actually **6.8 pF**, despite historical PLAN.md passages saying 10 pF. With the MCU's typical 5.5 pF on each oscillator pin, the equal-sided nominal load is (6.8 + 5.5)/2 = **6.15 pF before PCB stray capacitance**. That is a plausible starting value for a 7 pF crystal, not proof of startup or timekeeping accuracy. The MCU datasheet lists an 80 kΩ ESR limit at 7.5 pF and 40 kΩ at 12.5 pF. The old blanket statement that a 12.5 pF crystal is outside MCU limits is inaccurate: ESR must also be considered. Keep the present selection pending startup/frequency validation; do not swap it only to save a fee. [Microchip oscillator specifications](https://onlinedocs.microchip.com/oxy/GUID-9175774B-9B45-45D7-A62D-28F07E411073-en-US-4/GUID-E7FE8424-FF3A-4E84-8E9A-83C19635B6BF.html). [AN2648](https://www.microchip.com/content/dam/mchp/documents/MCU08/ApplicationNotes/ApplicationNotes/AN2648-Selecting_Testing-32KHz-Crystal-Osc-for-AVR-MCUs-00002648.pdf) recommends testing oscillator robustness even with recommended crystal combinations.
- **Cells:** the three two-cell strings are directly paralleled, with no branch reverse-current isolation. Mixed charge states, reversed cells or externally driving VBAT can produce unwanted current between sources. The clip MPN is specified, but the actual SR44 cell manufacturer/model is not. Confirm the chosen cells' pulse capability and permitted arrangement, replace the full set together, and resolve insertion/protection provisions before relying on unattended use. No battery runtime claim is made.
- **Surface finish:** HASL is allowed by the current four-layer fab profile. ENIG would provide a flatter finish for the 0.4 mm-pitch MCU and 120 leadless NANDs; it is a recommendation, not a mandatory fab-rule change or an option selected by this review.
- **Clearances:** the 0.125 mm minimum track exceeds the fab's 0.09 mm base-price limit and is only 0.002 mm below Backplane's 0.127 mm recommendation. It is not a manufacturing error. Do not globally widen fine-pitch escapes simply to remove this note.
- No hardware, oscilloscope measurements, full transistor corner simulation, battery load test, crystal startup/accuracy test or assembled-board functional test was performed. No successful prototype was available as evidence during this review. No firmware was invented or silently assumed.

## Datasheet audit evidence

Package checks cover all repeated instances via the live IPC snapshot; they are distinct from the outstanding functional qualification above. Pin-1/cathode orientation still needs the final fab placement preview, whose coordinate convention is independent of KiCad's.

| References | Datasheet evidence | Result |
|---|---|---|
| U1–U120 | Diodes DS37926 pp. 1–2, 10 | NAND pin mapping and 0.5 mm-pitch 0.3 × 0.6 mm lands match |
| U121 | Microchip DS40001997C p. 16 and pp. 620–622 | QFN pin map, 3 × 3 mm body, 0.4 mm pitch and exposed pad match; corner lands are custom polygons |
| Q1–Q30 | Diodes DS30123 pp. 1, 7 | NPN E/B/C = 1/2/6, PNP E/B/C = 4/5/3; SOT-363 geometry matches |
| RN1–RN47 | Uniroyal array specification pp. 4–5 | 4D02 2 × 1 mm, 0.5 mm pitch; pairs 1–8, 2–7, 3–6, 4–5 |
| Q31/Q32 | AOS AO3401A / AO3400A pp. 1–2 and package drawing | Correct P/N type, G/S/D connections and SOT-23; low-voltage qualification remains open |
| D1–D60 | Kento KT-0603R p. 2 | 0603 body, cathode/anode physical orientation; numbering convention accounted for |
| Y1 | Epson FC-135/FC-255 data p. 1 | 3.2 × 1.5 mm, two 1.0 × 1.8 mm lands at 2.5 mm spacing |
| SW1 | Alps SKRTLAE010 pp. 2–3 | Side-actuated switch terminals, holes and mounting geometry |
| BT1–BT6 | MYOUNG MY-LR44-02 drawing, 2021-05-11, sheet 1 | Three positive clip legs and central PCB negative contact; enlarged solder lands |
| C1–C36, R1–R3 | Samsung MLCC catalog, Fenghua general MLCC specification, Uniroyal thick-film specification | Two-terminal nonpolar packages, size codes, nominal values and catalog ratings checked |
| J1 | Custom PCB feature, no fitted component | UPDI/GND/VBAT connectivity verified; no supplier datasheet applies |

The manufacturer's PDFs were accessed through the [parts datasheet service](https://pcbparts.dev/mcp/datasheet/C842639). Per-part files and rendered evidence are in `.build/ds/` and `.build/review/`. The audit snapshot, `check_logic.py` and `logic-check.json` are in `.build/review/`; they do not modify native KiCad files.

## Stock at review

The limiting item is **74LVC2G00HD4-7: 889 in stock**, with 120 per board and 600 required for five boards before wastage. Six top-side types are extended: NANDs, transistor pairs, MCU, crystal, switch and 1 kΩ arrays. The 10 kΩ arrays and 6.8 pF capacitors are preferred; other top-side passives, LEDs and MOSFETs are basic. The hand-fitted clips are extended and are a separate purchasing line. Exact availability, attrition and fees must be rechecked at order time.

Ordering should remain on hold. Once these issues are closed and the review is refreshed, **Buy it** opens Backplane's quote, export and payment flow; this review placed no order.
