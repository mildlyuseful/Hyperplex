"""Draw part of the routed board from the router's own state (.build/route.pkl, written by gen_board.py
before contested nets are taken off), so shorts and their neighbours can be looked at.

Run:  py -3.11 view_route.py <out.png> x0 y0 x1 y1 [px per mm] [layers, e.g. F,In2]
One panel per layer.  Pads grey (own net's name beside them when zoomed), tracks coloured by net,
vias as rings, contested grid states as red crosses.
"""
import colorsys
import os
import pickle
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
LN = ['F', 'In1', 'In2', 'B']


def colour(net):
    h = (net * 0.61803398875) % 1.0
    r, g, b = colorsys.hsv_to_rgb(h, 0.75, 0.95 if net % 2 else 0.7)
    return int(r * 255), int(g * 255), int(b * 255)


def main():
    out = sys.argv[1]
    x0, y0, x1, y1 = (float(v) for v in sys.argv[2:6])
    z = float(sys.argv[6]) if len(sys.argv) > 6 else 40
    layers = [LN.index(n) for n in sys.argv[7].split(',')] if len(sys.argv) > 7 else [0, 1, 2, 3]
    st = pickle.load(open(os.path.join(ROOT, '.build', sys.argv[8] if len(sys.argv) > 8 else 'route.pkl'), 'rb'))
    names = st['names']
    pw, ph = int((x1 - x0) * z), int((y1 - y0) * z)
    img = Image.new('RGB', (pw * len(layers) + 6 * (len(layers) - 1), ph + 14), (20, 20, 20))
    try:
        font = ImageFont.truetype('arial.ttf', 11)
    except OSError:
        font = ImageFont.load_default()
    used = {}
    for k, l in enumerate(layers):
        ox = k * (pw + 6)
        d = ImageDraw.Draw(img)

        def P(x, y):
            return ox + (x - x0) * z, 14 + (y - y0) * z
        d.rectangle([ox, 0, ox + pw, 13], fill=(60, 60, 60))
        d.text((ox + 3, 0), '%s  x %.2f..%.2f  y %.2f..%.2f' % (LN[l], x0, x1, y0, y1), fill=(255, 255, 255), font=font)
        # grid dots every 1 mm
        if z >= 30:
            xx = int(x0)
            while xx <= x1:
                yy = int(y0)
                while yy <= y1:
                    px, py = P(xx, yy)
                    if ox <= px < ox + pw and py >= 14:
                        d.point((px, py), fill=(110, 110, 110))
                    yy += 1
                xx += 1
        for p in st['pads']:
            if l not in p['layers'] or p['x'] + p['hw'] < x0 or p['x'] - p['hw'] > x1 or p['y'] + p['hh'] < y0 or p['y'] - p['hh'] > y1:
                continue
            a, b = P(p['x'] - p['hw'], p['y'] - p['hh']), P(p['x'] + p['hw'], p['y'] + p['hh'])
            col = tuple(c // 2 for c in colour(p['net'])) if p['net'] > 0 else (70, 70, 70)
            if p['circle']:
                d.ellipse([a, b], fill=col)
            else:
                d.rectangle([a, b], fill=col)
        for (sl, sx1, sy1, sx2, sy2, net, routed) in st['segs']:
            if sl != l or max(sx1, sx2) < x0 or min(sx1, sx2) > x1 or max(sy1, sy2) < y0 or min(sy1, sy2) > y1:
                continue
            d.line([P(sx1, sy1), P(sx2, sy2)], fill=colour(net), width=max(1, int(0.125 * z)))
            used[net] = used.get(net, 0) + 1
        for (vx, vy, net, routed) in st['vias']:
            if x0 - 0.3 <= vx <= x1 + 0.3 and y0 - 0.3 <= vy <= y1 + 0.3:
                a, b = P(vx - 0.225, vy - 0.225), P(vx + 0.225, vy + 0.225)
                d.ellipse([a, b], outline=colour(net), width=max(1, int(0.075 * z)))
                used[net] = used.get(net, 0) + 1
        for (cl, cx, cy, who) in st['contested']:
            if cl == l and x0 <= cx <= x1 and y0 <= cy <= y1:
                px, py = P(cx, cy)
                d.line([px - 5, py - 5, px + 5, py + 5], fill=(255, 0, 0), width=2)
                d.line([px - 5, py + 5, px + 5, py - 5], fill=(255, 0, 0), width=2)
        if z >= 50:
            for p in st['pads']:
                if l in p['layers'] and x0 <= p['x'] <= x1 and y0 <= p['y'] <= y1:
                    px, py = P(p['x'], p['y'])
                    d.text((px - 8, py - 6), '%s.%s' % (p['ref'], p['num']), fill=(255, 255, 255), font=font)
    img.save(out)
    print(out, img.size)
    for net, n in sorted(used.items(), key=lambda kv: -kv[1])[:40]:
        print('  %-22s rgb%s' % (names[net], colour(net)))


if __name__ == '__main__':
    main()
