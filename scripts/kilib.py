"""Load symbols/footprints from the stock KiCad libraries (read-only)."""
import os
import copy
from sexpr import parse, find, findall

KICAD_SHARE = r"C:/Program Files/KiCad/9.0/share/kicad"
_cache = {}


def _lib(lib):
    if lib not in _cache:
        p = lib if os.path.isfile(lib) else os.path.join(KICAD_SHARE, 'symbols', lib + '.kicad_sym')
        _cache[lib] = parse(open(p, encoding='utf8').read())
    return _cache[lib]


def get_symbol(lib, name, newname=None):
    """Return a flattened (no 'extends') copy of a library symbol."""
    root = _lib(lib)

    def raw(n):
        for c in findall(root, 'symbol'):
            if c[1] == n:
                return c
        raise KeyError(n)

    sym = copy.deepcopy(raw(name))
    ext = find(sym, 'extends')
    if ext is not None:
        parent = get_symbol(lib, ext[1])
        props = {p[1]: p for p in findall(sym, 'property')}
        out = copy.deepcopy(parent)
        pname = parent[1]
        out[1] = name
        newc = []
        for c in out[2:]:
            if isinstance(c, list) and c[0] == 'property' and c[1] in props:
                newc.append(props.pop(c[1]))
            elif isinstance(c, list) and c[0] == 'symbol':
                c[1] = name + c[1][len(pname):]
                newc.append(c)
            else:
                newc.append(c)
        idx = next((i for i, c in enumerate(newc) if isinstance(c, list) and c[0] == 'symbol'), len(newc))
        newc[idx:idx] = list(props.values())
        out[2:] = newc
        sym = out
    if newname:
        rename(sym, newname)
    return sym


def rename(sym, newname):
    old = sym[1]
    sym[1] = newname
    for c in findall(sym, 'symbol'):
        c[1] = newname + c[1][len(old):]
    return sym


def pins(sym):
    """[(unit, number, name, x, y, angle, length, etype)]"""
    res = []
    base = sym[1].split(':')[-1]
    for sub in findall(sym, 'symbol'):
        unit = int(sub[1][len(base) + 1:].split('_')[0])
        for p in findall(sub, 'pin'):
            at = find(p, 'at')
            ln = find(p, 'length')
            res.append((unit, find(p, 'number')[1], find(p, 'name')[1], float(at[1]), float(at[2]),
                        float(at[3]), float(ln[1]), str(p[1])))
    return res


def get_footprint(lib, name):
    p = os.path.join(KICAD_SHARE, 'footprints', lib + '.pretty', name + '.kicad_mod')
    return parse(open(p, encoding='utf8').read())


if __name__ == '__main__':
    import sys
    for spec in sys.argv[1:]:
        lib, name = spec.split(':')
        s = get_symbol(lib, name)
        print('==', spec, [(p[1], p[2]) for p in findall(s, 'property') if p[1] in ('Footprint', 'Value')])
        for p in sorted(pins(s), key=lambda r: (r[0], int(r[1]) if r[1].isdigit() else 0)):
            print('  u%d pin %-3s %-22s at (%g,%g) ang %g len %g %s' % p)
