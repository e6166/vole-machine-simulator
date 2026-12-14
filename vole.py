import argparse
import sys
from memory import Memory

# Ekip arkadaşların cpu.py ve float8.py dosyalarını eklediğinde otomatik bağlanır
try:
    from cpu import CPU
except ImportError:
    CPU = None

try:
    from float8 import to_float
except ImportError:
    to_float = None


def parse_start_address(start_str):
    """--start XY argümanını doğrular ve tamsayıya çevirir."""
    cleaned = start_str.strip()
    if len(cleaned) != 2:
        raise ValueError(f"Invalid --start address '{start_str}': must be 2 hex digits.")
    return int(cleaned, 16)


def print_final_state(halt_reason, pc, registers, memory):
    """Kılavuzdaki kesin sıraya uygun FINAL STATE çıktısını yazdırır."""
    print("FINAL STATE:")
    print(f"{halt_reason} at PC={pc & 0xFF:02X}")

    # R0 - RF yazmaçları (16 adet, onaltılık)
    reg_parts = [f"R{i:X}={registers[i] & 0xFF:02X}" for i in range(16)]
    print(" ".join(reg_parts[:8]))
    print(" ".join(reg_parts[8:]))

    # Değeri değişen bellek hücreleri
    modified = memory.get_modified_cells()
    if modified:
        mem_parts = [f"[{addr:02X}]={val:02X}" for addr, val in modified]
        print("Modified memory:", " ".join(mem_parts))
    else:
        print("Modified memory: None")


def main():
    parser = argparse.ArgumentParser(description="Vole Machine Simulator")
    parser.add_argument("program", help="Path to the machine code program file")
    parser.add_argument("--trace", action="store_true", help="Print step-by-step execution trace")
    parser.add_argument("--start", default="00", help="Starting PC address in hex (default: 00)")
    args = parser.parse_args()

    try:
        start_pc = parse_start_address(args.start)
    except ValueError as e:
        print(f"Argument error: {e}")
        sys.exit(1)

    mem = Memory()
    if not mem.load_file(args.program):
        sys.exit(1)

    if CPU is None:
        print("cpu.py is not implemented yet. Memory loaded successfully.")
        sys.exit(0)

    # B rolündeki CPU sınıfı ile ortak arayüz
    cpu = CPU(memory=mem, float_decoder=to_float)
    result = cpu.run(start_pc=start_pc, trace=args.trace)

    # 1. OUTPUT
    if result["outputs"]:
        print("OUTPUT:")
        for line in result["outputs"]:
            print(line)

    # 2. TRACE (yalnızca --trace verildiyse)
    if args.trace and result["traces"]:
        print("TRACE:")
        for line in result["traces"]:
            print(line)

    # 3. FINAL STATE
    print_final_state(
        halt_reason=result["halt_reason"],
        pc=result["pc"],
        registers=result["registers"],
        memory=mem,
    )


if __name__ == "__main__":
    main()