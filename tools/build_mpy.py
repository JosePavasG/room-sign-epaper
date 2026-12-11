"""Precompile the sign's modules so that it wakes faster (importing .py files costs about 0.8 s).

Usage: python tools/build_mpy.py

Needs mpy-cross of the same version as the firmware (pip install "mpy-cross==1.28.*"). Writes
build/lib/*.mpy; copy them to /lib of the board INSTEAD of the .py files (a .py with the same
name wins over the .mpy). sign_secrets.py, boot.py and main.py stay as they are.
"""

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "app" / "lib"
OUTPUT = ROOT / "build" / "lib"
SKIP = ("sign_secrets.py", "sign_secrets_example.py")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for module in sorted(SOURCE.glob("*.py")):
        if module.name in SKIP:
            continue
        target = OUTPUT / (module.stem + ".mpy")
        subprocess.run([sys.executable, "-m", "mpy_cross", "-march=xtensawin", "-o", str(target), str(module)], check=True)
        print("{:16s} {:6d} bytes".format(target.name, target.stat().st_size))


if __name__ == "__main__":
    main()
