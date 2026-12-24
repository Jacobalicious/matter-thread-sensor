# Matter over Thread temperature + humidity sensor

A tiny wireless sensor you can build yourself. It runs on a coin cell and works with Home Assistant over Matter + Thread.

![The case, closed and open](docs/img/case.png)

- **Small:** about 37 x 23 x 49 mm with the case
- **Sensor:** Sensirion SHT40
- **Radio:** Ebyte E73 module (nRF52840)
- **Battery:** one CR2450 coin cell. Measured about 2.5 uA asleep
- **No cloud, no hub from us:** it joins your own Thread network

## Build it

| Step | Guide |
|---|---|
| 1 | [Buy the parts](docs/1-parts.md) |
| 2 | [Solder the board](docs/2-solder.md) |
| 3 | [Flash the firmware](docs/3-flash.md) (ready-made file, nothing to compile) |
| 4 | [Pair it](docs/4-pair.md) |
| 5 | [Print the case](docs/5-case.md) |

Something wrong? See [troubleshooting](docs/troubleshooting.md).

**You need:** a hot plate, a soldering iron, a multimeter, tweezers, a computer, a 3D printer (or a print service), and a Thread border router (for example a Google Nest Wifi Pro, an Apple TV/HomePod with Thread, or a Home Assistant Thread stick).

**Difficulty:** medium. The SHT40 is a 1.5 mm chip, soldered with paste on a hot plate.

## What is tested

| | |
|---|---|
| Two boards hand-built, paired to Home Assistant, reporting | Yes |
| Rejoins by itself after losing power | Yes |
| Sleep current about 2.5 uA (multimeter) | Yes |
| Battery life | **Not yet.** The target is about 3 years; average current with the radio is not measured |
| This version of the case | **Not yet.** It passes a computer fit check; the first print is under way |
| Pairing from an Android phone through Google | **Not yet** |
| Pair button on the board | **Not yet** |
| Newer chips (rev 3, see the flash guide) | **Not yet.** Both test boards have older chips |

## Good to know

- It is a DIY device, not Matter certified. It uses the public Matter **test** codes, so every board has the same pairing code.
- No wireless updates. New firmware means connecting the programmer again.
- It measures every 5 minutes and sends when the value changed by 0.2 C or 2 % humidity.

## Folders

- `docs/` the guide
- `firmware/` source, `prebuilt/sensor.hex`, and `build.sh` if you want to compile it
- `hardware/pcb/` `gerbers.zip` for ordering, KiCad board, and the scripts that make it
- `hardware/case/` STL files and the script that makes them

## License

MIT, except `firmware/`, which is based on Nordic's Matter sample and stays under [Nordic's license](firmware/LICENSE) (only for use on Nordic chips).
