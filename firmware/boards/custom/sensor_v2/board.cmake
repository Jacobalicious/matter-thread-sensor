# Flashed with a CMSIS-DAP / DAPLink stick + pyOCD over J1 (no J-Link, no USB bootloader)
board_runner_args(pyocd "--target=nrf52840" "--frequency=4000000")
include(${ZEPHYR_BASE}/boards/common/pyocd.board.cmake)
include(${ZEPHYR_BASE}/boards/common/openocd.board.cmake)
