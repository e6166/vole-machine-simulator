import argparse
from memory import Memory

try:
    from float8 import float8_to_str as _float8_to_str
except ImportError:
    _float8_to_str = None

try:
    from cpu import CPU
except ImportError:
    CPU = None


def format_float8(val: int) -> str:
    val &= 0xFF
    if callable(_float8_to_str):
        return str(_float8_to_str(val))
    return f"{val:02X}"


def format_output_section(outputs: list[str]) -> list[str]:
    lines = ["OUTPUT:"]
    if outputs:
        for item in outputs:
            lines.append(f"  {item}")
    else:
        lines.append("  (none)")
    return lines


def format_trace_section(trace_entries: list[str]) -> list[str]:
    lines = ["TRACE:"]
    for entry in trace_entries:
        lines.append(f"  {entry}")
    return lines


def format_final_state(
    halt_reason: str,
    steps: int,
    pc: int,
    registers: list[int],
    memory: Memory,
) -> list[str]:
    lines = [
        "FINAL STATE:",
        f"  Halt reason: {halt_reason} (steps: {steps}, PC: {pc:02X})",
    ]

    reg_parts = [f"R{idx:X}={registers[idx] & 0xFF:02X}" for idx in range(16)]
    lines.append("  Registers: " + " ".join(reg_parts[:8]))
    lines.append("             " + " ".join(reg_parts[8:]))

    modified = memory.get_modified_cells()
    if modified:
        mod_str = ", ".join(f"[{addr:02X}]={val:02X}" for addr, val in modified)
        lines.append(f"  Changed memory: {mod_str}")
    else:
        lines.append("  Changed memory: none")

    return lines


def run_simulator(program_path: str, trace: bool = False) -> int:
    memory = Memory()
    if not memory.load_file(program_path):
        return 1

    registers = [0] * 16
    outputs: list[str] = []
    trace_entries: list[str] = []
    pc = 0
    steps = 0
    halt_reason = "HALT"

    if CPU is not None:
        cpu = CPU(memory=memory, registers=registers, float_to_str_fn=format_float8)
        result = cpu.run(trace=trace)
        if isinstance(result, dict):
            outputs = result.get("outputs", [])
            trace_entries = result.get("trace", [])
            halt_reason = result.get("halt_reason", "HALT")
            steps = result.get("steps", 0)
            pc = result.get("pc", 0)

    lines: list[str] = []
    lines.extend(format_output_section(outputs))
    if trace:
        lines.extend(format_trace_section(trace_entries))
    lines.extend(format_final_state(halt_reason, steps, pc, registers, memory))

    print("\n".join(lines))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="VOLE Machine Simulator")
    parser.add_argument("program", help="Path to VOLE program file")
    parser.add_argument("--trace", action="store_true", help="Print step-by-step execution trace")
    args = parser.parse_args()
    return run_simulator(args.program, trace=args.trace)


if __name__ == "__main__":
    raise SystemExit(main())
