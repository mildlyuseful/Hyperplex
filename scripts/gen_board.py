"""Generate Hyperplex.kicad_pcb from the schematic netlist and design.py.

Everything is on a 0.25 mm grid: tracks 0.125 mm, clearance 0.11 mm, vias 0.45 / 0.3 mm.
  1. placement (panel, LED resistor arrays, latch field, detectors, MCU and power groups, clips)
  2. fixed patterns: latch cells, power rails, the via-free LED panel and its fan-out
  3. a grid router (A*) for every remaining connection

Run:  py -3.11 gen_board.py [--stage 1|2|3]     then  py -3.11 check_board.py
"""
import copy
import heapq
import math
import pickle
import random
import os
import subprocess
import sys
import time
import uuid

import design as D
from sexpr import parse, dump, find, findall, Sym

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
BUILD = os.path.join(ROOT, '.build')
PRETTY = os.path.join(ROOT, 'Hyperplex.pretty')
CLI = next(p for p in (r'C:/Users/dylan/AppData/Local/Backplane/kicad/10.99.0-bp.6/bin/kicad-cli.exe',
                       r'C:/Program Files/KiCad/9.0/bin/kicad-cli.exe') if os.path.isfile(p))
NS = uuid.UUID('6ee62bb2-73b4-48c8-9b40-8bcdcd06e942')

# ---- board constants -----------------------------------------------------------------------
G = 0.25                      # routing grid
W, H = 62.0, 62.0             # board size
RC = 3.0                      # corner radius
RC_BL = 4.5                   # bottom-left corner: concentric with the keyring hole
TRACK, VIA_D, VIA_H = 0.125, 0.45, 0.3
T_PAD = 0.215                 # a track node must be this far from foreign copper (0.11 clearance)
NX, NY = int(round(W / G)) + 1, int(round(H / G)) + 1
N = NX * NY
F, I1, I2, B = 0, 1, 2, 3
LNAME = ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu']
HOLE = (RC_BL, H - RC_BL, 2.0)   # keyring hole: x, y, radius; copper stays 2 mm away

# LED panel
PX0, PY0, PITCH = 10.0, 2.0, 3.0
# latch field
CELL_X0, CELL_PX, CELL_PY = 3.0, 4.0, 5.75
# clips on the back: reference -> (x, y, rotation); the open side is footprint +X
CLIPS = {'BT1': (7.0, 8.0, 180), 'BT2': (23.5, 7.0, 90), 'BT3': (55.0, 8.0, 0), 'BT4': (38.5, 7.0, 90),
         'BT5': (23.5, 55.0, 270), 'BT6': (38.5, 55.0, 270)}
CLIP_KEEP = 4.25              # no B.Cu copper and no vias under the cell's contact face


def uid(key):
    return str(uuid.uuid5(NS, 'pcb/' + key))


def rnd(v):
    return round(v / G) * G


# ---- netlist -------------------------------------------------------------------------------
def load_netlist():
    os.makedirs(BUILD, exist_ok=True)
    out = os.path.join(BUILD, 'Hyperplex.net')
    subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', out,
                    os.path.join(ROOT, 'Hyperplex.kicad_sch')], capture_output=True, text=True)
    tree = parse(open(out, encoding='utf8').read())
    comps = {}
    for c in findall(find(tree, 'components'), 'comp'):
        props = {}
        for p in findall(c, 'property'):
            v = find(p, 'value')
            props[find(p, 'name')[1]] = v[1] if v is not None and len(v) > 1 else ''
        sp = find(c, 'sheetpath')
        desc = ''
        for fl in findall(find(c, 'fields'), 'field'):
            if find(fl, 'name')[1] == 'Description' and len(fl) > 2:
                desc = fl[2]
        comps[find(c, 'ref')[1]] = dict(
            desc=desc,
            fp=find(c, 'footprint')[1].split(':')[1], value=find(c, 'value')[1],
            path=find(sp, 'tstamps')[1] + find(c, 'tstamps')[1],
            sheetname=props.get('Sheetname', ''), sheetfile=props.get('Sheetfile', ''), props=props)
    nets, pin_net = {}, {}
    for n_ in findall(find(tree, 'nets'), 'net'):
        name = find(n_, 'name')[1]
        nets[name] = [(find(nd, 'ref')[1], find(nd, 'pin')[1]) for nd in findall(n_, 'node')]
        for rp in nets[name]:
            pin_net[rp] = name
    return comps, nets, pin_net


COMPS, NETS, PIN_NET = load_netlist()
NET_ID = {name: i + 1 for i, name in enumerate(sorted(NETS))}
NET_NAME = {i: n for n, i in NET_ID.items()}


def nid(ref, pin):
    return NET_ID[PIN_NET[(ref, str(pin))]]


# ---- footprints ----------------------------------------------------------------------------
class FP:
    def __init__(self, name):
        self.name = name
        self.tree = parse(open(os.path.join(PRETTY, name + '.kicad_mod'), encoding='utf8').read())
        self.pads = []
        for p in findall(self.tree, 'pad'):
            at, sz, dr = find(p, 'at'), find(p, 'size'), find(p, 'drill')
            layers = [str(v) for v in find(p, 'layers')[1:]]
            x, y = float(at[1]), float(at[2])
            w, h = float(sz[1]), float(sz[2])
            if str(p[3]) == 'custom':            # QFN corner pads: same extent as their neighbours
                w, h = (0.8, 0.2) if abs(x) > abs(y) else (0.2, 0.8)
            self.pads.append(dict(num=str(p[1]), kind=str(p[2]), shape=str(p[3]), x=x, y=y, w=w, h=h,
                                  layers=layers, drill=float(dr[1]) if dr else 0.0))


FPS = {}


def fp_of(ref):
    name = COMPS[ref]['fp']
    if name not in FPS:
        FPS[name] = FP(name)
    return FPS[name]


PL = {}          # reference -> (x, y, rotation, on the back)


def place(ref, x, y, rot=0, back=False):
    assert ref in COMPS and ref not in PL, ref
    PL[ref] = (x, y, rot % 360, back)


def xf(ref, lx, ly):
    """Footprint-local point -> board point."""
    x, y, rot, back = PL[ref]
    if back:
        ly = -ly
    c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[rot]
    return x + lx * c + ly * s, y - lx * s + ly * c


def pads_abs(ref):
    """Copper pads of a placed part: dicts with board position, half sizes, layers and net."""
    x0, y0, rot, back = PL[ref]
    res = []
    for p in fp_of(ref).pads:
        if not any(l.endswith('.Cu') for l in p['layers']):
            continue
        x, y = xf(ref, p['x'], p['y'])
        w, h = (p['h'], p['w']) if rot in (90, 270) else (p['w'], p['h'])
        if '*.Cu' in p['layers']:
            layers = [F, I1, I2, B]
        else:
            layers = [B if back else F]
        net = nid(ref, p['num']) if (ref, p['num']) in PIN_NET else -1
        res.append(dict(ref=ref, num=p['num'], x=x, y=y, hw=w / 2, hh=h / 2, layers=layers, net=net,
                        circle=p['shape'] == 'circle', kind=p['kind'], drill=p['drill']))
    return res


def pad_xy(ref, num):
    for p in fp_of(ref).pads:
        if p['num'] == str(num):
            return xf(ref, p['x'], p['y'])
    raise KeyError((ref, num))


