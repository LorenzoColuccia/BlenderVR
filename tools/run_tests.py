import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BLENDER_PYTHON = os.environ.get("VRM_BLENDER_PYTHON", sys.executable)
CORE_PYTHONS = os.environ.get("VRM_CORE_PYTHONS", sys.executable).split(os.pathsep)


def run(label, cmd, cwd, timeout):
    print(f"== {label}")
    try:
        done = subprocess.run(cmd, cwd=cwd, timeout=timeout, capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        print(f"TIMEOUT after {timeout}s")
        return False
    tail = (done.stdout + done.stderr).strip().splitlines()[-3:]
    print("\n".join(tail))
    return done.returncode == 0


def main():
    ok = run("static checks", [sys.executable, "tools/check.py"], ROOT, 60)
    for python in CORE_PYTHONS:
        ok &= run(f"core tests ({python})",
                  [python, "-W", "error", "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py"],
                  os.path.join(ROOT, "tests", "core"), 120)
    ok &= run(f"blender tests ({BLENDER_PYTHON})",
              [BLENDER_PYTHON, "-W", "error", "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py"],
              os.path.join(ROOT, "tests", "blender"), 600)
    print("ALL OK" if ok else "FAILURES")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
