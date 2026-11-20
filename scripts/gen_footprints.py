"""Build the project footprint library Hyperplex.pretty (and Hyperplex.3dshapes, fp-lib-table).

Stock footprints are copied unchanged from the KiCad 9 libraries (with their 3D models, so the project
is self-contained).  Three footprints are drawn here from the datasheets:

  USB_C_Receptacle_ShouHan_TYPE-C-6P  SHOU HAN TYPE-C 6P power-only receptacle (drawing 1006-FGBXXX)
  UPDI_Pads_1x03_P2.54mm     three plated holes for programming
  X2-DFN2010-8_2x1mm_P0.5mm  Diodes 74LVC2G00HD4-7 (DS37926, suggested pad layout)

(BatteryClip_MY-LR44-02 was drawn here until 17 Nov 2026, when the SR44 cells gave way to USB-C:
see git history.)

Run:  py -3.11 gen_footprints.py
"""
import os
import re
import shutil
import sexpr

import design as D

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SHARE = r'C:/Program Files/KiCad/9.0/share/kicad'
PRETTY = os.path.join(ROOT, 'Hyperplex.pretty')
SHAPES = os.path.join(ROOT, 'Hyperplex.3dshapes')

STOCK = {
    'VQFN-20-1EP_3x3mm_P0.4mm_EP1.7x1.7mm': 'Package_DFN_QFN',
    'SOT-363_SC-70-6': 'Package_TO_SOT_SMD',
    'R_Array_Convex_4x0402': 'Resistor_SMD',
    'Crystal_SMD_3215-2Pin_3.2x1.5mm': 'Crystal',
    'SW_Push_1P1T-MP_NO_Horizontal_Alps_SKRTLAE010': 'Button_Switch_SMD',
    'LED_0603_1608Metric': 'LED_SMD',
    'R_0402_1005Metric': 'Resistor_SMD',
    'C_0402_1005Metric': 'Capacitor_SMD',
    'C_0603_1608Metric': 'Capacitor_SMD',
    'SOT-23': 'Package_TO_SOT_SMD',
}

FONT = '(effects (font (size 1 1) (thickness 0.15)))'


def header(name, descr, tags, attr, ref_y, val_y):
    return ['(footprint "%s"' % name, '\t(version 20241229)', '\t(generator "hyperplex_gen_footprints")',
            '\t(layer "F.Cu")', '\t(descr "%s")' % descr, '\t(tags "%s")' % tags,
            '\t(property "Reference" "REF**" (at 0 %s 0) (layer "F.SilkS") %s)' % (ref_y, FONT),
            '\t(property "Value" "%s" (at 0 %s 0) (layer "F.Fab") %s)' % (name, val_y, FONT),
            '\t(property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) %s)' % FONT,
            '\t(property "Description" "" (at 0 0 0) (layer "F.Fab") (hide yes) %s)' % FONT,
            '\t(attr %s)' % attr]


def line(x0, y0, x1, y1, layer, w):
    return '\t(fp_line (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (layer "%s"))' % (x0, y0, x1, y1, w, layer)


def circle(r, layer, w, cx=0, cy=0):
    return '\t(fp_circle (center %g %g) (end %g %g) (stroke (width %g) (type solid)) (fill no) (layer "%s"))' % (
        cx, cy, cx + r, cy, w, layer)


def rect(x0, y0, x1, y1, layer, w):
    return '\t(fp_rect (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (fill no) (layer "%s"))' % (
        x0, y0, x1, y1, w, layer)


def text(s, x, y, layer, size=1.0, rot=0):
    return '\t(fp_text user "%s" (at %g %g %g) (layer "%s") (effects (font (size %g %g) (thickness %g))))' % (
        s, x, y, rot, layer, size, size, size * 0.15)


