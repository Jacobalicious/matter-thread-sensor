# Troubleshooting

| Problem | Try |
|---|---|
| LED never blinks | Jumper cap on **G and B-**? Battery + side out? Check the module and the crystal Y1 for bad solder joints |
| Programmer not listed | Another USB port or cable |
| Programmer listed, chip not found | Check CK and IO are not swapped, 3V and G connected, cap off |
| Chip locks itself after flashing | It is an older chip: make the file again with `--old-chip`. Unlocking erases the pairing |
| Phone does not find it | Take the cap off for a few seconds and put it back, Bluetooth on, move closer. Android: see the Google part of [pairing](4-pair.md) |
| Readings missing | Check the SHT40 solder joints and which way round it is |
| Two sensors show as one device | They have the same serial number. Run `prepare_hex.py` for each board, flash, and pair again |
| Drops off the network | Stand it upright, away from metal, closer to a Thread device that is plugged into the wall |

## Measure the current
1. Sensor paired and idle. Multimeter on mA, black lead on **G**, red lead on **B-**.
2. Take the jumper cap off. All the current now goes through the meter.
3. Asleep it should be a few uA, with short jumps when the radio talks.
4. Put the cap back **before** you remove the meter.
