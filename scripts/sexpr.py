"""Minimal KiCad s-expression reader/writer used by the Hyperplex generators."""
import re

BS = chr(92)


class Sym(str):
    """Bare (unquoted) token."""
    __slots__ = ()


_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')


def _unesc(s):
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == BS and i + 1 < len(s):
            n = s[i + 1]
            out.append({'n': '\n', 't': '\t'}.get(n, n))
            i += 2
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def parse(text):
    pos = 0
    stack = [[]]
    while True:
        m = _tok.match(text, pos)
        if not m:
            break
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            top = stack.pop()
            stack[-1].append(top)
        elif m.group(3) is not None:
            stack[-1].append(_unesc(m.group(3)))
        else:
            stack[-1].append(Sym(m.group(4)))
    return stack[0][0]


def q(s):
    return '"' + s.replace(BS, BS + BS).replace('"', BS + '"').replace('\n', BS + 'n') + '"'


def dump(node, indent=0):
    if isinstance(node, Sym):
        return str(node)
    if isinstance(node, str):
        return q(node)
    if isinstance(node, bool):
        return 'yes' if node else 'no'
    if isinstance(node, int):
        return str(node)
    if isinstance(node, float):
        s = ('%.6f' % node).rstrip('0').rstrip('.')
        return s if s not in ('-0', '') else '0'
    simple = all(not isinstance(c, list) for c in node)
    if simple:
        return '(' + ' '.join(dump(c) for c in node) + ')'
    out = '(' + dump(node[0])
    i = 1
    while i < len(node) and not isinstance(node[i], list):
        out += ' ' + dump(node[i])
        i += 1
    pad = '\t' * (indent + 1)
    for c in node[i:]:
        out += '\n' + pad + dump(c, indent + 1)
    out += '\n' + '\t' * indent + ')'
    return out


def S(*a):
    """Build a list node; first arg becomes a bare symbol."""
    return [Sym(a[0])] + list(a[1:])


def find(node, name):
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None


def findall(node, name):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == name]
