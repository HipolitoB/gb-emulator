# gb-emulator

[![CI](https://github.com/HipolitoB/gb-emulator/actions/workflows/ci.yml/badge.svg)](https://github.com/HipolitoB/gb-emulator/actions/workflows/ci.yml)

## About

`gb-emulator` is a compact Game Boy hardware emulation prototype implementing SM83 CPU opcode dispatch, flag register updates, and a 64 KB memory management unit (MMU).

## Features

- **SM83 Instruction Decode:** Executes core 8-bit arithmetic, load, and jump operations with accurate flag state.
- **64 KB Address Space:** Models ROM, WRAM, and register boundaries in a testable Python layout.

## Architecture & Memory Map

| Component / Region | Address / Width | Purpose in `gb-emulator` |
| --- | --- | --- |
| General Registers | `A, F, B, C, D, E, H, L` (8-bit, `HL` 16-bit pair) | Arithmetic, loop counters, and indirect addressing |
| Flag Bits (`F`) | `Z` (`0x80`), `N` (`0x40`), `H` (`0x20`), `C` (`0x10`) | Zero, Subtract, Half-Carry, and Carry status flags |
| Control Registers | `PC` (init `0x0100`), `SP` (init `0xFFFE`) | Instruction fetch pointer and call/return stack |
| ROM / Program | `0x0000–0xFFFF` (64 KB `bytearray`, default load `0x0100`) | Loaded program opcodes and data |
| WRAM Demo Target | `0xC000` | Stores computed sum (`1+2+3+4+5 = 15`) in `gb_emu.cli` |
| Serial I/O Trap | `0xFF01` (`SB`), `0xFF02` (`SC` bit `0x80`) | Captures Blargg-style serial debug bytes into `mmu.serial_out` |

## How to Use

### Run Demo, ROMs & Tests

```bash
python -m gb_emu.cli
python -m gb_emu.cli --rom path/to/rom.gb --max-steps 1000 --trace
python -m unittest discover -s tests -v
```

## Example Output

```text
$ python -m gb_emu.cli
Halted=True Steps=19 Cycles=132 A=15 MEM[0xC000]=15

$ python -m unittest discover -s tests -v
test_call_ret_and_serial_io (test_gb_emulator.TestGBEmulator.test_call_ret_and_serial_io) ... ok
test_flags_overflow_and_zero (test_gb_emulator.TestGBEmulator.test_flags_overflow_and_zero) ... ok
test_sum_loop_program_stores_15_and_halts (test_gb_emulator.TestGBEmulator.test_sum_loop_program_stores_15_and_halts) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.001s

OK
```
