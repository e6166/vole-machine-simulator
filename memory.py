class Memory:
    def __init__(self):
        # 00 - FF arası 256 hücrelik bellek (her hücre 1 bayt: 0-255)
        self.cells = [0] * 256
        # Program yüklendikten sonraki ilk hali (FINAL STATE değişim farkı için)
        self.initial_cells = [0] * 256

    def read(self, address):
        """Verilen adresteki 1 baytlık değeri döndürür."""
        return self.cells[address & 0xFF]

    def write(self, address, value):
        """Verilen adrese 1 baytlık değer yazar."""
        self.cells[address & 0xFF] = value & 0xFF

    def load_file(self, filepath):
        """
        Program dosyasını okur, doğrular ve belleğe yükler.
        Herhangi bir satır geçersizse tüm hatalı satırları satır numaralarıyla
        yazdırır ve False döndürür.
        """
        errors = []
        valid_entries = []

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                for line_num, raw_line in enumerate(f, start=1):
                    # ';' sonrası yorumları at ve boşlukları temizle
                    clean_line = raw_line.split(";", 1)[0].strip()
                    if not clean_line:
                        continue

                    if ":" not in clean_line:
                        errors.append(f"Line {line_num}: missing ':' separator")
                        continue

                    addr_str, val_str = clean_line.split(":", 1)
                    addr_str = addr_str.strip()
                    val_str = val_str.strip()

                    # Adres kontrolü (tam 2 haneli hex)
                    if len(addr_str) != 2:
                        errors.append(f"Line {line_num}: invalid address '{addr_str}'")
                        continue
                    try:
                        addr = int(addr_str, 16)
                    except ValueError:
                        errors.append(f"Line {line_num}: non-hex address '{addr_str}'")
                        continue

                    # Değer kontrolü (tam 2 veya 4 haneli hex)
                    if len(val_str) not in (2, 4):
                        errors.append(f"Line {line_num}: value must be 2 or 4 hex digits, got '{val_str}'")
                        continue
                    try:
                        int(val_str, 16)
                    except ValueError:
                        errors.append(f"Line {line_num}: non-hex value '{val_str}'")
                        continue

                    # 2 baytlık değer FF adresine yazılırsa bellek sınırını aşar
                    if len(val_str) == 4 and addr == 0xFF:
                        errors.append(f"Line {line_num}: 2-byte value overflows memory at FF")
                        continue

                    valid_entries.append((addr, val_str))

        except OSError as e:
            print("LOAD ERRORS:")
            print(f"  File error: {e}")
            print("1 error(s) found. Program not run.")
            return False

        if errors:
            print("LOAD ERRORS:")
            for err in errors:
                print(f"  {err}")
            print(f"{len(errors)} error(s) found. Program not run.")
            return False

        # Belleği sıfırla ve geçerli kayıtları yerleştir
        self.cells = [0] * 256
        for addr, val_str in valid_entries:
            if len(val_str) == 2:
                self.write(addr, int(val_str, 16))
            else:
                high_byte = int(val_str[:2], 16)
                low_byte = int(val_str[2:], 16)
                self.write(addr, high_byte)
                self.write(addr + 1, low_byte)

        # Yükleme sonrası anlık görüntüyü kaydet
        self.initial_cells = self.cells.copy()
        return True

    def get_modified_cells(self):
        """Başlangıca göre değeri değişen bellek hücrelerini (adres, değer) olarak döndürür."""
        modified = []
        for addr in range(256):
            if self.cells[addr] != self.initial_cells[addr]:
                modified.append((addr, self.cells[addr]))
        return modified

    def execute_memory_instruction(self, opcode, op1, op2, op3, registers, float_to_str_fn=None):
        """
        Rol A kapsamındaki işlem kodlarını (1, 2, 3, D, E, F) çalıştırır.
        Dönüş: (trace_note, output_line)
        """
        r = op1
        xy = (op2 << 4) | op3
        trace_note = ""
        output_line = None

        if opcode == 0x1:  # 1 RXY: LOAD R <- [XY]
            val = self.read(xy)
            registers[r] = val
            trace_note = f"R{r:X} <- {val:02X} (from [{xy:02X}])"

        elif opcode == 0x2:  # 2 RXY: LOAD R <- XY
            registers[r] = xy & 0xFF
            trace_note = f"R{r:X} <- {xy:02X}"

        elif opcode == 0x3:  # 3 RXY: STORE [XY] <- R
            val = registers[r] & 0xFF
            self.write(xy, val)
            trace_note = f"[{xy:02X}] <- {val:02X}"

        elif opcode == 0xD:  # D ROS: LOAD R <- [S]
            target_addr = registers[op3] & 0xFF
            val = self.read(target_addr)
            registers[r] = val
            trace_note = f"R{r:X} <- {val:02X} (from [R{op3:X}={target_addr:02X}])"

        elif opcode == 0xE:  # E ROS: STORE [S] <- R
            target_addr = registers[op3] & 0xFF
            val = registers[r] & 0xFF
            self.write(target_addr, val)
            trace_note = f"[R{op3:X}={target_addr:02X}] <- {val:02X}"

        elif opcode == 0xF:  # F ROX: OUTPUT R (X=0 hex, 1 signed, 2 ASCII, 3 float)
            val = registers[r] & 0xFF
            mode = op3
            if mode == 0:
                output_line = f"{val:02X}"
            elif mode == 1:
                signed_val = val - 256 if val >= 128 else val
                output_line = str(signed_val)
            elif mode == 2:
                output_line = chr(val)
            elif mode == 3:
                if float_to_str_fn is not None:
                    output_line = str(float_to_str_fn(val))
                else:
                    output_line = f"{val:02X}"
            else:
                raise ValueError("INVALID_INSTRUCTION")
            trace_note = f"OUTPUT {output_line}"

        else:
            raise ValueError("INVALID_INSTRUCTION")

        return trace_note, output_line
