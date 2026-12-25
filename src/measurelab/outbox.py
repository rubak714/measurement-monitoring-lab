# I set the idea and the direction. Claude, an AI assistant, wrote the code.
"""A letter bag that forgets a reading only when the monitor has stored it.

Two earlier versions lost readings. The first kept them in memory, and a restart erased them. The
second trusted the receipt of the broker, but the broker can accept a reading when nobody is there
to receive it. The story is in docs/incident-reports/05-the-lucky-test.md.
"""

import json
import logging
import sqlite3
import time
from pathlib import Path

log = logging.getLogger(__name__)

SIZE = 10_000         # the oldest readings are dropped first when the bag is full
BATCH = 200           # so that a full bag does not hold up the next round of measurements
RESEND_SECONDS = 10   # without a confirmation, the same reading is sent again


# When the post office is closed, I do not throw my letters away. I keep them in a bag and hand
# them in when it opens. And I tear up my copy only when the reader says "I have it", because the
# post office can only promise that it took the letter.
class Outbox:
    def __init__(self, path, publish, size=SIZE):
        self.publish, self.size = publish, size
        self.db = self._open(Path(path))
        # Whatever is left from before a restart is late, and nobody knows if it was sent.
        self.db.execute("UPDATE letters SET late = 1, sent = NULL")

    @staticmethod
    def _open(path):
        """Open the file. A damaged file is put aside, because measuring must go on."""
        for attempt in (1, 2):
            db = sqlite3.connect(path, isolation_level=None)
            try:
                if db.execute("PRAGMA quick_check").fetchone()[0] == "ok":
                    db.execute("""CREATE TABLE IF NOT EXISTS letters (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT NOT NULL,
                        ts REAL NOT NULL, message TEXT NOT NULL, sent REAL,
                        late INTEGER NOT NULL DEFAULT 0)""")
                    return db
            except sqlite3.DatabaseError as error:
                if attempt == 2:
                    raise
                log.error("the outbox file is damaged: %s", error)
            db.close()
            path.replace(path.with_suffix(".damaged"))
        raise RuntimeError("could not create a new outbox file")

    def __len__(self):
        return self.db.execute("SELECT count(*) FROM letters").fetchone()[0]

    def store(self, topic, message):
        """Write the reading down before anybody tries to send it."""
        self.db.execute("INSERT INTO letters (topic, ts, message) VALUES (?, ?, ?)",
                        (topic, message["ts"], json.dumps(message)))
        self.db.execute("""DELETE FROM letters WHERE id <=
                               (SELECT max(id) FROM letters) - ?""", (self.size,))

    def confirm(self, topic, ts):
        """The monitor has stored this reading. Now the copy may go."""
        self.db.execute("DELETE FROM letters WHERE topic = ? AND ts = ?", (topic, ts))

    def deliver(self, connected, now=None):
        """Send what was never sent, and what stayed without a confirmation for too long."""
        now = time.monotonic() if now is None else now
        if not connected:
            self.db.execute("UPDATE letters SET late = 1 WHERE late = 0")
            return
        letters = self.db.execute(
            """SELECT id, topic, message, late OR sent IS NOT NULL FROM letters
               WHERE sent IS NULL OR sent <= ? ORDER BY id LIMIT ?""",
            (now - RESEND_SECONDS, BATCH)).fetchall()
        for number, topic, message, late in letters:
            if late:
                message = json.dumps(json.loads(message) | {"buffered": True})
            self.publish(topic, message)
            self.db.execute("UPDATE letters SET sent = ? WHERE id = ?", (now, number))