# ---- grid state ----------------------------------------------------------------------------
own = [0] * (4 * N)           # 0 free, -1 blocked, n > 0: only net n may put copper here
novia = bytearray(N)
segs = []                     # (layer, x1, y1, x2, y2, net)
vias = []                     # (x, y, net)
parent, members, netset = {}, {}, {}
errors = []
REC = None                    # while routing: the record of the net being routed, for rip-up
VIA_OFF = [dx + dy * NX for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
NEAR_OFF = VIA_OFF + [-2, 2, -2 * NX, 2 * NX]


def node(x, y):
    ix, iy = int(round(x / G)), int(round(y / G))
    assert abs(ix * G - x) < 1e-6 and abs(iy * G - y) < 1e-6, (x, y)
    assert 0 <= ix < NX and 0 <= iy < NY, (x, y)
    return iy * NX + ix


def nxy(i):
    return (i % NX) * G, (i // NX) * G


def claim(s, net):
    o = own[s]
    if o == 0:
        own[s] = net
    elif o != net:
        own[s] = -1


def near_nodes(xa, ya, xb, yb, T):
    """Grid nodes within T of the box (xa, ya)-(xb, yb): yields (index, x, y)."""
    for iy in range(max(0, int(math.ceil((ya - T) / G - 1e-9))), min(NY - 1, int(math.floor((yb + T) / G + 1e-9))) + 1):
        for ix in range(max(0, int(math.ceil((xa - T) / G - 1e-9))), min(NX - 1, int(math.floor((xb + T) / G + 1e-9))) + 1):
            yield iy * NX + ix, ix * G, iy * G


def d_rect(px, py, cx, cy, hw, hh):
    return math.hypot(max(abs(px - cx) - hw, 0.0), max(abs(py - cy) - hh, 0.0))


def d_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


# connectivity: union-find per net over the grid states that carry its copper
K4 = 4 * N


def find_(net, s):
    k = net * K4 + s
    r = k
    while parent[r] != r:
        r = parent[r]
    while parent[k] != r:
        parent[k], k = r, parent[k]
    return r


def add_node(net, s):
    k = net * K4 + s
    if k not in parent:
        parent[k] = k
        members[k] = {s}
        netset.setdefault(net, set()).add(s)


def union(net, a, b):
    ra, rb = find_(net, a), find_(net, b)
    if ra == rb:
        return
    if len(members[ra]) < len(members[rb]):
        ra, rb = rb, ra
    parent[rb] = ra
    members[ra] |= members.pop(rb)


def comps_of(net):
    return {find_(net, s) for s in netset.get(net, ())}


def put_track(net, layer, a, b, check=True):
    """Copper between two grid nodes in line (indices a, b) on one layer."""
    step = (1 if b > a else -1) * (1 if abs(b - a) < NX and a // NX == b // NX else NX)
    assert (b - a) % step == 0, (nxy(a), nxy(b))
    base = layer * N
    i, last = a, None
    while True:
        s = base + i
        if check and own[s] not in (0, net):
            errors.append('track of %s blocked at %s on %s by %s' % (NET_NAME[net], nxy(i), LNAME[layer],
                                                                    NET_NAME.get(own[s], own[s])))
        own[s] = net
        add_node(net, s)
        if last is not None:
            union(net, last, s)
        last = s
        if i == b:
            break
        i += step
    x1, y1 = nxy(a)
    x2, y2 = nxy(b)
    if a != b:
        segs.append((layer, x1, y1, x2, y2, net))


def track(net, layer, pts):
    for p, q in zip(pts, pts[1:]):
        put_track(net, layer, node(*p), node(*q))


def can_via(i, net):
    if novia[i]:
        return False
    for base in (0, N, 2 * N, 3 * N):
        for off in VIA_OFF:
            o = own[base + i + off]
            if o != 0 and o != net:
                return False
    return True


def put_via(net, i, check=True):
    if check and not can_via(i, net):
        errors.append('via of %s blocked at %s' % (NET_NAME[net], nxy(i)))
    for base in (0, N, 2 * N, 3 * N):
        for off in VIA_OFF:
            own[base + i + off] = net
        add_node(net, base + i)
    for base in (N, 2 * N, 3 * N):
        union(net, i, base + i)
    for off in NEAR_OFF:
        novia[i + off] += 1
    x, y = nxy(i)
    vias.append((x, y, net))


def via(net, x, y):
    put_via(net, node(x, y))


def raw_seg(net, layer, x1, y1, x2, y2):
    """Off-grid copper (MCU fan-out): claims the nodes around it."""
    for s, px, py in near_nodes(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2), 0.26):
        if d_seg(px, py, x1, y1, x2, y2) < 0.26 - 1e-9:
            claim(layer * N + s, net)
    segs.append((layer, x1, y1, x2, y2, net))


# ---- placement -----------------------------------------------------------------------------
def led_x(col):
    return PX0 + 12.0 * (col // 3) + 3.0 * (col % 3)


def led_y(row):
    return PY0 + PITCH * row


SLOT_CELL = {D.cell_slot(X, c): (X, c) for X in D.PINS for c, _, _ in D.group_cells(X)}
FEEDS = []       # LED feeds left to right: dict(src x, pixel, array index, element index 0..3)
for _col in range(D.FIELD_COLS):
    for _row in range(D.FIELD_ROWS):
        _lr, _lc = D.slot_led(_row, _col)
        _j = 4 * _col + _row
        FEEDS.append(dict(j=_j, xs=led_x(_lc) + 0.75 + 0.25 * (_j % 5), led_row=_lr, led_col=_lc,
                          pixel=_lr * D.COLS + _lc + 1, arr=_col, el=_row))
ARR_X = []
for _i in range(D.FIELD_COLS):
    _m = rnd(sum(f['xs'] for f in FEEDS[4 * _i:4 * _i + 4]) / 4)
    ARR_X.append(max(_m, ARR_X[-1] + 2.5) if ARR_X else _m)
for _f in FEEDS:
    _f['xd'] = ARR_X[_f['arr']] - 0.75 + 0.5 * _f['el']
# fan-out levels: within a run of feeds shifting the same way, the one that travels under the
# others turns lowest
_i = 0
while _i < len(FEEDS):
    _sg = (FEEDS[_i]['xd'] > FEEDS[_i]['xs']) - (FEEDS[_i]['xd'] < FEEDS[_i]['xs'])
    _k = _i
    while _k < len(FEEDS) and ((FEEDS[_k]['xd'] > FEEDS[_k]['xs']) - (FEEDS[_k]['xd'] < FEEDS[_k]['xs'])) == _sg:
        _k += 1
    for _q in range(_i, _k):
        FEEDS[_q]['lev'] = 0 if _sg == 0 else (_k - 1 - _q if _sg > 0 else _q - _i)
    _i = _k
Y_LEV0 = led_y(4) + 1.5                                     # first fan-out row under the panel
ARR_Y = rnd(Y_LEV0 + 0.25 * max(f['lev'] for f in FEEDS) + 1.25)
Y_CAP_T = ARR_Y + 3.75                                      # top row of decoupling caps and the VLOGIC spine
CELL_Y0 = Y_CAP_T + 4.75
CELL_Y = [CELL_Y0 + CELL_PY * r for r in range(D.FIELD_ROWS)]
Y_CAP_B = CELL_Y[-1] + 3.25                                 # bottom row of caps and the GND spine
CELL_X = [CELL_X0 + CELL_PX * i for i in range(D.FIELD_COLS)]
MCU_XY = (5.5, 7.5)
DET_SLOTS = []


def do_placement():
    # LEDs: cathode pad up, anode pad down
    for p in range(1, D.N_PIXELS + 1):
        r, c = D.pixel_rc(p)
        place('D%d' % p, led_x(c), led_y(r), 270)
    for i in range(D.FIELD_COLS):
        place('RN%d' % (i + 1), ARR_X[i], ARR_Y, 90)
    # latch field
    for (row, col), (X, c) in SLOT_CELL.items():
        p = D.PIXEL[(X, c)]
        place(D.dec_ref(p), CELL_X[col], CELL_Y[row], 0)
        place(D.latch_ref(p), CELL_X[col], CELL_Y[row] - 2.5, 0)
    caps = ['C%d' % k for k in range(1, 31)]
    for i in range(D.FIELD_COLS - 1):
        place(caps.pop(0), CELL_X[i] + 2.0, Y_CAP_T, 180)
    for i in range(D.FIELD_COLS - 1):
        place(caps.pop(0), CELL_X[i] + 2.0, Y_CAP_B, 180)
    place(caps.pop(0), 60.75, 53.75, 90)
    place(caps.pop(0), 60.75, 57.0, 90)
    # clips
    for ref, (x, y, rot) in CLIPS.items():
        place(ref, x, y, rot, back=True)
    # detectors: a grid of slots in the bottom band, skipping the keyring corner
    y0 = Y_CAP_B + 2.5
    for r in range(4):
        for k in range(8):
            qx, qy = 4.25 + 7.25 * k, y0 + 3.25 * r
            if math.hypot(max(qx - 2.25 - HOLE[0], 0, HOLE[0] - qx - 4.75), max(qy - 1.25 - HOLE[1], 0, HOLE[1] - qy - 1.25)) < HOLE[2] + 2.0 + 0.1:
                continue
            DET_SLOTS.append((qx, qy))
    assert len(DET_SLOTS) >= len(D.CHANNELS), len(DET_SLOTS)

    def gx(g):                      # centre x of a group's block
        return CELL_X[5 * ((g - 1) % 3) + 2]
    chans = sorted(D.CHANNELS, key=lambda ch: (gx(ch[0]) + gx(ch[1]), ch))
    slots = sorted(DET_SLOTS[:len(chans)], key=lambda s: (s[0], s[1]))
    for ch, (qx, qy) in zip(chans, slots):
        place(D.DET_Q[ch], qx, qy, 0)
        place(D.DET_RN[ch], qx + 3.25, qy, 0)
    # MCU group, left of the panel
    mx, my = MCU_XY
    place(D.MCU_REF, mx, my, 0)
    place(D.C_MCU, 1.5, 8.0, 0)                  # ground pad towards pin 3, VBAT pad outside: the two supplies do not cross
    place(D.C_VBAT, 2.0, 5.0, 270)               # ground pad at the bottom, facing the MCU cap's
    place('Y1', 7.0, 11.5, 180)                 # TOSC1 pad on the left: the lines from pins 11 and 12 do not cross
    place(D.C_XTAL[0], 5.75, 13.75, 270)
    place(D.C_XTAL[1], 8.25, 13.75, 270)
    place('RN16', 4.5, 3.25, 90)
    place('RN17', 2.25, 11.75, 180)
    place('SW1', 1.8, 18.0, 270)
    # power group, right of the panel
    place(D.Q_LED, 58.5, 2.75, 0)
    place(D.R_LED_PD, 58.5, 5.25, 0)
    place(D.Q_PWR, 58.5, 7.75, 0)
    place(D.R_PWR_PU, 56.5, 10.0, 0)
    place(D.R_GATE, 58.5, 10.0, 0)
    place(D.C_GATE, 60.5, 10.0, 0)
    place(D.C_VLOGIC, 57.25, 11.75, 0)
    place('J1', 59.75, 17.0, 90)
    missing = sorted(set(COMPS) - set(PL))
    assert not missing, missing


# ---- obstacles -----------------------------------------------------------------------------
ACCESS = {}      # (ref, pad number) -> grid states inside the pad


CORNERS = [(RC, RC, RC), (W - RC, RC, RC), (W - RC, H - RC, RC), (RC_BL, H - RC_BL, RC_BL)]   # centre x, y, radius


def inside_board(x, y, m):
    """True if (x, y) is at least m inside the rounded outline."""
    if x < m or y < m or x > W - m or y > H - m:
        return False
    for cx, cy, r in CORNERS:
        if (x < cx) == (cx < W / 2) and (y < cy) == (cy < H / 2):
            return math.hypot(x - cx, y - cy) <= r - m
    return True


def do_obstacles():
    for i in range(N):
        x, y = nxy(i)
        if not inside_board(x, y, 0.4) or math.hypot(x - HOLE[0], y - HOLE[1]) < HOLE[2] + 2.0 + TRACK / 2:
            for base in (0, N, 2 * N, 3 * N):
                own[base + i] = -1
            novia[i] = 1
        elif not inside_board(x, y, 0.3 + VIA_D / 2 + 0.05):
            novia[i] = 1
    for ref in PL:
        for k_pad, p in enumerate(pads_abs(ref)):
            r = p['hw']
            if p['kind'] == 'np_thru_hole':
                for s, px, py in near_nodes(p['x'], p['y'], p['x'], p['y'], r + 0.33):
                    if math.hypot(px - p['x'], py - p['y']) < r + 0.33:
                        for base in (0, N, 2 * N, 3 * N):
                            own[base + s] = -1
                        novia[s] = 1
                continue
            acc = []
            for s, px, py in near_nodes(p['x'] - p['hw'], p['y'] - p['hh'], p['x'] + p['hw'], p['y'] + p['hh'], 0.5):
                d = math.hypot(px - p['x'], py - p['y']) - r if p['circle'] else d_rect(px, py, p['x'], p['y'], p['hw'], p['hh'])
                if d < 0.30:
                    novia[s] = 1
                if d < T_PAD - 1e-9:
                    for l in p['layers']:
                        claim(l * N + s, p['net'])
                if p['circle']:
                    ins = math.hypot(px - p['x'], py - p['y']) <= r - 0.02
                else:
                    ins = abs(px - p['x']) <= p['hw'] - 0.02 and abs(py - p['y']) <= p['hh'] - 0.02
                if ins:
                    acc += [l * N + s for l in p['layers']]
            ACCESS[(ref, p['num'], k_pad)] = acc
    # clips: nothing on B.Cu and no vias under the cell's contact face, except a corridor from the
    # centre pad to the open side
    for ref, (cx, cy, rot) in CLIPS.items():
        for s, px, py in near_nodes(cx, cy, cx, cy, CLIP_KEEP + 0.3):
            d = math.hypot(px - cx, py - cy)
            if d < CLIP_KEEP + 0.3:
                novia[s] = 1
            if d < CLIP_KEEP and own[B * N + s] == 0:
                own[B * N + s] = -1
        dx, dy = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}[rot]
        net = nid(ref, 2)
        k = 3.25
        while k <= CLIP_KEEP + 0.01:
            own[B * N + node(cx + dx * k, cy + dy * k)] = net
            k += G
    # pads become connectivity components; pads with no node inside are reported
    for (ref, num, k_pad), acc in ACCESS.items():
        if (ref, num) not in PIN_NET:
            continue
        net = nid(ref, num)
        good = [s for s in acc if own[s] == net]
        ACCESS[(ref, num, k_pad)] = good
        if not good and len(NETS[PIN_NET[(ref, num)]]) > 1 and ref != D.MCU_REF:
            errors.append('no grid node inside pad %s.%s' % (ref, num))
        for s in good:
            add_node(net, s)
            union(net, good[0], s)


def mcu_fanout():
    """The QFN's pads are on a 0.4 mm pitch: each used pad gets a short stub out to a grid node."""
    ref = D.MCU_REF
    mx, my = MCU_XY
    ends = {}
    for p in fp_of(ref).pads:
        if p['num'] in ('', '21') or len(NETS[PIN_NET[(ref, p['num'])]]) < 2:
            continue
        net = nid(ref, p['num'])
        if abs(p['x']) > abs(p['y']):
            sx = 1 if p['x'] > 0 else -1
            pts = [(p['x'], p['y']), (sx * 2.0, p['y']), (sx * 2.5, p['y'] * 1.25)]
        else:
            sy = 1 if p['y'] > 0 else -1
            pts = [(p['x'], p['y']), (p['x'], sy * 2.0), (p['x'] * 1.25, sy * 2.5)]
        for a, b in zip(pts, pts[1:]):
            raw_seg(net, F, mx + a[0], my + a[1], mx + b[0], my + b[1])
        s = node(mx + pts[-1][0], my + pts[-1][1])
        if own[s] != net:
            errors.append('MCU stub end of pad %s is not free' % p['num'])
        own[s] = net
        add_node(net, s)
        ends[p['num']] = s
        for key, acc in ACCESS.items():
            if key[0] == ref and key[1] == p['num']:
                for o in acc:
                    union(net, o, s)
    # ground pin 3 joins the exposed pad directly
    gnd = nid(ref, 3)
    raw_seg(gnd, F, mx - 1.45, my, mx - 0.5, my)
    ep = [acc for key, acc in ACCESS.items() if key[0] == ref and key[1] == '21'][0]
    union(gnd, ends['3'], ep[0])


# ---- fixed patterns ------------------------------------------------------------------------
def cell_pattern(row, col):
    X, c = SLOT_CELL[(row, col)]
    p = D.PIXEL[(X, c)]
    d, l = D.dec_ref(p), D.latch_ref(p)
    cx, cy = CELL_X[col], CELL_Y[row]

    def t(net, pts):
        track(net, F, [(cx + x, cy + y) for x, y in pts])

    def v(net, x, y):
        via(net, cx + x, cy + y)
    vcc, gnd = nid(d, 8), nid(d, 4)
    t(vcc, [(-0.75, -0.5), (-1.5, -0.5)])          # VLOGIC: out to the column's front-layer rail, no via
    t(vcc, [(-0.75, -3.0), (-1.5, -3.0)])
    t(gnd, [(0.75, 0.5), (1.5, 0.5)]); v(gnd, 1.5, 0.5)
    t(gnd, [(0.75, -2.0), (1.5, -2.0)]); v(gnd, 1.5, -2.0)
    n = nid(d, 1); t(n, [(-0.75, 0.5), (-0.75, 1.25)]); v(n, -0.75, 1.25)
    n = nid(d, 2); t(n, [(-0.25, 0.5), (-0.25, 2.0)]); v(n, -0.25, 2.0)
    n = nid(d, 6); t(n, [(0.25, -0.5), (0.25, -1.25)]); v(n, 0.25, -1.25)
    n = nid(d, 5); t(n, [(0.75, -0.5), (0.75, -1.25), (1.0, -1.25)]); v(n, 1.0, -1.25)
    t(nid(d, 7), [(-0.25, -0.5), (-0.25, -1.0), (-0.75, -1.0), (-0.75, -2.0)])                     # nS
    t(nid(d, 3), [(0.25, 0.5), (0.25, 1.0), (2.0, 1.0), (2.0, -3.0), (0.75, -3.0)])              # nR
    t(nid(l, 2), [(-0.25, -2.0), (-0.25, -1.75), (0.25, -1.75), (0.25, -2.0)])                   # nQ
    q = nid(l, 7)
    t(q, [(-0.25, -3.0), (-0.25, -3.25), (0.25, -3.25), (0.25, -3.0)])
    t(q, [(0.25, -3.25), (0.25, -3.5), (0.5, -3.5), (0.5, -3.75)]); v(q, 0.5, -3.75)


def rails():
    """VLOGIC: a front-layer rail down the left of every cell column, from the top decoupling cap's pad
    to the bottom one's, joined by a spine on In1 through one via per column.  With no VLOGIC vias in
    the cells, four straight lanes per column and eight per row stay open on the other layers.
    GND: a rail on In1 down the right of every column (two vias per cell), a spine along the bottom,
    and a via beside each cap's ground pad."""
    vcc, gnd = NET_ID['VLOGIC'], NET_ID['GND']
    for k, x in enumerate(CELL_X):
        track(vcc, F, [(x - 1.5, Y_CAP_T), (x - 1.5, Y_CAP_B if k else CELL_Y[-1] - 0.5)])
        track(vcc, I1, [(x - 1.5, Y_CAP_T), (x - 1.5, Y_CAP_T + 0.75)])
        via(vcc, x - 1.5, Y_CAP_T + 0.75)
        track(gnd, I1, [(x + 1.5, Y_CAP_T + 0.75), (x + 1.5, Y_CAP_B)])
        if k < len(CELL_X) - 1:
            track(gnd, F, [(x + 1.5, Y_CAP_T), (x + 1.5, Y_CAP_T + 0.75)])
            via(gnd, x + 1.5, Y_CAP_T + 0.75)
            track(gnd, F, [(x + 1.5, Y_CAP_B), (x + 1.5, Y_CAP_B - 0.75)])
            via(gnd, x + 1.5, Y_CAP_B - 0.75)
    track(vcc, I1, [(CELL_X[0] - 1.5, Y_CAP_T), (CELL_X[-1] - 1.5, Y_CAP_T)])
    track(gnd, I1, [(CELL_X[0] + 1.5, Y_CAP_B), (CELL_X[-1] + 1.5, Y_CAP_B)])


def panel():
    k_net = NET_ID['LED_K']
    cols = [led_x(c) for c in range(D.COLS)]
    for xc in cols:
        track(k_net, F, [(xc - 0.75, 0.5), (xc - 0.75, led_y(4) - 0.75)])
        for r in range(D.ROWS):
            track(k_net, F, [(xc - 0.75, led_y(r) - 0.75), (xc - 0.25, led_y(r) - 0.75)])
    track(k_net, F, [(cols[0] - 0.75, 0.5), (cols[-1] - 0.75, 0.5)])
    for f in FEEDS:
        ref = 'D%d' % f['pixel']
        net = nid(ref, 2)
        xc, yr = led_x(f['led_col']), led_y(f['led_row'])
        ylev = Y_LEV0 + 0.25 * f['lev']
        pts = [(xc + 0.25, yr + 0.75), (f['xs'], yr + 0.75), (f['xs'], ylev), (f['xd'], ylev), (f['xd'], ARR_Y - 0.5)]
        track(net, F, pts)
        # the array element's other end: a stub down to a via, the vias staggered in two rows
        rn = 'RN%d' % (f['arr'] + 1)
        qn = nid(rn, f['el'] + 1)
        yv = ARR_Y + (1.5 if f['el'] % 2 == 0 else 2.25)
        track(qn, F, [(f['xd'], ARR_Y + 0.5), (f['xd'], yv)])
        via(qn, f['xd'], yv)


# ---- router --------------------------------------------------------------------------------
def detector_pattern():
    """One detector: transistor pair at (0, 0), array at (3.25, 0).  The three nets that stay inside it
    (NPN collector, PNP base, output to its pull-down) are front-layer tracks.  Every net that leaves
    gets a via where one fits: emitter, base and output in a column left of the transistors, the two
    VLOGIC pads and ground on the right.  Over a clip no via fits and the router finds the way out."""
    for ch in D.CHANNELS:
        q, rn = D.DET_Q[ch], D.DET_RN[ch]
        qx, qy = PL[q][0], PL[q][1]

        def t(net, pts):
            track(net, F, [(qx + x, qy + y) for x, y in pts])

        def v(net, pts):
            if can_via(node(qx + pts[-1][0], qy + pts[-1][1]), net):
                t(net, pts)
                via(net, qx + pts[-1][0], qy + pts[-1][1])
        nb = nid(q, D.PNP['B'])
        t(nb, [(1.5, 0), (2.75, 0)])
        t(nb, [(2.75, -0.75), (2.75, 0.25)])
        t(nid(q, D.NPN['C']), [(1.5, -0.75), (1.5, -1.25), (3.75, -1.25), (3.75, -0.25)])
        nl = nid(q, D.PNP['C'])
        t(nl, [(-0.5, 0.75), (-0.5, 1.25), (2.75, 1.25), (2.75, 0.75)])
        v(nid(q, D.NPN['E']), [(-1.5, -0.75), (-2.0, -0.75)])
        v(nid(q, D.NPN['B']), [(-1.5, 0), (-2.0, 0)])
        v(nl, [(-1.5, 0.75), (-2.0, 0.75)])
        v(nid(q, D.PNP['E']), [(1.5, 0.75), (2.0, 0.75)])
        v(nid(rn, 6), [(3.75, 0.25), (4.5, 0.25), (4.5, -0.75)])
        v(nid(rn, 5), [(3.75, 0.75), (4.5, 0.75)])


COSTS = {F: (12, 12), I1: (30, 10), I2: (10, 14), B: (11, 11)}        # (step along x, step along y)
VIA_COST = 80
VIA_SHARE = 3.5               # per shared state of a via's zone, times the sharing factor (a track step: 10 to 14)
HALO_COST = 30                # stepping next to another net's terminal
BIG = float('inf')
stats = dict(conn=0, fail=0, pops=0)
halo = [0] * (4 * N)
occ = [0] * (4 * N)           # how many nets have routed copper (or a via's clearance zone) on a state
hist = [0.0] * (4 * N)        # price a state has built up by being fought over
MINE = {}                     # net -> dict(states, segs, vias, viaset): what the router laid for it
FIXED = {}
ZONE = [l * N + off for l in range(4) for off in VIA_OFF]


def snapshot():
    """Remember the fixed copper, and ring every terminal with a soft keep-out."""
    FIXED['own'] = list(own)
    FIXED['comps'] = {net: [list(members[r]) for r in comps_of(net)] for net in netset}
    ring = [dx + dy * NX for dy in range(-2, 3) for dx in range(-2, 3) if max(abs(dx), abs(dy)) == 2]
    for x, y, net in vias:
        i = node(x, y)
        for base in (0, N, 2 * N, 3 * N):
            for off in ring:
                s = base + i + off
                halo[s] = net if halo[s] in (0, net) else -1
    for ref in PL:
        for p in pads_abs(ref):
            if p['net'] <= 0 or len(NETS[NET_NAME[p['net']]]) < 2:
                continue
            for s, px, py in near_nodes(p['x'] - p['hw'], p['y'] - p['hh'], p['x'] + p['hw'], p['y'] + p['hh'], 0.55):
                for l in p['layers']:
                    if own[l * N + s] == 0:
                        halo[l * N + s] = p['net'] if halo[l * N + s] in (0, p['net']) else -1


def via_cost(i, net, pf, mine, myv):
    """Price of a via at node i, or -1 if it cannot be there at all."""
    if novia[i]:
        return -1
    for off in NEAR_OFF:
        if i + off in myv:
            return -1
    fown = FIXED['own']
    c, share = float(VIA_COST), 0
    for z in ZONE:
        s = z + i
        o = fown[s]
        if o != 0 and o != net:
            return -1
        n_ = occ[s]
        if n_ and s in mine:
            n_ -= 1
        share += n_
        c += hist[s] * 0.25
    # sharing a via's clearance zone is priced below sharing a track step, so that a net which has to
    # cross another one takes a via beside a neighbour's track (the neighbour then moves over a lane
    # on its next turn) rather than staying shorted to the net it crosses
    return c + pf * share * VIA_SHARE


def search(net, src, tgt, goal, win, hw, pf):
    x0, x1, y0, y1 = win
    gx, gy = goal
    best, prev, heap, viac = {}, {}, [], {}
    for s in src:
        i = s % N
        y, x = divmod(i, NX)
        if x0 <= x <= x1 and y0 <= y <= y1:
            best[s] = 0
            heap.append(((abs(x - gx) + abs(y - gy)) * hw, 0, s))
    heapq.heapify(heap)
    occ_, hist_, halo_, fown, push, pop = occ, hist, halo, FIXED['own'], heapq.heappush, heapq.heappop
    mine, myv = MINE[net]['states'], MINE[net]['viaset']
    pops = 0
    while heap:
        f, g, s = pop(heap)
        if g > best[s]:
            continue
        pops += 1
        if s in tgt:
            stats['pops'] += pops
            path = [s]
            while s in prev:
                s = prev[s]
                path.append(s)
            return path
        l, i = divmod(s, N)
        y, x = divmod(i, NX)
        ch, cv = COSTS[l]
        for ok_, s2, c, x2, y2 in ((x > x0, s - 1, ch, x - 1, y), (x < x1, s + 1, ch, x + 1, y),
                                   (y > y0, s - NX, cv, x, y - 1), (y < y1, s + NX, cv, x, y + 1)):
            if not ok_:
                continue
            o = fown[s2]
            if o != 0 and o != net:
                continue
            c2 = c + hist_[s2]
            n_ = occ_[s2]
            if n_:
                if s2 in mine:
                    n_ -= 1
                if n_:
                    c2 *= 1 + pf * n_
            h_ = halo_[s2]
            if h_ and h_ != net:
                c2 += HALO_COST
            g2 = g + c2
            if g2 < best.get(s2, BIG):
                best[s2] = g2
                prev[s2] = s
                push(heap, (g2 + (abs(x2 - gx) + abs(y2 - gy)) * hw, g2, s2))
        vc = viac.get(i)
        if vc is None:
            vc = viac[i] = via_cost(i, net, pf, mine, myv)
        if vc >= 0:
            g2 = g + vc
            h = (abs(x - gx) + abs(y - gy)) * hw
            for l2 in (0, 1, 2, 3):
                if l2 != l:
                    s2 = l2 * N + i
                    if g2 < best.get(s2, BIG):
                        best[s2] = g2
                        prev[s2] = s
                        push(heap, (g2 + h, g2, s2))
    stats['pops'] += pops
    return None


def commit(net, path):
    rec = MINE[net]
    rec['paths'].append(path)
    mine = rec['states']

    def take(s):
        if s not in mine:
            mine.add(s)
            occ[s] += 1
        add_node(net, s)

    take(path[0])
    k = 0
    while k < len(path) - 1:
        a, b = path[k], path[k + 1]
        if a // N != b // N:                      # a via
            i = a % N
            for z in ZONE:
                if z + i not in mine:
                    mine.add(z + i)
                    occ[z + i] += 1
            for base in (0, N, 2 * N, 3 * N):
                add_node(net, base + i)
                union(net, i, base + i)
            rec['vias'].append(i)
            rec['viaset'].add(i)
            k += 1
            continue
        d = b - a
        m = k + 1
        while m < len(path) - 1 and path[m + 1] - path[m] == d:
            m += 1
        for q in range(k, m):
            take(path[q + 1])
            union(net, path[q], path[q + 1])
        x1, y1 = nxy(path[k] % N)
        x2, y2 = nxy(path[m] % N)
        rec['segs'].append((a // N, x1, y1, x2, y2, net))
        k = m


def rip(net):
    """Take a net's routed copper off the board; its fixed copper and pads stay."""
    rec = MINE.get(net)
    if rec:
        for s in rec['states']:
            occ[s] -= 1
    MINE[net] = dict(states=set(), segs=[], vias=[], viaset=set(), paths=[])
    for s in netset.get(net, ()):
        k = net * K4 + s
        parent.pop(k, None)
        members.pop(k, None)
    netset[net] = set()
    for comp in FIXED['comps'].get(net, []):
        for s in comp:
            add_node(net, s)
        for s in comp[1:]:
            union(net, comp[0], s)


def connect(net, root, pf):
    A = members[root]
    tgt = netset[net] - A
    if not tgt:
        return True
    a0 = next(iter(A))
    ay, ax = divmod(a0 % N, NX)
    if len(tgt) > 1500:
        goal, hw = (ax, ay), 0
    else:
        samp = list(tgt)[::max(1, len(tgt) // 80)]
        g = min(samp, key=lambda s: abs(s % N % NX - ax) + abs(s % N // NX - ay))
        goal, hw = (g % N % NX, g % N // NX), 10
    xs = [s % N % NX for s in A]
    ys = [s % N // NX for s in A]
    bx0, bx1 = min(min(xs), goal[0]), max(max(xs), goal[0])
    by0, by1 = min(min(ys), goal[1]), max(max(ys), goal[1])
    mine = MINE[net]['states']
    for k, m in enumerate((16, 60, 400)):
        win = (max(0, bx0 - m), min(NX - 1, bx1 + m), max(0, by0 - m), min(NY - 1, by1 + m))
        path = search(net, A, tgt, goal, win, hw, pf)
        if path:
            # late in the negotiation a path that still shares copper may only be the best one inside
            # the small window: look once more in the wider one (a free via spot can lie just outside)
            if k == 0 and pf >= 20 and any(occ[s] > (s in mine) for s in path_states(path)):
                continue
            commit(net, path)
            return True
    return False


def route_net(net, pf):
    bad = []
    while True:
        roots = comps_of(net)
        if len(roots) <= 1:
            break
        badroots = {find_(net, b) for b in bad}
        cand = [r for r in roots if r not in badroots]
        if not cand or (len(cand) == 1 and badroots):
            break
        root = min(cand, key=lambda r: (len(members[r]), r))
        stats['conn'] += 1
        if not connect(net, root, pf):
            stats['fail'] += 1
            print('    no path: %s from %s' % (NET_NAME[net], (LNAME[next(iter(members[root])) // N], nxy(next(iter(members[root])) % N))), flush=True)
            bad.append(next(iter(members[root])))


def net_span(net):
    reps = [nxy(r % K4 % N) for r in comps_of(net)]
    if len(reps) < 2:
        return 0.0
    return (max(p[0] for p in reps) - min(p[0] for p in reps)) + (max(p[1] for p in reps) - min(p[1] for p in reps))


def overused():
    """Nets whose routed copper shares a state with another net, and the states fought over."""
    nets, states = set(), set()
    for net, rec in MINE.items():
        for s in rec['states']:
            if occ[s] > 1:
                nets.add(net)
                states.add(s)
    return nets, states


def dump_state(states=(), name='route.pkl'):
    """Everything view_route.py needs to draw the board as the router sees it."""
    pads = [p for ref in PL for p in pads_abs(ref)]
    st = dict(names=NET_NAME, pads=pads,
              segs=[sg + (False,) for sg in segs] + [sg + (True,) for r in MINE.values() for sg in r['segs']],
              vias=[v + (False,) for v in vias] + [nxy(i) + (net, True) for net, r in MINE.items() for i in r['vias']],
              contested=[(st_ // N,) + nxy(st_ % N) + (sorted(NET_NAME[n] for n, rec in MINE.items() if st_ in rec['states']),)
                         for st_ in sorted(states)])
    with open(os.path.join(BUILD, name), 'wb') as fh:
        pickle.dump(st, fh)


def path_states(path):
    """Every state a routed connection holds: its nodes and the clearance zones of its vias."""
    out = set(path)
    for a, b in zip(path, path[1:]):
        if a // N != b // N:
            i = a % N
            out.update(z + i for z in ZONE)
    return out


def rip_near(net, near):
    """Take off only the connections of a net that pass through the states in near."""
    keep = [p_ for p_ in MINE[net]['paths'] if near.isdisjoint(p_)]
    rip(net)
    for p_ in keep:
        commit(net, p_)


def region(states, r):
    """All states within r grid steps of the given ones, on every layer."""
    out = set()
    for st in states:
        y, x = divmod(st % N, NX)
        for yy in range(max(0, y - r), min(NY - 1, y + r) + 1):
            for xx in range(max(0, x - r), min(NX - 1, x + r) + 1):
                i = yy * NX + xx
                out.update((i, N + i, 2 * N + i, 3 * N + i))
    return out


CKPT = os.path.join(BUILD, 'route_ckpt.pkl')
# --out <file>: write the board somewhere else (a staging copy to check before it replaces the real one)
OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(ROOT, 'Hyperplex.kicad_pcb')


def route_all(max_iter=60, resume=False):
    """Negotiated routing.  Every pass rips and re-routes the nets that share a grid state with another
    net; sharing gets dearer each pass.  Once few shared states are left, a pass takes off everything
    near them at once (whole signal nets, the nearby connections of the supply nets), routes the nets
    in conflict first and then their neighbours, over a neighbourhood that grows while nothing improves.
    --resume starts from the state saved when that end game began (same placement and patterns only)."""
    power = [NET_ID[n] for n in ('VLOGIC', 'GND', 'VBAT')]
    todo = [n for n in netset if len(comps_of(n)) > 1 and n not in power]
    span = {n: net_span(n) for n in todo}
    order = sorted([n for n in todo if span[n] < 4.0], key=lambda n: span[n]) + power + \
        sorted([n for n in todo if span[n] >= 4.0], key=lambda n: span[n])
    rank = {n: k for k, n in enumerate(order)}
    rng = random.Random(1)
    t0 = time.time()
    pf, nets, near = 0.4, list(order), None
    best_n, stall, best = 1 << 30, 0, None

    def restore(paths):
        for net in order:
            rip(net)
        for net, pp in paths.items():
            for p_ in pp:
                commit(net, p_)

    if resume:
        ck = pickle.load(open(CKPT, 'rb'))
        restore(ck['paths'])
        for s_, h in ck['hist'].items():
            hist[s_] = h
        pf = ck['pf']
        over, states = overused()
        print('  resumed: %d contested states in %d nets' % (len(states), len(over)), flush=True)
        best_n, best = len(states), ck['paths']
        nets = sorted(over, key=lambda n: rank[n])
    for it in range(max_iter):
        if near is None:
            for net in nets:
                rip(net)
                route_net(net, pf)
        else:
            for net in nets:
                if net in over:
                    rip(net)
                else:
                    rip_near(net, near)
            for net in nets:
                route_net(net, pf)
        over, states = overused()
        print('  pass %2d: %3d nets re-routed%s, %4d contested states in %3d nets, %d connections so far, %.0f s' % (
            it, len(nets), '' if near is None else ' together', len(states), len(over), stats['conn'], time.time() - t0), flush=True)
        if len(states) < best_n:
            best_n, stall = len(states), 0
            best = {n: list(r_['paths']) for n, r_ in MINE.items()}
            if best_n <= 60:
                with open(CKPT, 'wb') as fh:
                    pickle.dump(dict(paths=best, pf=pf, hist={k: h for k, h in enumerate(hist) if h}), fh)
        else:
            stall += 1
        if not over or stall >= 30:
            break
        for s in states:
            hist[s] += 6.0
        pf = min(pf * 1.5, 400.0)
        nets, near = sorted(over, key=lambda n: rank[n]), None
        if stall >= 2:
            rng.shuffle(nets)                     # the same order would repeat the same pass
        if stall and stall % 6 == 0:
            # nothing improves: take off everything near the stuck spots at once, route the nets in
            # conflict first and then the connections of their neighbours that passed there
            near = region(states, 3 + stall // 3)
            nets += sorted((n for n in MINE if n not in over and not near.isdisjoint(MINE[n]['states'])),
                           key=lambda n: rank[n])
    over, states = overused()
    if best is not None and len(states) > best_n:
        restore(best)
    # anything still contested is taken off rather than left shorted
    over, states = overused()
    with open(os.path.join(BUILD, 'contested.txt'), 'w') as fh:
        for st in sorted(states):
            who = sorted(NET_NAME[n] for n, rec in MINE.items() if st in rec['states'])
            fh.write('%s %s %s\n' % (LNAME[st // N], nxy(st % N), who))
        for n in sorted(netset):
            if len(comps_of(n)) > 1:
                fh.write('OPEN %s: %s\n' % (NET_NAME[n], [(LNAME[r % K4 // N], nxy(r % K4 % N)) for r in comps_of(n)]))
    dump_state(states)
    # Only the connections that pass a contested state come off, one net of each pair: a signal net
    # before a supply net, then the net that loses the fewest connections.  The rest of both nets
    # stays, so what is left open is a handful of short connections.
    dropped = []
    while over:
        hit = {}
        for n in over:
            bad = {s for s in MINE[n]['states'] if occ[s] > 1}
            hit[n] = [p_ for p_ in MINE[n]['paths'] if not bad.isdisjoint(path_states(p_))]
        net = min(over, key=lambda n: (n in power, len(hit[n]), n))
        gone = set(map(id, hit[net]))
        keep = [p_ for p_ in MINE[net]['paths'] if id(p_) not in gone]
        rip(net)
        for p_ in keep:
            commit(net, p_)
        dropped.append('%s (%d)' % (NET_NAME[net], len(hit[net])))
        over, states = overused()
    left = {NET_NAME[n]: len(comps_of(n)) for n in netset if len(comps_of(n)) > 1}
    print('routed: %d connections, taken off again: %s, %d nets open, %.1f M node visits, %.0f s' % (
        stats['conn'], ', '.join(dropped) or 'none', len(left), stats['pops'] / 1e6, time.time() - t0))
    return left


# ---- output --------------------------------------------------------------------------------
HEADER = '''(kicad_pcb
	(version 20241229)
	(generator "pcbnew")
	(generator_version "9.0")
	(general
		(thickness 1.6)
		(legacy_teardrops no)
	)
	(paper "A4")
	(title_block
		(title "Hyperplex")
		(comment 1 "Generated by scripts/gen_board.py; do not edit by hand")
	)
	(layers
		(0 "F.Cu" signal)
		(4 "In1.Cu" signal)
		(6 "In2.Cu" signal)
		(2 "B.Cu" signal)
		(9 "F.Adhes" user "F.Adhesive")
		(11 "B.Adhes" user "B.Adhesive")
		(13 "F.Paste" user)
		(15 "B.Paste" user)
		(5 "F.SilkS" user "F.Silkscreen")
		(7 "B.SilkS" user "B.Silkscreen")
		(1 "F.Mask" user)
		(3 "B.Mask" user)
		(17 "Dwgs.User" user "User.Drawings")
		(19 "Cmts.User" user "User.Comments")
		(21 "Eco1.User" user "User.Eco1")
		(23 "Eco2.User" user "User.Eco2")
		(25 "Edge.Cuts" user)
		(27 "Margin" user)
		(31 "F.CrtYd" user "F.Courtyard")
		(29 "B.CrtYd" user "B.Courtyard")
		(35 "F.Fab" user)
		(33 "B.Fab" user)
	)
	(setup
		(pad_to_mask_clearance 0)
		(allow_soldermask_bridges_in_footprints yes)
		(tenting front back)
	)'''


def flip_item(it):
    for k, c in enumerate(it):
        if isinstance(c, list):
            flip_item(c)
        elif isinstance(c, str) and not isinstance(c, Sym) and k > 0 and it[0] in ('layer', 'layers'):
            if c.startswith('F.'):
                it[k] = 'B.' + c[2:]
            elif c.startswith('B.'):
                it[k] = 'F.' + c[2:]
    if it and it[0] in ('at', 'start', 'end', 'center', 'mid', 'xy') and len(it) >= 3:
        it[2] = -float(it[2])


def fnum(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def emit_footprint(ref):
    c = COMPS[ref]
    x, y, rot, back = PL[ref]
    t = fp_of(ref).tree
    out = [Sym('footprint'), 'Hyperplex:' + c['fp'], [Sym('layer'), 'B.Cu' if back else 'F.Cu'],
           [Sym('uuid'), uid('fp/' + ref)], [Sym('at'), x, y] + ([rot] if rot else [])]
    tail = []
    for item in t[2:]:
        if not isinstance(item, list) or item[0] in ('version', 'generator', 'generator_version', 'layer', 'embedded_fonts'):
            continue
        it = copy.deepcopy(item)
        if it[0] == 'property':
            if it[1] == 'Reference':
                it[2] = ref
                find(it, 'layer')[1] = 'F.Fab'
            elif it[1] == 'Value':
                it[2] = c['value']
                if find(it, 'hide') is None:
                    it.insert(3, [Sym('hide'), Sym('yes')])
            elif it[1] == 'Description':
                it[2] = c['desc']
        if it[0] == 'pad':
            num = str(it[1])
            if (ref, num) in PIN_NET:
                net = nid(ref, num)
                it.append([Sym('net'), net, NET_NAME[net]])
            it.append([Sym('uuid'), uid('pad/%s/%s/%d' % (ref, num, len(out)))])
        if back:
            flip_item(it)
            eff = find(it, 'effects') if it[0] in ('property', 'fp_text') else None
            if eff is not None:
                j = find(eff, 'justify')
                if j is None:
                    eff.append([Sym('justify'), Sym('mirror')])
                elif 'mirror' not in j:
                    j.append(Sym('mirror'))
        if it[0] in ('pad', 'property', 'fp_text') and rot:
            at = find(it, 'at')
            a = (float(at[3]) if len(at) > 3 else 0.0) + rot
            at[3:] = [a]
        (tail if it[0] == 'model' else out).append(it)
    extra = dict((k, c['props'].get(k)) for k in ('MPN', 'Manufacturer', 'LCSC'))
    if not any(isinstance(it, list) and it[0] == 'property' and it[1] == 'Description' for it in out):
        extra['Description'] = c['desc']
    for k in extra:
        if extra[k] or k != 'Description':      # the symbol's fields go on the footprint even when empty (parity)
            out.append([Sym('property'), k, extra[k] or '', [Sym('at'), 0, 0, 0], [Sym('layer'), 'B.Fab' if back else 'F.Fab'],
                        [Sym('hide'), Sym('yes')],
                        [Sym('effects'), [Sym('font'), [Sym('size'), 1, 1], [Sym('thickness'), 0.15]]]])
    out += [[Sym('path'), c['path']], [Sym('sheetname'), c['sheetname']], [Sym('sheetfile'), c['sheetfile']]]
    return '\t' + dump(out + tail, 1)


def prune(all_segs, all_vias):
    """Drop copper that leads nowhere.  A track end that touches no pad, via or other track of its net
    is cut back to the last place along the track where something does (or the track goes, if nothing
    does); a via with copper on fewer than two layers goes (the patterns' optional vias the router did
    not use, the MCU stubs it went round).  Repeats until nothing more comes off."""
    EPS = 1e-6
    pads = {}
    for ref in PL:
        for p in pads_abs(ref):
            if p['net'] > 0:
                pads.setdefault(p['net'], []).append(p)

    def on_pad(net, l, x, y):
        for p in pads.get(net, ()):
            if l in p['layers']:
                if p['circle']:
                    if math.hypot(x - p['x'], y - p['y']) <= p['hw'] + EPS:
                        return True
                elif abs(x - p['x']) <= p['hw'] + EPS and abs(y - p['y']) <= p['hh'] + EPS:
                    return True
        return False

    by_net = {}
    for sg in all_segs:
        by_net.setdefault(sg[5], [[], []])[0].append(sg)
    for v_ in all_vias:
        by_net.setdefault(v_[2], [[], []])[1].append(v_)
    segs_out, vias_out, n_s, n_t, n_v = [], [], 0, 0, 0
    for net, (ss, vv) in by_net.items():
        ss, vv = list(ss), list(vv)
        while True:
            def touched(l, x, y, skip=None):
                for sg in ss:
                    if sg is not skip and sg[0] == l and d_seg(x, y, sg[1], sg[2], sg[3], sg[4]) < EPS:
                        return True
                return False

            def end_ok(sg, x, y):
                if on_pad(net, sg[0], x, y) or touched(sg[0], x, y, sg):
                    return True
                return any(abs(v_[0] - x) < EPS and abs(v_[1] - y) < EPS for v_ in vv)

            def holds(sg):
                """Where along the track (0 to 1) something of the net touches it."""
                l, x1, y1, x2, y2, _ = sg
                dx, dy = x2 - x1, y2 - y1
                L2 = dx * dx + dy * dy
                pts = [(v_[0], v_[1]) for v_ in vv]
                for o in ss:
                    if o is not sg and o[0] == l:
                        pts += [(o[1], o[2]), (o[3], o[4])]
                ts = [((x - x1) * dx + (y - y1) * dy) / L2 for x, y in pts if d_seg(x, y, x1, y1, x2, y2) < EPS]
                n = max(1, int(math.sqrt(L2) / 0.05))
                ts += [k / n for k in range(n + 1) if on_pad(net, l, x1 + dx * k / n, y1 + dy * k / n)]
                return ts
            ss2, changed = [], False
            for sg in ss:
                ok1, ok2 = end_ok(sg, sg[1], sg[2]), end_ok(sg, sg[3], sg[4])
                if ok1 and ok2:
                    ss2.append(sg)
                    continue
                changed = True
                ts = holds(sg) + ([0.0] if ok1 else []) + ([1.0] if ok2 else [])
                if not ts or max(ts) - min(ts) < EPS:
                    n_s += 1
                    continue
                l, x1, y1, x2, y2, _ = sg
                t1, t2 = min(ts), max(ts)
                ss2.append((l, x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1, x1 + (x2 - x1) * t2, y1 + (y2 - y1) * t2, net))
                n_t += 1
            vv2 = [v_ for v_ in vv
                   if sum(1 for l in range(4) if on_pad(net, l, v_[0], v_[1]) or touched(l, v_[0], v_[1])) >= 2]
            n_v += len(vv) - len(vv2)
            if not changed and len(vv2) == len(vv):
                break
            ss, vv = ss2, vv2
        segs_out += ss
        vias_out += vv
    print('pruned: %d tracks cut back, %d tracks and %d vias taken off (they led nowhere)' % (n_t, n_s, n_v))
    return segs_out, vias_out


def write_board():
    o = [HEADER, '\t(net 0 "")']
    for i in sorted(NET_NAME):
        o.append('\t(net %d "%s")' % (i, NET_NAME[i].replace('"', '')))
    for ref in sorted(PL):
        o.append(emit_footprint(ref))
    # outline: rounded rectangle and the keyring hole
    ed = '(stroke (width 0.1) (type solid)) (layer "Edge.Cuts")'
    (tlx, tly, tlr), (trx, try_, trr), (brx, bry, brr), (blx, bly, blr) = CORNERS
    for (x1, y1, x2, y2) in ((tlr, 0, W - trr, 0), (W, trr, W, H - brr), (W - brr, H, blr, H), (0, H - blr, 0, tlr)):
        o.append('\t(gr_line (start %s %s) (end %s %s) %s (uuid "%s"))' % (fnum(x1), fnum(y1), fnum(x2), fnum(y2), ed,
                                                                         uid('edge/%s/%s' % (x1, y1))))
    q = math.sqrt(0.5)
    for (sx, sy, mx, my, ex, ey) in ((0, tlr, tlr * (1 - q), tlr * (1 - q), tlr, 0),
                                     (W - trr, 0, W - trr * (1 - q), trr * (1 - q), W, trr),
                                     (W, H - brr, W - brr * (1 - q), H - brr * (1 - q), W - brr, H),
                                     (blr, H, blr * (1 - q), H - blr * (1 - q), 0, H - blr)):
        o.append('\t(gr_arc (start %s %s) (mid %s %s) (end %s %s) %s (uuid "%s"))' % (
            fnum(sx), fnum(sy), fnum(mx), fnum(my), fnum(ex), fnum(ey), ed, uid('arc/%s/%s' % (sx, sy))))
    o.append('\t(gr_circle (center %s %s) (end %s %s) %s (fill no) (uuid "%s"))' % (
        fnum(HOLE[0]), fnum(HOLE[1]), fnum(HOLE[0] + HOLE[2]), fnum(HOLE[1]), ed, uid('hole')))
    all_segs = segs + [sg for r in MINE.values() for sg in r['segs']]
    all_vias = vias + [nxy(i) + (net,) for net, r in MINE.items() for i in r['vias']]
    if MINE:
        all_segs, all_vias = prune(all_segs, all_vias)
    for k_, (l, x1, y1, x2, y2, net) in enumerate(all_segs):
        o.append('\t(segment (start %s %s) (end %s %s) (width %s) (layer "%s") (net %d) (uuid "%s"))' % (
            fnum(x1), fnum(y1), fnum(x2), fnum(y2), fnum(TRACK), LNAME[l], net, uid('seg/%d' % k_)))
    for k_, (x, y, net) in enumerate(all_vias):
        o.append('\t(via (at %s %s) (size %s) (drill %s) (layers "F.Cu" "B.Cu") (net %d) (uuid "%s"))' % (
            fnum(x), fnum(y), fnum(VIA_D), fnum(VIA_H), net, uid('via/%d' % k_)))
    o.append('\t(embedded_fonts no)\n)\n')
    with open(OUT, 'w', encoding='utf8', newline='\n') as f:
        f.write('\n'.join(o))


def main():
    stage = int(sys.argv[sys.argv.index('--stage') + 1]) if '--stage' in sys.argv else 3
    print('board %g x %g mm; arrays at y %.2f, cells at y %s, caps at y %.2f / %.2f' % (W, H, ARR_Y, CELL_Y, Y_CAP_T, Y_CAP_B))
    do_placement()
    do_obstacles()
    mcu_fanout()
    if stage >= 2:
        panel()
        rails()
        for (row, col) in SLOT_CELL:
            cell_pattern(row, col)
        detector_pattern()
    for e in errors[:40]:
        print('  PATTERN ERROR:', e)
    print('patterns: %d tracks, %d vias, %d errors' % (len(segs), len(vias), len(errors)))
    left = {}
    if stage >= 3 and not errors:
        snapshot()
        left = route_all(int(sys.argv[sys.argv.index('--iters') + 1]) if '--iters' in sys.argv else 80, '--resume' in sys.argv)
        print('nets left open:', left)
    write_board()
    print('wrote %s: %d footprints' % (OUT, len(PL)))
    return 1 if errors or left else 0


if __name__ == '__main__':
    sys.exit(main())