def _battery_clip_retired():
    """MY-LR44-02.  Origin: cell centre.  The clip (cell +) stands on three legs: -Y, +Y and -X, at
    6.45 mm from the centre (datasheet lands 2.2 x 0.8 mm).  The +X side is open: the cell slides in
    from there.  The cell's negative face rests on the round centre pad.

    Lands are enlarged to 2.6 x 1.4 mm (centred 6.55 mm out) for hand soldering: the feet reach from
    6.0 to 7.0 mm.  The centre pad is 6 mm across, well inside the cell's negative cap, so the rim of
    the positive can never touches it."""
    n = 'BatteryClip_MY-LR44-02'
    o = header(n, 'MYOUNG MY-LR44-02 LR44/SR44/AG13 cell clip, SMD, cell inserted from +X side, hand soldered',
               'battery clip LR44 SR44 AG13 A76', 'smd exclude_from_pos_files', -8.6, 8.6)
    L = 6.55
    for x, y, w, h in ((0, -L, 2.6, 1.4), (0, L, 2.6, 1.4), (-L, 0, 1.4, 2.6)):
        o.append('\t(pad "1" smd roundrect (at %g %g) (size %g %g) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.15))'
                 % (x, y, w, h))
    o.append('\t(pad "2" smd circle (at 0 0) (size 6 6) (layers "F.Cu" "F.Mask"))')
    # silkscreen: cell outline (11.6 mm), broken at the legs, polarity
    import math
    r = 5.95
    for a0, a1 in ((20, 70), (110, 160), (200, 250), (290, 340)):
        pts = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(a0, a1 + 1, 5)]
        for p, q in zip(pts, pts[1:]):
            o.append(line(round(p[0], 3), round(p[1], 3), round(q[0], 3), round(q[1], 3), 'F.SilkS', 0.12))
    o.append(text('+ UP', 0, -4.1, 'F.SilkS', 0.8))
    o.append(text('LR44', 0, 4.1, 'F.SilkS', 0.8))
    # fabrication layer: clip ring, legs, insertion arrow
    o.append(circle(5.5, 'F.Fab', 0.1))
    for x0, y0, x1, y1 in ((-0.95, -7.0, 0.95, -5.5), (-0.95, 5.5, 0.95, 7.0), (-7.0, -1.5, -5.5, 1.5)):
        o.append(rect(x0, y0, x1, y1, 'F.Fab', 0.1))
    o.append(line(9.5, 0, 6.5, 0, 'Cmts.User', 0.1))
    o.append(line(6.5, 0, 7.3, -0.6, 'Cmts.User', 0.1))
    o.append(line(6.5, 0, 7.3, 0.6, 'Cmts.User', 0.1))
    o.append(text('cell slides in', 12.5, 0, 'Cmts.User', 0.6, 90))
    o.append(text('${REFERENCE}', 0, 0, 'F.Fab', 1.0))
    o.append(rect(-7.5, -7.5, 6.8, 7.5, 'F.CrtYd', 0.05))
    o.append('\t(embedded_fonts no)\n)\n')
    return n, '\n'.join(o)


