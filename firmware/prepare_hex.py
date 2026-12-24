"""Get sensor.hex ready for ONE board.

  python prepare_hex.py prebuilt/sensor.hex board1.hex              newer chip (rev 3)
  python prepare_hex.py prebuilt/sensor.hex board1.hex --old-chip   older chip

- Gives the board its own random serial number. Home Assistant merges two boards
  with the same serial into one device, so run this once per board.
- --old-chip removes the "keep the debug port open" setting. New chips need it,
  but on older chips the same setting LOCKS the debug port. See docs/3-flash.md.
"""
import argparse, secrets
from intelhex import IntelHex

FACTORY, SIZE = 0xF7000, 0x1000        # Matter factory data
LOCK = range(0x10001208, 0x1000120C)   # UICR.APPROTECT
OLD_SERIAL = b'11223344556677889900'

ap = argparse.ArgumentParser()
ap.add_argument('input')
ap.add_argument('output')
ap.add_argument('--old-chip', action='store_true')
ap.add_argument('--serial', help='exactly 20 digits (default: random)')
a = ap.parse_args()
serial = a.serial or ''.join(secrets.choice('0123456789') for _ in range(20))
if len(serial) != 20 or not (serial.isascii() and serial.isdigit()):
    ap.error('--serial must be exactly 20 digits')

h = IntelHex(a.input)
data = h.tobinstr(start=FACTORY, size=SIZE)
if data.count(OLD_SERIAL) != 1:
    raise SystemExit('Serial number not found: use the original sensor.hex as input.')
h.puts(FACTORY + data.index(OLD_SERIAL), serial.encode())
if a.old_chip:
    for x in [x for x in LOCK if x in h.todict()]:
        del h[x]
h.write_hex_file(a.output)
print('Wrote', a.output, '| serial', serial, '|', 'old chip' if a.old_chip else 'new chip (rev 3)')
