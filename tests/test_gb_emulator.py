import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gb_emu.cli import build_fibonacci_sum_rom, main
from gb_emu.cpu import SM83CPU
from gb_emu.mmu import MMU


class TestGBEmulator(unittest.TestCase):
    def test_sum_loop_program_stores_15_and_halts(self) -> None:
        mmu = MMU()
        mmu.load_rom(build_fibonacci_sum_rom(), offset=0x0100)
        cpu = SM83CPU(mmu)
        steps = cpu.run(max_steps=100)
        self.assertTrue(cpu.halted)
        self.assertGreater(steps, 10)
        self.assertEqual(cpu.a, 15)
        self.assertEqual(mmu.read_byte(0xC000), 15)

    def test_call_ret_and_serial_io(self) -> None:
        # 0100: CALL 0108 (CD 08 01); HALT (76)
        # 0108: LD A, 'H' (3E 48); LDH ($01), A (E0 01); LD A, $81 (3E 81); LDH ($02), A (E0 02); RET (C9)
        rom = bytes([
            0xCD, 0x08, 0x01, 0x76, 0x00, 0x00, 0x00, 0x00,
            0x3E, 0x48, 0xE0, 0x01, 0x3E, 0x81, 0xE0, 0x02, 0xC9,
        ])
        mmu = MMU()
        mmu.load_rom(rom, offset=0x0100)
        cpu = SM83CPU(mmu)
        cpu.run(max_steps=50)
        self.assertTrue(cpu.halted)
        self.assertEqual(bytes(mmu.serial_out), b"H")

    def test_flags_overflow_and_zero(self) -> None:
        rom = bytes([0x3E, 0xFF, 0xC6, 0x01, 0x76])  # LD A, 255; ADD A, 1; HALT
        mmu = MMU()
        mmu.load_rom(rom, offset=0x0100)
        cpu = SM83CPU(mmu)
        cpu.run(max_steps=10)
        self.assertEqual(cpu.a, 0)
        self.assertTrue(cpu.f & SM83CPU.FLAG_Z)
        self.assertTrue(cpu.f & SM83CPU.FLAG_C)

    def test_alu_logic_and_cp_opcodes(self) -> None:
        # 0x3E 0x3C (LD A, 0x3C), 0xE6 0x0F (AND 0x0F -> 0x0C, H=1),
        # 0xF6 0x80 (OR 0x80 -> 0x8C), 0x47 (LD B, A), 0x3D (DEC A -> 0x8B),
        # 0x4F (LD C, A), 0xA8 (XOR B -> 0x07), 0xB0 (OR B -> 0x8F),
        # 0xFE 0x8F (CP 0x8F -> Z=1, N=1), 0x79 (LD A, C -> 0x8B), 0xAF (XOR A -> 0, Z=1), 0x76 (HALT)
        rom = bytes([
            0x3E, 0x3C,
            0xE6, 0x0F,
            0xF6, 0x80,
            0x47,
            0x3D,
            0x4F,
            0xA8,
            0xB0,
            0xFE, 0x8F,
            0x79,
            0xAF,
            0x76,
        ])
        mmu = MMU()
        mmu.load_rom(rom, offset=0x0100)
        cpu = SM83CPU(mmu)
        cpu.run(max_steps=20)
        self.assertTrue(cpu.halted)
        self.assertEqual(cpu.b, 0x8C)
        self.assertEqual(cpu.c, 0x8B)
        self.assertEqual(cpu.a, 0x00)
        self.assertEqual(cpu.f, SM83CPU.FLAG_Z)

    def test_hl_indirect_and_conditional_jumps(self) -> None:
        # Store 0x42 at 0xC000 via LD (HL+), A; read it back via LD A, (HL) and LD A, (HL+);
        # verify JR Z, JP NZ, JP Z
        rom = bytes([
            0x21, 0x00, 0xC0,  # LD HL, 0xC000
            0x3E, 0x42,        # LD A, 0x42
            0x22,              # LD (HL+), A -> HL=0xC001
            0x21, 0x00, 0xC0,  # LD HL, 0xC000
            0xAF,              # XOR A -> A=0, Z=1
            0x28, 0x02,        # JR Z, +2 (skip 2 bytes)
            0x3E, 0x99,        # (skipped)
            0x7E,              # LD A, (HL) -> A=0x42
            0xFE, 0x42,        # CP 0x42 -> Z=1
            0xC2, 0x17, 0x01,  # JP NZ, 0x0117 (not taken)
            0xCA, 0x19, 0x01,  # JP Z, 0x0119 (taken)
            0x3E, 0xFF,        # 0x0117: (skipped)
            0x2A,              # 0x0119: LD A, (HL+) -> A=0x42, HL=0xC001
            0x76,              # HALT
        ])
        mmu = MMU()
        mmu.load_rom(rom, offset=0x0100)
        cpu = SM83CPU(mmu)
        cpu.run(max_steps=30)
        self.assertTrue(cpu.halted)
        self.assertEqual(cpu.a, 0x42)
        self.assertEqual(cpu.hl, 0xC001)

    def test_stack_push_pop_and_register_pairs(self) -> None:
        mmu = MMU()
        cpu = SM83CPU(mmu)
        cpu.af = 0x12FF  # low nibble of F must be masked to 0xF0
        cpu.bc = 0x3456
        cpu.de = 0x789A
        cpu.hl = 0xBCDE
        self.assertEqual(cpu.af, 0x12F0)

        rom = bytes([
            0xF5,  # PUSH AF
            0xC5,  # PUSH BC
            0xD5,  # PUSH DE
            0xE5,  # PUSH HL
            0xAF,  # XOR A
            0xC1,  # POP BC (gets old HL)
            0xD1,  # POP DE (gets old DE)
            0xE1,  # POP HL (gets old BC)
            0xF1,  # POP AF (gets old AF)
            0x76,  # HALT
        ])
        mmu.load_rom(rom, offset=0x0100)
        cpu.run(max_steps=20)
        self.assertTrue(cpu.halted)
        self.assertEqual(cpu.bc, 0xBCDE)
        self.assertEqual(cpu.de, 0x789A)
        self.assertEqual(cpu.hl, 0x3456)
        self.assertEqual(cpu.af, 0x12F0)
        self.assertEqual(cpu.sp, 0xFFFE)

    def test_cli_rom_execution_and_trace(self) -> None:
        rom = bytes([0x3E, 0x07, 0xEA, 0x00, 0xC0, 0x76])  # LD A, 7; LD (0xC000), A; HALT
        with tempfile.TemporaryDirectory() as tmpdir:
            rom_path = Path(tmpdir) / "sample.gb"
            rom_path.write_bytes(rom)
            buf = io.StringIO()
            with redirect_stdout(buf):
                main(["--rom", str(rom_path), "--max-steps", "10", "--trace"])
            out = buf.getvalue()
            self.assertIn("PC=0x0100 OP=0x3E", out)
            self.assertIn("Halted=True Steps=3", out)
            self.assertIn("A=7 MEM[0xC000]=7", out)


if __name__ == "__main__":
    unittest.main()