def usb_c_6p():
    """SHOU HAN TYPE-C 6P (the fab's C456012), a power-only, top-mount, right-angle receptacle.

    Origin: the middle of the four shell slots' rectangle, shifted so the numbers below are the
    fab's own footprint for the part (TYPE-C-SMD_TYPE-C-6P_1) turned 180 degrees: the mouth faces -Y,
    the board edge.  It agrees with the maker's recommended PCB layout (drawing 1006-FGBXXX): signal
    lands on a 1.0 mm pitch (CC +-0.5, VBUS +-1.5, GND +-2.7 mm), shell slots 8.64 mm apart across and
    3.80 mm along, slot 0.6 x 1.4 mm in a 1.1 x 1.9 mm land.  The mouth stands 2.60 mm in front of the
    front slots, at y = -4.625; place the board edge at y = -4.0 so the mouth sits 0.6 mm proud of it.
    The shell (pad S1) is tied to GND in the schematic."""
    n = 'USB_C_Receptacle_ShouHan_TYPE-C-6P'
    o = header(n, 'SHOU HAN TYPE-C 6P USB-C power-only receptacle, top mount, horizontal; board edge at y=-4.0',
               'USB C Type-C receptacle power-only 6P', 'through_hole', -6.2, 4.2)
    for num, x, w in (('A5', 0.5, 0.7), ('B5', -0.5, 0.7), ('A9', -1.5, 0.7), ('B9', 1.5, 0.7),
                      ('A12', -2.7, 0.8), ('B12', 2.7, 0.8)):
        o.append('	(pad "%s" smd rect (at %g 1.825) (size %g 1.0) (layers "F.Cu" "F.Mask" "F.Paste"))' % (num, x, w))
    for x in (-4.32, 4.32):
        for y in (-2.025, 1.775):
            o.append('	(pad "S1" thru_hole oval (at %g %g) (size 1.1 1.9) (drill oval 0.6 1.4) '
                     '(layers "*.Cu" "*.Mask"))' % (x, y))
    # silkscreen: the body's sides between the slot lands, clear of all copper
    for x in (-4.6, 4.6):
        o.append(line(x, -0.85, x, 0.6, 'F.SilkS', 0.15))
    o.append(rect(-4.47, -4.625, 4.47, 2.175, 'F.Fab', 0.1))
    o.append(line(-5.5, -4.0, 5.5, -4.0, 'Dwgs.User', 0.1))
    o.append(text('board edge', 0, -3.4, 'Dwgs.User', 0.5))
    o.append(text('${REFERENCE}', 0, 0, 'F.Fab', 0.8))
    o.append(rect(-4.95, -4.9, 4.95, 2.9, 'F.CrtYd', 0.05))
    o.append('\t(embedded_fonts no)\n)\n')
    return n, '\n'.join(o)


def updi_pads():
    """Three plated holes, 2.54 mm pitch, 1.0 mm drill in 1.7 mm pads: a pin header, pogo pins or
    soldered wires.  Pad 1 UPDI (square), 2 GND, 3 VBAT."""
    n = 'UPDI_Pads_1x03_P2.54mm'
    o = header(n, 'UPDI programming holes, 1x03 2.54 mm pitch: 1 UPDI, 2 GND, 3 VBAT (the 3.3 V rail). Not populated',
               'UPDI programming header pogo', 'through_hole exclude_from_pos_files exclude_from_bom', -2.4, 3.6)
    for num, x, shape in (('1', -2.54, 'rect'), ('2', 0, 'circle'), ('3', 2.54, 'circle')):
        o.append('\t(pad "%s" thru_hole %s (at %g 0) (size 1.7 1.7) (drill 1) (layers "*.Cu" "*.Mask"))'
                 % (num, shape, x))
    for s, x in (('U', -2.54), ('G', 0), ('+', 2.54)):
        o.append(text(s, x, -2.1, 'F.SilkS', 1.0))
        o.append(text(s, x, -2.1, 'B.SilkS', 1.0).replace('(thickness 0.15))', '(thickness 0.15)) (justify mirror)'))
    o.append(rect(-3.81, -1.27, 3.81, 1.27, 'F.Fab', 0.1))
    # nothing is mounted here, so the courtyard is only the row of holes, on the front
    o.append(rect(-3.9, -1.4, 3.9, 1.4, 'F.CrtYd', 0.05))
    o.append(text('${REFERENCE}', 0, 0, 'F.Fab', 0.8))
    o.append('\t(embedded_fonts no)\n)\n')
    return n, '\n'.join(o)


