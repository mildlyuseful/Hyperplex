"""Generate the Hyperplex schematic from design.py.

Writes, in the project root:
  Hyperplex.kicad_sch   root sheet (MCU, power, crossplex opto network, seven group sheet symbols)
  pixels15.kicad_sch    15 latch pixels, instantiated six times (groups 1..6)
  pixels10.kicad_sch    10 latch pixels, instantiated once (group 7)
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

    for nm in ('R_Small_US', 'C_Small', 'LED_Small', 'Crystal_Small', 'Battery_Cell'):
        stock('Device', nm)
    stock('Isolator', 'LTV-247')
    stock('Transistor_FET', 'AO3400A')
    stock('power', 'GND')
    stock('power', 'PWR_FLAG')
    s = stock('power', 'VDD', 'VBAT')
    _setprop(s, 'Value', 'VBAT')
    _setprop(s, 'Description', 'Power symbol creates a global label with name "VBAT"')
    s = stock('power', 'GND', 'LGND')
    _setprop(s, 'Value', 'LGND')
    _setprop(s, 'Description', 'Power symbol creates a global label with name "LGND" (switched logic ground)')

    # 74HC00BQ: one body style only, exposed pad as pin 15 next to pin 7
    g = stock('74xx', '74HC00', '74HC00BQ')
    g[:] = [c for c in g if not (isinstance(c, list) and c[0] == 'symbol' and c[1].endswith('_2'))]
    _setprop(g, 'Value', '74HC00BQ')
    _setprop(g, 'Datasheet', 'https://assets.nexperia.com/documents/data-sheet/74HC_HCT00.pdf')
    for sub in findall(g, 'symbol'):
        if sub[1] == '74HC00BQ_5_0':
            p7 = [p for p in findall(sub, 'pin') if find(p, 'number')[1] == '7'][0]
            find(p7, 'at')[1] = -2.54
            ep = copy.deepcopy(p7)
            find(ep, 'at')[1] = 2.54
            find(ep, 'name')[1] = 'EP'
            find(ep, 'number')[1] = '15'
            ep[1] = Sym('passive')
            find(ep, 'at')[2] = -10.16          # shorter, so its end stays clear of the LGND rail
            find(ep, 'length')[1] = 2.54
            sub.append(ep)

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
            in_bom=True, power=False):
        """refs: one reference per sheet instance. ref / val: (dx, dy, justify) or None to hide."""
        if isinstance(refs, str):
            refs = [refs] * len(self.paths)
        self.used.add(lib)
        fa = 90 if rot in (90, 270) else 0
        fields = {}
        if part:
            value, fp, mpn, mfr, code, desc = D.PARTS[part]
            fields = [('Footprint', fp), ('Datasheet', ''), ('Description', desc), ('MPN', mpn),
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

        o = ['\t(symbol (lib_id "%s:%s") (at %s %s %d) (unit %d) (exclude_from_sim no) (in_bom %s) (on_board yes) '
             '(dnp no) (uuid "%s")' % (LIB, lib, n(x), n(y), rot, unit, 'yes' if in_bom else 'no', self.u('sym')),
             prop('Reference', refs[0], ref), prop('Value', value, val)]
        for k, v in fields:
            o.append(prop(k, v, None))
        o.append('\t\t(instances (project "%s"' % PROJECT)
        for path, r in zip(self.paths, refs):
            o.append('\t\t\t(path "%s" (reference "%s") (unit %d))' % (path, r, unit))
        o.append('\t\t))\n\t)')
        self.items.append('\n'.join(o))
        res = {}
        for num, (pu, px, py) in PINS[lib].items():
            if pu in (0, unit):
                dx, dy = xform(px, py, rot)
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


# ---- pixel group sheets --------------------------------------------------------------------
def pixel_sheet(fname, groups, sheet_uuids, title):
    """One sheet shared by the given groups (all with the same number of partners)."""
    paths = ['/%s/%s' % (ROOT_UUID, sheet_uuids[X]) for X in groups]
    sh = Sheet(fname, 'A3', title, paths,
               'Generated by scripts/gen_schematic.py from scripts/design.py; do not edit by hand')
    cells = D.group_cells(groups[0])
    COLS = 5
    rows = (len(cells) + COLS - 1) // COLS
    X0, Y0, PX, PY = 27.94, 38.1, 73.66, 38.1
    sh.box(15.24, 20.32, 396.24, Y0 + rows * PY - 7.62, 'Latch pixels: one 74HC00BQ each; pins 4+5 high light the LED, '
           'pins 1+2 high clear it', (120, 60, 160))
    rail_bottom = {}
    for c, a, b in cells:
        col, row = (c - 1) % COLS, (c - 1) // COLS
        cx, cy = X0 + col * PX, Y0 + row * PY
        U = ['U%d' % D.PIXEL[(X, c)] for X in groups]
        R = ['R%d' % D.PIXEL[(X, c)] for X in groups]
        Dr = ['D%d' % D.PIXEL[(X, c)] for X in groups]
        sh.text('cell %d: partners %d, %d%s' % (c, a, b, ' (swapped: I lines light it)' if D.swapped(groups[0], c) else ''),
                cx + 7.62, cy - 7.62, 1.27, False, (120, 60, 160))
        # gate 2 (4, 5 -> 6) = nS feeds gate 3 (9, 10 -> 8) = Q; gate 1 (1, 2 -> 3) = nR feeds
        # gate 4 (12, 13 -> 11) = nQ.  This pin choice lets nS and nR run under the package.
        A = sh.sym('74HC00BQ', cx + 15.24, cy, U, part='gate', unit=2, ref=(0, -5.08, 'c'))
        B = sh.sym('74HC00BQ', cx + 38.1, cy + 2.54, U, part='gate', unit=3, ref=(0, -5.08, 'c'))
        C = sh.sym('74HC00BQ', cx + 38.1, cy + 15.24, U, part='gate', unit=4, ref=(0, 5.08, 'c'))
        Dg = sh.sym('74HC00BQ', cx + 15.24, cy + 17.78, U, part='gate', unit=1, ref=(0, 5.08, 'c'))
        on, off = ('I', 'O') if D.swapped(groups[0], c) else ('O', 'I')
        sh.hlabel('%s%d' % (on, a), *A['4'])
        sh.hlabel('%s%d' % (on, b), *A['5'])
        sh.hlabel('%s%d' % (off, a), *Dg['1'])
        sh.hlabel('%s%d' % (off, b), *Dg['2'])
        sh.wire(A['6'], B['9'])
        sh.wire(Dg['3'], C['13'])
        qx = B['8'][0] + 2.54
        # Q: gate 3 output -> gate 4 input, and on to the LED
        sh.wire(B['8'], (qx, B['8'][1]), (qx, cy + 7.62), (C['12'][0] - 2.54, cy + 7.62),
                (C['12'][0] - 2.54, C['12'][1]), C['12'])
        # nQ: gate 4 output -> gate 3 input
        sh.wire(C['11'], (qx, C['11'][1]), (qx, cy + 10.16), (B['10'][0] - 5.08, cy + 10.16),
                (B['10'][0] - 5.08, B['10'][1]), B['10'])
        r = sh.sym('R_Small_US', cx + 53.34, cy + 2.54, R, part='r1k', rot=90, ref=(0, -2.03, 'c'), val=(0, 2.03, 'c'))
        d = sh.sym('LED_Small', cx + 60.96, cy + 2.54, Dr, part='led', rot=180, ref=(0, -2.54, 'c'), val=(0, 2.54, 'c'))
        sh.wire((qx, B['8'][1]), r['1'])
        sh.wire(r['2'], d['2'])
        rx = cx + 66.04
        sh.wire(d['1'], (rx, d['1'][1]))
        if row > 0:
            sh.wire((rx, d['1'][1] - PY), (rx, d['1'][1]))
        rail_bottom[col] = (rx, d['1'][1])
    for col, (rx, ry) in rail_bottom.items():
        sh.wire((rx, ry), (rx, ry + 20.32))
        sh.glabel('LED_K', rx, ry + 20.32, 270)

    # supply bank: power units and decoupling between two rails
    by = Y0 + rows * PY + 25.4
    sh.box(15.24, by - 27.94, 396.24, by + 22.86, 'Gate supply and decoupling, VBAT to switched logic ground (gates: 74HC00BQ,115; exposed pads on floating lands)',
           (160, 60, 60))
    xs = []
    for c, a, b in cells:
        x = 30.48 + (c - 1) * 17.78
        U = ['U%d' % D.PIXEL[(X, c)] for X in groups]
        p = sh.sym('74HC00BQ', x, by, U, part='gate', unit=5, ref=(1.27, -10.16, 'l'))
        assert abs(p['14'][1] - (by - 12.7)) < 1e-6 and abs(p['7'][1] - (by + 12.7)) < 1e-6
        xs += [p['14'][0], p['7'][0]]
        sh.nc(p['15'])
    caps = [D.group_caps(X) for X in groups]
    x = 30.48 + len(cells) * 17.78
    for i in range(len(caps[0])):
        cxx = x + i * 12.7
        p = sh.sym('C_Small', cxx, by, [cc[i] for cc in caps], part='c100n', ref=(1.78, -1.27, 'l'), val=(1.78, 1.27, 'l'))
        sh.wire(p['1'], (cxx, by - 12.7))
        sh.wire(p['2'], (cxx, by + 12.7))
        xs.append(cxx)
    sh.wire((22.86, by - 12.7), (max(xs), by - 12.7))
    sh.wire((22.86, by + 12.7), (max(xs), by + 12.7))
    sh.power('VBAT', 22.86, by - 12.7)
    sh.power('LGND', 22.86, by + 12.7)
    sh.write()


# ---- root sheet ----------------------------------------------------------------------------
def root_sheet():
    sh = Sheet('Hyperplex.kicad_sch', 'A2', 'Hyperplex: 20 x 5 latched LED panel on a 7-pin crossplex',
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
        r = sh.sym('R_Small_US', p[0] + 7.62, p[1], D.PIN_RES_REF[X], part='r220', rot=90,
                   ref=(-2.79, -1.78, 'c'), val=(2.79, -1.78, 'c'))
        sh.wire(p, r['1'])
        sh.out('X%d' % X, r['2'][0], p[1], r['2'][0] + 5.08, col=COL_X)
    for key, net, col in (('PB0', 'LED_EN', COL_CTL), ('PB1', 'PWR_EN', COL_CTL), ('PB2', 'TOSC2', None),
                          ('PB3', 'TOSC1', None), ('PC2', 'BTN', None)):
        p = P[key]
        sh.stub(net, p[0] - 10.16, p[1], p[0], p[1], col=col)
    for key in ('PB4', 'PB5', 'PC0', 'PC1', 'PC3'):
        sh.nc(P[key])
    yv = my - 35.56
    sh.wire(P['VCC'], (mx, yv), (mx + 20.32, yv))
    sh.power('VBAT', mx, yv)
    c29 = sh.sym('C_Small', mx + 10.16, yv + 2.54, 'C29', part='c100n', ref=RR, val=VR)
    c30 = sh.sym('C_Small', mx + 20.32, yv + 2.54, 'C30', part='c10u', ref=RR, val=VR)
    sh.wire(c29['2'], c30['2'])
    sh.power('GND', *c30['2'])
    sh.wire(P['GND'], P['EP'])
    sh.power('GND', *P['GND'])
    # crystal
    X, Y = 40.64, 127.0
    y1 = sh.sym('Crystal_Small', X, Y, 'Y1', part='xtal', ref=(0, -5.08, 'c'), val=(0, -2.79, 'c'))
    sh.stub('TOSC1', X - 15.24, Y, y1['1'][0], Y)
    sh.out('TOSC2', y1['2'][0], Y, X + 7.62)
    c32 = sh.sym('C_Small', X - 5.08, Y + 5.08, 'C32', part='c10p', ref=RL, val=VL)
    c33 = sh.sym('C_Small', X + 5.08, Y + 5.08, 'C33', part='c10p', ref=RR, val=VR)
    sh.wire((X - 5.08, Y), c32['1'])
    sh.wire((X + 5.08, Y), c33['1'])
    sh.wire(c32['2'], (X, Y + 7.62), c33['2'])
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
    sh.box(20.32, 160.02, 149.86, 284.48, 'Power: 3 x 2 LR44, logic and LED ground switches', (170, 60, 40))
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
    # Q1: logic ground switch with soft start
    y = 236.22
    sh.stub('PWR_EN', 27.94, y, 43.18, y, col=COL_CTL)
    r150 = sh.sym('R_Small_US', 38.1, y + 5.08, 'R150', part='r100k', ref=RL, val=VL)
    sh.wire((38.1, y), r150['1'])
    sh.power('GND', *r150['2'])
    r152 = sh.sym('R_Small_US', 45.72, y, 'R152', part='r100k', rot=90, ref=(0, -2.03, 'c'), val=(0, 2.03, 'c'))
    q1 = sh.sym('AO3400A', 63.5, y, 'Q1', part='fet', ref=(6.35, -1.27, 'l'), val=(6.35, 1.27, 'l'))
    sh.wire(r152['2'], q1['1'])
    c28 = sh.sym('C_Small', 53.34, y + 5.08, 'C28', part='c100n', ref=RR, val=VR)
    sh.wire((53.34, y), c28['1'])
    sh.power('GND', *c28['2'])
    sh.wire(q1['2'], (q1['2'][0], y + 7.62))
    sh.power('GND', q1['2'][0], y + 7.62)
    yd = y - 10.16
    sh.wire(q1['3'], (q1['3'][0], yd), (99.06, yd))
    c31 = sh.sym('C_Small', 76.2, yd - 5.08, 'C31', part='c10u', ref=RR, val=VR)
    sh.wire(c31['2'], (76.2, yd))
    sh.power('VBAT', *c31['1'])
    sh.wire((88.9, yd), (88.9, yd + 2.54))
    sh.power('LGND', 88.9, yd + 2.54)
    sh.power('PWR_FLAG', 99.06, yd)
    sh.text('Soft start: R152 x C28 = 10 ms, so the logic rail charges without dipping VBAT', 27.94, 209.55, 1.27)
    # Q2: LED return switch
    y = 264.16
    q2 = sh.sym('AO3400A', 63.5, y, 'Q2', part='fet', ref=(6.35, -1.27, 'l'), val=(6.35, 1.27, 'l'))
    sh.stub('LED_EN', 27.94, y, q2['1'][0], y, col=COL_CTL)
    r151 = sh.sym('R_Small_US', 38.1, y + 5.08, 'R151', part='r100k', ref=RL, val=VL)
    sh.wire((38.1, y), r151['1'])
    sh.power('GND', *r151['2'])
    sh.wire(q2['2'], (q2['2'][0], y + 7.62))
    sh.power('GND', q2['2'][0], y + 7.62)
    sh.wire(q2['3'], (q2['3'][0], y - 7.62), (76.2, y - 7.62))
    sh.glabel('LED_K', 76.2, y - 7.62, 0)
    sh.text('LED_K: all 100 LED cathodes, PWM dimmed', 91.44, y - 6.99, 1.27)

    # ---------------- crossplex opto network ----------------
    OX, OY, PXo, PYo = 187.96, 55.88, 50.8, 30.48
    sh.box(157.48, 27.94, 482.6, 284.48, 'Crossplex opto network: 42 channels, anode Xx, cathode Xy, output Lxy '
           '(U101..U111: LTV-247-G)', (0, 80, 160))
    for x in D.PINS:
        uy = OY + (x - 1) * PYo
        partners = [y for y in D.PINS if y != x]
        for i, y in enumerate(partners):
            ux = OX + i * PXo
            ref, unit = D.OPTO[(x, y)]
            p = sh.sym('LTV-247', ux, uy, ref, part='opto', unit=unit, ref=(0, -6.35, 'c'))
            a, k, c, e = (p[q] for q in D.OPTO_PINS[unit])
            sh.stub('X%d' % x, ux - 17.78, a[1], a[0], a[1], col=COL_X)
            sh.stub('X%d' % y, ux - 17.78, k[1], k[0], k[1], col=COL_X)
            sh.wire(c, (ux + 10.16, c[1]), (ux + 10.16, uy - 10.16))
            sh.wire(e, (ux + 12.7, e[1]))
            sh.out(D.net_L(x, y), ux + 12.7, e[1], ux + 15.24, col=COL_L)
            r = sh.sym('R_Small_US', ux + 12.7, uy + 7.62, D.PULLDOWN_REF[(x, y)], part='r10k', ref=RR, val=VR)
            sh.wire((ux + 12.7, e[1]), r['1'])
            sh.wire(r['2'], (ux + 12.7, uy + 12.7))
        x_last = OX + 5 * PXo
        sh.wire((165.1, uy - 10.16), (x_last + 10.16, uy - 10.16))
        sh.power('VBAT', 165.1, uy - 10.16)
        sh.wire((OX + 12.7, uy + 12.7), (x_last + 27.94, uy + 12.7))
        sh.power('LGND', x_last + 27.94, uy + 12.7)
    # spares
    uy = OY + 7 * PYo - 2.54
    sh.text('Spare channels (not connected)', OX - 17.78, uy - 8.89, 1.27)
    for i, (ref, unit) in enumerate(D.OPTO_SPARE):
        p = sh.sym('LTV-247', OX + i * PXo, uy, ref, part='opto', unit=unit, ref=(0, -6.35, 'c'))
        for q in D.OPTO_PINS[unit]:
            sh.nc(p[q])

    # ---------------- pixel groups ----------------
    sh.box(490.22, 27.94, 574.04, 368.3, 'Pixel groups', (120, 60, 160))
    uuids = {}
    for X in D.PINS:
        nidx = len(D.PARTNERS[X])
        pins = ['O%d' % k for k in range(1, nidx + 1)] + ['I%d' % k for k in range(1, nidx + 1)]
        sy = 43.18 + (X - 1) * 45.72
        px = sorted(D.PIXEL[(X, c)] for c, _, _ in D.group_cells(X))
        su, pp = sh.sheet(523.24, sy, 33.02, 2.54 * (len(pins) + 1),
                          'Group %d (pixels %d to %d)' % (X, px[0], px[-1]),
                          'pixels15.kicad_sch' if nidx == 6 else 'pixels10.kicad_sch', pins, X + 1, 'group%d' % X)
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
    pixel_sheet('pixels15.kicad_sch', [1, 2, 3, 4, 5, 6], uuids, 'Hyperplex pixel group (15 pixels), groups 1 to 6')
    pixel_sheet('pixels10.kicad_sch', [7], uuids, 'Hyperplex pixel group (10 pixels), group 7')
    print('wrote Hyperplex.kicad_sch, pixels15.kicad_sch, pixels10.kicad_sch, Hyperplex.kicad_sym, sym-lib-table')
