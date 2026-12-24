# Imports Freerouting result, adds GND pours on both layers, fills, saves.
import pcbnew, os
from pcbnew import VECTOR2I_MM as P
W, H = 27.0, 44.0
b = pcbnew.LoadBoard('/w/sensor.kicad_pcb')
if os.path.exists('/w/sensor.ses'):
    print('SES', pcbnew.ImportSpecctraSES(b, '/w/sensor.ses'))
gnd = b.FindNet('GND')
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
    z.SetLocalClearance(pcbnew.FromMM(0.3)); z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    o = z.Outline(); o.NewOutline()
    for x, y in [(0, 0), (W, 0), (W, H), (0, H)]: o.Append(P(x, y))
    b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
# Tent all vias (no bare copper under the coin cell)
ds = b.GetDesignSettings()
for a in ('m_TentViasFront', 'm_TentViasBack'):
    if hasattr(ds, a): setattr(ds, a, True); print('tent', a)
for f in b.GetFootprints():
    if f.GetReference() == 'BT1': f.Reference().SetVisible(False)
b.Save('/w/sensor.kicad_pcb')
print('tracks', len(b.GetTracks()))
