# Case for the 27 x 44 mm sensor board: base with two rails + one lift-off cover. CadQuery.
#   python case.py   -> cover.stl, base.stl and a fit check
# Frame: X = KiCad x, Z = up (antenna end on top), front = -Y (parts side), PCB back face at Y=0, front face Y=-1.6.
import math, cadquery as cq
W, H, T = 27.0, 44.0, 1.6
BZ = 3.6                               # board bottom edge height
WALL = 1.2
XI0, XI1, YI0, YI1 = -1.85, 28.85, -5.1, 9.1   # cover inside (module 3.0 in front; holder 7.5, pins + black cap 8.5 behind: pins on the BATTERY side)
ROOF = BZ + H + 0.6
X0, X1, Y0, Y1 = XI0 - WALL, XI1 + WALL, YI0 - WALL, YI1 + WALL
ZTOP = ROOF + WALL
CX, CY, OW, OD = (X0 + X1) / 2, (Y0 + Y1) / 2, X1 - X0, Y1 - Y0
RP, RT, RTI = 4.7, 3.0, 1.6                      # corner radius seen from above, top edge radius
FL = 3.0                               # base plate height = where the cover starts
RAIL = 1.45                            # rail outer face, from the board edge
RING = 1.2                             # ring thickness
GAP = 0.25                             # ring to cover, each side
SNAP = 0.12                            # how far the snap bars catch
LIPT = 6.6                             # top of the ring the cover pushes over
SHT = (24.0, 40.5)


def b(x0, x1, y0, y1, z0, z1):
    return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def plate(w, d, r, z0, z1):
    return cq.Workplane('XY').workplane(offset=z0).center(CX, CY).rect(w, d).extrude(z1 - z0).edges('|Z').fillet(r)


def outline(pitch, r=RP):              # evenly spaced points + outward angle round the cover
    a, c = OW / 2 - r, OD / 2 - r
    segs = [('l', (-a, -c - r), (a, -c - r), -90), ('a', (a, -c), -90), ('l', (a + r, -c), (a + r, c), 0), ('a', (a, c), 0),
            ('l', (a, c + r), (-a, c + r), 90), ('a', (-a, c), 90), ('l', (-a - r, c), (-a - r, -c), 180), ('a', (-a, -c), 180)]
    L = 4 * a + 4 * c + 2 * math.pi * r
    n = int(round(L / pitch / 2)) * 2
    pts = []
    for i in range(n):
        s = (i + 0.5) * L / n
        for g in segs:
            gl = math.dist(g[1], g[2]) if g[0] == 'l' else math.pi * r / 2
            if s > gl: s -= gl; continue
            if g[0] == 'l':
                t = s / gl; pts.append((CX + g[1][0] + t * (g[2][0] - g[1][0]), CY + g[1][1] + t * (g[2][1] - g[1][1]), g[3]))
            else:
                an = g[2] + math.degrees(s / r)
                pts.append((CX + g[1][0] + r * math.cos(math.radians(an)), CY + g[1][1] + r * math.sin(math.radians(an)), an))
            break
    return pts


def cover():
    s = plate(OW, OD, RP, FL + 0.05, ZTOP).faces('>Z').edges().fillet(RT)
    inn = plate(OW - 2 * WALL, OD - 2 * WALL, RP - WALL, FL - 1, ROOF).faces('>Z').edges().fillet(RTI)
    s = s.cut(inn)
    cuts, flutes = [], []
    for x, y, a in outline(2.0):       # fine flutes all round, vents hidden in the grooves
        flutes.append(cq.Workplane('XY').workplane(offset=FL - 1).center(x, y).circle(0.5).extrude(ZTOP))
        cuts.append(slot(x, y, a, 0.8, 7.4, 17.0))
    for group in (flutes, cuts):       # separately: overlapping tools in one compound cut nothing, silently
        if group:
            v0 = s.val().Volume()
            s = s.cut(cq.Workplane(obj=cq.Compound.makeCompound([o.val() for o in group])))
            assert s.val().Volume() < v0 - 50, 'pattern did not cut'
    # snap groove for the ring's bumps
    for sy in (-1, 1):
        s = s.cut(bump(sy, 0.15))
    return s


def slot(x, y, a, w, z0, z1):          # vertical slot, round ends
    f = (cq.Workplane('YZ').center(0, (z0 + z1) / 2).slot2D(z1 - z0, w, 90).extrude(2.6, both=True))
    return f.rotate((0, 0, 0), (0, 0, 1), a).translate((x, y, 0))


def bump(sy, g):                       # shallow snap bar on the left/right of the ring: only SNAP past the cover wall
    x = CX + sy * (OW / 2 - WALL + SNAP - 1.0)       # (first print, 0.3 past the wall + 0.15 gap, could not be pulled off)
    return cq.Workplane('XZ').workplane(offset=-(CY + 3 + g)).center(x, 5.2).circle(1.0 + g).extrude(6 + 2 * g)


