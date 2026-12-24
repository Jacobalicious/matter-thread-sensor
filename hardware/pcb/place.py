# Builds sensor.kicad_pcb (parts, nets, placement, outline, hand routing). Run by run.sh.
# Run inside kicad/kicad:9.0 docker with this folder mounted at /w.
import pcbnew
from pcbnew import VECTOR2I_MM as P

S = '/usr/share/kicad/footprints/'
W, H = 27.0, 44.0  # board size mm, origin top-left
# Coordinates below were drawn for the old 30x46 board; T() maps them onto the 27x44 one:
# shift left 1.5, shift bottom half (y>30) up 2, button corridor x1.6->0.8, SWD pad column x27.2->25.4.
def T(x, y):
    if abs(x - 27.2) < 1e-6: x = 25.4 + 1.5
    if abs(x - 1.6) < 1e-6: x = 0.8 + 1.5
    return (x - 1.5, y - 2.0 if y > 30 else y)

b = pcbnew.BOARD()
b.SetCopperLayerCount(2)
ds = b.GetDesignSettings()
ds.m_TrackMinWidth = pcbnew.FromMM(0.15)
ds.m_MinClearance = pcbnew.FromMM(0.15)
ds.m_ViasMinSize = pcbnew.FromMM(0.5)
ds.m_MinThroughDrill = pcbnew.FromMM(0.3)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetTrackWidth(pcbnew.FromMM(0.25))
nc.SetClearance(pcbnew.FromMM(0.2))
nc.SetViaDiameter(pcbnew.FromMM(0.6))
nc.SetViaDrill(pcbnew.FromMM(0.3))

nets = {}
def net(n):
    if n not in nets:
        ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
    return nets[n]

