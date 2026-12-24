# 5. Print the case

Print [`cover.stl`](../hardware/case/cover.stl) and [`base.stl`](../hardware/case/base.stl).

- PLA, 0.4 mm nozzle, 0.12 mm layers, 15 % infill, **no supports**
- About 8 g, 1 h 20 min on a Bambu P1S
- Print both the way the files are: the base on its foot, the cover with its open end down

## Put it together
1. Slide the board down between the two rails, module and antenna at the **top**.
2. Push the cover on until it clicks.

It needs the pin header on the battery side of the board.

## Cover too loose or too tight?
Open `hardware/case/case.py` and change `SNAP` (how far the clips catch: bigger = tighter) or `GAP` (space around the ring), then:
```
cd hardware/case
docker build -t cadquery .
docker run --rm -v "${PWD}:/w" -w /w cadquery python case.py
```

## Where to put it
Standing up, away from metal, not in the sun. Lying flat on a desk gives a clearly weaker signal.
