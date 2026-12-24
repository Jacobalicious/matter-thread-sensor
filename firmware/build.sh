#!/bin/sh
# Build the firmware yourself (Linux + Docker). Most people can skip this and use prebuilt/sensor.hex.
#   ./build.sh           -> prebuilt/sensor.hex
#   ./build.sh debug     -> prebuilt/sensor-debug.hex (logs over RTT)
# The first run downloads the nRF Connect SDK into $NCS (default ~/ncs, needs a lot of disk space).
set -e
V=${1:-release}
case "$V" in
  release) SUF="-DFILE_SUFFIX=release"; OUT=sensor.hex ;;
  debug) SUF=""; OUT=sensor-debug.hex ;;
  *) echo "usage: $0 [release|debug]"; exit 2 ;;
esac
HERE=$(cd "$(dirname "$0")" && pwd)
NCS=${NCS:-$HOME/ncs}
mkdir -p "$NCS"
run() { docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$NCS:/ncs" -w /ncs ghcr.io/nrfconnect/sdk-nrf-toolchain:v3.4.3 "$1"; }

[ -d "$NCS/.west" ] || run "west init -m https://github.com/nrfconnect/sdk-nrf --mr v3.4.3 /ncs"
[ -d "$NCS/modules/lib/matter" ] || run "west update --narrow -o=--depth=1"

rm -rf "$NCS/app/sensor" "$NCS/app/build-$V"
mkdir -p "$NCS/app/sensor"
cp -r "$HERE"/CMakeLists.txt "$HERE"/Kconfig* "$HERE"/VERSION "$HERE"/*.conf "$HERE"/boards "$HERE"/src "$NCS/app/sensor/"
B=/ncs/app/build-$V
run "west build -p always -b sensor_v2/nrf52840 -d $B /ncs/app/sensor -- -DBOARD_ROOT=/ncs/app/sensor $SUF"
# Join app + Matter factory data + the setting that keeps the debug port open on rev 3 chips.
run "cd $B && python3 -c 'from intelhex import IntelHex; h=IntelHex(); h.puts(0x10001208, bytes([0x5A,0,0,0])); h.write_hex_file(\"uicr.hex\")' && python3 /ncs/zephyr/scripts/build/mergehex.py -o merged.hex sensor/zephyr/zephyr.hex matter_factory_data/zephyr/factory_data.hex uicr.hex"
mkdir -p "$HERE/prebuilt"
cp "$NCS/app/build-$V/merged.hex" "$HERE/prebuilt/$OUT"
ls -l "$HERE/prebuilt/$OUT"