def part(ref, lib, name, x, y, rot=0, back=False, val='', pins=None):
    f = pcbnew.FootprintLoad(lib, name)
    f.SetReference(ref); f.SetValue(val or name)
    b.Add(f)
    if ref in ('J1', 'SW1'): f.Reference().SetVisible(False)
    x, y = T(x, y)
    f.SetPosition(P(x, y)); f.SetOrientationDegrees(rot)
    if back:
        f.Flip(P(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for p in f.Pads():
        n = (pins or {}).get(p.GetNumber())
        if n: p.SetNet(net(n))
    return f

R = S + 'Resistor_SMD.pretty'; C = S + 'Capacitor_SMD.pretty'
# Module, antenna at top edge (footprint antenna is at +y, so rotate 180)
part('U1', '/w/lib/e73.pretty', 'WIRELM-SMD_E73-2G4M08S1C', 15, 11, 180, val='E73-2G4M08S1C', pins={
    '5': 'GND', '21': 'GND', '24': 'GND', '27': 'GND', '19': 'VDD', '23': 'VDD',
    '3': 'BTN', '8': 'LED', '9': 'SCL', '10': 'SDA',
    '11': 'XL1', '13': 'XL2', '37': 'SWDIO', '39': 'SWCLK', '26': 'RST'})
# CR2450 holder on the back (TE/Linx BAT-HLD-008-SMT-TR, DigiKey 343-BAT-HLD-008-SMT-TRCT-ND): + tab bottom, - tab top (under module GND)
part('BT1', '/w/lib/te.pretty', 'TE_BAT-HLD-008-SMT', 15, 25.0, 90, back=True, val='CR2450',
     pins={'1': 'VDD', '2': 'BN'})  # cell minus -> J1 pin 6 (B-); jumper G-B- closes it (low-side current shunt)
# 32.768 kHz crystal + load caps
part('Y1', S + 'Crystal.pretty', 'Crystal_SMD_3215-2Pin_3.2x1.5mm', 11.5, 22, 0, val='32.768kHz', pins={'1': 'XL2', '2': 'XL1'})
part('C4', C, 'C_0603_1608Metric', 10.25, 24.9, 270, val='22pF', pins={'1': 'XL1', '2': 'GND'})
part('C5', C, 'C_0603_1608Metric', 12.75, 24.9, 270, val='22pF', pins={'1': 'XL2', '2': 'GND'})
# Supply caps
part('C1', C, 'C_0603_1608Metric', 18.17, 22, 270, val='100nF', pins={'1': 'VDD', '2': 'GND'})
part('C2', C, 'C_0805_2012Metric', 20.5, 22.2, 270, val='10uF', pins={'1': 'VDD', '2': 'GND'})
part('C3', C, 'C_1206_3216Metric', 23.2, 22.6, 270, val='100uF', pins={'1': 'VDD', '2': 'GND'})
# LED (active low on P0.29) left of module
part('D1', S + 'LED_SMD.pretty', 'LED_0603_1608Metric', 4.5, 12.88, 180, val='LED', pins={'1': 'LED', '2': 'LEDA'})
part('R3', R, 'R_0603_1608Metric', 4.5, 10.3, 0, val='1k', pins={'1': 'LEDA', '2': 'VDD'})
# Pair / reset button
part('SW1', S + 'Button_Switch_SMD.pretty', 'SW_SPST_TL3342', 7.0, 39.5, 0, val='BTN', pins={'1': 'BTN', '2': 'GND'})
# I2C pull-ups 10k to VDD (left corridor; pads double as SDA/SCL probe points)
part('R2', R, 'R_0603_1608Metric', 4.4, 22, 0, val='10k', pins={'1': 'VDD', '2': 'SCL'})
part('R1', R, 'R_0603_1608Metric', 7.9, 24, 0, val='10k', pins={'1': 'SDA', '2': 'VDD'})
# SHT40 bottom-right corner
part('U2', S + 'Sensor_Humidity.pretty', 'Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad', 25.5, 42.5, 0, val='SHT40',
     pins={'1': 'SDA', '2': 'SCL', '3': 'VDD', '4': 'GND'})
# SWD + power + current header, right of module: 6 pins 2.54 mm (pin 1 square = SWCLK), male header soldered on top.
# Jumper shunt on G-B- = normal running. Shunt off = cell disconnected (program from DAPLink with cell in),
# meter on G and B- = whole-board current.
part('J1', S + 'Connector_PinHeader_2.54mm.pretty', 'PinHeader_1x06_P2.54mm_Vertical', 27.2, 6.0, 0, val='SWD',
     pins={'1': 'SWCLK', '2': 'SWDIO', '3': 'RST', '4': 'VDD', '5': 'GND', '6': 'BN'})

# Outline with rounded corners
def seg(a, c):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(P(*a)); s.SetEnd(P(*c)); s.SetWidth(pcbnew.FromMM(0.1)); b.Add(s)
def arc(cx, cy, sx, sy, deg):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetCenter(P(cx, cy)); s.SetStart(P(sx, sy)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(deg, pcbnew.DEGREES_T))
    s.SetWidth(pcbnew.FromMM(0.1)); b.Add(s)
r = 2.0
seg((r, 0), (W - r, 0)); seg((W, r), (W, H - r)); seg((W - r, H), (r, H)); seg((0, H - r), (0, r))
arc(W - r, r, W - r, 0, 90); arc(W - r, H - r, W, H - r, 90); arc(r, H - r, r, H, 90); arc(r, r, 0, r, 90)

# SWD labels
for i, n in enumerate(['CK', 'IO', 'RS', '3V', 'G', 'B-']):
    t = pcbnew.PCB_TEXT(b); t.SetText(n); t.SetLayer(pcbnew.F_SilkS)
    t.SetPosition(P(23.2, 6.0 + i * 2.54)); t.SetTextSize(P(0.8, 0.8)); t.SetTextThickness(pcbnew.FromMM(0.12))
    t.SetTextAngleDegrees(90); b.Add(t)
for txt, x, y, ly in [('sensor-over-thread v2', 15, 30, pcbnew.F_SilkS), ('PAIR', 7, 36, pcbnew.F_SilkS)]:
    t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetLayer(ly); t.SetPosition(P(*T(x, y)))
    t.SetTextSize(P(0.9, 0.9)); t.SetTextThickness(pcbnew.FromMM(0.15)); b.Add(t)

# Back side: battery holder polarity (holder fits either way round; the end with the LONG spring arm = minus)
for txt, x, y, sz in [('- NEG (long spring)', 13.5, 4.6, 0.8), ('+ POS', 19.5, 42.2, 0.8), ('CR2450', 13.5, 24.0, 1.5), ('+ side OUT', 13.5, 26.5, 1.0)]:
    t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetLayer(pcbnew.B_SilkS); t.SetPosition(P(x, y)); t.SetMirrored(True)
    t.SetTextSize(P(sz, sz)); t.SetTextThickness(pcbnew.FromMM(0.15)); b.Add(t)

# Back, beside the header: never feed 3V with the coin cell in (it would charge a non-rechargeable cell)
t = pcbnew.PCB_TEXT(b); t.SetText('JUMPER OFF before 3V'); t.SetLayer(pcbnew.B_SilkS); t.SetPosition(P(23.0, 11.0)); t.SetMirrored(True)
t.SetTextAngleDegrees(90); t.SetTextSize(P(0.8, 0.8)); t.SetTextThickness(pcbnew.FromMM(0.12)); b.Add(t)

def rule_area(pts, layers, pour=True, tracks=True, vias=True):
    z = pcbnew.ZONE(b); z.SetIsRuleArea(True)
    ls = pcbnew.LSET();
    for l in layers: ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetDoNotAllowCopperPour(pour); z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(P(x, y))
    b.Add(z)

# Antenna keep-out: no copper above the module pads, both layers
rule_area([(0, 0), (W, 0), (W, 3.4), (0, 3.4)], [pcbnew.F_Cu, pcbnew.B_Cu])
# Nothing on top copper under the module body (inside its pad ring)
rule_area([(8.7, 0), (18.3, 0), (18.3, 16.3), (8.7, 16.3)], [pcbnew.F_Cu], vias=False)

# ---- hand routing ----
def trk(netname, pts, w=0.25, layer=pcbnew.F_Cu):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*T(*a))); t.SetEnd(P(*T(*c))); t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(layer); t.SetNet(net(netname)); b.Add(t)
def via(netname, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(*T(x, y))); v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3))
    v.SetNet(net(netname)); b.Add(v)
