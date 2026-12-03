"""Build the ATtiny1616 image with avr-gcc. The pixel map comes from the PCB design."""
import os
import random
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


ADDRESS_PINS = 0x7E  # PA1..PA6


def bulk_clear_sequence(table):
    """Bulk writes drive all six pins (the high mask high, the rest low), so no node floats and
    each one writes exactly the pixels whose whole set or clear command it contains.  Return high
    masks that clear every pixel from any state, found last-writer-first: a write may come
    before the end only if every pixel it sets is cleared again by a later write."""
    writes = []
    for high in range(2, ADDRESS_PINS, 2):
        low = ADDRESS_PINS & ~high
        sets = clears = 0
        for pixel, (hi, lo) in table.items():
            if hi & high == hi and lo & low == lo:
                sets |= 1 << pixel
            if lo & high == lo and hi & low == hi:
                clears |= 1 << pixel
        writes.append((high, sets, clears))
    everything = sum(1 << pixel for pixel in table)
    done, order = 0, []
    while done != everything:
        usable = [(bin(clears & ~done).count("1"), high, sets, clears)
                  for high, sets, clears in writes if not sets & ~done and clears & ~done]
        assert usable, "no bulk write sequence clears every pixel"
        _, high, sets, clears = max(usable, key=lambda w: w[0])
        order.append(high)
        done |= sets | clears
    order.reverse()
    random.seed(0)
    for _ in range(1000):
        state = random.getrandbits(61) & everything
        for high in order:
            _, sets, clears = next(w for w in writes if w[0] == high)
            state = (state | sets) & ~clears
        assert state == 0
    return order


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
    clear_all = bulk_clear_sequence(table)
    with (BUILD / "addresses.h").open("w", newline="\n") as out:
        out.write("static const uint8_t addresses[60][2] PROGMEM = {\n")
        for pixel in range(1, 61):
            out.write("    {0x%02x, 0x%02x},\n" % table[pixel])
        out.write("};\n")
        out.write("static const uint8_t bulk_clear[%d] PROGMEM = {%s};\n"
                  % (len(clear_all), ", ".join("0x%02x" % high for high in clear_all)))


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    write_address_table()
    cc = compiler()
    sibling = lambda name: cc.with_name(name + cc.suffix)
    elf = BUILD / "Hyperplex.elf"
    image = HERE / "Hyperplex.hex"
    subprocess.run([str(cc), "-mmcu=attiny1616", "-DF_CPU=10000000UL", "-std=gnu11",
                    "-Os", "-g", "-Wall", "-Wextra", "-Werror", "-ffunction-sections",
                    "-fdata-sections", "-Wl,--gc-sections", "-I", str(BUILD),
                    str(HERE / "main.c"), str(HERE / "display.c"), "-o", str(elf)], check=True)
    subprocess.run([str(sibling("avr-size")), "-C", "--mcu=attiny1616", str(elf)], check=True)
    subprocess.run([str(sibling("avr-objcopy")), "-O", "ihex", "-j", ".text", "-j", ".rodata",
                    "-j", ".data", str(elf), str(image)], check=True)
    print(image)


if __name__ == "__main__":
    main()
