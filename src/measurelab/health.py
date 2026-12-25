# I set the idea and the direction. Claude, an AI assistant, wrote the code. (Rubaiya)
"""Is this service still working, or is it only still running?

Every service touches a small file after each round of work. Docker looks at the age of the file.
A process that hangs is still "running", but its file grows old.
"""

import logging
import sys
import time
from pathlib import Path

# I compare it with a baby monitor. Silence can mean that everything is fine or that the
# battery is empty. So we ask for a small sound every few seconds.
SIGN_OF_LIFE = Path("/tmp/alive")
TOO_OLD_SECONDS = 20


def alive(path=SIGN_OF_LIFE):
    """Say: I have just finished one round of work."""
    path.touch()


def is_healthy(path=SIGN_OF_LIFE):
    try:
        return time.time() - path.stat().st_mtime < TOO_OLD_SECONDS
    except FileNotFoundError:
        return False


def start_logging():
    """Give every log line a UTC time and a level, the same in all services."""
    logging.Formatter.converter = time.gmtime
    logging.basicConfig(stream=sys.stdout, level=logging.INFO, datefmt="%Y-%m-%dT%H:%M:%SZ",
                        format="%(asctime)s %(levelname)-7s %(message)s")
    # This library writes raw bytes on every failed read. Our incident already says it better.
    logging.getLogger("pymodbus").setLevel(logging.CRITICAL)


if __name__ == "__main__":
    sys.exit(0 if is_healthy() else 1)
