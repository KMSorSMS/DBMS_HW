"""Single-coordinator operation barrier, durable catalog and MySQL XA decisions."""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import ExitStack, closing, contextmanager
from pathlib import Path


class OperationGate:
    """Allow parallel reads. A writer waits for whole queries, including worker threads."""

    def __init__(self):
        self.cv = threading.Condition()
        self.readers = self.waiting = 0
        self.writer = False
        self.blocked = False

    @contextmanager
    def access(self, write=False):
        with self.cv:
            if write:
                self.waiting += 1
                try:
                    self.cv.wait_for(lambda: not self.writer and not self.readers)
                    self.writer = True
                finally:
                    self.waiting -= 1
            else:
                self.cv.wait_for(lambda: not self.writer and not self.waiting)
                self.readers += 1
        try:
            if self.blocked:
                raise RuntimeError("Unresolved coordinator state. Restore participants and restart for recovery.")
            yield
        finally:
            with self.cv:
                if write:
                    self.writer = False
                else:
                    self.readers -= 1
                self.cv.notify_all()


class Journal:
    """Only one writer is admitted. Persist the intended routes with its decision."""

    def __init__(self, directory):
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        self.path = path / "coordinator.sqlite3"
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS state (name TEXT PRIMARY KEY, data TEXT)")

    @contextmanager
    def _db(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            yield db

    def read(self, key):
        with self._db() as db:
            row = db.execute("SELECT data FROM state WHERE name=?", (key,)).fetchone()
            return json.loads(row[0]) if row else None

    def save(self, key, value):
        with self._db() as db:
            db.execute("INSERT OR REPLACE INTO state VALUES (?,?)", (key, json.dumps(value)))

    def finish(self, routes=None):
        with self._db() as db:
            if routes is not None:
                db.execute("INSERT OR REPLACE INTO state VALUES ('routes',?)", (json.dumps(routes),))
            db.execute("DELETE FROM state WHERE name='pending'")


class Transactions:
    """Dedicated (never reconnecting pooled) MySQL sessions, one per logical shard."""

    def __init__(self, directory, connect):
        self.journal = Journal(directory)
        self.connect = connect
        self.gate = OperationGate()
        self.gate.blocked = bool(self.journal.read("pending"))

    @staticmethod
    def _server(cur):
        cur.execute("SELECT @@server_uuid AS server_id")
        return cur.fetchone()["server_id"]

    @staticmethod
    def _branch(tx, site):
        return (tx["id"], site)

    def recover(self):
        """Before admitting requests, finish only this coordinator's known branches."""
        tx = self.journal.read("pending")
        if not tx:
            return
        self.gate.blocked = True
        for site, server in tx["servers"].items():
            with closing(self.connect(site)) as conn, conn.cursor() as cur:
                if self._server(cur) != server:
                    raise RuntimeError(f"XA recovery requires original server for {site}")
                cur.execute("XA RECOVER")
                expected = (tx["id"] + site).encode()
                for row in cur.fetchall():
                    data = row["data"]
                    if isinstance(data, str):
                        data = data.encode()
                    if (row["formatID"] == 1 and row["gtrid_length"] == len(tx["id"])
                            and row["bqual_length"] == len(site) and data == expected):
                        command = "XA COMMIT" if tx["commit"] else "XA ROLLBACK"
                        cur.execute(command + " %s,%s", self._branch(tx, site))
                        break
                # A lost COMMIT acknowledgement and a missing branch look alike.
                # Confirm the receipt written inside the original transaction.
                cur.execute("SELECT xid FROM ddb_xa_receipt WHERE xid=%s", (tx["id"],))
                if bool(cur.fetchone()) != tx["commit"]:
                    raise RuntimeError(f"Unconfirmed XA decision on {site} for {tx['id']}")
        self.journal.finish(tx["routes"] if tx["commit"] else None)
        self.gate.blocked = False

    @contextmanager
    def write(self, sites, routes=None):
        """Caller holds gate.access(write=True) from planning to cache invalidation."""
        sites = sorted(set(sites))
        if not sites:
            raise ValueError("No write participants")
        if self.gate.blocked:
            raise RuntimeError("Pending XA decision")
        with ExitStack() as stack:
            conns = {s: stack.enter_context(closing(self.connect(s))) for s in sites}
            cursors = {s: stack.enter_context(c.cursor()) for s, c in conns.items()}
            if len(sites) == 1 and routes is None:
                conn = conns[sites[0]]
                conn.begin()
                try:
                    yield cursors
                    conn.commit()
                except BaseException:
                    conn.rollback()
                    raise
                return
            servers = {s: self._server(c) for s, c in cursors.items()}
            if len(set(servers.values())) != len(sites):
                raise RuntimeError("XA participants must be distinct MySQL instances")
            for cur in cursors.values():
                cur.execute("CREATE TABLE IF NOT EXISTS ddb_xa_receipt "
                            "(xid CHAR(36) PRIMARY KEY) ENGINE=InnoDB")
            tx = dict(id="ddb_" + uuid.uuid4().hex, servers=servers, commit=False, routes=routes)
            self.journal.save("pending", tx)
            try:
                for site, cur in cursors.items():
                    cur.execute("XA START %s,%s", self._branch(tx, site))
                    cur.execute("INSERT INTO ddb_xa_receipt VALUES (%s)", (tx["id"],))
                yield cursors
                for site, cur in cursors.items():
                    cur.execute("XA END %s,%s", self._branch(tx, site))
                    cur.execute("XA PREPARE %s,%s", self._branch(tx, site))
                tx["commit"] = True
                self.journal.save("pending", tx)
                for site, cur in cursors.items():
                    cur.execute("XA COMMIT %s,%s", self._branch(tx, site))
                self.journal.finish(routes)
            except BaseException:
                # Closing raw sessions aborts unprepared branches. Prepared branches
                # remain recoverable. Never roll back after a durable commit vote.
                self.gate.blocked = True
                stack.close()
                if tx["commit"]:
                    raise RuntimeError(f"Uncertain commit {tx['id']}. Restart for recovery before retrying.")
                self.recover()
                raise