def base():
    s = plate(OW + 4, OD + 6, RP + 2.5, 0, 2.2).faces('>Z').edges().fillet(1.4).union(plate(OW - 1.6, OD - 1.6, RP - 0.8, 2.0, FL))
    s = s.union(plate(OW - 2 * WALL - 2 * GAP, OD - 2 * WALL - 2 * GAP, RP - WALL - GAP, FL - 0.1, LIPT))
    for sy in (-1, 1):
        s = s.union(bump(sy, 0))
    s = s.cut(plate(OW - 2 * (WALL + GAP + RING), OD - 2 * (WALL + GAP + RING), 2.0, BZ, LIPT + 1))      # board bottom sits on this floor
    s = s.cut(b(5, 22, 4, 8, BZ, LIPT + 1))      # battery holder reaches past the ring here
    # C rails: board slides down between them. Front lips stay below the header; cell stays free to slide out sideways.
    G = 0.15
    for left in (True, False):
        def m(x0, x1, y0, y1, z0, z1):
            return b(x0, x1, y0, y1, z0, z1) if left else b(W - x1, W - x0, y0, y1, z0, z1)
        top = BZ + (36 if left else 22.5)        # right rail stays below the pins (back) and their solder tails (front)
        s = s.union(m(-RAIL, -0.25, -T - 1.5, 1.4, FL, top))
        s = s.union(m(-RAIL, 1.0, G, 1.4, FL, top))
        s = s.union(m(-RAIL, 1.2, -T - 1.5, -T - G, FL, top))
    return s


def ky(y): return BZ + H - y


def parts():
    p = {'pcb': b(0, W, -T, 0, BZ, BZ + H).edges('|Y').fillet(2.0)}
    for n, x0, y0, x1, y1, h in [('U1', 7, 0, 20, 18, 3.0), ('Y1', 8.4, 21.25, 11.6, 22.75, .9), ('C3', 16.2, 21, 22.5, 24.2, 1.6), ('C4', 8.3, 24.1, 11.7, 25.7, .8),
                                 ('D1', 2.2, 12.48, 3.8, 13.28, .6), ('R3', 2.2, 9.9, 3.8, 10.7, .5), ('R2', 2.1, 21.6, 3.7, 22.4, .5), ('R1', 5.6, 23.6, 7.2, 24.4, .5),
                                 ('SW1', 3.4, 35.9, 7.6, 39.1, 2.5), ('U2', 23.25, 39.75, 24.75, 41.25, .5),
                                 ('TAILS', 24.7, 5.3, 26.1, 19.4, 1.8)]:
        p[n] = b(x0, x1, -T - h, -T, ky(y1), ky(y0))
    for n, x0, y0, x1, y1, h in [('J1', 24.13, 4.73, 26.67, 19.97, 2.5), ('J1pins', 25.08, 5.68, 25.72, 19.0, 8.4), ('CAP', 24.0, 14.9, 26.8, 20.0, 8.5)]:
        p[n] = b(x0, x1, 0, h, ky(y1), ky(y0))
    p['BT1'] = (b(5.5, 21.5, 6.8, 7.5, ky(43.1), ky(6.9)).union(b(5.5, 21.5, 0, 7.5, ky(10.1), ky(6.5))).union(b(5.5, 21.5, 0, 7.5, ky(43.5), ky(39.9))))
    p['CELL'] = cq.Workplane('XZ').center(13.5, ky(25)).circle(12.25).extrude(-5.0).translate((0, 1.6, 0))
    return p


def vol(a, c):
    return sum(x.Volume() for x in a.intersect(c).vals() if hasattr(x, 'Volume'))


if __name__ == '__main__':
    P, c, f, bad = parts(), cover(), base(), []

    def chk(n, a, d):
        v = vol(a, d)
        if v > 0.001: bad.append('%s %.3f' % (n, v))
    chk('cover x base', c, f)
    for n, s in P.items():
        chk('cover x ' + n, c, s); chk('base x ' + n, f, s)
        for d in (1, 3, 6, 10, 15, 20, 28, 36, 44):
            chk('board lifted %d: %s' % (d, n), f, s.translate((0, 0, d)))
            chk('cover lifted %d: %s' % (d, n), c.translate((0, 0, d)), s)
    for d in range(3, 34, 5):
        for g in (1, -1): chk('cell slid %d' % (g * d), f, P['CELL'].translate((g * d, 0, 0)))
    for n, s in (('cover', c), ('base', f)):
        if s.solids().size() != 1 or not s.val().isValid(): bad.append(n + ' is not one valid solid')
        cq.exporters.export(s, n + '.stl', tolerance=0.01, angularTolerance=0.08)
        print(n, 'volume %.2f' % s.val().Volume())
    print('PROBLEMS:', bad or 'none')
