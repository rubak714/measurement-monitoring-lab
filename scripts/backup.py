# I set the idea and the direction. Claude, an AI assistant, wrote the code. (Rubaiya)
"""Save the database, prove that the copy is good, and bring it back.

    python scripts/backup.py save                 write backups/lab-DATE.dump and check it
    python scripts/backup.py check FILE           restore into a spare database and compare
    python scripts/backup.py restore FILE --yes   replace the live database with the copy
"""

import argparse
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# A spare key is only useful if I have tried it in the lock. So every backup is opened once in a
# spare room before I trust it.
SPARE = "restore_check"
TABLES = ("instruments", "equipment_log", "readings", "incidents")


def docker(*args, stdin=None):
    done = subprocess.run(["docker", "compose", *args], input=stdin, capture_output=True)
    if done.returncode:
        sys.exit(f"docker compose {' '.join(args)} failed:\n{done.stderr.decode()}")
    return done.stdout


def sql(query, database="lab"):
    return docker("exec", "-T", "db", "psql", "-U", "lab", "-d", database, "-At",
                  "-v", "ON_ERROR_STOP=1", "-c", query).decode().strip()


def save():
    folder = Path("backups")
    folder.mkdir(exist_ok=True)
    target = folder / f"lab-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.dump"
    target.write_bytes(docker("exec", "-T", "db", "pg_dump", "-U", "lab", "-Fc", "lab"))
    print(f"Saved {target} ({target.stat().st_size / 1024:.0f} KiB)")
    return target


def fingerprint(database, until):
    """Count all readings before a moment and add up a checksum over their content."""
    return sql(f"""SELECT count(*), coalesce(sum(hashtext(readings::text)), 0) FROM readings
                   WHERE received_at < '{until}'""", database)


def check(path):
    """Restore into a spare database and compare it with the live one."""
    sql(f"DROP DATABASE IF EXISTS {SPARE}")
    sql(f"CREATE DATABASE {SPARE}")
    try:
        docker("exec", "-T", "db", "pg_restore", "-U", "lab", "-d", SPARE, "--exit-on-error",
               stdin=Path(path).read_bytes())
        for name in TABLES:
            print(f"  {name:14} {sql(f'SELECT count(*) FROM {name}', SPARE)} rows")
        # The live lab keeps writing, so compare only what existed when the copy was made.
        until = sql("SELECT coalesce(max(received_at), 'epoch') FROM readings", SPARE)
        same = fingerprint("lab", until) == fingerprint(SPARE, until)
    finally:
        sql(f"DROP DATABASE {SPARE}")
    print("The copy can be restored and its readings match the live database." if same
          else "WARNING: the readings differ from the live database.")
    return same


def restore(path):
    """Replace the live data. The monitor pauses, and the broker keeps its messages."""
    data = Path(path).read_bytes()
    docker("stop", "monitor")
    try:
        docker("exec", "-T", "db", "pg_restore", "-U", "lab", "-d", "lab", "--clean",
               "--if-exists", "--single-transaction", stdin=data)
    finally:
        docker("start", "monitor")
    print(f"The database is back to the state of {path}.")


def main():
    parser = argparse.ArgumentParser(description="Backup and restore of the lab database")
    parser.add_argument("action", choices=["save", "check", "restore"])
    parser.add_argument("file", nargs="?")
    parser.add_argument("--yes", action="store_true", help="really replace the live data")
    args = parser.parse_args()
    if args.action == "save":
        sys.exit(0 if check(save()) else 1)
    if not args.file:
        parser.error("please name a backup file")
    if args.action == "check":
        sys.exit(0 if check(args.file) else 1)
    if not args.yes:
        sys.exit("This replaces all live data. Add --yes if you really want that.")
    restore(args.file)


if __name__ == "__main__":
    main()
