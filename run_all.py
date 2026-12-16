"""Offline entry point for all four synthetic experiments. Python 3.10+."""
from pathlib import Path
from subprocess import run
import sys

ROOT = Path(__file__).resolve().parent
if not __debug__ or sys.argv[1:]:
    raise SystemExit("Use python3 -I -B run_all.py")


def check(script, expected=None):
    result = run([sys.executable, "-I", "-B", script], cwd=ROOT, check=True,
                 stdout=-1, text=True)
    if expected:
        assert result.stdout == (ROOT/expected).read_text(encoding="utf-8"), expected
    print(script, "passed")
    if not expected:
        print(result.stdout, end="")


if __name__ == "__main__":
    check("pieces/replay.py", "expected.txt")
    check("pieces/test_allocation.py")
    check("slices/check.py")
    check("slices/independent.py")
    check("slices/compare_prior.py")
    check("height/check.py")
    check("canary/check.py")
    check("canary/independent.py")
    print("PASS All offline checks")
