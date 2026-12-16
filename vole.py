import argparse
import inspect
import sys
from cpu import CPU
from float8 import float8_to_str
from memory import Memory


def format_float8(val: int) -> str:
    return str(float8_to_str(val & 0xFF))


def format_output_section(outputs: list[str]) -> list[str]:
    lines = ["OUTPUT:"]
    if outputs:
        for item in outputs:
            lines.append(f"  {item}")
    else:
        lines.append("  (none)")
    return lines


def format_trace_section(trace_entries: list[str]) -> list[str]:
    lines = [
        "TRACE:",
        "  STEP PC IR    INSTRUCTION            EFFECT",
    ]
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
        f"  {halt_reason} at PC={pc:02X} after {steps} steps",
    ]

    reg_parts = [f"R{idx:X}={registers[idx] & 0xFF:02X}" for idx in range(16)]
    lines.append("  " + " ".join(reg_parts[:8]))
    lines.append("  " + " ".join(reg_parts[8:]))

    modified = memory.get_modified_cells()
    if modified:
        mod_str = ", ".join(f"[{addr:02X}]={val:02X}" for addr, val in modified)
        lines.append(f"  Changed memory: {mod_str}")
    else:
        lines.append("  Changed memory: none")

    return lines


def _parse_start_addr(start_str: str | None) -> int:
    if start_str is None:
        return 0
    s = start_str.strip()
    if s.lower().startswith("0x"):
        s = s[2:]
    if len(s) != 2 or any(ch not in "0123456789abcdefABCDEF" for ch in s):
        raise ValueError(f"Invalid --start address: '{start_str}'")
    return int(s, 16)


def run_simulator(program_path: str, trace: bool = False, start_pc: int = 0) -> int:
    memory = Memory()
    if not memory.load_file(program_path):
        return 1

    registers = [0] * 16
    outputs: list[str] = []
    trace_entries: list[str] = []
    pc = start_pc & 0xFF
    steps = 0
    halt_reason = "HALT"

    cpu = CPU(memory=memory, registers=registers, float_to_str_fn=format_float8)
    run_sig = inspect.signature(cpu.run)
    if "start_pc" in run_sig.parameters:
        result = cpu.run(trace=trace, start_pc=pc)
    elif "pc" in run_sig.parameters:
        result = cpu.run(trace=trace, pc=pc)
    else:
        if hasattr(cpu, "pc"):
            cpu.pc = pc
        result = cpu.run(trace=trace)

    if isinstance(result, dict):
        outputs = result.get("outputs", [])
        trace_entries = result.get("trace", [])
        halt_reason = result.get("halt_reason", "HALT")
        steps = result.get("steps", 0)
        pc = result.get("pc", pc)

    lines: list[str] = []
    lines.extend(format_output_section(outputs))
    if trace:
        lines.extend(format_trace_section(trace_entries))
    lines.extend(format_final_state(halt_reason, steps, pc, registers, memory))

    print("\n".join(lines))
    return 0


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description="VOLE Machine Simulator")
        parser.add_argument("program", help="Path to VOLE program file")
        parser.add_argument("--trace", action="store_true", help="Print step-by-step execution trace")
        parser.add_argument("--start", default=None, help="Starting PC address in 2-digit hex (XY)")
        args = parser.parse_args()
        start_pc = _parse_start_addr(args.start)
        return run_simulator(args.program, trace=args.trace, start_pc=start_pc)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
