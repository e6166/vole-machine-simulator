# Test calistirici

import difflib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VOLE = os.path.join(ROOT, "vole.py")
TIMEOUT = 10  # sure siniri (saniye)


def find_tests():                           #test adi, program_dosyasi, beklenen_dosyasi uclulerini doldurur.
    tests = []
    for name in sorted(os.listdir(HERE)):
        for suffix in ("_expected.txt", "_expected"):
            if name.endswith(suffix):
                base = name[: -len(suffix)]
                program = None
                for cand in (base + ".txt", base):
                    if os.path.isfile(os.path.join(HERE, cand)):
                        program = cand
                        break
                tests.append((base, program, name))
                break
    return tests


def normalize(text):                                              # Satir sonu (\r\n) ve sondaki bosluk/bos satir farklarini temizleyip satir listesine cevirir   
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def read_file(path):                                                # Dosyalari UTF-8 olarak (bozuk karakter varsa hata vermeden) okur
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def get_args(program_path):                                        # Program dosyasindan komut satiri argumanlarini (ARGS) okur
    for line in read_file(program_path).splitlines():
        s = line.strip()
        if s.startswith(";") and "ARGS:" in s:
            return s.split("ARGS:", 1)[1].split()
    return []


def run_simulator(program_path, args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, VOLE, program_path] + args,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=TIMEOUT, cwd=ROOT, env=env,
    )


def owner_of(name):
    m = re.match(r"test_([a-z])\d", name)
    return m.group(1).upper() if m else "Ornek program"

def run_test(name, program, expected_file):
    #(sonuc, ayrinti_satirlari) dondurur; sonuc PASS veya FAIL.
    if program is None:
        return "FAIL", [f"program dosyasi bulunamadi ({name}.txt)"]
    program_path = os.path.join(HERE, program)
    expected = normalize(read_file(os.path.join(HERE, expected_file)))
    try:
        proc = run_simulator(program_path, get_args(program_path))
    except subprocess.TimeoutExpired:
        return "FAIL", [f"{TIMEOUT} saniyede bitmedi (sonsuz dongu?)"]
    if "Traceback" in proc.stderr:  # program asla cokmemeli
        last = proc.stderr.strip().splitlines()[-1]
        return "FAIL", ["simulator coktu: " + last]
    actual = normalize(proc.stdout)
    if actual == expected:
        return "PASS", []
    diff = list(difflib.unified_diff(expected, actual, "beklenen", "gercek", lineterm=""))
    return "FAIL", diff[:40]


def write_report(results):
    passed = sum(1 for r in results if r[2] == "PASS")
    path = os.path.join(HERE, "test_report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("# Test raporu\n\n")
        f.write(f"Toplam: {len(results)} test, {passed} gecti, {len(results) - passed} kaldi.\n\n")
        f.write("| Test | Sahip | Sonuc |\n|---|---|---|\n")
        for name, owner, result, _ in results:
            f.write(f"| {name} | {owner} | {result} |\n")
    print(f"Rapor yazildi: {path}")


def main():                                                  #dosya bulma, test calistirma, rapor yazma
    tests = find_tests()
    if not tests:
        print("tests/ icinde hic *_expected dosyasi bulunamadi.")
        return 1
    results = []
    for name, program, expected_file in tests:
        result, detail = run_test(name, program, expected_file)
        results.append((name, owner_of(name), result, detail))
        print(f"{result}  {name}")
        for line in detail:
            print("      " + line)
    passed = sum(1 for r in results if r[2] == "PASS")
    print(f"\n{passed}/{len(results)} test gecti")
    if "--report" in sys.argv:
        write_report(results)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
