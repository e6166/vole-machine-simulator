class Memory:
    def __init__(self):
        self.cells = [0] * 256
        self.initial_cells = [0] * 256

    def read(self, address):
        return self.cells[address & 0xFF]

    def write(self, address, value):
        self.cells[address & 0xFF] = value & 0xFF

    @staticmethod
    def _is_strict_hex(s: str) -> bool:
        if not s:
            return False
        for ch in s:
            if ch not in "0123456789abcdefABCDEF":
                return False
        return True

    def load_file(self, filepath):
        errors = []
        valid_entries = []

        try:
            with open(filepath, "rb") as f:
                raw_bytes = f.read()
        except OSError as e:
            print("LOAD ERRORS:")
            print(f"  File error: '{filepath}': {e}")
            print("1 error(s) found. Program not run.")
            return False

        try:
            text = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as e:
            print("LOAD ERRORS:")
            print(f"  File encoding error: {e}")
            print("1 error(s) found. Program not run.")
            return False

        for line_num, raw_line in enumerate(text.splitlines(), start=1):
            no_comment = raw_line.split(";", 1)[0]
            clean_line = no_comment.strip()
            if not clean_line:
                continue

            if ":" not in clean_line:
                errors.append(f"Line {line_num}: missing ':' in '{clean_line}'")
                continue

            addr_part, val_part = clean_line.split(":", 1)
            addr_str = addr_part.strip()
            val_str = val_part.strip()

            if len(addr_str) != 2 or not self._is_strict_hex(addr_str):
                errors.append(f"Line {line_num}: invalid address in '{clean_line}'")
                continue
            addr = int(addr_str, 16)

            if len(val_str) not in (2, 4) or not self._is_strict_hex(val_str):
                errors.append(f"Line {line_num}: invalid hex value '{clean_line}'")
                continue

            if len(val_str) == 4 and addr == 0xFF:
                errors.append(f"Line {line_num}: 2-byte value overflows memory at FF in '{clean_line}'")
                continue

            valid_entries.append((addr, val_str))

        if errors:
            print("LOAD ERRORS:")
            for err in errors:
                print(f"  {err}")
            print(f"{len(errors)} error(s) found. Program not run.")
            return False

        self.cells = [0] * 256
        for addr, val_str in valid_entries:
            if len(val_str) == 2:
                self.write(addr, int(val_str, 16))
            else:
                high_byte = int(val_str[:2], 16)
                low_byte = int(val_str[2:], 16)
                self.write(addr, high_byte)
                self.write(addr + 1, low_byte)

        self.initial_cells = self.cells.copy()
        return True

    def get_modified_cells(self):
        modified = []
        for addr in range(256):
            if self.cells[addr] != self.initial_cells[addr]:
                modified.append((addr, self.cells[addr]))
        return modified

    def execute_memory_instruction(self, opcode, op1, op2, op3, registers, float_to_str_fn=None):
        r = op1
        xy = (op2 << 4) | op3
        trace_note = ""
        output_line = None

        if opcode == 0x1:
            val = self.read(xy)
            registers[r] = val
            trace_note = f"R{r:X}={val:02X}"

        elif opcode == 0x2:
            registers[r] = xy & 0xFF
            trace_note = f"R{r:X}={xy & 0xFF:02X}"

        elif opcode == 0x3:
            val = registers[r] & 0xFF
            self.write(xy, val)
            trace_note = f"[{xy:02X}]={val:02X}"

        elif opcode == 0xD:
            target_addr = registers[op3] & 0xFF
            val = self.read(target_addr)
            registers[r] = val
            trace_note = f"R{r:X}={val:02X}"

        elif opcode == 0xE:
            target_addr = registers[op3] & 0xFF
            val = registers[r] & 0xFF
            self.write(target_addr, val)
            trace_note = f"[{target_addr:02X}]={val:02X}"

        elif opcode == 0xF:
            val = registers[r] & 0xFF
            mode = op3
            if mode == 0:
                output_line = f"{val:02X}"
            elif mode == 1:
                signed_val = val - 256 if val >= 128 else val
                output_line = str(signed_val)
            elif mode == 2:
                output_line = chr(val) if 32 <= val < 127 else "."
            elif mode == 3:
                if float_to_str_fn is not None:
                    output_line = str(float_to_str_fn(val))
                else:
                    output_line = f"{val:02X}"
            else:
                raise ValueError("INVALID_INSTRUCTION")
            trace_note = f"output: {output_line}"

        else:
            raise ValueError("INVALID_INSTRUCTION")

        return trace_note, output_line
