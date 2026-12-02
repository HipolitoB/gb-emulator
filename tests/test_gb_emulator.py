import unittest

from gb_emu.cli import build_fibonacci_sum_rom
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


if __name__ == "__main__":
    unittest.main()
