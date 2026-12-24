# 2. Solder the board

## Paste
Clean the board with isopropyl. Put a small dot of paste on every grey pad, also the pads **inside** the module outline.
Too little is easy to fix later. Too much makes bridges.

![Where the paste goes](img/1-paste.png)

## Place the parts
![Which part goes where](img/2-parts.png)

Three parts have a right way round: the module, the LED and the sensor.

![Which way round](img/3-orientation.png)

Leave the pin header and the battery holder for later.

## Heat
1. Board on the cold hot plate. Set it to 160-170 C.
2. The paste goes from grey to shiny. Wait 20 more seconds, then switch off.
3. Let it cool without touching it.

## Check
- Zoom in with your phone: no solder joining two pads, no part standing on one end.
- Multimeter on beep, touch **3V** and **G**: it must **not** beep.

## Pin header (J1): on the battery side
Put the header on the **back** of the board, the same side as the battery, and solder it on the front.
The case only fits this way.

## Battery holder (on the back, with the iron)
![Back of the board](img/bottom.png)

The **long spring** goes to the pad marked **- NEG**.

**Check this before you ever put a battery in:** multimeter on beep, between the long spring and pin **B-**. It must beep.
If it does not, the holder is the wrong way round and would damage the board.

## Clean
Remove leftover flux with isopropyl, but keep it away from the hole in the SHT40.

Next: [flash the firmware](3-flash.md)
