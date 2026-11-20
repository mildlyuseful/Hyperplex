"""Hyperplex design data: the netlist as plain data, with no drawing in it.

Everything that decides connectivity lives here: which crossplex pins partner which index in each
group, which pixel each latch drives, which resistor-array element serves what, the parts and their
order codes.  The schematic generator, the netlist check, the board generator and the firmware
pixel table are all derived from this file.

Design (14 Nov 2026): four 3 x 5 digits = 60 pixels on a 6-pin crossplex (n = 6 gives exactly
6 x C(5, 2) = 60 latches, none spare).  Each of the 30 ordered pin pairs has a two-transistor
current detector instead of an opto channel.

Vocabulary
  pin X (1..6)      crossplex node X (MCU pin PAX behind a 1 k resistor), net "X<X>"
  channel (x, y)    detector whose NPN base is on Xx and emitter on Xy: current from Xx to Xy turns
                    it on; its active-high output net is "L<x><y>"
  element (X; p, q) the latch set by X=H, p=L, q=L and cleared by X=L, p=H, q=H
  group X           the latches whose first pin is X
  index k (1..5)    position of a partner pin inside a group: partner = PARTNERS[X][k-1]
  cell              one latch + LED inside a group, numbered from 1
"""
from itertools import combinations

PINS = [1, 2, 3, 4, 5, 6]

# Partner pin at each index, per group.  Free to permute for routing.
PARTNERS = {X: [p for p in PINS if p != X] for X in PINS}


def cell_pairs(n_index):
    """Index pairs (a, b), a < b, in lexicographic order: cell c uses cell_pairs(n)[c-1]."""
    return list(combinations(range(1, n_index + 1), 2))


def group_cells(X):
    """[(cell number, a, b)] for group X."""
    return [(c + 1, a, b) for c, (a, b) in enumerate(cell_pairs(len(PARTNERS[X])))]


# ---- display ------------------------------------------------------------------------------
# Four digits of 3 x 5 pixels, no colon.  Pixel numbers run 1..60 row-major over the 12 LED
# columns (pixel 1 = top-left of the hours-tens digit); the gaps between digits are not columns.
DIGITS, DIGIT_COLS, ROWS = 4, 3, 5
COLS = DIGITS * DIGIT_COLS
N_PIXELS = COLS * ROWS

# Board slots.  The latch field is FIELD_ROWS x FIELD_COLS cells.  Group X fills a block of two
# rows by five columns: groups 1, 2, 3 side by side in rows 0-1, groups 4, 5, 6 in rows 2-3.
FIELD_ROWS, FIELD_COLS = 4, 15


