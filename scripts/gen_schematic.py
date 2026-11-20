"""Generate the Hyperplex schematic from design.py.

Writes, in the project root:
  Hyperplex.kicad_sch   root sheet (MCU, power, crossplex detectors, six group sheet symbols)
  pixels10.kicad_sch    10 latch pixels, instantiated six times (groups 1..6)
  Hyperplex.kicad_sym   every symbol used
  sym-lib-table

Run:  py -3.11 gen_schematic.py     then  py -3.11 check_schematic.py
"""
import copy
import os
import uuid

import design as D
import kilib
from sexpr import parse, dump, find, findall, Sym, S

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PROJECT = 'Hyperplex'
LIB = 'Hyperplex'
NS = uuid.UUID('6ee62bb2-73b4-48c8-9b40-8bcdcd06e942')
ROOT_UUID = str(NS)

COL_X = (200, 100, 0)       # crossplex nodes
COL_L = (0, 100, 180)       # opto outputs
COL_CTL = (0, 130, 60)      # control nets


def uid(key):
    return str(uuid.uuid5(NS, key))


def n(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def pt(x, y):
    return (round(x, 4), round(y, 4))


# ---- symbol library ------------------------------------------------------------------------
FONT = '(effects (font (size 1.27 1.27))%s)'


def _prop(name, value, x, y, hide=False):
    return '(property "%s" "%s" (at %s %s 0) %s)' % (name, value, n(x), n(y), FONT % (' (hide yes)' if hide else ''))


def boxsym(name, prefix, x0, y0, x1, y1, pins, desc=''):
    """Rectangular symbol. pins: (number, name, x, y, angle, electrical type)."""
    out = ['(symbol "%s" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)' % name,
           _prop('Reference', prefix, x0, y1 + 1.27), _prop('Value', name, x0, y0 - 1.27),
           _prop('Footprint', '', 0, 0, True), _prop('Datasheet', '', 0, 0, True),
           _prop('Description', desc, 0, 0, True),
           '(symbol "%s_0_1" (rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type default)) '
           '(fill (type background))))' % (name, n(x0), n(y1), n(x1), n(y0)),
           '(symbol "%s_1_1"' % name]
    for num, pname, x, y, ang, et in pins:
        out.append('(pin %s line (at %s %s %s) (length 2.54) (name "%s" %s) (number "%s" %s))'
                   % (et, n(x), n(y), n(ang), pname, FONT % '', num, FONT % ''))
    out.append(') (embedded_fonts no))')
    return parse('\n'.join(out))


def _setprop(sym, name, value):
    for p in findall(sym, 'property'):
        if p[1] == name:
            p[2] = value


def build_lib():
    L = {}

    def stock(lib, name, newname=None):
        s = kilib.get_symbol(lib, name, newname)
        L[s[1]] = s
        return s

    for nm in ('R_Small_US', 'C_Small', 'LED_Small', 'Crystal_Small', 'Battery_Cell', 'R_Pack04_Split'):
        stock('Device', nm)
    stock('Transistor_FET', 'AO3400A')
    stock('Transistor_FET', 'AO3401A')
    stock('power', 'GND')
    stock('power', 'PWR_FLAG')
    s = stock('power', 'VDD', 'VBAT')
    _setprop(s, 'Value', 'VBAT')
    _setprop(s, 'Description', 'Power symbol creates a global label with name "VBAT"')
    s = stock('power', 'VDD', 'VLOGIC')
    _setprop(s, 'Value', 'VLOGIC')
    _setprop(s, 'Description', 'Power symbol creates a global label with name "VLOGIC" (switched logic supply)')

    # 74LVC2G00: gate 1 = pins 1, 2 -> 7; gate 2 = pins 5, 6 -> 3; power unit 8, 4
    g = stock('74xGxx', '74LVC2G00')
    _setprop(g, 'Datasheet', 'https://www.diodes.com/assets/Datasheets/74LVC2G00.pdf')
    assert {p[1]: p[0] for p in kilib.pins(g)} == {'1': 1, '2': 1, '7': 1, '5': 2, '6': 2, '3': 2, '8': 3, '4': 3}

    # Preserve the established gate geometry and match the TI DYY pin table.
    quad = copy.deepcopy(g)
    kilib.rename(quad, 'SN74HCS00')
    _setprop(quad, 'Value', 'SN74HCS00')
    _setprop(quad, 'Datasheet', 'https://www.ti.com/lit/ds/symlink/sn74hcs00.pdf')
    _setprop(quad, 'Description', 'Four 2-input Schmitt NAND gates')
    originals = findall(quad, 'symbol')
    for sub in originals:
        quad.remove(sub)
    for new, old, mapping in ((1,1,dict(zip(('1','2','7'),D.G1))),
                              (2,2,dict(zip(('5','6','3'),D.G2))),
                              (3,1,dict(zip(('1','2','7'),D.G3))),
                              (4,2,dict(zip(('5','6','3'),D.G4))),
                              (5,3,{'8':'14','4':'7'})):
        for orig in originals:
            _, source_unit, style = orig[1].rsplit('_', 2)
            if int(source_unit) != old:
                continue
            sub = copy.deepcopy(orig)
            sub[1] = f'SN74HCS00_{new}_{style}'
            for pin in findall(sub, 'pin'):
                number = find(pin, 'number')
                number[1] = mapping[number[1]]
            quad.insert(-1, sub)
    L['SN74HCS00'] = quad

    # MMDT3946: unit 1 = NPN (pads 1 E, 2 B, 6 C), unit 2 = PNP (pads 4 E, 5 B, 3 C).  The stock
    # symbol numbers the transistors the other way round from the Diodes datasheet, so name the
    # pins plainly.
    q = stock('Transistor_BJT', 'MMDT3946')
    _setprop(q, 'Datasheet', 'https://www.diodes.com/assets/Datasheets/ds30123.pdf')
    want = dict(list({D.NPN[k]: (1, k) for k in 'EBC'}.items()) + list({D.PNP[k]: (2, k) for k in 'EBC'}.items()))
    for sub in findall(q, 'symbol'):
        for p in findall(sub, 'pin'):
            num = find(p, 'number')[1]
            unit, role = want[num]
            assert sub[1] == 'MMDT3946_%d_1' % unit and find(p, 'name')[1][0] == role, (sub[1], num)
            find(p, 'name')[1] = role

    # MCU: pins rearranged for wiring; numbers, names and types taken from the stock symbol
    st = kilib.get_symbol('MCU_Microchip_ATtiny', 'ATtiny1616-M')
    info = {p[1]: (p[2], p[7]) for p in kilib.pins(st)}                 # number -> (name, type)
    pos = {}
    for i in range(8):
        pos['PA%d' % i] = (15.24, 17.78 - 5.08 * i, 180)
    for k, y in (('PB0', 17.78), ('PB1', 15.24), ('PB2', 10.16), ('PB3', 7.62), ('PB4', 2.54), ('PB5', 0),
                 ('PC0', -5.08), ('PC1', -7.62), ('PC2', -12.7), ('PC3', -15.24)):
        pos[k] = (-15.24, y, 0)
    pos['VCC'] = (0, 27.94, 270)
    pos['GND'] = (0, -27.94, 90)
    pos['EP'] = (2.54, -27.94, 90)
    pins = []
    for key, num in D.MCU_PIN.items():
        name, et = info[num]
        assert key in ('EP',) or name.endswith(key), (key, name)
        x, y, a = pos[key]
        pins.append((num, name, x, y, a, et))
    assert len(pins) == len(info) == 21
    L['ATtiny1616-MNR'] = boxsym('ATtiny1616-MNR', 'U', -12.7, -25.4, 12.7, 25.4, pins,
                                 'tinyAVR 1-series MCU, 16 KB flash, QFN-20')
    L['SKRTLAE010'] = boxsym('SKRTLAE010', 'SW', -5.08, -5.08, 5.08, 5.08, [
        ('2', 'SW', -7.62, 0, 0, 'passive'), ('1', 'COM', 7.62, 1.27, 180, 'passive'),
        ('MP', 'FRAME', 7.62, -1.27, 180, 'passive')],
        'Side-push tactile switch: 2 = contact, 1 = common (both outer terminals), MP = frame tabs')
    L['UPDI_Pads'] = boxsym('UPDI_Pads', 'J', -7.62, -7.62, 7.62, 7.62, [
        ('1', 'UPDI', -10.16, 0, 0, 'passive'), ('3', 'VBAT', 0, 10.16, 270, 'passive'),
        ('2', 'GND', 0, -10.16, 90, 'passive')], 'UPDI programming holes')
    return L


LIBSYM = build_lib()
PINS = {}       # lib name -> {number: (unit, x, y)}
for _name, _s in LIBSYM.items():
    PINS[_name] = {p[1]: (p[0], p[3], p[4]) for p in kilib.pins(_s)}


def xform(px, py, rot):
    """Library pin offset (y up) -> sheet offset (y down) for a symbol rotated rot degrees CCW."""
    x, y = px, -py
    return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[rot]


# ---- sheet builder -------------------------------------------------------------------------
class Sheet:
    def __init__(self, fname, paper, title, paths, comment=''):
        self.fname, self.paper, self.title, self.paths, self.comment = fname, paper, title, paths, comment
        self.items = []
        self.wires = []          # (p, q, colour)
        self.pinpts = set()
        self.used = set()
        self.cnt = 0
        self.pwr = 0

    def u(self, kind):
        self.cnt += 1
        return uid('%s/%s/%d' % (self.fname, kind, self.cnt))

    # symbols
    def sym(self, lib, x, y, refs, value='', part=None, rot=0, unit=1, ref=None, val=None,
            in_bom=True, power=False, mirror=None):
        """refs: one reference per sheet instance. ref / val: (dx, dy, justify) or None to hide.
        unit: one unit, or one per sheet instance (the units of a part must then share one shape;
        the pin positions returned are keyed by the first instance's pin numbers).
        mirror: 'x' flips the symbol top to bottom (only with rot 0)."""
        if isinstance(refs, str):
            refs = [refs] * len(self.paths)
        units = list(unit) if isinstance(unit, (list, tuple)) else [unit] * len(self.paths)
        unit = units[0]
        assert mirror in (None, 'x') and not (mirror and rot)
        self.used.add(lib)
        fa = 90 if rot in (90, 270) else 0
        fields = {}
        if part:
            value, fp, mpn, mfr, code, desc = D.PARTS[part]
            datasheet = 'https://www.ti.com/lit/ds/symlink/sn74hcs00.pdf' if part == 'pixel' else ''
            fields = [('Footprint', fp), ('Datasheet', datasheet), ('Description', desc), ('MPN', mpn),
                      ('Manufacturer', mfr), ('LCSC', code)]
        else:
            fields = [('Footprint', ''), ('Datasheet', ''), ('Description', '')]

        def prop(name, v, place):
            if place is None:
                return '\t\t(property "%s" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))' % (
                    name, v, n(x), n(y))
            dx, dy, just = place
            j = '' if just == 'c' else ' (justify %s)' % {'l': 'left', 'r': 'right'}[just]
            return '\t\t(property "%s" "%s" (at %s %s %d) (effects (font (size 1.27 1.27))%s))' % (
                name, v, n(x + dx), n(y + dy), fa, j)

        o = ['\t(symbol (lib_id "%s:%s") (at %s %s %d)%s (unit %d) (exclude_from_sim no) (in_bom %s) (on_board yes) '
             '(dnp no) (uuid "%s")' % (LIB, lib, n(x), n(y), rot, ' (mirror x)' if mirror else '', unit,
                                       'yes' if in_bom else 'no', self.u('sym')),
             prop('Reference', refs[0], ref), prop('Value', value, val)]
        for k, v in fields:
            o.append(prop(k, v, None))
        o.append('\t\t(instances (project "%s"' % PROJECT)
        for path, r, un in zip(self.paths, refs, units):
            o.append('\t\t\t(path "%s" (reference "%s") (unit %d))' % (path, r, un))
        o.append('\t\t))\n\t)')
        self.items.append('\n'.join(o))
        res = {}
        for num, (pu, px, py) in PINS[lib].items():
            if pu in (0, unit):
                dx, dy = (px, py) if mirror else xform(px, py, rot)
                res[num] = pt(x + dx, y + dy)
                self.pinpts.add(res[num])
        return res

    def power(self, name, x, y):
        self.pwr += 1
        refs = ['#PWR%d%03d' % (i + 1, self.pwr) for i in range(len(self.paths))]
        if name == 'PWR_FLAG':
            refs = ['#FLG%d%03d' % (i + 1, self.pwr) for i in range(len(self.paths))]
        dy = 3.81 if name in ('GND', 'LGND') else -3.81
        self.sym(name, x, y, refs, name, val=(0, dy, 'c'), power=True)

    # wiring
    def wire(self, *pts, col=None):
        pts = [pt(*p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a != b:
                assert a[0] == b[0] or a[1] == b[1], (a, b)
                self.wires.append((a, b, col))

    def label(self, name, x, y, rot=0, col=None):
        c = ' (color %d %d %d 1)' % col if col else ''
        just = 'left bottom' if rot in (0, 90) else 'right bottom'
        self.items.append('\t(label "%s" (at %s %s %d) (effects (font (size 1.27 1.27)%s) (justify %s)) (uuid "%s"))'
                          % (name, n(x), n(y), rot, c, just, self.u('label')))

    def stub(self, name, x0, y0, x1, y1, col=None):
        """Wire from (x0, y0) to (x1, y1), labelled at its left end."""
        self.wire((x0, y0), (x1, y1), col=col)
        self.label(name, min(x0, x1), y0, 0, col)

    def out(self, name, x0, y0, x1, col=None):
        """Wire from (x0, y0) right to x1, labelled at its right end (text continues to the right)."""
        self.wire((x0, y0), (x1, y0), col=col)
        self.label(name, x1, y0, 0, col)

    def glabel(self, name, x, y, rot=0):
        just = 'left' if rot in (0, 90) else 'right'
        self.items.append('\t(global_label "%s" (shape passive) (at %s %s %d) (effects (font (size 1.27 1.27)) '
                          '(justify %s)) (uuid "%s")\n\t\t(property "Intersheetrefs" "${INTERSHEET_REFS}" (at 0 0 0) '
                          '(effects (font (size 1.27 1.27)) (hide yes)))\n\t)' % (name, n(x), n(y), rot, just,
                                                                                 self.u('glabel')))

    def hlabel(self, name, x, y, rot=180):
        just = 'left' if rot in (0, 90) else 'right'
        self.items.append('\t(hierarchical_label "%s" (shape input) (at %s %s %d) (effects (font (size 1.27 1.27)) '
                          '(justify %s)) (uuid "%s"))' % (name, n(x), n(y), rot, just, self.u('hlabel')))

    def nc(self, p):
        self.items.append('\t(no_connect (at %s %s) (uuid "%s"))' % (n(p[0]), n(p[1]), self.u('nc')))

    def text(self, s, x, y, size=1.27, bold=False, col=None):
        c = ' (color %d %d %d 1)' % col if col else ''
        self.items.append('\t(text "%s" (exclude_from_sim no) (at %s %s 0) (effects (font (size %s %s)%s%s) '
                          '(justify left bottom)) (uuid "%s"))' % (s, n(x), n(y), n(size), n(size),
                                                                  ' (bold yes)' if bold else '', c, self.u('text')))

    def box(self, x0, y0, x1, y1, title, col):
        self.items.append('\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.3) (type dash) (color %d %d %d 1)) '
                          '(fill (type none)) (uuid "%s"))' % (n(x0), n(y0), n(x1), n(y1), col[0], col[1], col[2],
                                                               self.u('rect')))
        self.text(title, x0 + 2.54, y0 + 6.35, 2.54, True, col)

    def sheet(self, x, y, w, h, name, fname, pins, page, key):
        su = uid('sheet/' + key)
        o = ['\t(sheet (at %s %s) (size %s %s) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
             '(stroke (width 0.1524) (type solid)) (fill (color 255 255 220 1)) (uuid "%s")' % (n(x), n(y), n(w), n(h), su),
             '\t\t(property "Sheetname" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left bottom)))'
             % (name, n(x), n(y - 0.7)),
             '\t\t(property "Sheetfile" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left top)))'
             % (fname, n(x), n(y + h + 0.6))]
        res = {}
        for i, pn in enumerate(pins):
            py = y + 2.54 * (i + 1)
            o.append('\t\t(pin "%s" input (at %s %s 180) (uuid "%s") (effects (font (size 1.27 1.27)) (justify left)))'
                     % (pn, n(x), n(py), uid('sheetpin/%s/%s' % (key, pn))))
            res[pn] = pt(x, py)
            self.pinpts.add(res[pn])
        o.append('\t\t(instances (project "%s" (path "/%s" (page "%d"))))\n\t)' % (PROJECT, ROOT_UUID, page))
        self.items.append('\n'.join(o))
        return su, res

    # output
    def _finish_wires(self):
        """Split wires at every node lying on them, then put junctions where three or more ends meet."""
        nodes = set(self.pinpts)
        for a, b, _ in self.wires:
            nodes.add(a)
            nodes.add(b)
        segs = []
        for a, b, col in self.wires:
            lo, hi = min(a, b), max(a, b)
            if a[0] == b[0]:
                mid = sorted(p for p in nodes if p[0] == a[0] and lo[1] < p[1] < hi[1])
            else:
                mid = sorted(p for p in nodes if p[1] == a[1] and lo[0] < p[0] < hi[0])
            chain = [lo] + mid + [hi]
            segs += [(p, q, col) for p, q in zip(chain, chain[1:])]
        segs = sorted(set(segs), key=lambda s: (s[0], s[1]))
        ends = {}
        for a, b, _ in segs:
            ends[a] = ends.get(a, 0) + 1
            ends[b] = ends.get(b, 0) + 1
        out = []
        for a, b, col in segs:
            c = ' (color %d %d %d 1)' % col if col else ''
            out.append('\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)%s) (uuid "%s"))'
                       % (n(a[0]), n(a[1]), n(b[0]), n(b[1]), c, self.u('wire')))
        for p in sorted(ends):
            if ends[p] + (1 if p in self.pinpts else 0) >= 3:
                out.append('\t(junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid "%s"))'
                           % (n(p[0]), n(p[1]), self.u('junction')))
        return out

    def write(self, root=False, file_uuid=None):
        o = ['(kicad_sch', '\t(version 20250114)', '\t(generator "eeschema")', '\t(generator_version "9.0")',
             '\t(uuid "%s")' % (file_uuid or uid('file/' + self.fname)), '\t(paper "%s")' % self.paper,
             '\t(title_block\n\t\t(title "%s")\n\t\t(company "Hyperplex")\n\t\t(comment 1 "%s")\n\t)' % (
                 self.title, self.comment),
             '\t(lib_symbols']
        for name in sorted(self.used):
            s = copy.deepcopy(LIBSYM[name])
            s[1] = '%s:%s' % (LIB, name)
            o.append('\t\t' + dump(s, 2))
        o.append('\t)')
        o += self.items
        o += self._finish_wires()
        if root:
            o.append('\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)')
        o.append('\t(embedded_fonts no)\n)\n')
        with open(os.path.join(ROOT, self.fname), 'w', encoding='utf8', newline='\n') as f:
            f.write('\n'.join(o))


# ---- pixel group sheet ---------------------------------------------------------------------
def pixel_sheet(fname, groups, sheet_uuids, title):
    """One sheet shared by the given groups (all with the same number of partners)."""
    paths = ['/%s/%s' % (ROOT_UUID, sheet_uuids[X]) for X in groups]
    sh = Sheet(fname, 'A2', title, paths,
               'Generated by scripts/gen_schematic.py from scripts/design.py; do not edit by hand')
    cells = D.group_cells(groups[0])
    COLS = 5
    rows = (len(cells) + COLS - 1) // COLS
    X0, Y0, PX, PY = 27.94, 45.72, 104.14, 40.64
    XR = X0 + (COLS - 1) * PX + 101.6
    VIO = (120, 60, 160)
    sh.box(15.24, 20.32, XR, Y0 + rows * PY - 5.08, 'SN74HCS00 pixels: gates A/B decode, gates C/D latch. '
           'LED resistors are elements of the 1 kOhm x4 arrays RN1..RN15', VIO)
    rail_bottom = {}
    for c, a, b in cells:
        col, row = (c - 1) % COLS, (c - 1) // COLS
        cx, cy = X0 + col * PX, Y0 + row * PY
        px = [D.PIXEL[(X, c)] for X in groups]
        UD = [D.dec_ref(p) for p in px]
        RN = [D.LED_RES[p][0] for p in px]
        RU = [D.LED_RES[p][1] for p in px]
        Dr = ['D%d' % p for p in px]
        sw = D.swapped(groups[0], c)
        sh.text('cell %d: partners %d, %d%s' % (c, a, b, ' (swapped: I lines light it)' if sw else ''),
                cx + 7.62, cy - 8.89, 1.27, False, VIO)
        A = sh.sym('SN74HCS00', cx + 20.32, cy, UD, part='pixel', unit=1, ref=(0, -6.35, 'c'))
        B = sh.sym('SN74HCS00', cx + 20.32, cy + 17.78, UD, part='pixel', unit=2, ref=(0, 6.35, 'c'))
        Q = sh.sym('SN74HCS00', cx + 55.88, cy + 2.54, UD, part='pixel', unit=3, ref=(0, -6.35, 'c'))
        NQ = sh.sym('SN74HCS00', cx + 55.88, cy + 15.24, UD, part='pixel', unit=4, ref=(0, 6.35, 'c'), mirror='x')
        on, off = ('I', 'O') if sw else ('O', 'I')
        sh.hlabel('%s%d' % (on, a), *A[D.G1[0]])
        sh.hlabel('%s%d' % (on, b), *A[D.G1[1]])
        sh.hlabel('%s%d' % (off, a), *B[D.G2[0]])
        sh.hlabel('%s%d' % (off, b), *B[D.G2[1]])
        sh.wire(A[D.G1[2]], Q[D.G3[0]])
        sh.wire(B[D.G2[2]], NQ[D.G4[0]])
        qo, nqo = Q[D.G3[2]], NQ[D.G4[2]]
        qx = qo[0] + 2.54
        qin, nqin = NQ[D.G4[1]], Q[D.G3[1]]
        # Q: latch gate 1 output -> gate 2 input, and on to the LED
        sh.wire(qo, (qx, qo[1]), (qx, cy + 7.62), (qin[0] - 2.54, cy + 7.62), (qin[0] - 2.54, qin[1]), qin)
        # nQ: latch gate 2 output -> gate 1 input
        sh.wire(nqo, (qx, nqo[1]), (qx, cy + 10.16), (nqin[0] - 5.08, cy + 10.16), (nqin[0] - 5.08, nqin[1]), nqin)
        ra, rb = D.arr(RU[0])
        r = sh.sym('R_Pack04_Split', qx + 7.62, qo[1], RN, part='rn1k', rot=270, unit=RU, ref=(0, -2.54, 'c'))
        d = sh.sym('LED_Small', qx + 16.51, qo[1], Dr, part='led', rot=180, ref=(0, -2.54, 'c'), val=(0, 2.54, 'c'))
        sh.wire((qx, qo[1]), r[ra])
        sh.wire(r[rb], d['2'])
        rx = qx + 21.59
        sh.wire(d['1'], (rx, d['1'][1]))
        if row > 0:
            sh.wire((rx, d['1'][1] - PY), (rx, d['1'][1]))
        rail_bottom[col] = (rx, d['1'][1])
    for col, (rx, ry) in rail_bottom.items():
        sh.wire((rx, ry), (rx, ry + 25.4))
        sh.glabel('LED_K', rx, ry + 25.4, 270)

    # supply bank: power units and decoupling between two rails
    by = Y0 + rows * PY + 33.02
    sh.box(15.24, by - 25.4, XR, by + 22.86, 'Gate supply and decoupling, switched VLOGIC to GND '
           '(one 100 nF per two pixel packages)', (160, 60, 60))
    yt, yb = by - 10.16, by + 10.16
    xs = []
    for c, a, b in cells:
        x = 30.48 + (c - 1) * 25.4
        U = [D.dec_ref(D.PIXEL[(X, c)]) for X in groups]
        p = sh.sym('SN74HCS00', x, by, U, part='pixel', unit=5, ref=(1.27, -7.62, 'l'))
        assert abs(p['14'][1] - yt) < 1e-6 and abs(p['7'][1] - yb) < 1e-6
        xs.append(x)
    caps = [D.group_caps(X) for X in groups]
    x0 = 30.48 + 2 * len(cells) * 12.7
    for i in range(len(caps[0])):
        cxx = x0 + i * 12.7
        p = sh.sym('C_Small', cxx, by, [cc[i] for cc in caps], part='c100n', ref=(1.78, -1.27, 'l'), val=(1.78, 1.27, 'l'))
        sh.wire(p['1'], (cxx, yt))
        sh.wire(p['2'], (cxx, yb))
        xs.append(cxx)
    sh.wire((22.86, yt), (max(xs), yt))
    sh.wire((22.86, yb), (max(xs), yb))
    sh.power('VLOGIC', 22.86, yt)
    sh.power('GND', 22.86, yb)
    sh.write()


# ---- root sheet ----------------------------------------------------------------------------
def root_sheet():
    sh = Sheet('Hyperplex.kicad_sch', 'A2', 'Hyperplex: four 3 x 5 digits, 60 latched LEDs on a 6-pin crossplex',
               ['/' + ROOT_UUID],
               'Generated by scripts/gen_schematic.py from scripts/design.py; do not edit by hand')
    RL, RR = (-1.78, -1.27, 'r'), (1.78, -1.27, 'l')        # passive text left / right of a vertical part
    VL, VR = (-1.78, 1.27, 'r'), (1.78, 1.27, 'l')

    # ---------------- MCU ----------------
    sh.box(20.32, 27.94, 149.86, 149.86, 'MCU, clock, button, UPDI', (0, 110, 110))
    mx, my = 83.82, 83.82
    m = sh.sym('ATtiny1616-MNR', mx, my, D.MCU_REF, part='mcu', ref=(-3.81, -29.21, 'r'), val=(-3.81, -26.92, 'r'))
    P = {k: m[v] for k, v in D.MCU_PIN.items()}
    sh.out('UPDI', P['PA0'][0], P['PA0'][1], P['PA0'][0] + 2.54)
    for X in D.PINS:
        p = P['PA%d' % X]
        rn, e = D.PIN_RES[X]
        ra, rb = D.arr(e)
        r = sh.sym('R_Pack04_Split', p[0] + 8.89, p[1], rn, part='rn1k', rot=270, unit=e, ref=(0, -2.03, 'c'))
        sh.wire(p, r[ra])
        sh.out('X%d' % X, r[rb][0], p[1], r[rb][0] + 5.08, col=COL_X)
    sh.text('RN16, RN17: 1 kOhm x4,', 124.46, 60.96, 1.27)
    sh.text('pin resistors', 124.46, 63.5, 1.27)
    sh.text('Spare elements', 124.46, 83.82, 1.27)
    for i, (rn, e) in enumerate(D.PIN_RES_SPARE):
        r = sh.sym('R_Pack04_Split', 127.0 + 10.16 * i, 91.44, rn, part='rn1k', unit=e, ref=(1.78, 0, 'l'))
        for q in D.arr(e):
            sh.nc(r[q])
    for key, net, col in (('PB0', 'LED_EN', COL_CTL), ('PB1', 'nPWR_EN', COL_CTL), ('PB2', 'TOSC2', None),
                          ('PB3', 'TOSC1', None), ('PC2', 'BTN', None)):
        p = P[key]
        sh.stub(net, p[0] - 10.16, p[1], p[0], p[1], col=col)
    for key in D.MCU_SPARE:
        sh.nc(P[key])
    yv = my - 35.56
    sh.wire(P['VCC'], (mx, yv), (mx + 20.32, yv))
    sh.power('VBAT', mx, yv)
    c1 = sh.sym('C_Small', mx + 10.16, yv + 2.54, D.C_MCU, part='c100n', ref=RR, val=VR)
    c2 = sh.sym('C_Small', mx + 20.32, yv + 2.54, D.C_VBAT, part='c10u', ref=RR, val=VR)
    sh.wire(c1['2'], c2['2'])
    sh.power('GND', *c2['2'])
    sh.wire(P['GND'], P['EP'])
    sh.power('GND', *P['GND'])
    # crystal
    X, Y = 40.64, 127.0
    y1 = sh.sym('Crystal_Small', X, Y, 'Y1', part='xtal', ref=(0, -5.08, 'c'), val=(0, -2.79, 'c'))
    sh.stub('TOSC1', X - 15.24, Y, y1['1'][0], Y)
    sh.out('TOSC2', y1['2'][0], Y, X + 7.62)
    ca = sh.sym('C_Small', X - 5.08, Y + 5.08, D.C_XTAL[0], part='c6p8', ref=RL, val=VL)
    cb = sh.sym('C_Small', X + 5.08, Y + 5.08, D.C_XTAL[1], part='c6p8', ref=RR, val=VR)
    sh.wire((X - 5.08, Y), ca['1'])
    sh.wire((X + 5.08, Y), cb['1'])
    sh.wire(ca['2'], (X, Y + 7.62), cb['2'])
    sh.power('GND', X, Y + 7.62)
    # button
    bx, by = 86.36, 132.08
    sw = sh.sym('SKRTLAE010', bx, by, 'SW1', part='sw', ref=(-5.08, -8.89, 'l'), val=(-5.08, -6.6, 'l'))
    sh.stub('BTN', bx - 17.78, by, sw['2'][0], by)
    sh.wire(sw['1'], sw['MP'], (sw['MP'][0], by + 7.62))
    sh.power('GND', sw['MP'][0], by + 7.62)
    # UPDI pads
    jx, jy = 124.46, 129.54
    j = sh.sym('UPDI_Pads', jx, jy, 'J1', part='updi', ref=(8.89, -1.27, 'l'), val=(8.89, 1.27, 'l'), in_bom=False)
    sh.stub('UPDI', jx - 20.32, jy, j['1'][0], jy)
    sh.power('VBAT', *j['3'])
    sh.power('GND', *j['2'])
    sh.text('Holes on a 2.54 mm pitch, not populated', 101.6, 147.32, 1.27)

    # ---------------- power ----------------
    sh.box(20.32, 160.02, 149.86, 284.48, 'Power: 2S3P SR44, logic and LED switches', (170, 60, 40))
    yt, yb = 180.34, 200.66
    for s in range(3):
        x = 35.56 + 12.7 * s
        hi = sh.sym('Battery_Cell', x, 185.42, 'BT%d' % (2 * s + 1), part='cell', ref=(2.54, -1.9, 'l'), val=(2.54, 0.64, 'l'))
        lo = sh.sym('Battery_Cell', x, 198.12, 'BT%d' % (2 * s + 2), part='cell', ref=(2.54, -1.9, 'l'), val=(2.54, 0.64, 'l'))
        assert abs(hi['1'][1] - yt) < 1e-6 and abs(lo['2'][1] - yb) < 1e-6
        sh.wire(hi['2'], lo['1'])
    sh.wire((35.56, yt), (86.36, yt))
    sh.wire((35.56, yb), (86.36, yb))
    sh.power('VBAT', 73.66, yt)
    sh.power('PWR_FLAG', 86.36, yt)
    sh.power('GND', 73.66, yb)
    sh.power('PWR_FLAG', 86.36, yb)
    # Q31: high-side VLOGIC switch (P-FET, source up), active-low enable, soft start
    y = 229.87
    yr = y - 7.62
    sh.stub('nPWR_EN', 27.94, y, 43.18, y, col=COL_CTL)
    rpu = sh.sym('R_Small_US', 38.1, y - 5.08, D.R_PWR_PU, part='r100k', rot=180, ref=(-1.78, -1.27, 'l'), val=(-1.78, 1.27, 'l'))
    sh.wire((38.1, y), rpu['1'])
    rg = sh.sym('R_Small_US', 45.72, y, D.R_GATE, part='r100k', rot=90, ref=(0, 2.03, 'c'), val=(0, 4.06, 'c'))
    q1 = sh.sym('AO3401A', 63.5, y, D.Q_PWR, part='pfet', mirror='x', ref=(6.35, -1.27, 'l'), val=(6.35, 1.27, 'l'))
    sh.wire(rg['2'], q1['1'])
    cg = sh.sym('C_Small', 53.34, y - 5.08, D.C_GATE, part='c100n', rot=180, ref=(1.78, -1.27, 'r'), val=(1.78, 1.27, 'r'))
    sh.wire((53.34, y), cg['1'])
    sh.wire(rpu['2'], cg['2'], (q1['2'][0], yr), q1['2'])
    sh.power('VBAT', 45.72, yr)
    yd = y + 10.16
    sh.wire(q1['3'], (q1['3'][0], yd), (99.06, yd))
    cl = sh.sym('C_Small', 76.2, yd + 5.08, D.C_VLOGIC, part='c10u', ref=RR, val=VR)
    sh.wire((76.2, yd), cl['1'])
    sh.power('GND', *cl['2'])
    sh.power('VLOGIC', 88.9, yd)
    sh.power('PWR_FLAG', 99.06, yd)
    sh.text('nPWR_EN low switches the logic supply on; R1 holds it off while the MCU is in reset.', 27.94, 209.55, 1.27)
    sh.text('Soft start: R3 x C31 = 10 ms, so VLOGIC charges without dipping VBAT.', 27.94, 212.09, 1.27)
    # Q32: LED return switch
    y = 266.7
    q2 = sh.sym('AO3400A', 63.5, y, D.Q_LED, part='nfet', ref=(6.35, -1.27, 'l'), val=(6.35, 1.27, 'l'))
    sh.stub('LED_EN', 27.94, y, q2['1'][0], y, col=COL_CTL)
    rpd = sh.sym('R_Small_US', 38.1, y + 5.08, D.R_LED_PD, part='r100k', ref=RL, val=VL)
    sh.wire((38.1, y), rpd['1'])
    sh.power('GND', *rpd['2'])
    sh.wire(q2['2'], (q2['2'][0], y + 7.62))
    sh.power('GND', q2['2'][0], y + 7.62)
    sh.wire(q2['3'], (q2['3'][0], y - 7.62), (76.2, y - 7.62))
    sh.glabel('LED_K', 76.2, y - 7.62, 0)
    sh.text('LED_K: all 60 LED cathodes, PWM dimmed', 91.44, y - 6.99, 1.27)

    # ---------------- crossplex detectors ----------------
    OX, OY, PXo, PYo = 187.96, 71.12, 60.96, 40.64
    sh.box(157.48, 27.94, 482.6, 297.18, 'Crossplex detectors: 30 channels, base on Xx, emitter on Xy, output Lxy', (0, 80, 160))
    sh.text('Each channel: Q<n> = MMDT3946-7-F (A: NPN, B: PNP) and RN<n+17> = 10 kOhm x4 (A and B in parallel: collector to base; '
            'C: base to VLOGIC; D: pull-down).', 160.02, 39.37, 1.27)
    sh.text('Current from Xx to Xy through the NPN base-emitter junction turns the PNP on and drives Lxy high.',
            160.02, 41.91, 1.27)
    for x in D.PINS:
        uy = OY + (x - 1) * PYo
        yv, yg, yb = uy - 20.32, uy + 12.7, uy - 7.62
        partners = [y for y in D.PINS if y != x]
        for i, y in enumerate(partners):
            ux = OX + i * PXo
            ch = (x, y)
            q, rn = D.DET_Q[ch], D.DET_RN[ch]
            t1 = sh.sym('MMDT3946', ux, uy, q, part='det', unit=1, ref=(-1.27, -5.08, 'r'))
            t2 = sh.sym('MMDT3946', ux + 30.48, yb, q, part='det', unit=2, mirror='x', ref=(6.35, 0, 'l'))
            nb, nc_, ne = (t1[D.NPN[k]] for k in 'BCE')
            pb, pc, pe = (t2[D.PNP[k]] for k in 'BCE')
            assert abs(pb[1] - yb) < 1e-6 and pe[1] < pc[1]
            sh.stub('X%d' % x, ux - 17.78, uy, nb[0], uy, col=COL_X)
            sh.wire(ne, (ne[0], uy + 7.62))
            sh.stub('X%d' % y, ux - 17.78, uy + 7.62, ne[0], uy + 7.62, col=COL_X)
            # collector -> two array elements in parallel -> PNP base
            e1, e2 = D.DET_RC
            r1 = sh.sym('R_Pack04_Split', ux + 12.7, yb, rn, part='rn10k', rot=90, unit=e1, ref=(0, -2.03, 'c'))
            r2 = sh.sym('R_Pack04_Split', ux + 12.7, yb - 5.08, rn, part='rn10k', rot=90, unit=e2, ref=(0, -2.03, 'c'))
            (a1, b1), (a2, b2) = D.arr(e1), D.arr(e2)
            sh.wire(nc_, (nc_[0], yb), r1[b1])
            sh.wire((ux + 5.08, yb), (ux + 5.08, yb - 5.08), r2[b2])
            sh.wire(r1[a1], pb)
            sh.wire(r2[a2], (ux + 20.32, yb - 5.08), (ux + 20.32, yb))
            # base -> VLOGIC
            a3, b3 = D.arr(D.DET_RBE)
            r3 = sh.sym('R_Pack04_Split', ux + 22.86, yb - 7.62, rn, part='rn10k', unit=D.DET_RBE, ref=(1.78, 0, 'l'))
            sh.wire(r3[a3], (ux + 22.86, yb))
            sh.wire(r3[b3], (ux + 22.86, yv))
            sh.wire(pe, (pe[0], yv))
            # output and its pull-down
            sh.wire(pc, (pc[0], uy))
            sh.out(D.net_L(x, y), pc[0], uy, pc[0] + 5.08, col=COL_L)
            a4, b4 = D.arr(D.DET_RPD)
            r4 = sh.sym('R_Pack04_Split', pc[0], uy + 5.08, rn, part='rn10k', rot=180, unit=D.DET_RPD, ref=(1.78, 0, 'l'))
            sh.wire((pc[0], uy), r4[a4])
            sh.wire(r4[b4], (pc[0], yg))
        x_last = OX + (len(partners) - 1) * PXo
        sh.wire((165.1, yv), (x_last + 33.02, yv))
        sh.power('VLOGIC', 165.1, yv)
        sh.wire((OX + 33.02, yg), (x_last + 40.64, yg))
        sh.power('GND', x_last + 40.64, yg)

    # ---------------- pixel groups ----------------
    sh.box(490.22, 27.94, 574.04, 312.42, 'Pixel groups', (120, 60, 160))
    uuids = {}
    for X in D.PINS:
        nidx = len(D.PARTNERS[X])
        pins = ['O%d' % k for k in range(1, nidx + 1)] + ['I%d' % k for k in range(1, nidx + 1)]
        sy = 43.18 + (X - 1) * 45.72
        px = sorted(D.PIXEL[(X, c)] for c, _, _ in D.group_cells(X))
        su, pp = sh.sheet(523.24, sy, 33.02, 2.54 * (len(pins) + 1),
                          'Group %d (pixels %d to %d)' % (X, px[0], px[-1]),
                          'pixels10.kicad_sch', pins, X + 1, 'group%d' % X)
        uuids[X] = su
        for k in range(1, nidx + 1):
            pa = D.PARTNERS[X][k - 1]
            for pn, net in (('O%d' % k, D.net_L(X, pa)), ('I%d' % k, D.net_L(pa, X))):
                q = pp[pn]
                sh.stub(net, q[0] - 12.7, q[1], q[0], q[1], col=COL_L)
    sh.write(root=True, file_uuid=ROOT_UUID)
    return uuids


def write_library():
    o = ['(kicad_symbol_lib', '\t(version 20241209)', '\t(generator "kicad_symbol_editor")',
         '\t(generator_version "9.0")']
    for name in sorted(LIBSYM):
        o.append('\t' + dump(LIBSYM[name], 1))
    o.append(')\n')
    with open(os.path.join(ROOT, 'Hyperplex.kicad_sym'), 'w', encoding='utf8', newline='\n') as f:
        f.write('\n'.join(o))
    with open(os.path.join(ROOT, 'sym-lib-table'), 'w', encoding='utf8', newline='\n') as f:
        f.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "Hyperplex")(type "KiCad")'
                '(uri "${KIPRJMOD}/Hyperplex.kicad_sym")(options "")(descr "Hyperplex project symbols"))\n)\n')


if __name__ == '__main__':
    D.check()
    write_library()
    uuids = root_sheet()
    pixel_sheet('pixels10.kicad_sch', D.PINS, uuids, 'Hyperplex pixel group (10 pixels), groups 1 to 6')
    print('wrote Hyperplex.kicad_sch, pixels10.kicad_sch, Hyperplex.kicad_sym, sym-lib-table')


