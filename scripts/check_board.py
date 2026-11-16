"""Check the generated board: KiCad DRC with schematic parity, and optional layer renders.

Run:  py -3.11 check_board.py [--render] [--list N]
Renders go to .build/pcb/<layer>.svg (convert with scripts/crop.py or PyMuPDF to look at them).
"""
import json
import os
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
BUILD = os.path.join(ROOT, '.build')
PCB = os.path.join(ROOT, 'Hyperplex.kicad_pcb')
CLI = next(p for p in (r'C:/Users/dylan/AppData/Local/Backplane/kicad/10.99.0-bp.6/bin/kicad-cli.exe',
                       r'C:/Program Files/KiCad/9.0/bin/kicad-cli.exe') if os.path.isfile(p))


def run(*args):
    r = subprocess.run([CLI] + list(args), capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def drc(nlist):
    out = os.path.join(BUILD, 'drc.json')
    if os.path.isfile(out):
        os.remove(out)
    code, msg = run('pcb', 'drc', '--schematic-parity', '--severity-all', '--format', 'json', '-o', out, PCB)
    if not os.path.isfile(out):
        print('drc failed:', msg)
        return False
    rep = json.load(open(out, encoding='utf8'))
    counts, shown = {}, {}
    for section in ('violations', 'unconnected_items', 'schematic_parity'):
        for v in rep.get(section, []):
            key = (section, v.get('severity', ''), v.get('type', ''))
            counts[key] = counts.get(key, 0) + 1
            if shown.get(key, 0) < nlist:
                shown[key] = shown.get(key, 0) + 1
                items = ['%s @ %s' % (i.get('description', ''), i.get('pos', '')) for i in v.get('items', [])][:2]
                print('  ', v.get('type'), '|', v.get('description'), '|', items)
    for key in sorted(counts):
        print('%6d  %s' % (counts[key], ' / '.join(key)))
    if not counts:
        print('DRC: clean')
    return not any(k[1] == 'error' for k in counts)


def render():
    d = os.path.join(BUILD, 'pcb')
    os.makedirs(d, exist_ok=True)
    for layers, name in (('F.Cu,Edge.Cuts', 'F'), ('In1.Cu,Edge.Cuts', 'In1'), ('In2.Cu,Edge.Cuts', 'In2'),
                         ('B.Cu,Edge.Cuts', 'B'), ('F.Cu,F.Fab,F.CrtYd,Edge.Cuts', 'Ffab'),
                         ('B.Cu,B.Fab,B.SilkS,Edge.Cuts', 'Bfab')):
        code, msg = run('pcb', 'export', 'svg', '--layers', layers, '--mode-single', '--page-size-mode', '2',
                        '--exclude-drawing-sheet', '-o', os.path.join(d, name + '.svg'), PCB)
        if code:
            print(name, msg[-300:])
    print('renders:', sorted(os.listdir(d)))


if __name__ == '__main__':
    os.makedirs(BUILD, exist_ok=True)
    n = int(sys.argv[sys.argv.index('--list') + 1]) if '--list' in sys.argv else 3
    ok = drc(n)
    if '--render' in sys.argv:
        render()
    sys.exit(0 if ok else 1)
