# Hyperplex purchase review

**Ready to order two front-side assembled boards for the first hardware build.** The order manifest specifies a 62 × 64 mm, four-layer, 1.6 mm FR-4 board with 1 oz copper, green solder mask and HASL. The fab’s Economic assembly profile supports this board and quantity. Review completed 19 November 2026, Pacific time.

## Fabrication and assembly

- The saved board has zero reported DRC violations, unconnected items or schematic parity errors. The schematic has zero ERC findings under the project’s configured checks. Backplane’s order review found zero mandatory changes. Board revision `21a8280`, SHA-256 `fb725a9ab124cdf0ff856b1ada52501a522e51ead1e635cd2c7a0bbdd3728ea8`.
- The release archive contains eleven Gerbers, the Gerber job file and both plated and nonplated drill files. The plotted outline forms one closed loop. The smallest plated drill is 0.30 mm. The narrowest trace is 0.125 mm, above the fab’s 0.09 mm base-price minimum and slightly below Backplane’s 0.127 mm recommendation. [Fabrication archive](../mfg/2026-11-19/Hyperplex-Gerbers.zip)
- This KiCad version can miss shorts in filled zones. An independent geometric intersection check on the actual four copper plots, including all 119 fill regions, found zero contacts between different nets. A separate check of plotted pads, traces and vias found no violations of the tested pad spacing, pad-to-track and via-hole-to-track limits.
- Checks on both faces found no mask web below 0.10 mm and no silkscreen stroke within 0.15 mm of a mask opening. All 458 plotted silk strokes are 0.15 mm wide. The fab’s current text rules are active alongside the project’s lower general text defaults.
- The placement file and BOM agree on all 307 front-side components per board. All 1,767 electrical pad/net assignments agree with the schematic, and every surface-mount land has corresponding paste. Component centers, rotations, pad mapping and physical LED cathodes were checked against the fab’s component footprints. J1 is a three-hole UPDI programming connection and requires no fitted header. [Assembly BOM](../mfg/2026-11-19/Hyperplex-BOM.csv) · [Placement file](../mfg/2026-11-19/Hyperplex-CPL.csv)

## Parts for two assemblies

The fab’s live stock was checked at 22:52 Pacific on 19 November. Quantities below cover both boards before assembly loss. The tightest item is the GT decoder, with 100 available for 84 fitted. All 19 order codes are listed for Economic assembly. Ten extended items can incur loading fees. Availability and the final price are determined at checkout.

| Manufacturer part number | Needed for two | Fab stock | Stock class |
| --- | ---: | ---: | --- |
| CL05B104KO5NNNC | 64 | 34,132,086 | basic |
| CL10A106KP8NNNC | 8 | 10,100,705 | basic |
| 0402CG6R8C500NT | 4 | 212,466 | preferred |
| KT-0603R | 120 | 8,535,548 | basic |
| TYPE-C 6P | 2 | 956,565 | extended |
| MMDT3946-7-F | 60 | 5,237 | extended |
| AO3401A | 2 | 1,329,522 | basic |
| AO3400A | 2 | 1,567,034 | basic |
| 0402WGF1003TCE | 6 | 8,317,357 | basic |
| 0402WGF5101TCE | 4 | 4,118,368 | basic |
| 4D02WGJ0102TCE | 34 | 78,472 | extended |
| 4D02WGJ0103TCE | 60 | 68,258 | preferred |
| SKRTLAE010 | 2 | 30,105 | extended |
| 74AUP2G132GXX | 36 | 67 | extended |
| 74AUP2G132GT,115 | 84 | 100 | extended |
| 74LVC2G00HD4-7 | 120 | 889 | extended |
| ATTINY1616-MNR | 2 | 7,617 | extended |
| AP2210N-3.3TRG1 | 2 | 61,768 | extended |
| Q13FC13500002 | 2 | 53,243 | extended |

## Clock operation and first power-up

The 60 pixel decoders now use Schmitt-trigger inputs to accommodate the detector’s slow falling edge. Each board uses 42 GT and 18 GX packages. The 60 output latches retain the 74LVC2G00. The firmware discharges the detector lines between address commands. The compiled image was traced through the schematic for all 120 set/clear addresses. Host tests passed all 1,440 clock times and the button, standby and rollover cases. An AVRDUDE dry run verified the 3,578-byte flash image and both fuse writes. [Functional review](functional-review.md) · [Decoder datasheet](https://assets.nexperia.com/documents/data-sheet/74AUP2G132.pdf)

Assembly alone does not program the clock. Flash the supplied image through J1 on each board. Holding the side button while connecting USB power runs the 60-pixel walking test. Crystal startup, timekeeping accuracy and powered display operation remain to be confirmed on the assembled boards. The clock loses its time when unplugged. [Firmware and programming instructions](../firmware/README.md) · [Flash image](../firmware/Hyperplex.hex)