BK = pcbnew.B_Cu
# VDD: module pins 19+23 -> caps -> right corridor -> SWD pad
trk('VDD', [(15.63, 18.01), (15.63, 20.3), (25.5, 20.3), (25.5, 13.62), (27.2, 13.62)], 0.4)
trk('VDD', [(18.17, 18.01), (18.17, 21.23)], 0.4)
trk('VDD', [(20.5, 20.3), (20.5, 21.25)], 0.4)
trk('VDD', [(23.2, 20.3), (23.2, 21.12)], 0.4)
via('VDD', 25.5, 20.3)
# VDD on the back: right edge -> holder + tab (bottom) -> left edge -> LED resistor; pull-up vias
trk('VDD', [(25.5, 20.3), (27.4, 20.3), (27.4, 41.8), (15, 41.8), (15, 43.5)], 0.4, BK)
trk('VDD', [(15, 41.8), (2.5, 41.8), (2.5, 11.2), (6.4, 11.2)], 0.4, BK)
via('VDD', 6.4, 11.2); via('VDD', 27.4, 41.8)
trk('VDD', [(2.5, 23.3), (3.625, 23.3)], 0.3, BK); via('VDD', 3.625, 23.3); trk('VDD', [(3.625, 23.3), (3.625, 22)], 0.3)
trk('VDD', [(2.5, 25.3), (8.675, 25.3)], 0.3, BK); via('VDD', 8.675, 25.3); trk('VDD', [(8.675, 25.3), (8.675, 24)], 0.3)
trk('SCL', [(5.175, 22), (5.8, 22)])
trk('SDA', [(7.125, 24), (6.6, 24)])
# Cell minus (BN) on the back: holder - tab (top) -> J1 pin 6
trk('BN', [(27.2, 18.7), (24.0, 18.7), (15.5, 10.2), (15, 8.3)], 0.4, BK)
trk('VDD', [(6.4, 11.2), (6.4, 10.3), (5.32, 10.3)], 0.3)
trk('VDD', [(27.4, 41.8), (27.4, 42.9), (26.2, 42.9)], 0.3)
# LED
trk('LED', [(8.5, 12.88), (5.29, 12.88)])
trk('LEDA', [(3.71, 12.88), (3.68, 10.3)])
# Button
trk('BTN', [(8.5, 6.5), (1.6, 6.5), (1.6, 37.6), (10.15, 37.6)])
trk('GND', [(26.2, 42.1), (26.75, 42.1), (26.75, 41.0), (26.0, 40.4)])
# I2C down the left corridor, across to SHT40
trk('SCL', [(8.5, 14.15), (5.8, 14.15), (5.8, 34.5), (22.6, 34.5), (22.6, 42.9), (24.8, 42.9)])
trk('SDA', [(8.5, 15.42), (6.6, 15.42), (6.6, 33.5), (23.6, 33.5), (23.6, 42.1), (24.8, 42.1)])
# Crystal
trk('XL1', [(10.55, 18.01), (10.55, 20.0), (10.25, 20.3), (10.25, 22.0), (10.25, 24.13)])
trk('XL2', [(11.82, 18.01), (11.82, 20.0), (12.75, 20.9), (12.75, 22.0), (12.75, 24.13)])
# SWD
trk('SWCLK', [(21.5, 6.53), (24.5, 6.53), (25.03, 6.0), (27.2, 6.0)])
trk('SWDIO', [(21.5, 7.8), (24.5, 7.8), (25.24, 8.54), (27.2, 8.54)])
trk('RST', [(21.5, 15.42), (23.8, 15.42), (23.8, 11.08), (27.2, 11.08)])
# Module GND pin 24 (inner pad): via-in-pad to back GND pour. VBUS pin 27 tied to GND (USB unused).
via('GND', 18.81, 15.91)
trk('GND', [(21.5, 14.15), (22.9, 14.15)])
via('GND', 22.9, 14.15)
# GND stitching vias
for x, y in [(16.9, 19.6), (18.17, 23.9), (20.5, 24.3), (23.2, 25.4), (10.25, 26.8), (12.75, 26.8),
             (6.5, 8.3), (24.6, 13.0), (26.0, 40.4), (11.6, 43.5), (24.5, 30.0), (3.6, 30.0)]:
    via('GND', x, y)

for f in b.GetFootprints():
    if f.GetReference() == 'BT1':
        for p in f.Pads(): print('BT1 pad', p.GetNumber(), p.GetNetname(), p.GetPosition().x/1e6, p.GetPosition().y/1e6)
b.Save('/w/sensor.kicad_pcb')
for f in b.GetFootprints():
    bb = f.GetBoundingBox(False)
    print(f.GetReference(), round(bb.GetLeft()/1e6,1), round(bb.GetTop()/1e6,1), round(bb.GetRight()/1e6,1), round(bb.GetBottom()/1e6,1))
