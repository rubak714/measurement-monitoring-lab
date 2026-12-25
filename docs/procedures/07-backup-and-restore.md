# Backup and restore

## Save

```bash
python scripts/backup.py save
```

This writes a file into `backups/`, restores it into a spare database, and compares the readings
with the live database. Expected last line: "The copy can be restored and its readings match the
live database."

The file contains all data of the lab. Keep a copy on another disk, because a backup on the same
disk dies together with it.

## Check an old backup

```bash
python scripts/backup.py check backups/FILE.dump
```

A warning about different readings means that stored readings were changed after the backup, or that
the file belongs to another lab.

## Bring it back

This replaces **all** live data with the state of the backup. Save the present state first.

```bash
python scripts/backup.py save
python scripts/backup.py restore backups/FILE.dump --yes
```

The monitor stops during the restore. The gateways keep new readings for it.

## Prove it

`./lab status` shows fresh values, and `./lab incidents` shows the old incidents again.
