"""CLI and built-in demo ROM runner for the Game Boy SM83 emulator."""

import argparse
from pathlib import Path

from gb_emu.cpu import SM83CPU
from gb_emu.mmu import MMU


def build_fibonacci_sum_rom() -> bytes:
    """Assemble a tiny SM83 program computing 1+2+3+4+5 into A and serial out."""
    # Entry at $0100:
    # 0100: LD B, 5       (06 05)
    # 0102: LD A, 0       (3E 00)
    # loop (0104):
    # 0104: ADD A, B      (80)
    # 0105: DEC B         (05)
    # 0106: JR NZ, -4     (20 FC) -> back to 0104
    # 0108: LD ($C000), A (EA 00 C0)
    # 010B: HALT          (76)
    return bytes([0x06, 0x05, 0x3E, 0x00, 0x80, 0x05, 0x20, 0xFC, 0xEA, 0x00, 0xC0, 0x76])


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run a Game Boy SM83 ROM or built-in demo.")
    parser.add_argument("--rom", type=Path, help="Path to raw binary .gb ROM file to load and execute")
    parser.add_argument("--max-steps", type=int, default=1000, help="Maximum instructions to execute (default: 1000)")
    parser.add_argument("--trace", action="store_true", help="Print step-by-step PC, opcode, and register trace")
    args = parser.parse_args(argv)

    mmu = MMU()
    if args.rom is not None:
        rom_bytes = args.rom.read_bytes()
        offset = 0x0000 if len(rom_bytes) > 0x0100 else 0x0100
        mmu.load_rom(rom_bytes, offset=offset)
    else:
        mmu.load_rom(build_fibonacci_sum_rom(), offset=0x0100)

    cpu = SM83CPU(mmu)
    if args.trace:
        steps = 0
        while not cpu.halted and steps < args.max_steps:
            op = mmu.read_byte(cpu.pc)
            print(
                f"PC=0x{cpu.pc:04X} OP=0x{op:02X} "
                f"AF={cpu.af:04X} BC={cpu.bc:04X} DE={cpu.de:04X} HL={cpu.hl:04X} SP={cpu.sp:04X}"
            )
            cpu.step()
            steps += 1
    else:
        steps = cpu.run(max_steps=args.max_steps)

    print(f"Halted={cpu.halted} Steps={steps} Cycles={cpu.cycles} A={cpu.a} MEM[0xC000]={mmu.read_byte(0xC000)}")


if __name__ == "__main__":
    main()
