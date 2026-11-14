"""Hyperplex design data: the netlist as plain data, with no drawing in it.

Everything that decides connectivity lives here: which crossplex pins partner which index in each
group, which pixel each latch drives, which opto channel sits in which package, the parts and their
order codes.  The schematic generator, the netlist check, the board generator and the firmware
pixel table are all derived from this file.

Vocabulary
  pin X (1..7)      crossplex node X (MCU pin PAX behind a 220 R resistor), net "X<X>"
  channel (x, y)    opto emitter with anode on Xx and cathode on Xy; its output net is "L<x><y>"
  element (X; p, q) the latch set by X=H, p=L, q=L and cleared by X=L, p=H, q=H
  group X           the latches whose first pin is X
  index k (1..6)    position of a partner pin inside a group: partner = PARTNERS[X][k-1]
  cell              one latch + resistor + LED inside a group, numbered from 1
"""
from itertools import combinations

PINS = [1, 2, 3, 4, 5, 6, 7]

# Partner pin at each index, per group.  Free to permute for routing.
# Group 7 only uses five partners (the pairs among them give its 10 pixels); the five
# addresses that involve the dropped partner are the spares.
PARTNERS = {
    1: [2, 3, 4, 5, 6, 7],
    2: [1, 3, 4, 5, 6, 7],
    3: [1, 2, 4, 5, 6, 7],
    4: [1, 2, 3, 5, 6, 7],
    5: [1, 2, 3, 4, 6, 7],
    6: [1, 2, 3, 4, 5, 7],
    7: [1, 2, 3, 4, 5],
}


def cell_pairs(n_index):
    """Index pairs (a, b), a < b, in lexicographic order: cell c uses cell_pairs(n)[c-1]."""
    return list(combinations(range(1, n_index + 1), 2))


def group_cells(X):
    """[(cell number, a, b)] for group X."""
    return [(c + 1, a, b) for c, (a, b) in enumerate(cell_pairs(len(PARTNERS[X])))]


# Pixel driven by each cell: PIXEL[(X, cell)] = pixel number 1..100, row-major, pixel 1 top-left.
# Default is the build plan's order (group 1 gets pixels 1-15, ... group 7 gets 91-100).
PIXEL = {}
_n = 0
for _X in PINS:
    for _c, _a, _b in group_cells(_X):
        _n += 1
        PIXEL[(_X, _c)] = _n
assert _n == 100

COLS, ROWS = 20, 5

# Latch polarity.  Every latch has two addresses: (X high, p and q low) drives its "O" lines and
# (X low, p and q high) its "I" lines.  In a normal cell the O lines go to the gate that turns the
# LED on and the I lines to the gate that turns it off.  In a swapped cell it is the other way
# round (the board needs this for the row of cells on the far side of each bus bundle, see PLAN.md).
# Nothing else changes: the firmware table lists which address lights each pixel.
# Cells are swapped by cell number, the same in every group, because groups share a sheet.


def swapped(X, cell):
    n = len(group_cells(X))
    return cell > (n + 1) // 2          # second half of the cells: the lower row of the block


def led_on_lines(X, cell):
    """'O' or 'I': which pair of lines lights the LED of this cell."""
    return 'I' if swapped(X, cell) else 'O'


def pixel_rc(p):
    """(row, col), both from 0, of pixel p."""
    return (p - 1) // COLS, (p - 1) % COLS


def net_L(x, y):
    return 'L%d%d' % (x, y)


def element_of(X, cell):
    """Element (X; p, q) as pins, for a cell of group X."""
    _, a, b = group_cells(X)[cell - 1]
    return X, PARTNERS[X][a - 1], PARTNERS[X][b - 1]


# ---- opto channels ------------------------------------------------------------------------
CHANNELS = [(x, y) for x in PINS for y in PINS if x != y]          # 42, ordered by anode then cathode
PULLDOWN_REF = {ch: 'R%d' % (101 + i) for i, ch in enumerate(CHANNELS)}

