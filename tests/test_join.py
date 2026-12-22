"""Exercise the real parser, planner and merge with two independent SQL sites."""
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock

from coordinator.cluster_manager import ClusterManager
from coordinator.query_engine import DistributedQueryEngine


class JoinTest(unittest.TestCase):
    join = " FROM user u JOIN user_read r ON u.uid=r.uid"

    def setUp(self):
        self.sites = {}
        for site, uid, region, reads in [
            ("dbms1", 1, "Beijing", [(7, 10), (7, 30), (8, None)]),
            ("dbms2", 2, "Hong Kong", [(7, 80), (8, None)]),
        ]:
            db = sqlite3.connect(":memory:", check_same_thread=False)
            self.addCleanup(db.close)
            db.row_factory = sqlite3.Row
            db.executescript("""
                CREATE TABLE user(uid INTEGER, region TEXT);
                CREATE TABLE user_read(uid INTEGER, aid INTEGER, readTimeLength INTEGER);
                CREATE TABLE article(aid INTEGER, category TEXT);
                INSERT INTO article VALUES (7, 'science'), (8, 'technology');
            """)
            db.execute("INSERT INTO user VALUES (?,?)", (uid, region))
            db.executemany("INSERT INTO user_read VALUES (?,?,?)", [(uid, *r) for r in reads])
            self.sites[site] = db
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cluster = ClusterManager(state_dir=tmp.name)
        cluster.execute_on_shard = self.execute
        self.engine = DistributedQueryEngine(cluster, Mock())

    def execute(self, site, sql):
        return [dict(r) for r in self.sites[site].execute(sql)]

    def query(self, fields, tail=""):
        return self.engine.execute_sql("SELECT " + fields + self.join + tail, enable_cache=False)["rows"]

    def test_count(self):
        self.assertEqual(self.query("COUNT(*) AS n"), [{"n": 5}])

    def test_group(self):
        self.assertEqual(self.query("r.aid AS a, COUNT(*) AS n", " GROUP BY r.aid ORDER BY n DESC"),
                         [{"a": 7, "n": 3}, {"a": 8, "n": 2}])

    def test_3way(self):
        self.assertEqual(self.query("COUNT(*) AS n", " JOIN article a ON r.aid=a.aid WHERE a.category='science'"),
                         [{"n": 3}])

    def test_global_order_limit_nulls_and_average(self):
        fields = "r.aid, AVG(r.readTimeLength) AS av, SUM(r.readTimeLength) AS s, MIN(r.readTimeLength) AS lo, MAX(r.readTimeLength) AS hi"
        tail = " GROUP BY r.aid ORDER BY av DESC LIMIT 1"
        self.assertEqual(self.query(fields, tail), [{"aid": 7, "av": 40, "s": 120, "lo": 10, "hi": 80}])
        self.assertEqual(self.query(fields, tail + " OFFSET 1"), [{"aid": 8, "av": None, "s": None, "lo": None, "hi": None}])

    def test_hidden_key(self):
        self.assertEqual(self.query("COUNT(*) AS n", " GROUP BY r.aid ORDER BY COUNT(*) DESC"), [{"n": 3}, {"n": 2}])

    def test_empty_and_single_site(self):
        self.assertEqual(self.query("COUNT(*) AS n", " WHERE r.aid = 99"), [{"n": 0}])
        self.assertEqual(self.query("COUNT(*) AS n", " WHERE u.region='Beijing'"), [{"n": 3}])

    def test_unsupported(self):
        with self.assertRaisesRegex(ValueError, "DISTINCT"):
            self.query("COUNT(DISTINCT r.aid)")

    def test_single_table_group_still_works(self):
        result = self.engine.execute_sql(
            "SELECT region, COUNT(*) AS n FROM user GROUP BY region ORDER BY region", enable_cache=False)
        self.assertEqual(result["rows"], [{"region": "Beijing", "n": 1}, {"region": "Hong Kong", "n": 1}])

    def test_replicated_table_count_without_pruning_does_not_double_count(self):
        # dbms1 holds only science (aid=7); dbms2 holds science + technology (aid=7, 8)
        self.sites["dbms1"].execute("DELETE FROM article WHERE category='technology'")
        result = self.engine.execute_sql(
            "SELECT COUNT(*) AS n FROM article", enable_cache=False, enable_pruning=False)
        self.assertEqual(result["rows"], [{"n": 2}])
