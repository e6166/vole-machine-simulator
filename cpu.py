from float8 import fadd, FloatOverflow


class CPU:
    """İşlemci komutlarını çalıştırır."""

    def __init__(self, memory, registers=None, float_to_str_fn=None):
        self.memory = memory
        self.registers = registers if registers is not None else [0] * 16
        self.float_to_str_fn = float_to_str_fn
        self.pc = 0
        self.ir = [0, 0]
        self.outputs = []
        self.trace_entries = []
        self.steps = 0
        self.halt_reason = "HALT"

    @staticmethod
    def _reg(r):
        return f"R{r:X}"

    def disassemble(self, instruction):
        op = (instruction >> 12) & 0xF
        a = (instruction >> 8) & 0xF
        b = (instruction >> 4) & 0xF
        c = instruction & 0xF

        if op in (1, 2, 3):
            address = (b << 4) | c
            return {
                1: f"LOAD {self._reg(a)} <- [{address:02X}]",
                2: f"LOAD {self._reg(a)} <- {address:02X}",
                3: f"STORE [{address:02X}] <- {self._reg(a)}",
            }[op]
        if op == 4:
            # 4 0RS: R yazmacını S yazmacına kopyala.
            return f"MOVE {self._reg(c)} <- {self._reg(b)}"
        if op == 5:
            return f"ADD {self._reg(a)} <- {self._reg(b)} + {self._reg(c)}"
        if op == 6:
            return f"FLOAT ADD {self._reg(a)} <- {self._reg(b)} + {self._reg(c)}"
        if op == 7:
            return f"OR {self._reg(a)} <- {self._reg(b)} OR {self._reg(c)}"
        if op == 8:
            return f"AND {self._reg(a)} <- {self._reg(b)} AND {self._reg(c)}"
        if op == 9:
            return f"XOR {self._reg(a)} <- {self._reg(b)} XOR {self._reg(c)}"
        if op == 0xA:
            return f"ROTATE {self._reg(a)} RIGHT {c}"
        if op == 0xB:
            return f"JUMP {b:X}{c:X}"
        if op == 0xC:
            return "HALT"
        if op == 0xD:
            # D R0S: R <- [S]
            return f"LOAD {self._reg(a)} <- [{self._reg(c)}]"
        if op == 0xE:
            # E R0S: [S] <- R
            return f"STORE [{self._reg(c)}] <- {self._reg(a)}"
        if op == 0xF:
            # F R0X: R yazmacını seçilen biçimde yazdır.
            modes = {0: "HEX", 1: "SIGNED", 2: "ASCII", 3: "FLOAT"}
            mode = modes.get(c)
            if mode is None:
                return "INVALID INSTRUCTION"
            return f"OUTPUT {self._reg(a)} ({mode})"
        return "INVALID INSTRUCTION"

    def _execute(self, instruction):
        op = (instruction >> 12) & 0xF
        a = (instruction >> 8) & 0xF
        b = (instruction >> 4) & 0xF
        c = instruction & 0xF
        note = "OK"
        output = None

        if op in (1, 2, 3, 0xD, 0xE, 0xF):
            note, output = self.memory.execute_memory_instruction(
                op, a, b, c, self.registers,
                float_to_str_fn=self.float_to_str_fn
            )
            if output is not None:
                self.outputs.append(output)

        elif op == 4:  # 4 0RS: R yazmacını S yazmacına kopyala
            self.registers[c] = self.registers[b] & 0xFF
            note = f"{self._reg(c)} <- {self.registers[c]:02X}"

        elif op == 5:  # 5 RST: signed addition, keep low byte
            x = self.registers[b] & 0xFF
            y = self.registers[c] & 0xFF
            sx = x if x < 0x80 else x - 0x100
            sy = y if y < 0x80 else y - 0x100
            total = sx + sy
            self.registers[a] = total & 0xFF
            note = f"{self._reg(a)} <- {self.registers[a]:02X}"
            if total < -128 or total > 127:
                note += " OVERFLOW"

        elif op == 6:  # 6 RST: Float8 addition
            try:
                self.registers[a] = fadd(
                    self.registers[b] & 0xFF,
                    self.registers[c] & 0xFF
                )
                note = f"{self._reg(a)} <- {self.registers[a]:02X}"
            except FloatOverflow:
                self.halt_reason = "FLOAT OVERFLOW"
                note = "FLOAT OVERFLOW"
                return note, True

        elif op == 7:
            self.registers[a] = (self.registers[b] | self.registers[c]) & 0xFF
            note = f"{self._reg(a)} <- {self.registers[a]:02X}"

        elif op == 8:
            self.registers[a] = (self.registers[b] & self.registers[c]) & 0xFF
            note = f"{self._reg(a)} <- {self.registers[a]:02X}"

        elif op == 9:
            self.registers[a] = (self.registers[b] ^ self.registers[c]) & 0xFF
            note = f"{self._reg(a)} <- {self.registers[a]:02X}"

        elif op == 0xA:  # A R0X: rotate R right X times
            value = self.registers[a] & 0xFF
            for _ in range(c):
                value = ((value >> 1) | ((value & 1) << 7)) & 0xFF
            self.registers[a] = value
            note = f"{self._reg(a)} <- {value:02X}"

        elif op == 0xB:  # B RXY; B0XY is unconditional
            target = (b << 4) | c
            if a == 0 or self.registers[a] == self.registers[0]:
                self.pc = target
                note = f"JUMP TO {target:02X}"
            else:
                note = "JUMP NOT TAKEN"

        elif op == 0xC:
            self.halt_reason = "HALT"
            note = "PROGRAM HALTED"
            return note, True

        else:
            self.halt_reason = "INVALID INSTRUCTION"
            return "INVALID INSTRUCTION", True

        return note, False

    def run(self, trace=False):
        self.pc = 0
        self.steps = 0
        self.outputs = []
        self.trace_entries = []
        self.halt_reason = "HALT"
        stop_pc = None

        while self.steps < 1000:
            instruction_pc = self.pc
            high = self.memory.read(self.pc)
            low = self.memory.read((self.pc + 1) & 0xFF)
            self.ir = [high, low]
            instruction = (high << 8) | low
            self.pc = (self.pc + 2) & 0xFF
            self.steps += 1

            if ((instruction >> 12) & 0xF) == 0:
                decoded = "INVALID INSTRUCTION"
                note = "INVALID INSTRUCTION"
                self.halt_reason = "INVALID INSTRUCTION"
                halted = True
            else:
                decoded = self.disassemble(instruction)
                try:
                    note, halted = self._execute(instruction)
                except ValueError:
                    note = "INVALID INSTRUCTION"
                    self.halt_reason = "INVALID INSTRUCTION"
                    halted = True

            if trace:
                self.trace_entries.append(
                    f"Step {self.steps} | PC={instruction_pc:02X} | "
                    f"IR={instruction:04X} | {decoded} | {note}"
                )

            if halted:
                stop_pc = instruction_pc
                break
        else:
            self.halt_reason = "STEP LIMIT REACHED"

        final_pc = stop_pc if stop_pc is not None else self.pc
        return {
            "outputs": self.outputs.copy(),
            "trace": self.trace_entries.copy(),
            "halt_reason": self.halt_reason,
            "steps": self.steps,
            "pc": final_pc,
        }