def x2dfn2010():
    """Diodes X2-DFN2010-8 (74LVC2G00HD4-7), 2.0 x 1.0 x 0.4 mm, 0.5 mm pitch, no exposed pad.

    Lands from the datasheet's suggested pad layout (DS37926): 0.3 x 0.6 mm, pitch C = 0.5, overall
    X1 = 1.8 and Y1 = 1.4, so the rows are centred 0.4 mm from the middle with 0.2 mm between them
    (nothing routes under the package).  Pad 1 is bottom-left seen from the top; 1..4 run along the
    bottom, 5..8 back along the top.  Courtyard 0.1 mm outside the lands, for tight rows."""
    n = 'X2-DFN2010-8_2x1mm_P0.5mm'
    o = header(n, 'Diodes X2-DFN2010-8, 2.0x1.0x0.4mm, 0.5mm pitch, lands per DS37926 suggested pad layout',
               'X2-DFN2010-8 DFN 8 0.5 74LVC2G', 'smd', -1.7, 1.7)
    o[6] = o[6].replace('(size 1 1) (thickness 0.15)', '(size 0.5 0.5) (thickness 0.08)')
    o[7] = o[7].replace('(size 1 1) (thickness 0.15)', '(size 0.5 0.5) (thickness 0.08)')
    for i in range(4):
        x = -0.75 + 0.5 * i
        for num, y in ((1 + i, 0.4), (8 - i, -0.4)):
            o.append('\t(pad "%d" smd rect (at %g %g) (size 0.3 0.6) (layers "F.Cu" "F.Mask" "F.Paste"))' % (num, x, y))
    # pin 1 mark: a dot beyond the bottom-left land, and the two end lines of the body
    o.append('\t(fp_circle (center -1.25 0.85) (end -1.175 0.85) (stroke (width 0.15) (type solid)) (fill yes) (layer "F.SilkS"))')
    o.append(line(-1.0, -0.5, 1.0, -0.5, 'F.Fab', 0.05))
    o.append(line(1.0, -0.5, 1.0, 0.5, 'F.Fab', 0.05))
    o.append(line(1.0, 0.5, -0.75, 0.5, 'F.Fab', 0.05))
    o.append(line(-0.75, 0.5, -1.0, 0.25, 'F.Fab', 0.05))
    o.append(line(-1.0, 0.25, -1.0, -0.5, 'F.Fab', 0.05))
    o.append(text('${REFERENCE}', 0, 0, 'F.Fab', 0.4))
    o.append(rect(-1.1, -0.8, 1.1, 0.8, 'F.CrtYd', 0.05))
    o.append('\t(embedded_fonts no)\n)\n')
    return n, '\n'.join(o)


def x2son_sot1233():
    """Eight lands from the GX assembly-library drawing, including the two rotated supply lands."""
    name = 'X2SON-8_SOT1233-2'
    o = header(name, 'Nexperia SOT1233-2, X2SON8, body 1.35 x 0.8 mm', '74AUP2G132GX X2SON8', 'smd', -1.7, 1.7)
    for pin, x, y, angle in [(1,-.5,.4,0),(2,0,.4,0),(3,.5,.4,0),(4,.27,0,45),
                             (5,.5,-.4,0),(6,0,-.4,0),(7,-.5,-.4,0),(8,-.27,0,45)]:
        o.append('\t(pad "%d" smd rect (at %g %g %d) (size 0.2 0.2) (layers "F.Cu" "F.Mask" "F.Paste"))'
                 % (pin, x, y, angle))
    o.append('\t(fp_circle (center -1.25 0.85) (end -1.175 0.85) (stroke (width 0.15) (type solid)) (fill yes) (layer "F.SilkS"))')
    o.append(rect(-.675, -.4, .675, .4, 'F.Fab', .05))
    o.append(rect(-.8, -.6, .8, .6, 'F.CrtYd', .05))
    o.append(text('${REFERENCE}', 0, 0, 'F.Fab', .4))
    o.append('\t(embedded_fonts no)\n)\n')
    return name, '\n'.join(o)


