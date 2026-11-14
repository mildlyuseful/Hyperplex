"""Check the generated schematic against design.py.

1. Exports the netlist with kicad-cli and compares every net's pin set with design.netlist().
2. Runs ERC.
3. With --plot, exports SVGs and converts them to PNG (needs .build/venv with PyMuPDF).

Run:  py -3.11 check_schematic.py [--plot]
"""
import json
import os
import subprocess
import sys

import design as D
from sexpr import parse, find, findall

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
BUILD = os.path.join(ROOT, '.build')
SCH = os.path.join(ROOT, 'Hyperplex.kicad_sch')
CLI = next(p for p in (r'C:/Users/dylan/AppData/Local/Backplane/kicad/10.99.0-bp.6/bin/kicad-cli.exe',
                       r'C:/Program Files/KiCad/9.0/bin/kicad-cli.exe') if os.path.isfile(p))
NAMED = ('VBAT', 'GND', 'VLOGIC', 'LED_K', 'UPDI', 'BTN', 'TOSC1', 'TOSC2', 'nPWR_EN', 'LED_EN')


def run(*args):
    r = subprocess.run([CLI] + list(args), capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def netlist_check():
    out = os.path.join(BUILD, 'Hyperplex.net')
    code, msg = run('sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', out, SCH)
    if not os.path.isfile(out):
        print('netlist export failed:', msg)
        return False
    tree = parse(open(out, encoding='utf8').read())
    got = {}
    for net in findall(find(tree, 'nets'), 'net'):
        name = find(net, 'name')[1]
        got[name] = frozenset((find(nd, 'ref')[1], find(nd, 'pin')[1]) for nd in findall(net, 'node'))
    comps = findall(find(tree, 'components'), 'comp')
    want = D.netlist()
    want_sets = {frozenset(v): k for k, v in want.items()}
    for ref, pin in D.unconnected_pins():
        want_sets[frozenset([(ref, pin)])] = 'unconnected %s.%s' % (ref, pin)
    got_sets = {v: k for k, v in got.items()}
    ok = True
    for s, k in want_sets.items():
        if s not in got_sets:
            ok = False
            print('MISSING net %s: %s' % (k, sorted(s)[:8]))
    for s, k in got_sets.items():
        if s not in want_sets:
            ok = False
            print('EXTRA net %s: %s' % (k, sorted(s)[:8]))
    names = list(NAMED) + ['X%d' % x for x in D.PINS] + [D.net_L(x, y) for x, y in D.CHANNELS]
    for nm in names:
        g = got.get(nm) or got.get('/' + nm)
        if g != frozenset(want[nm]):
            ok = False
            print('NAME mismatch on', nm)
    refs = {find(c, 'ref')[1] for c in comps}
    want_refs = {r for v in want.values() for r, _ in v}
    if refs != want_refs:
        ok = False
        print('component mismatch:', sorted(refs ^ want_refs)[:20])
    nofp = [find(c, 'ref')[1] for c in comps if not (find(c, 'footprint') and find(c, 'footprint')[1])]
    if nofp:
        ok = False
        print('no footprint:', nofp[:10])
    print('netlist: %d nets, %d components, %s' % (len(got), len(comps), 'MATCHES design.py' if ok else 'DIFFERS'))
    return ok


def erc():
    out = os.path.join(BUILD, 'erc.json')
    code, msg = run('sch', 'erc', '--format', 'json', '--severity-all', '-o', out, SCH)
    if not os.path.isfile(out):
        print('erc failed:', msg)
        return False
    rep = json.load(open(out, encoding='utf8'))
    counts = {}
    shown = 0
    for sheet in rep.get('sheets', []):
        for v in sheet.get('violations', []):
            key = (v['severity'], v['type'])
            counts[key] = counts.get(key, 0) + 1
            if shown < 12:
                shown += 1
                print('  ', v['severity'], v['type'], sheet.get('path'), v['description'],
                      [i.get('description') for i in v.get('items', [])][:2])
    print('ERC:', counts if counts else 'clean')
    return not any(k[0] == 'error' for k in counts)


def plot():
    d = os.path.join(BUILD, 'plot')
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    run('sch', 'export', 'svg', '-o', d, SCH)
    print('plots:', sorted(os.listdir(d)))


if __name__ == '__main__':
    os.makedirs(BUILD, exist_ok=True)
    a = netlist_check()
    b = erc()
    if '--plot' in sys.argv:
        plot()
    sys.exit(0 if a and b else 1)
