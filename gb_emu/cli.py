"""Built-in demo ROM runner for the Game Boy SM83 MVP."""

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


def main() -> None:
    mmu = MMU()
    mmu.load_rom(build_fibonacci_sum_rom(), offset=0x0100)
    cpu = SM83CPU(mmu)
    steps = cpu.run(max_steps=100)
    print(f"Halted={cpu.halted} Steps={steps} Cycles={cpu.cycles} A={cpu.a} MEM[0xC000]={mmu.read_byte(0xC000)}")


if __name__ == "__main__":
    main()