def sot23_thin_dyy14():
    """TI drawing 4224643/D, DYY0014A, example board and stencil layouts."""
    name = 'SOT-23-THIN-14_DYY0014A'
    out = header(name, 'Texas Instruments DYY0014A, 4.2 x 2.0 mm body, 0.5 mm pitch',
                 'SOT-23-THIN-14 SN74HCS00DYYR', 'smd', -3.0, 3.0)
    for y_index in range(7):
        y = (y_index - 3) * 0.5
        for number, x in ((y_index + 1, -1.5), (14 - y_index, 1.5)):
            out.append(f'\t(pad "{number}" smd roundrect (at {x} {y}) (size 1.05 0.3) '
                       '(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.166667))')
    # A chamfer and a silk dot both identify lead 1 on the leaded package.
    outline = [(-0.6,-2.1), (1,-2.1), (1,2.1), (-1,2.1), (-1,-1.7), (-0.6,-2.1)]
    for a, b in zip(outline, outline[1:]):
        out.append(line(*a, *b, 'F.Fab', 0.1))
    out.append(circle(0.075, 'F.SilkS', 0.15, -1.5, -2.05))
    out.append(rect(-2.15, -2.25, 2.15, 2.25, 'F.CrtYd', 0.05))
    out.append(text('${REFERENCE}', 0, 0, 'F.Fab', 0.85))
    out.append('\t(embedded_fonts no)\n)\n')
    return name, '\n'.join(out)


def trim_switch(s):
    """Alps' own land pattern puts the two outer terminal lands 0.075 mm from the guide-boss holes.
    A fab keeps copper 0.2 mm from an unplated hole, so the lands are shortened by 0.4 mm at the
    hole end (1.8 -> 1.4 mm long): 0.21 mm from the holes.  The two frame lands are 0.15 mm from the
    holes: they lose 0.1 mm on the hole side (0.9 -> 0.8 mm), leaving 0.25 mm."""
    pat = re.compile(r'(\(pad "1" smd roundrect\s*\(at -?1\.225 )-0\.9(\)\s*\(size 0\.75 )1\.8\)')
    s, n = pat.subn(r'\g<1>-1.1\g<2>1.4)', s)
    assert n == 2, n
    pat = re.compile(r'(\(pad "MP" smd roundrect\s*\(at -?1\.85 )1\.05(\)\s*\(size 1\.3 )0\.9\)')
    s, n = pat.subn(r'\g<1>1.1\g<2>0.8)', s)
    assert n == 2, n
    return 'SW_Push_1P1T-MP_NO_Horizontal_Alps_SKRTLAE010', s


TRIM = {'SW_Push_1P1T-MP_NO_Horizontal_Alps_SKRTLAE010': trim_switch}


def production_legend(name, source):
    """Keep package outlines on F.Fab and printable orientation marks on silk."""
    def graphic(match):
        item = match.group()
        if '(layer "F.SilkS")' not in item:
            return item
        keep = item.startswith('\t(fp_poly') or (
            name == 'LED_0603_1608Metric' and '(start -1.485 -0.735)' in item
            and '(end -1.485 0.735)' in item)
        return item.replace('(width 0.12)', '(width 0.15)') if keep else ''
    return re.sub(r'^\t\(fp_(?:line|poly|rect|arc|circle)\n.*?^\t\)\n', graphic,
                  source, flags=re.M | re.S)


def regulator_footprint(sot23):
    """Diodes DS37517 page 28, SOT-23-3 suggested pad layout."""
    source = sot23.replace('(footprint "SOT-23"', '(footprint "SOT-23_AP2210"')
    source = source.replace('(at -0.9375 ', '(at -1.3 ').replace('(at 0.9375 ', '(at 1.3 ')
    source = source.replace('(xy -1.3 -0.38)', '(xy -1.3 -0.28)')
    for x in ('-1.06', '-1.54'):
        source = source.replace(f'(xy {x} -0.05)', f'(xy {x} 0.05)')
    return source.replace('(size 1.475 0.6)', '(size 1 0.7)')


# Placement-angle offsets from matching the catalog land patterns to the
# original footprints. Rebase the footprint itself so a plain KiCad position
# export is ready for assembly without a second rotation correction.
ASSEMBLY_DATUM = {
    'R_Array_Convex_4x0402': -90,
    'VQFN-20-1EP_3x3mm_P0.4mm_EP1.7x1.7mm': -90,
    'USB_C_Receptacle_ShouHan_TYPE-C-6P': 180,
    'Crystal_SMD_3215-2Pin_3.2x1.5mm': 180,
    'SOT-363_SC-70-6': 180,
    'SOT-23': 180,
    'SOT-23_AP2210': 180,
}


