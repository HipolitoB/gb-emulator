# gb-emulator

Clean-room Python **Game Boy (DMG / Sharp SM83)** CPU & 64 KB MMU emulator MVP with zero external runtime dependencies.

## Features
- **`gb_emu/mmu.py`**: 64 KB addressable memory space with ROM loader, 16-bit read/write helpers, and `$FF01/$FF02` serial trap.
- **`gb_emu/cpu.py`**: Fetch-decode-execute SM83 core (`LD`, `ADD`, `SUB`, `INC`, `DEC`, `JR`, `JR NZ`, `JP`, `CALL`, `RET`, `LDH`, `HALT`, Z/N/H/C flags).
- **`gb_emu/cli.py`**: Built-in machine-code demo summing `1+2+3+4+5` into `A` and `$C000`.

## Run & Test
```bash
python -m gb_emu.cli
python -m unittest discover -s tests -v
```