def cell_slot(X, cell):
    """(row, column) of the latch field slot of a cell."""
    k = cell - 1
    return 2 * ((X - 1) // 3) + k // 5, 5 * ((X - 1) % 3) + k % 5


# LED resistor arrays stand in a row under the panel, array i (RN<i+1>) above field column i, and
# its four elements serve the four cells of that column (element = row + 1).  The LED feeds leave
# the arrays in left-to-right order without crossing: feed j = 4 * column + row goes to LED column
# j // 5, and within an LED column the feeds are ordered bottom LED first.
def slot_led(row, col):
    """(LED row 0..4 from the top, LED column 0..11) fed by the cell in a slot."""
    j = 4 * col + row
    return 4 - j % 5, j // 5


# Pixel driven by each cell: PIXEL[(X, cell)] = pixel number, following the board slots above.
PIXEL = {}
LED_RES = {}             # pixel -> (array reference, element 1..4)
for _X in PINS:
    for _c, _a, _b in group_cells(_X):
        _row, _col = cell_slot(_X, _c)
        _lr, _lc = slot_led(_row, _col)
        _p = _lr * COLS + _lc + 1
        assert _p not in LED_RES
        PIXEL[(_X, _c)] = _p
        LED_RES[_p] = ('RN%d' % (_col + 1), _row + 1)
assert len(LED_RES) == N_PIXELS == 60


def pixel_rc(p):
    """(row, column), both from 0, of pixel p; column 0..11 counts LED columns only."""
    return (p - 1) // COLS, (p - 1) % COLS


def pixel_digit(p):
    """(digit 0..3, row 0..4, column inside the digit 0..2) of pixel p."""
    r, c = pixel_rc(p)
    return c // DIGIT_COLS, r, c % DIGIT_COLS


# Latch polarity.  Every latch has two addresses: (X high, p and q low) drives its "O" lines and
# (X low, p and q high) its "I" lines.  In a normal cell the O lines light the LED and the I lines
# clear it.  A swapped cell is the other way round, which the board may want for some cells; the
# firmware table lists which address lights each pixel, so nothing else changes.  Cells are swapped
# by cell number, the same in every group, because the groups share one sheet.  None at present.


def swapped(X, cell):
    return False


def decoder_part(cell):
    # Three shared-sheet cells repeat six times: 18 GX and 42 GT packages per board.
    return 'schmitt_gx' if cell in (1, 2, 3) else 'schmitt_gt'


def led_on_lines(X, cell):
    """'O' or 'I': which pair of lines lights the LED of this cell."""
    return 'I' if swapped(X, cell) else 'O'


def net_L(x, y):
    return 'L%d%d' % (x, y)


def element_of(X, cell):
    """Element (X; p, q) as pins, for a cell of group X."""
    _, a, b = group_cells(X)[cell - 1]
    return X, PARTNERS[X][a - 1], PARTNERS[X][b - 1]


# ---- resistor arrays ----------------------------------------------------------------------
# A 4 x 0402 array has elements 1..4; element e lies between pads e and 9 - e.
def arr(e):
    return str(e), str(9 - e)


# LED series resistors: RN1..RN15, four pixels each: LED_RES above.
# Crossplex pin resistors: the same 1 k array.  RN16 serves X1..X4, RN17 X5 and X6.
# The elements follow the order in which the MCU's pins come round its corners, so the six PA tracks
# reach the arrays on the front layer without crossing (no via fits there: a clip is behind):
# RN16 above the MCU takes pins 2, 1, 20 (PA3, PA2, PA1), RN17 below it pins 5, 6, 7 (PA4, PA5, PA6).
PIN_RES = {3: ('RN16', 1), 2: ('RN16', 2), 1: ('RN16', 3),
           4: ('RN17', 4), 5: ('RN17', 3), 6: ('RN17', 2)}
PIN_RES_SPARE = [('RN16', 4), ('RN17', 1)]

# ---- detector channels --------------------------------------------------------------------
CHANNELS = [(x, y) for x in PINS for y in PINS if x != y]          # 30, ordered by base then emitter
# One MMDT3946 (NPN + PNP) and one 10 k array per channel.
DET_Q = {ch: 'Q%d' % (1 + i) for i, ch in enumerate(CHANNELS)}     # Q1..Q30
DET_RN = {ch: 'RN%d' % (18 + i) for i, ch in enumerate(CHANNELS)}  # RN18..RN47
# MMDT3946 pads: NPN emitter 1, base 2, collector 6; PNP emitter 4, base 5, collector 3
NPN = {'E': '1', 'B': '2', 'C': '6'}
PNP = {'E': '4', 'B': '5', 'C': '3'}
# Array elements of a detector: 1 and 2 in parallel (5 k) NPN collector -> PNP base,
# 3 PNP base -> VLOGIC, 4 output pull-down.  Pads 1, 2, 3 (one side of the array) are all the PNP
# base, pads 8, 7 the NPN collector, pad 6 VLOGIC, pad 4 the output and pad 5 GND.
DET_RC, DET_RBE, DET_RPD = (1, 2), 3, 4

# ---- reference designators ---------------------------------------------------------------
# Pixel n: decoder U<n>, latch U<60+n>, LED D<n>.
MCU_REF = 'U121'
Q_PWR, Q_LED = 'Q31', 'Q32'
# ATtiny1616 QFN-20 pin numbers
MCU_PIN = {'PA0': '19', 'PA1': '20', 'PA2': '1', 'PA3': '2', 'PA4': '5', 'PA5': '6', 'PA6': '7',
           'PA7': '8', 'PB0': '14', 'PB1': '13', 'PB2': '12', 'PB3': '11', 'PB4': '10', 'PB5': '9',
           'PC0': '15', 'PC1': '16', 'PC2': '17', 'PC3': '18', 'VCC': '4', 'GND': '3', 'EP': '21'}
MCU_SPARE = ('PA7', 'PB4', 'PB5', 'PC0', 'PC1', 'PC3')
# 74LVC2G00: gate 1 = pads 1, 2 -> 7; gate 2 = pads 5, 6 -> 3; VCC 8, GND 4
G1, G2 = ('1', '2', '7'), ('5', '6', '3')


def dec_ref(p):
    return 'U%d' % p


def latch_ref(p):
    return 'U%d' % (N_PIXELS + p)


def group_caps(X):
    """References of the 100 nF decouplers drawn in group X's sheet: one per four gate packages."""
    return ['C%d' % (5 * (X - 1) + i) for i in range(1, 6)]            # C1..C30


C_GATE, C_MCU, C_VBAT, C_VLOGIC, C_XTAL = 'C31', 'C32', 'C33', 'C34', ('C35', 'C36')
R_PWR_PU, R_LED_PD, R_GATE = 'R1', 'R2', 'R3'
# USB-C power (17 Nov 2026, replaces the six SR44 cells): J2 receptacle, R4/R5 the 5.1 k CC
# pull-downs that make any USB-C source give 5 V, U122 a 3.3 V LDO, C37 its input and C38 its output
# capacitor.  The regulated rail keeps the name VBAT so the routed board's nets stay as they are.
USB_REF, LDO_REF, R_CC, C_VBUS, C_LDO = 'J2', 'U122', ('R4', 'R5'), 'C37', 'C38'

# ---- parts --------------------------------------------------------------------------------
# key: (value, footprint, MPN, manufacturer, order code, description)
FP = 'Hyperplex:'
PARTS = {
    'gate':   ('74LVC2G00', FP + 'X2-DFN2010-8_2x1mm_P0.5mm', '74LVC2G00HD4-7', 'Diodes Incorporated', 'C842639',
               'Dual 2-input NAND, X2-DFN2010-8'),
    'schmitt_gt': ('74AUP2G132', FP + 'X2-DFN2010-8_2x1mm_P0.5mm', '74AUP2G132GT,115', 'Nexperia', 'C546076',
                   'Dual Schmitt NAND decoder, SOT833-1, 0.5 mm pitch'),
    'schmitt_gx': ('74AUP2G132', FP + 'X2SON-8_SOT1233-2', '74AUP2G132GXX', 'Nexperia', 'C546077',
                   'Dual Schmitt NAND decoder, SOT1233-2 with two centre supply lands'),
    'det':    ('MMDT3946', FP + 'SOT-363_SC-70-6', 'MMDT3946-7-F', 'Diodes Incorporated', 'C151354',
               'NPN + PNP transistor pair (3904 + 3906), SOT-363'),
    'mcu':    ('ATtiny1616-MNR', FP + 'VQFN-20-1EP_3x3mm_P0.4mm_EP1.7x1.7mm', 'ATTINY1616-MNR', 'Microchip', 'C507118',
               'tinyAVR 1-series MCU, 16 KB flash, QFN-20'),
    'xtal':   ('32.768kHz', FP + 'Crystal_SMD_3215-2Pin_3.2x1.5mm', 'Q13FC13500002', 'Seiko Epson', 'C48615',
               '32.768 kHz crystal, 7 pF, 20 ppm, FC-135'),
    'sw':     ('SKRTLAE010', FP + 'SW_Push_1P1T-MP_NO_Horizontal_Alps_SKRTLAE010', 'SKRTLAE010', 'ALPSALPINE', 'C110293',
               'Side-push tactile switch'),
    'led':    ('Red', FP + 'LED_0603_1608Metric', 'KT-0603R', 'Hubei KENTO Elec', 'C2286',
               'Red LED 0603'),
    'rn1k':   ('1kR x4', FP + 'R_Array_Convex_4x0402', '4D02WGJ0102TCE', 'UNI-ROYAL', 'C25726',
               'Resistor array 4 x 0402, 1 k 5%'),
    'rn10k':  ('10kR x4', FP + 'R_Array_Convex_4x0402', '4D02WGJ0103TCE', 'UNI-ROYAL', 'C25725',
               'Resistor array 4 x 0402, 10 k 5%'),
    'r100k':  ('100kR', FP + 'R_0402_1005Metric', '0402WGF1003TCE', 'UNI-ROYAL', 'C25741', 'Resistor 0402 1%'),
    'c100n':  ('100nF', FP + 'C_0402_1005Metric', 'CL05B104KO5NNNC', 'Samsung Electro-Mechanics', 'C1525',
               'MLCC 100 nF 16 V X7R 0402'),
    'c10u':   ('10uF', FP + 'C_0603_1608Metric', 'CL10A106KP8NNNC', 'Samsung Electro-Mechanics', 'C19702',
               'MLCC 10 uF 10 V X5R 0603'),
    'c6p8':   ('6.8pF', FP + 'C_0402_1005Metric', '0402CG6R8C500NT', 'FH (Guangdong Fenghua Advanced Tech)', 'C1576',
               'MLCC 6.8 pF 50 V C0G 0402'),
    'nfet':   ('AO3400A', FP + 'SOT-23', 'AO3400A', 'Alpha & Omega Semiconductor', 'C20917',
               'N-channel MOSFET 30 V, SOT-23'),
    'pfet':   ('AO3401A', FP + 'SOT-23', 'AO3401A', 'Alpha & Omega Semiconductor', 'C15127',
               'P-channel MOSFET 30 V, SOT-23'),
    'usbc':   ('USB-C 5V', FP + 'USB_C_Receptacle_ShouHan_TYPE-C-6P', 'TYPE-C 6P', 'SHOU HAN', 'C456012',
               'USB-C power-only receptacle, 6 pins, top mount'),
    'ldo':    ('AP2210N-3.3', FP + 'SOT-23_AP2210', 'AP2210N-3.3TRG1', 'Diodes Incorporated', 'C155508',
               '3.3 V 300 mA LDO, 13.2 V input, reverse-current protected, SOT-23-3 (1 GND, 2 VOUT, 3 VIN)'),
    'r5k1':   ('5.1kR', FP + 'R_0402_1005Metric', '0402WGF5101TCE', 'UNI-ROYAL', 'C25905', 'Resistor 0402 1%'),
    'updi':   ('UPDI', FP + 'UPDI_Pads_1x03_P2.54mm', '', '', '', 'UPDI programming holes: 1 UPDI, 2 GND, 3 VBAT (3.3 V)'),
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

    def res(net_a, net_b, ref, element):
        a, b = arr(element)
        add(net_a, ref, a)
        add(net_b, ref, b)

    # MCU
    m = MCU_REF
    add('VBAT', m, MCU_PIN['VCC'])
    add('GND', m, MCU_PIN['GND'])
    add('GND', m, MCU_PIN['EP'])
    add('UPDI', m, MCU_PIN['PA0'])
    for X in PINS:
        add('PA%d' % X, m, MCU_PIN['PA%d' % X])
        res('PA%d' % X, 'X%d' % X, *PIN_RES[X])
    add('LED_EN', m, MCU_PIN['PB0'])
    add('nPWR_EN', m, MCU_PIN['PB1'])
    add('TOSC2', m, MCU_PIN['PB2'])
    add('TOSC1', m, MCU_PIN['PB3'])
    add('BTN', m, MCU_PIN['PC2'])
    # decoupling, crystal, button, UPDI
    add('VBAT', C_MCU, 1); add('GND', C_MCU, 2)
    add('VBAT', C_VBAT, 1); add('GND', C_VBAT, 2)
    add('TOSC1', 'Y1', 1); add('TOSC2', 'Y1', 2)
    add('TOSC1', C_XTAL[0], 1); add('GND', C_XTAL[0], 2)
    add('TOSC2', C_XTAL[1], 1); add('GND', C_XTAL[1], 2)
    add('BTN', 'SW1', 2)
    for p in (1, 'MP'):                      # 1 = both outer terminals, MP = both frame tabs
        add('GND', 'SW1', p)
    add('UPDI', 'J1', 1); add('GND', 'J1', 2); add('VBAT', 'J1', 3)
    # USB-C power: 5 V from any source (5.1 k on each CC), 3.3 V LDO onto VBAT
    for p in ('A9', 'B9'):
        add('VBUS', USB_REF, p)
    for p in ('A12', 'B12', 'S1'):
        add('GND', USB_REF, p)
    add('CC1', USB_REF, 'A5'); add('CC2', USB_REF, 'B5')
    add('CC1', R_CC[0], 1); add('GND', R_CC[0], 2)
    add('CC2', R_CC[1], 1); add('GND', R_CC[1], 2)
    add('VBUS', LDO_REF, 3); add('VBAT', LDO_REF, 2); add('GND', LDO_REF, 1)
    add('VBUS', C_VBUS, 1); add('GND', C_VBUS, 2)
    add('VBAT', C_LDO, 1); add('GND', C_LDO, 2)
    # VLOGIC high-side switch (P-FET: 1 gate, 2 source, 3 drain), active-low enable, soft start
    add('nPWR_EN', R_PWR_PU, 1); add('VBAT', R_PWR_PU, 2)
    add('nPWR_EN', R_GATE, 1); add('Q31.G', R_GATE, 2)
    add('Q31.G', C_GATE, 1); add('VBAT', C_GATE, 2)
    add('Q31.G', Q_PWR, 1); add('VBAT', Q_PWR, 2); add('VLOGIC', Q_PWR, 3)
    add('VLOGIC', C_VLOGIC, 1); add('GND', C_VLOGIC, 2)
    # LED return switch (N-FET)
    add('LED_EN', R_LED_PD, 1); add('GND', R_LED_PD, 2)
    add('LED_EN', Q_LED, 1); add('GND', Q_LED, 2); add('LED_K', Q_LED, 3)
    # detectors
    for ch in CHANNELS:
        x, y = ch
        q, rn = DET_Q[ch], DET_RN[ch]
        add('X%d' % x, q, NPN['B'])
        add('X%d' % y, q, NPN['E'])
        add(q + '.C', q, NPN['C'])
        for e in DET_RC:
            res(q + '.B', q + '.C', rn, e)
        add(q + '.B', q, PNP['B'])
        res(q + '.B', 'VLOGIC', rn, DET_RBE)
        add('VLOGIC', q, PNP['E'])
        add(net_L(x, y), q, PNP['C'])
        res(net_L(x, y), 'GND', rn, DET_RPD)
    # pixels
    for X in PINS:
        for c, a, b in group_cells(X):
            n = PIXEL[(X, c)]
            ud, ul, d = dec_ref(n), latch_ref(n), 'D%d' % n
            pa, pb = PARTNERS[X][a - 1], PARTNERS[X][b - 1]
            on = (net_L(X, pa), net_L(X, pb))          # O lines
            off = (net_L(pa, X), net_L(pb, X))         # I lines
            if swapped(X, c):
                on, off = off, on
            # decoder: gate 1 = nS = NAND(on lines), gate 2 = nR = NAND(off lines)
            add(on[0], ud, G1[0]); add(on[1], ud, G1[1]); add(ul + '.nS', ud, G1[2])
            add(off[0], ud, G2[0]); add(off[1], ud, G2[1]); add(ul + '.nR', ud, G2[2])
            # latch: gate 1 = Q = NAND(nS, nQ), gate 2 = nQ = NAND(nR, Q).
            # Q joins the neighbouring pads 7 and 6, nQ the neighbouring pads 3 and 2.
            add(ul + '.nS', ul, G1[0]); add(ul + '.nQ', ul, G1[1]); add(ul + '.Q', ul, G1[2])
            add(ul + '.nR', ul, G2[0]); add(ul + '.Q', ul, G2[1]); add(ul + '.nQ', ul, G2[2])
            for u in (ud, ul):
                add('VLOGIC', u, 8)
                add('GND', u, 4)
            res(ul + '.Q', d + '.A', *LED_RES[n])
            add(d + '.A', d, 2)
            add('LED_K', d, 1)
        for cref in group_caps(X):
            add('VLOGIC', cref, 1); add('GND', cref, 2)
    return nets


def unconnected_pins():
    """Pins that are deliberately left open."""
    out = [(MCU_REF, MCU_PIN[p]) for p in MCU_SPARE]
    for ref, e in PIN_RES_SPARE:
        out += [(ref, p) for p in arr(e)]
    return out


def check():
    """Sanity checks on the crossplex addressing and the reference bookkeeping."""
    nets = netlist()
    gates = {dec_ref(p) for p in range(1, N_PIXELS + 1)}
    loads = {ch: sum(1 for ref, pin in nets[net_L(*ch)] if ref in gates) for ch in CHANNELS}
    assert set(loads.values()) == {8}, loads                    # every detector output feeds 8 gate inputs
    # no two elements share an address
    elems = set()
    for X in PINS:
        for c, a, b in group_cells(X):
            e = element_of(X, c)
            key = (e[0], frozenset(e[1:]))
            assert key not in elems
            elems.add(key)
    assert len(elems) == N_PIXELS
    assert sorted(PIXEL.values()) == list(range(1, N_PIXELS + 1))
    # no pad is on two nets, and no deliberately open pad is on a net
    seen = {}
    for net, pins in nets.items():
        for rp in pins:
            assert rp not in seen, (rp, net, seen[rp])
            seen[rp] = net
    for rp in unconnected_pins():
        assert (rp[0], str(rp[1])) not in seen, rp
    # every array element is used exactly once (or listed as spare)
    used = [LED_RES[p] for p in LED_RES] + [PIN_RES[X] for X in PINS] + PIN_RES_SPARE
    assert len(used) == len(set(used)) == 4 * 17
    return loads


# ---- detector operating point ---------------------------------------------------------------
# Supply since 17 Nov 2026: a 3.3 V LDO from USB-C (VBAT is that rail).  At 3.135-3.465 V the
# commanded PNPs saturate with a forced gain of 1.3-3.9.  Each L line falls through its 10 k pull-down
# into eight gate inputs (~20-30 pF), far slower than the 74LVC's 10 ns/V recommendation, but only the
# decoder whose two inputs were both high (the latch just written) can glitch on that edge, so a glitch
# repeats the same set/clear.  Firmware must leave >= 5 us with all PA1..PA6 as inputs between commands.
# ---------------------------------------------------------------
R_PIN = 1000.0          # crossplex pin resistor
R_C = 5000.0            # NPN collector -> PNP base (two 10 k in parallel)
R_BE = 10000.0          # PNP base -> VLOGIC
R_PD = 10000.0          # L line pull-down
V_BE = 0.70             # saturated NPN base-emitter junction at about 0.5 mA
V_EB = 0.62             # PNP base-emitter at the tens of microamps it gets here
V_SAT = 0.10            # NPN collector-emitter, saturated


def operating_point(vbat, command):
    """First-order DC currents of one write.  command 'set': X high, two partners low (the emitter
    node is a partner, carrying one string); 'clear': X low, two partners high (the emitter node is
    X, carrying both strings, so it sits higher and leaves the PNP less headroom).

    Returns (string current, PNP base current, forced gain of the PNP, emitter node voltage).
    """
    k = 1.0 if command == 'set' else 2.0
    # emitter node: ve = k/3 (vbat - V_BE) + 2/3 R_PIN ic ; ic = (vbat - ve - V_SAT - V_EB) / R_C
    ic = (vbat - k / 3 * (vbat - V_BE) - V_SAT - V_EB) / (R_C + 2 / 3 * R_PIN)
    ve = k / 3 * (vbat - V_BE) + 2 / 3 * R_PIN * ic
    i_string = (vbat - V_BE - k * R_PIN * ic) / (3 * R_PIN)
    ib_pnp = ic - V_EB / R_BE
    load = (vbat - V_SAT) / R_PD
    return i_string, ib_pnp, (load / ib_pnp if ib_pnp > 0 else float('inf')), ve


if __name__ == '__main__':
    loads = check()
    nets = netlist()
    print('nets:', len(nets), ' pins:', sum(len(v) for v in nets.values()))
    print('gate inputs per detector output:', sorted(set(loads.values())))
    print('VBAT  command  string mA  PNP base uA  PNP forced gain  emitter node V')
    for v in (3.2, 3.0, 2.7, 2.4, 2.2, 2.0):
        for cmd in ('set', 'clear'):
            i, ib, g, ve = operating_point(v, cmd)
            print(' %.1f  %-6s   %.2f       %5.0f        %5.1f            %.2f' % (v, cmd, i * 1e3, ib * 1e6, g, ve))
