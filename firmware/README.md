# Hyperplex clock firmware

`Hyperplex.hex` is the flash image for the ATtiny1616-MNR on the USB-powered four-digit board. The assembled MCU requires programming through J1. Time starts at midnight when USB power is applied and is lost when USB power is removed.

## Using the clock

- Press the side button to wake the display. It stays on for ten seconds after the last button event in normal operation. The external 32.768 kHz RTC keeps time in standby.
- Hold the button for two seconds to set the hours. Tap to increment the blinking pair. Hold for two seconds again to set minutes. A final two-second hold saves the time and resets seconds to zero.
- Hold the button while applying USB power for the walking-pixel test. Each of the 60 LEDs should light alone, in reading order. All LEDs then light together, fade out and the clock starts. Release the button after the test. A persistent `ERR` at startup indicates the external oscillator or the one-second RTC tick failed its startup check.

## Programming

Power the board from USB-C and use a 3.3 V logic-level UPDI programmer. J1 pin 1 is UPDI, pin 2 is ground and pin 3 is the board's regulated 3.3 V reference. With the board already USB-powered, leave a programmer power **output** disconnected. A programmer with a target-voltage **sense input** can sense pin 3.

For AVRDUDE 8 and a SerialUPDI adapter, substitute the adapter's actual serial port for `COMx`. The command uses the device's 20 MHz oscillator setting and enables the 2.6 V brownout detector in active mode and sleep. AVRDUDE verifies writes by default.

```text
avrdude -c serialupdi -p t1616 -P COMx -b 230400 -U fuse1:w:0x45:m -U fuse2:w:0x02:m -U flash:w:firmware/Hyperplex.hex:i
```

## Rebuilding and testing

Run `python firmware/build.py` from the project root with an AVR GCC toolchain that supports the ATtiny1616. Set `AVR_GCC` to the compiler path if needed. The build generates all 120 set/clear addresses from the design mapping and a seven-write bulk sequence that clears every latch. The CPU runs at 10 MHz.

Each command drives three pins and leaves three floating. On the first assembled board the floating nodes settle at about 1.4 V during a set and 2.2 V during a clear. If they start at 0 V, they charge through other detectors when the command begins, and those pulses write other latches. Each command therefore starts with all six pins low. It releases them and raises all six nodes together with interleaved 100 ns pull-up pulses under ADC control. It stops just below the settled level measured for that command, drives the three pins for 100 µs, then releases all six before pulling them low. Each wake measures all 120 settled levels and clears the display with bulk writes that drive all six pins while the LEDs are off. These steps take about 50 ms. The intermediate bulk writes light a few pixels for about a millisecond, so the firmware runs them only with the LEDs off.

Edit `firmware/playlist.h` to add timed bitmaps or scrolling text. A short press advances the playlist while the display is awake. The supplied playlist shows the 24-hour clock. The host test covers all 1,440 displayed times and both edit masks. It runs with a C11 compiler.

```sh
cc -std=c11 firmware/display.c firmware/test_display.c -o test_display
./test_display
```

The firmware self-test checks crystal startup and provides a visible pixel sequence. Verifying oscillator accuracy, display polarity and operation over USB power cycles requires a populated board. The RTC frequency can be checked against a calibrated time reference without loading the crystal pins. [ATtiny1616 datasheet](https://ww1.microchip.com/downloads/en/DeviceDoc/ATtiny1614-16-17-DataSheet-DS40002204A.pdf)