def assembly_datum(name, source):
    angle = ASSEMBLY_DATUM.get(name, 0)
    if not angle:
        return source
    footprint = sexpr.parse(source)
    for item in footprint[1:]:
        if not isinstance(item, list):
            continue
        if item[0] == 'model':
            rot = sexpr.find(sexpr.find(item, 'rotate'), 'xyz')
            rot[3] = (float(rot[3]) + angle) % 360
            continue
        # Coordinates of the primitive artwork inside a custom pad stay local
        # to that pad. Only rotate its anchor and angle here.
        coordinates = [node for node in item[1:] if isinstance(node, list)
                       and node[0] in ('at', 'start', 'end', 'mid', 'center')]
        pts = sexpr.find(item, 'pts')
        if pts:
            coordinates.extend(sexpr.findall(pts, 'xy'))
        for point in coordinates:
            x, y = map(float, point[1:3])
            point[1:3] = (y, -x) if angle == -90 else (-x, -y)
            if point[0] == 'at':
                old = float(point[3]) if len(point) == 4 else 0
                point[3:] = [(old - angle) % 360]
    return sexpr.dump(footprint) + '\n'


def write_one(fn):
    """Write a single drawn footprint into Hyperplex.pretty without rebuilding the rest."""
    name, s = fn()
    with open(os.path.join(PRETTY, name + '.kicad_mod'), 'w', encoding='utf8', newline='\n') as f:
        f.write(assembly_datum(name, s))
    return name


def main():
    os.makedirs(PRETTY, exist_ok=True)
    os.makedirs(SHAPES, exist_ok=True)
    for d in (PRETTY, SHAPES):                # both folders are generated: start clean
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
    made = set()
    for name, lib in STOCK.items():
        src = os.path.join(SHARE, 'footprints', lib + '.pretty', name + '.kicad_mod')
        s = open(src, encoding='utf8').read()

        def model(m):
            rel = m.group(1)                      # <lib>.3dshapes/<file>
            fn = os.path.basename(rel)
            p = os.path.join(SHARE, '3dmodels', rel)
            if os.path.isfile(p):
                shutil.copyfile(p, os.path.join(SHAPES, fn))
            else:
                print('  no 3D model:', rel)
            return '${KIPRJMOD}/Hyperplex.3dshapes/' + fn
        s = re.sub(r'\$\{KICAD\d+_3DMODEL_DIR\}/([^"]+)', model, s)
        if name in TRIM:
            name, s = TRIM[name](s)
        s = production_legend(name, s)
        if name == 'SOT-23':
            write_one(lambda: ('SOT-23_AP2210', regulator_footprint(s)))
            made.add('SOT-23_AP2210')
        with open(os.path.join(PRETTY, name + '.kicad_mod'), 'w', encoding='utf8', newline='\n') as f:
            f.write(assembly_datum(name, s))
        made.add(name)
    for name, s in (usb_c_6p(), updi_pads(), x2dfn2010(), x2son_sot1233(), sot23_thin_dyy14()):
        with open(os.path.join(PRETTY, name + '.kicad_mod'), 'w', encoding='utf8', newline='\n') as f:
            f.write(assembly_datum(name, s))
        made.add(name)
    with open(os.path.join(ROOT, 'fp-lib-table'), 'w', encoding='utf8', newline='\n') as f:
        f.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "Hyperplex")(type "KiCad")'
                '(uri "${KIPRJMOD}/Hyperplex.pretty")(options "")(descr "Hyperplex project footprints"))\n)\n')
    need = {v[1].split(':')[1] for v in D.PARTS.values()}
    assert need == made, (need - made, made - need)
    print('Hyperplex.pretty:', len(made), 'footprints;', len(os.listdir(SHAPES)), '3D models')


if __name__ == '__main__':
    main()
