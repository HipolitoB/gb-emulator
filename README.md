# gb-emulator

[![CI](https://github.com/HipolitoB/gb-emulator/actions/workflows/ci.yml/badge.svg)](https://github.com/HipolitoB/gb-emulator/actions/workflows/ci.yml)

## About

`gb-emulator` is a compact Game Boy hardware emulation prototype implementing SM83 CPU opcode dispatch, flag register updates, and a 64 KB memory management unit (MMU).

## Features

- **SM83 Instruction Decode:** Executes core 8-bit arithmetic, load, and jump operations with accurate flag state.
- **64 KB Address Space:** Models ROM, WRAM, and register boundaries in a testable Python/C layout.

## How to Use

### Run Tests

```bash
python -m unittest discover -s tests -v
```