# Package assignment: the two channels of an unordered pair share half a quad package.
# OPTO[(x, y)] = (reference, unit 1..4)
OPTO = {}
for _i, (_x, _y) in enumerate(combinations(PINS, 2)):
    _ref = 'U%d' % (101 + _i // 2)
    _u = 1 + 2 * (_i % 2)
    OPTO[(_x, _y)] = (_ref, _u)
    OPTO[(_y, _x)] = (_ref, _u + 1)
OPTO_SPARE = [('U111', 3), ('U111', 4)]
# LTV-247 pins per unit: (anode, cathode, collector, emitter)
OPTO_PINS = {1: ('1', '2', '16', '15'), 2: ('3', '4', '14', '13'),
             3: ('5', '6', '12', '11'), 4: ('7', '8', '10', '9')}

# ---- reference designators ---------------------------------------------------------------
PIN_RES_REF = {X: 'R%d' % (142 + X) for X in PINS}                 # R143..R149
MCU_REF = 'U112'
# ATtiny1616 QFN-20 pin numbers
MCU_PIN = {'PA0': '19', 'PA1': '20', 'PA2': '1', 'PA3': '2', 'PA4': '5', 'PA5': '6', 'PA6': '7',
           'PA7': '8', 'PB0': '14', 'PB1': '13', 'PB2': '12', 'PB3': '11', 'PB4': '10', 'PB5': '9',
           'PC0': '15', 'PC1': '16', 'PC2': '17', 'PC3': '18', 'VCC': '4', 'GND': '3', 'EP': '21'}


def group_caps(X):
    """References of the 100 nF decouplers drawn in group X's sheet."""
    if X <= 6:
        return ['C%d' % (4 * (X - 1) + i) for i in range(1, 5)]
    return ['C25', 'C26', 'C27']


# ---- parts --------------------------------------------------------------------------------
# key: (value, footprint, MPN, manufacturer, order code, description)
FP = 'Hyperplex:'
PARTS = {
    'gate':   ('74HC00BQ', FP + 'DHVQFN-14-1EP_2.5x3mm_P0.5mm_EP1x1.15mm', '74HC00BQ,115', 'Nexperia', 'C295467',
               'Quad 2-input NAND, DHVQFN-14'),
    'opto':   ('LTV-247', FP + 'SOP-16_4.4x10.4mm_P1.27mm', 'LTV-247-G', 'Lite-On', 'C3010981',
               'Quad phototransistor optocoupler, SOP-16'),
    'mcu':    ('ATtiny1616-MNR', FP + 'VQFN-20-1EP_3x3mm_P0.4mm_EP1.7x1.7mm', 'ATTINY1616-MNR', 'Microchip', 'C507118',
               'tinyAVR 1-series MCU, 16 KB flash, QFN-20'),
    'xtal':   ('32.768kHz', FP + 'Crystal_SMD_3215-2Pin_3.2x1.5mm', 'Q13FC13500002', 'Seiko Epson', 'C48615',
               '32.768 kHz crystal, 7 pF, 20 ppm, FC-135'),
    'sw':     ('SKRTLAE010', FP + 'SW_Push_1P1T-MP_NO_Horizontal_Alps_SKRTLAE010', 'SKRTLAE010', 'ALPSALPINE', 'C110293',
               'Side-push tactile switch'),
    'led':    ('Red', FP + 'LED_0402_1005Metric', 'XL-1005SURC', 'XINGLIGHT', 'C25503345',
               'Red LED 0402'),
    'r1k':    ('1kR', FP + 'R_0402_1005Metric', '0402WGF1001TCE', 'UNI-ROYAL', 'C11702', 'Resistor 0402 1%'),
    'r10k':   ('10kR', FP + 'R_0402_1005Metric', '0402WGF1002TCE', 'UNI-ROYAL', 'C25744', 'Resistor 0402 1%'),
    'r220':   ('220R', FP + 'R_0402_1005Metric', '0402WGF2200TCE', 'UNI-ROYAL', 'C25091', 'Resistor 0402 1%'),
    'r100k':  ('100kR', FP + 'R_0402_1005Metric', '0402WGF1003TCE', 'UNI-ROYAL', 'C25741', 'Resistor 0402 1%'),
    'c100n':  ('100nF', FP + 'C_0402_1005Metric', 'CL05B104KO5NNNC', 'Samsung Electro-Mechanics', 'C1525',
               'MLCC 100 nF 16 V X7R 0402'),
    'c10u':   ('10uF', FP + 'C_0603_1608Metric', 'CL10A106KP8NNNC', 'Samsung Electro-Mechanics', 'C19702',
               'MLCC 10 uF 10 V X5R 0603'),
    'c10p':   ('10pF', FP + 'C_0402_1005Metric', 'CL05C100JB5NNNC', 'Samsung Electro-Mechanics', 'C32949',
               'MLCC 10 pF 50 V C0G 0402'),
    'fet':    ('AO3400A', FP + 'SOT-23', 'AO3400A', 'Alpha & Omega Semiconductor', 'C20917',
               'N-channel MOSFET 30 V, SOT-23'),
    'cell':   ('LR44', FP + 'BatteryClip_MY-LR44-02', 'MY-LR44-02', 'MYOUNG', 'C2902345',
               'LR44/SR44 cell clip, back side, hand-soldered'),
    'updi':   ('UPDI', FP + 'UPDI_Pads_1x03_P2.54mm', '', '', '', 'UPDI programming holes: 1 UPDI, 2 GND, 3 VBAT'),
}


# ---- the netlist --------------------------------------------------------------------------
def netlist():
    """{net name: set of (reference, pin number)} for the whole board.

    Unnamed local nets get names of the form "<ref>.<role>" which only matter inside this file;
    compare with KiCad's export by pin sets, not by these names.
    """
    nets = {}

    def add(net, ref, pin):
        nets.setdefault(net, set()).add((ref, str(pin)))

    # MCU
    m = MCU_REF
    add('VBAT', m, MCU_PIN['VCC'])
    add('GND', m, MCU_PIN['GND'])
    add('GND', m, MCU_PIN['EP'])
    add('UPDI', m, MCU_PIN['PA0'])
    for X in PINS:
        add('PA%d' % X, m, MCU_PIN['PA%d' % X])
        add('PA%d' % X, PIN_RES_REF[X], 1)
        add('X%d' % X, PIN_RES_REF[X], 2)
    add('LED_EN', m, MCU_PIN['PB0'])
    add('PWR_EN', m, MCU_PIN['PB1'])
    add('TOSC2', m, MCU_PIN['PB2'])
    add('TOSC1', m, MCU_PIN['PB3'])
    add('BTN', m, MCU_PIN['PC2'])
    # decoupling, crystal, button, UPDI
    add('VBAT', 'C29', 1); add('GND', 'C29', 2)
    add('VBAT', 'C30', 1); add('GND', 'C30', 2)
    add('TOSC1', 'Y1', 1); add('TOSC2', 'Y1', 2)
    add('TOSC1', 'C32', 1); add('GND', 'C32', 2)
    add('TOSC2', 'C33', 1); add('GND', 'C33', 2)
    add('BTN', 'SW1', 2)
    for p in (1, 'MP'):                      # 1 = both outer terminals, MP = both frame tabs
        add('GND', 'SW1', p)
    add('UPDI', 'J1', 1); add('GND', 'J1', 2); add('VBAT', 'J1', 3)
    # cells: three strings of two
    for s in range(3):
        hi, lo = 'BT%d' % (2 * s + 1), 'BT%d' % (2 * s + 2)
        add('VBAT', hi, 1)
        add('BMID%d' % (s + 1), hi, 2)
        add('BMID%d' % (s + 1), lo, 1)
        add('GND', lo, 2)
    # logic-ground switch with soft start
    add('PWR_EN', 'R150', 1); add('GND', 'R150', 2)
    add('PWR_EN', 'R152', 1); add('Q1.G', 'R152', 2)
    add('Q1.G', 'C28', 1); add('GND', 'C28', 2)
    add('Q1.G', 'Q1', 1); add('GND', 'Q1', 2); add('LGND', 'Q1', 3)
    add('VBAT', 'C31', 1); add('LGND', 'C31', 2)
    # LED return switch
    add('LED_EN', 'R151', 1); add('GND', 'R151', 2)
    add('LED_EN', 'Q2', 1); add('GND', 'Q2', 2); add('LED_K', 'Q2', 3)
    # optos
    for (x, y) in CHANNELS:
        ref, u = OPTO[(x, y)]
        a, k, c, e = OPTO_PINS[u]
        add('X%d' % x, ref, a)
        add('X%d' % y, ref, k)
        add('VBAT', ref, c)
        add(net_L(x, y), ref, e)
        add(net_L(x, y), PULLDOWN_REF[(x, y)], 1)
        add('LGND', PULLDOWN_REF[(x, y)], 2)
    # pixels
    for X in PINS:
        for c, a, b in group_cells(X):
            n = PIXEL[(X, c)]
            u, r, d = 'U%d' % n, 'R%d' % n, 'D%d' % n
            pa, pb = PARTNERS[X][a - 1], PARTNERS[X][b - 1]
            on = (net_L(X, pa), net_L(X, pb))          # O lines
            off = (net_L(pa, X), net_L(pb, X))         # I lines
            if swapped(X, c):
                on, off = off, on
            # gate 2 (4, 5 -> 6) = nS, gate 1 (1, 2 -> 3) = nR,
            # gate 3 (9, 10 -> 8) = Q = NAND(nS, nQ), gate 4 (12, 13 -> 11) = nQ = NAND(Q, nR)
            add(on[0], u, 4); add(on[1], u, 5)
            add(off[0], u, 1); add(off[1], u, 2)
            add(u + '.nS', u, 6); add(u + '.nS', u, 9)
            add(u + '.nR', u, 3); add(u + '.nR', u, 13)
            add(u + '.Q', u, 8); add(u + '.Q', u, 12); add(u + '.Q', r, 1)
            add(u + '.nQ', u, 11); add(u + '.nQ', u, 10)
            add('VBAT', u, 14)
            add('LGND', u, 7)
            add(d + '.A', r, 2); add(d + '.A', d, 2)
            add('LED_K', d, 1)
        for cref in group_caps(X):
            add('VBAT', cref, 1); add('LGND', cref, 2)
    return nets


def unconnected_pins():
    """Pins that are deliberately left open."""
    res = [(MCU_REF, MCU_PIN[p]) for p in ('PB4', 'PB5', 'PC0', 'PC1', 'PC3')]
    for ref, u in OPTO_SPARE:
        res += [(ref, p) for p in OPTO_PINS[u]]
    # exposed pad of every gate: soldered to a floating land (allowed by the datasheet), so that the
    # latch feedback can run under the package
    res += [('U%d' % n, '15') for n in range(1, 101)]
    return res


def check():
    """Sanity checks on the crossplex addressing."""
    # every opto output feeds exactly ten gate inputs unless the dropped partner of group 7 is involved
    nets = netlist()
    loads = {}
    for (x, y) in CHANNELS:
        loads[(x, y)] = sum(1 for ref, pin in nets[net_L(x, y)] if ref.startswith('U') and int(ref[1:]) <= 100)
    # no two elements share an address
    elems = set()
    for X in PINS:
        for c, a, b in group_cells(X):
            e = element_of(X, c)
            key = (e[0], frozenset(e[1:]))
            assert key not in elems
            elems.add(key)
    assert len(elems) == 100
    assert sorted(PIXEL.values()) == list(range(1, 101))
    return loads


if __name__ == '__main__':
    loads = check()
    nets = netlist()
    print('nets:', len(nets), ' pins:', sum(len(v) for v in nets.values()))
    print('gate inputs per opto output:', sorted(set(loads.values())),
          {k: v for k, v in loads.items() if v != 10})
