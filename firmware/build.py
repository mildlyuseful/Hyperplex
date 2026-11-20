"""Build the ATtiny1616 image with avr-gcc. The pixel map comes from the PCB design."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "firmware"
BUILD = ROOT / ".build" / "firmware"
sys.path.insert(0, str(ROOT / "scripts"))
import design


def compiler():
    found = os.environ.get("AVR_GCC") or shutil.which("avr-gcc")
    if found:
        return Path(found)
    arduino = Path(os.environ.get("LOCALAPPDATA", ".")) / "Arduino15/packages/arduino/tools/avr-gcc"
    candidates = sorted(arduino.glob("*/bin/avr-gcc.exe"))
    if not candidates:
        raise SystemExit("Set AVR_GCC to an avr-gcc executable with ATtiny1616 device support.")
    return candidates[-1]


def write_address_table():
    design.check()
    table = {}
    for pin in design.PINS:
        for cell, _, _ in design.group_cells(pin):
            x, y, z = design.element_of(pin, cell)
            high, low = 1 << x, (1 << y) | (1 << z)
            if design.swapped(pin, cell):
                high, low = low, high
            table[design.PIXEL[pin, cell]] = high, low
    assert len({command for pair in table.values() for command in (pair, pair[::-1])}) == 120
    with (BUILD / "addresses.h").open("w", newline="\n") as out:
        out.write("static const uint8_t addresses[60][2] PROGMEM = {\n")
        for pixel in range(1, 61):
            out.write("    {0x%02x, 0x%02x},\n" % table[pixel])
        out.write("};\n")


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    write_address_table()
    cc = compiler()
    sibling = lambda name: cc.with_name(name + cc.suffix)
    elf = BUILD / "Hyperplex.elf"
    image = HERE / "Hyperplex.hex"
    subprocess.run([str(cc), "-mmcu=attiny1616", "-DF_CPU=3333333UL", "-std=gnu11",
                    "-Os", "-g", "-Wall", "-Wextra", "-Werror", "-ffunction-sections",
                    "-fdata-sections", "-Wl,--gc-sections", "-I", str(BUILD),
                    str(HERE / "main.c"), str(HERE / "display.c"), "-o", str(elf)], check=True)
    subprocess.run([str(sibling("avr-size")), "-C", "--mcu=attiny1616", str(elf)], check=True)
    subprocess.run([str(sibling("avr-objcopy")), "-O", "ihex", "-j", ".text",
                    "-j", ".data", str(elf), str(image)], check=True)
    print(image)


if __name__ == "__main__":
    main()
