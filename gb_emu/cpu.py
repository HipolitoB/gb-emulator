"""Sharp SM83 (Game Boy DMG) CPU core supporting core 8-bit/16-bit opcodes."""

from gb_emu.mmu import MMU


class SM83CPU:
    """Clean, extensible Sharp SM83 interpreter."""

    FLAG_Z = 0x80
    FLAG_N = 0x40
    FLAG_H = 0x20
    FLAG_C = 0x10

    def __init__(self, mmu: MMU) -> None:
        self.mmu = mmu
        self.a = 0
        self.f = 0
        self.b = 0
        self.c = 0
        self.d = 0
        self.e = 0
        self.h = 0
        self.l = 0
        self.sp = 0xFFFE
        self.pc = 0x0100
        self.cycles = 0
        self.halted = False

    def _set_flags(self, z: bool | None = None, n: bool | None = None, h: bool | None = None, c: bool | None = None) -> None:
        flags = self.f
        for bit, val in ((self.FLAG_Z, z), (self.FLAG_N, n), (self.FLAG_H, h), (self.FLAG_C, c)):
            if val is True:
                flags |= bit
            elif val is False:
                flags &= ~bit
        self.f = flags & 0xF0

    @property
    def af(self) -> int:
        return (self.a << 8) | (self.f & 0xF0)

    @af.setter
    def af(self, value: int) -> None:
        self.a = (value >> 8) & 0xFF
        self.f = value & 0xF0

    @property
    def bc(self) -> int:
        return (self.b << 8) | self.c

    @bc.setter
    def bc(self, value: int) -> None:
        self.b = (value >> 8) & 0xFF
        self.c = value & 0xFF

    @property
    def de(self) -> int:
        return (self.d << 8) | self.e

    @de.setter
    def de(self, value: int) -> None:
        self.d = (value >> 8) & 0xFF
        self.e = value & 0xFF

    @property
    def hl(self) -> int:
        return (self.h << 8) | self.l

    @hl.setter
    def hl(self, value: int) -> None:
        self.h = (value >> 8) & 0xFF
        self.l = value & 0xFF

    def _fetch(self) -> int:
        byte = self.mmu.read_byte(self.pc)
        self.pc = (self.pc + 1) & 0xFFFF
        return byte

    def _fetch16(self) -> int:
        lo = self._fetch()
        hi = self._fetch()
        return lo | (hi << 8)

    def _add8(self, value: int) -> None:
        res = self.a + value
        self._set_flags(
            z=(res & 0xFF) == 0,
            n=False,
            h=((self.a & 0x0F) + (value & 0x0F)) > 0x0F,
            c=res > 0xFF,
        )
        self.a = res & 0xFF

    def _sub8(self, value: int) -> None:
        res = self.a - value
        self._set_flags(
            z=(res & 0xFF) == 0,
            n=True,
            h=(self.a & 0x0F) < (value & 0x0F),
            c=self.a < value,
        )
        self.a = res & 0xFF

    def _cp8(self, value: int) -> None:
        self._set_flags(
            z=self.a == value,
            n=True,
            h=(self.a & 0x0F) < (value & 0x0F),
            c=self.a < value,
        )

    def _and8(self, value: int) -> None:
        self.a &= value
        self._set_flags(z=self.a == 0, n=False, h=True, c=False)

    def _or8(self, value: int) -> None:
        self.a |= value
        self._set_flags(z=self.a == 0, n=False, h=False, c=False)

    def _xor8(self, value: int) -> None:
        self.a ^= value
        self._set_flags(z=self.a == 0, n=False, h=False, c=False)

    def _push16(self, value: int) -> None:
        self.sp = (self.sp - 2) & 0xFFFF
        self.mmu.write_word(self.sp, value)

    def _pop16(self) -> int:
        val = self.mmu.read_word(self.sp)
        self.sp = (self.sp + 2) & 0xFFFF
        return val

    def _jr_cond(self, cond: bool) -> int:
        offset = self._fetch()
        if offset >= 0x80:
            offset -= 0x100
        if cond:
            self.pc = (self.pc + offset) & 0xFFFF
            return 12
        return 8

    def _jp_cond(self, cond: bool) -> int:
        target = self._fetch16()
        if cond:
            self.pc = target
            return 16
        return 12

    def step(self) -> int:
        """Fetch, decode, and execute a single SM83 instruction."""
        if self.halted:
            self.cycles += 4
            return 4

        op = self._fetch()
        cyc = 4

        if op == 0x00:  # NOP
            pass
        elif op == 0x04:  # INC B
            self.b = (self.b + 1) & 0xFF
            self._set_flags(z=self.b == 0, n=False, h=(self.b & 0x0F) == 0)
        elif op == 0x05:  # DEC B
            self._set_flags(n=True, h=(self.b & 0x0F) == 0)
            self.b = (self.b - 1) & 0xFF
            self._set_flags(z=self.b == 0)
        elif op == 0x06:  # LD B, n
            self.b = self._fetch()
            cyc = 8
        elif op == 0x0E:  # LD C, n
            self.c = self._fetch()
            cyc = 8
        elif op == 0x18:  # JR r8
            offset = self._fetch()
            if offset >= 0x80:
                offset -= 0x100
            self.pc = (self.pc + offset) & 0xFFFF
            cyc = 12
        elif op == 0x20:  # JR NZ, r8
            cyc = self._jr_cond(not (self.f & self.FLAG_Z))
        elif op == 0x21:  # LD HL, nn
            self.hl = self._fetch16()
            cyc = 12
        elif op == 0x22:  # LD (HL+), A
            self.mmu.write_byte(self.hl, self.a)
            self.hl = (self.hl + 1) & 0xFFFF
            cyc = 8
        elif op == 0x28:  # JR Z, r8
            cyc = self._jr_cond(bool(self.f & self.FLAG_Z))
        elif op == 0x2A:  # LD A, (HL+)
            self.a = self.mmu.read_byte(self.hl)
            self.hl = (self.hl + 1) & 0xFFFF
            cyc = 8
        elif op == 0x3C:  # INC A
            self.a = (self.a + 1) & 0xFF
            self._set_flags(z=self.a == 0, n=False, h=(self.a & 0x0F) == 0)
        elif op == 0x3D:  # DEC A
            self._set_flags(n=True, h=(self.a & 0x0F) == 0)
            self.a = (self.a - 1) & 0xFF
            self._set_flags(z=self.a == 0)
        elif op == 0x3E:  # LD A, n
            self.a = self._fetch()
            cyc = 8
        elif op == 0x47:  # LD B, A
            self.b = self.a
        elif op == 0x4F:  # LD C, A
            self.c = self.a
        elif op == 0x76:  # HALT
            self.halted = True
        elif op == 0x77:  # LD (HL), A
            self.mmu.write_byte(self.hl, self.a)
            cyc = 8
        elif op == 0x78:  # LD A, B
            self.a = self.b
        elif op == 0x79:  # LD A, C
            self.a = self.c
        elif op == 0x7E:  # LD A, (HL)
            self.a = self.mmu.read_byte(self.hl)
            cyc = 8
        elif op == 0x80:  # ADD A, B
            self._add8(self.b)
        elif op == 0x90:  # SUB B
            self._sub8(self.b)
        elif op == 0xA8:  # XOR B
            self._xor8(self.b)
        elif op == 0xAF:  # XOR A
            self._xor8(self.a)
        elif op == 0xB0:  # OR B
            self._or8(self.b)
        elif op == 0xC1:  # POP BC
            self.bc = self._pop16()
            cyc = 12
        elif op == 0xC2:  # JP NZ, nn
            cyc = self._jp_cond(not (self.f & self.FLAG_Z))
        elif op == 0xC3:  # JP nn
            self.pc = self._fetch16()
            cyc = 16
        elif op == 0xC5:  # PUSH BC
            self._push16(self.bc)
            cyc = 16
        elif op == 0xC6:  # ADD A, n
            self._add8(self._fetch())
            cyc = 8
        elif op == 0xCA:  # JP Z, nn
            cyc = self._jp_cond(bool(self.f & self.FLAG_Z))
        elif op == 0xCD:  # CALL nn
            target = self._fetch16()
            self._push16(self.pc)
            self.pc = target
            cyc = 24
        elif op == 0xC9:  # RET
            self.pc = self._pop16()
            cyc = 16
        elif op == 0xD1:  # POP DE
            self.de = self._pop16()
            cyc = 12
        elif op == 0xD5:  # PUSH DE
            self._push16(self.de)
            cyc = 16
        elif op == 0xE0:  # LDH (n), A
            offset = self._fetch()
            self.mmu.write_byte(0xFF00 + offset, self.a)
            cyc = 12
        elif op == 0xE1:  # POP HL
            self.hl = self._pop16()
            cyc = 12
        elif op == 0xE5:  # PUSH HL
            self._push16(self.hl)
            cyc = 16
        elif op == 0xE6:  # AND n
            self._and8(self._fetch())
            cyc = 8
        elif op == 0xEA:  # LD (nn), A
            self.mmu.write_byte(self._fetch16(), self.a)
            cyc = 16
        elif op == 0xF1:  # POP AF
            self.af = self._pop16()
            cyc = 12
        elif op == 0xF5:  # PUSH AF
            self._push16(self.af)
            cyc = 16
        elif op == 0xF6:  # OR n
            self._or8(self._fetch())
            cyc = 8
        elif op == 0xFA:  # LD A, (nn)
            self.a = self.mmu.read_byte(self._fetch16())
            cyc = 16
        elif op == 0xFE:  # CP n
            self._cp8(self._fetch())
            cyc = 8
        else:
            raise NotImplementedError(f"Unsupported SM83 opcode: 0x{op:02X} at PC=0x{(self.pc - 1) & 0xFFFF:04X}")

        self.cycles += cyc
        return cyc

    def run(self, max_steps: int = 1000) -> int:
        """Run until HALT or ``max_steps`` instructions executed."""
        steps = 0
        while not self.halted and steps < max_steps:
            self.step()
            steps += 1
        return steps
