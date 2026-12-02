"""64 KB Memory Management Unit (MMU) for the Game Boy (DMG) prototype."""


class MMU:
    """Minimal 64 KB Game Boy address space with ROM, WRAM, and HRAM."""

    def __init__(self) -> None:
        self._mem = bytearray(0x10000)
        self.serial_out: list[int] = []

    def load_rom(self, data: bytes, offset: int = 0x0000) -> None:
        """Load ROM bytes into memory starting at ``offset``."""
        end = offset + len(data)
        if end > 0x10000:
            raise ValueError("ROM exceeds 64 KB address space")
        self._mem[offset:end] = data

    def read_byte(self, addr: int) -> int:
        return self._mem[addr & 0xFFFF]

    def write_byte(self, addr: int, value: int) -> None:
        addr &= 0xFFFF
        val = value & 0xFF
        # Trap Blargg-style serial debug output ($FF01 SB / $FF02 SC)
        if addr == 0xFF02 and (val & 0x80):
            self.serial_out.append(self._mem[0xFF01])
        self._mem[addr] = val

    def read_word(self, addr: int) -> int:
        lo = self.read_byte(addr)
        hi = self.read_byte(addr + 1)
        return lo | (hi << 8)

    def write_word(self, addr: int, value: int) -> None:
        self.write_byte(addr, value & 0xFF)
        self.write_byte(addr + 1, (value >> 8) & 0xFF)
