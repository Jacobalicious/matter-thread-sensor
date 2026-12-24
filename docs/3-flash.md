# 3. Flash the firmware

The commands work in Windows PowerShell, macOS and Linux. You need [Python](https://www.python.org/downloads/).

## Install the tools
```
python -m pip install pyocd intelhex
```

Download this project (green **Code** button, **Download ZIP**), unpack it, and open a terminal in its `firmware` folder.

## Connect the programmer
**Take the jumper cap off G and B- first.** Never connect 3V with the cap on and a battery in: that charges the battery, which is dangerous.

| Programmer | Board |
|---|---|
| SWCLK / TCK | CK |
| SWDIO / TMS | IO |
| RST | RS |
| 3V3 (**not** 5V) | 3V |
| GND | G |

B- stays empty. Check that the computer sees the programmer:
```
python -m pyocd list
```

## Find out which chip you have
This matters: the wrong file can lock the chip.
```
python -m pyocd cmd -t nrf52840 -O auto_unlock=false -c "read32 0x10000104"
```

| You see | Chip |
|---|---|
| `41414430` or another value that is not below | older |
| `41414630` | newer (rev 3) |
| An error that the chip is locked | almost always newer (rev 3), they come locked |

## Make the file for your board
Run this once **for each board**. It gives every board its own serial number.

Older chip:
```
python prepare_hex.py prebuilt/sensor.hex board1.hex --old-chip
```
Newer chip:
```
python prepare_hex.py prebuilt/sensor.hex board1.hex
```

## Flash
Older chip:
```
python -m pyocd flash -t nrf52840 -e sector -O auto_unlock=false board1.hex
```
Newer chip (this unlocks it first, which erases it):
```
python -m pyocd flash -t nrf52840 -e sector board1.hex
```
It takes about a minute.

## Switch it on
1. Unplug all the programmer wires.
2. Put in the CR2450, **+ side facing out**.
3. Put the jumper cap on **G and B-**. The LED blinks.

Next: [pair it](4-pair.md)
