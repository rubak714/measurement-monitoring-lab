# I set the idea and the direction. Claude, an AI assistant, wrote the code.
"""Play the detective game without Docker: python scripts/mystery.py
"""

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("REGISTER_FILE", str(ROOT / "config" / "equipment.yaml"))

from measurelab.mystery import cmd_mystery  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Find the hidden fault")
    parser.add_argument("--case", type=int, help="play a case by its number")
    cmd_mystery(parser.parse_args())
