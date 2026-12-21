"""Three SQLite stores, with an explicit XA protocol double for failure injection.

No server, credentials or routable endpoints are used by these tests.
"""
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from unittest.mock import Mock

from coordinator.cluster_manager import ClusterManager
from coordinator.query_engine import DistributedQueryEngine
from coordinator.schema import TABLE_COLUMNS, PRIMARY_KEYS
from scripts.compare_q4 import SQL


class Site:
    def __init__(self, name):
        self.name = name
        self.db = sqlite3.connect(":memory:", isolation_level=None, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.prepared = None
        self.fault = None
        self.log = []
        for table, cols in TABLE_COLUMNS.items():
            fields = [f"`{col}` " + ("TEXT" if col in ("id", "uid", "aid") or col.endswith("List") else "NUMERIC")
                      for col in cols]
            self.db.execute(f"CREATE TABLE `{table}` ({','.join(fields)}, PRIMARY KEY ({PRIMARY_KEYS[table]}))")

    def begin(self):
        self.db.execute("BEGIN")

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    def cursor(self):
        return nullcontext(self)

    def close(self):
        if not self.prepared:
            self.db.rollback()

    def execute(self, sql, args=()):
        self.log.append(sql)
        self.rows = []
        if self.fault and sql.startswith(self.fault):
            self.fault = None
            raise ConnectionError(sql)
        if sql.startswith("SELECT @@server_uuid"):
            self.rows = [{"server_id": self.name}]
        elif sql.startswith("XA START"):
            self.db.execute("BEGIN")
        elif sql.startswith("XA END"):
            pass
        elif sql.startswith("XA PREPARE"):
            self.prepared = args
        elif sql == "XA RECOVER":
            if self.prepared:
                xid, branch = self.prepared
                self.rows = [dict(formatID=1, gtrid_length=len(xid), bqual_length=len(branch),
                                  data=(xid + branch).encode())]
        elif sql.startswith(("XA COMMIT", "XA ROLLBACK")):
            if self.prepared != args:
                raise AssertionError("Unknown branch")
            self.db.execute(sql.split()[1])
            self.prepared = None
        else:
            clean = sql.replace(" FOR UPDATE", "").replace(" ENGINE=InnoDB", "").replace("%s", "?")
            cur = self.db.execute(clean, args)
            self.rowcount = cur.rowcount
            self.rows = [dict(row) for row in cur]

    def executemany(self, sql, args):
        self.db.executemany(sql.replace("%s", "?"), args)

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows


class TransactionsTest(unittest.TestCase):
    science = "INSERT INTO article (timestamp,id,aid,title,category) VALUES (1,'a7','7','Test','science')"
    tech = "INSERT INTO article (timestamp,id,aid,title,category) VALUES (1,'a8','8','Second','technology')"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = tmp.name
        self.sites = {s: Site(s) for s in ("dbms1", "dbms2", "dbms3")}
        for site in self.sites.values():
            self.addCleanup(site.db.close)
        self.restart()
        self.cluster.uid_region_map = {"1": "Beijing", "2": "Hong Kong"}

    def restart(self):
        self.cluster = ClusterManager(state_dir=self.path)
        self.cluster.tx.connect = self.sites.__getitem__
        self.cluster.execute_on_shard = self.query
        self.cache = Mock()
        self.engine = DistributedQueryEngine(self.cluster, self.cache)

    def query(self, name, sql, args=(), fetch=True):
        if not fetch and "CREATE TABLE" in sql:
            return []
        return [dict(row) for row in self.sites[name].db.execute(sql.replace("%s", "?"), args)]

    def run_sql(self, sql, **kw):
        return self.engine.execute_sql(sql, enable_cache=False, **kw)

    def test_prepare_failure_aborts_both(self):
        self.sites["dbms2"].fault = "XA PREPARE"
        with self.assertRaises(ConnectionError):
            self.run_sql(self.science)
        for site in self.sites:
            self.assertEqual(self.query(site, "SELECT * FROM article"), [])
        self.assertIsNone(self.cluster.tx.journal.read("pending"))
        self.assertNotIn("7", self.cluster.aid_category_map)
        self.cache.invalidate_tables.assert_not_called()

    def test_commit_failure_restart(self):
        self.sites["dbms2"].fault = "XA COMMIT"
        with self.assertRaisesRegex(RuntimeError, "Uncertain"):
            self.run_sql(self.science)
        with self.assertRaisesRegex(RuntimeError, "Unresolved"):
            self.run_sql("SELECT COUNT(*) FROM article")
        self.restart()
        self.cluster.recover()
        self.cluster.recover()
        self.run_sql("UPDATE article SET title='New' WHERE aid='7'")
        for site in ("dbms1", "dbms2"):
            self.assertEqual(self.query(site, "SELECT title FROM article"), [{"title": "New"}])
        self.run_sql("DELETE FROM article WHERE aid='7'")
        for site in ("dbms1", "dbms2"):
            self.assertEqual(self.query(site, "SELECT title FROM article"), [])

    def test_missing_commit_receipt_blocks(self):
        self.sites["dbms2"].fault = "XA COMMIT"
        with self.assertRaises(RuntimeError):
            self.run_sql(self.science)
        self.sites["dbms1"].db.execute("DELETE FROM ddb_xa_receipt")
        self.restart()
        with self.assertRaisesRegex(RuntimeError, "Unconfirmed"):
            self.cluster.recover()
        self.assertTrue(self.cluster.tx.gate.blocked)

    def test_read_changes_and_replicas(self):
        self.run_sql(self.science)
        insert = "INSERT INTO user_read (timestamp,id,uid,aid,agreeOrNot,commentOrNot,shareOrNot) VALUES "
        self.run_sql(insert + "(10,'r1','1','7',1,0,1),(20,'r2','2','7',0,1,0)")
        self.cache.invalidate_tables.assert_called_with(["user_read", "be_read"])
        self.run_sql("UPDATE user_read SET agreeOrNot=1 WHERE id='r2'")
        for site in ("dbms1", "dbms2"):
            row = self.query(site, "SELECT * FROM be_read")[0]
            self.assertEqual((row["readNum"], row["agreeNum"], row["commentNum"], row["shareNum"]), (2, 2, 1, 1))
            self.assertEqual((row["readUidList"], row["commentUidList"], row["shareUidList"]), ("1,2", "2", "1"))
            self.assertEqual(row["timestamp"], 20)
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.run_sql(insert + "(40,'r1','2','7',0,0,0)")
        self.run_sql("DELETE FROM user_read WHERE id='r2'")
        self.assertEqual(self.query("dbms2", "SELECT readNum, timestamp FROM be_read"), [{"readNum": 1, "timestamp": 10}])
        self.run_sql("DELETE FROM user_read WHERE id='r1'")
        self.assertEqual(self.query("dbms1", "SELECT readNum FROM be_read"), [{"readNum": 0}])

    def test_read_rollback(self):
        self.run_sql(self.science)
        self.sites["dbms2"].fault = "XA PREPARE"
        with self.assertRaises(ConnectionError):
            self.run_sql("INSERT INTO user_read (timestamp,id,uid,aid) VALUES (1,'r1','1','7')")
        for site in ("dbms1", "dbms2"):
            self.assertEqual(self.query(site, "SELECT * FROM be_read"), [])
            self.assertEqual(self.query(site, "SELECT * FROM user_read"), [])

    def test_migration_and_restart(self):
        self.run_sql(self.tech)
        self.run_sql("INSERT INTO user_read (timestamp,id,uid,aid) VALUES (1,'r1','1','8')")
        self.cluster.expand_cluster_add_node()
        self.restart()
        self.cluster.recover()
        self.assertEqual(self.cluster.get_owners_for_fragment("article_technology"), ["dbms3"])
        self.assertEqual(self.cluster.nodes["dbms3"].role, "primary")
        self.assertEqual(self.query("dbms3", "SELECT readNum FROM be_read"), [{"readNum": 1}])
        self.cluster.uid_region_map["1"] = "Beijing"
        self.run_sql("INSERT INTO user_read (timestamp,id,uid,aid) VALUES (2,'r2','1','8')")
        self.assertEqual(self.query("dbms3", "SELECT readNum FROM be_read"), [{"readNum": 2}])
        self.cluster.drop_cluster_node()
        self.restart()
        self.assertEqual(self.cluster.get_owners_for_fragment("article_technology"), ["dbms2"])
        self.assertEqual(self.query("dbms2", "SELECT readNum FROM be_read"), [{"readNum": 2}])
        self.assertFalse(self.query("dbms3", "SELECT * FROM article"))

    def test_migration_recovery(self):
        self.run_sql(self.tech)
        self.sites["dbms3"].fault = "XA COMMIT"
        with self.assertRaisesRegex(RuntimeError, "Uncertain"):
            self.cluster.expand_cluster_add_node()
        self.restart()
        self.cluster.recover()
        self.assertEqual(self.cluster.get_owners_for_fragment("article_technology"), ["dbms3"])
        self.assertEqual(self.query("dbms3", "SELECT aid FROM article"), [{"aid": "8"}])

    def test_concurrent_insert_waits_for_cutover(self):
        self.run_sql(self.tech)
        original = self.cluster._copy_fragment
        ready, resume = threading.Event(), threading.Event()

        def paused(*args):
            out = original(*args)
            if out["table"] == "article":
                ready.set()
                if not resume.wait(3):
                    raise TimeoutError()
            return out

        self.cluster._copy_fragment = paused
        with ThreadPoolExecutor(2) as pool:
            move = pool.submit(self.cluster.expand_cluster_add_node)
            self.assertTrue(ready.wait(2))
            insert = pool.submit(self.run_sql, self.tech.replace("8", "9"))
            try:
                with self.cluster.tx.gate.cv:
                    self.assertTrue(self.cluster.tx.gate.cv.wait_for(lambda: self.cluster.tx.gate.waiting > 0, .25))
                self.assertFalse(insert.done())
            finally:
                resume.set()
            move.result()
            self.assertEqual(insert.result()["shard_writes"], {"dbms3": 1})
        self.assertEqual(self.query("dbms3", "SELECT aid FROM article ORDER BY aid"), [{"aid": "8"}, {"aid": "9"}])
        self.assertFalse(self.query("dbms2", "SELECT * FROM article"))

    def test_target_conflict_preserves_source(self):
        self.run_sql(self.tech)
        self.query("dbms3", "INSERT INTO article(aid,title) VALUES ('8','conflict')")
        with self.assertRaises(sqlite3.IntegrityError):
            self.cluster.expand_cluster_add_node()
        self.assertEqual(self.query("dbms2", "SELECT aid FROM article"), [{"aid": "8"}])
        self.assertEqual(self.cluster.get_owners_for_fragment("article_technology"), ["dbms2"])

    def test_paired_q4(self):
        self.run_sql(self.science)
        self.run_sql(self.tech)
        for idx in (1, 2):
            site = "dbms" + str(idx)
            self.query(site, "INSERT INTO user(uid,name) VALUES (?,?)", (idx, "name" + str(idx)))
            for j in range(24):
                self.query(site, "INSERT INTO user_read(uid,id,aid,agreeOrNot) VALUES (?,?,?,1)",
                           (idx, f"r{2*j+idx}", 7 if j % 3 else 8))
        a = self.run_sql(SQL, enable_colocated=False)
        b = self.run_sql(SQL)
        self.assertEqual(a["rows"], b["rows"])
        self.assertEqual(len(a["rows"]), 20)
        self.assertNotEqual(a["plan"]["strategy"], b["plan"]["strategy"])

    def test_gtid_timeout(self):
        cur = Mock()
        for val in [(1,), (None,), None]:
            cur.fetchone.return_value = val
            with self.assertRaisesRegex(RuntimeError, "GTID wait"):
                self.cluster._wait_gtid(cur, "gtid")
        cur.fetchone.return_value = (0,)
        self.cluster._wait_gtid(cur, "gtid")

    def test_user_move_takes_reads(self):
        self.run_sql(self.science)
        self.run_sql("INSERT INTO user (timestamp,id,uid,region) VALUES (1,'u1','1','Beijing')")
        self.run_sql("INSERT INTO user_read (timestamp,id,uid,aid) VALUES (1,'r1','1','7')")
        self.run_sql("UPDATE user SET region='Hong Kong' WHERE uid='1'")
        self.assertFalse(self.query("dbms1", "SELECT * FROM user_read"))
        self.assertEqual(self.query("dbms2", "SELECT uid FROM user_read"), [{"uid": "1"}])
        self.assertEqual(self.cluster.get_user_region("1"), "Hong Kong")
        for site in ("dbms1", "dbms2"):
            self.assertEqual(self.query(site, "SELECT readNum FROM be_read"), [{"readNum": 1}])
