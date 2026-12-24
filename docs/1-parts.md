# 1. Parts

## The board
Upload [`hardware/pcb/gerbers.zip`](../hardware/pcb/gerbers.zip) to a board maker such as JLCPCB.
Settings: 2 layers, 27 x 44 mm, 1.6 mm thick, HASL. No stencil, no assembly.

## Parts for one sensor

| Name on board | Part | Size | Qty |
|---|---|---|---|
| U1 | Ebyte **E73-2G4M08S1C** (nRF52840 module) | module | 1 |
| U2 | Sensirion **SHT40-AD1B** | 1.5 x 1.5 mm | 1 |
| BT1 | TE/Linx **BAT-HLD-008-SMT-TR** CR2450 holder | | 1 |
| Y1 | 32.768 kHz crystal, 12.5 pF, Epson Q13FC13500004 | 3215 | 1 |
| SW1 | E-Switch **TL3342** button | 4.2 x 3.2 mm pads | 1 |
| D1 | Liteon **LTST-C191KGKT** green LED | 0603 | 1 |
| R3 | 1 k resistor | 0603 | 1 |
| R1, R2 | 10 k resistor | 0603 | 2 |
| C4, C5 | 22 pF C0G | 0603 | 2 |
| C1 | 100 nF | 0603 | 1 |
| C2 | 10 uF X5R | 0805 | 1 |
| C3 | 100 uF X5R 6.3 V (Taiyo Yuden JMK316BJ107ML-T) | 1206 | 1 |
| J1 | 1 x 6 male pin header, 2.54 mm | | 1 |
| | Jumper cap, 2.54 mm (the on/off switch) | | 1 |
| | CR2450 battery | | 1 |

- Use exactly this battery holder. The pads and the case are made for it.
- Use this LED or another with about 2 V forward voltage. A 3 V "true green" LED goes dark as the battery drains.
- Buy spares of the tiny parts. They are easy to lose.

## Tools
- Low-temperature solder paste (SnBi, melts at 138 C) in a syringe with a fine tip
- Hot plate, soldering iron, tweezers, multimeter, isopropyl alcohol
- **DAPLink / CMSIS-DAP** USB programmer (a few dollars) and 5 female-female jumper wires

Next: [solder the board](2-solder.md)
