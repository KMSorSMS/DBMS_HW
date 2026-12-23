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

    def test_baseline_count_after_dedup_and_filter(self):
        self.sites["dbms1"].execute("DELETE FROM article WHERE category='technology'")
        for where, expected in [("", 2), (" WHERE category='science'", 1), (" WHERE aid=99", 0)]:
            rows = self.engine.execute_sql("SELECT COUNT(*) AS n FROM article" + where,
                                           enable_pushdown=False, enable_pruning=False, enable_cache=False)["rows"]
            self.assertEqual(rows, [{"n": expected}])
        with self.assertRaisesRegex(ValueError, "pushdown"):
            self.engine.execute_sql("SELECT SUM(uid) FROM user", enable_pushdown=False, enable_cache=False)

    def test_pruned_empty_count(self):
        rows = self.engine.execute_sql("SELECT COUNT(*) AS n FROM user WHERE region='Paris'",
                                       enable_cache=False)["rows"]
        self.assertEqual(rows, [{"n": 0}])

    def test_global_order_types_and_nulls(self):
        self.sites["dbms1"].execute("UPDATE user SET region='10'")
        self.sites["dbms2"].execute("UPDATE user SET region='2'")
        for pushed in [False, True]:
            def run(sql):
                return self.engine.execute_sql(sql, enable_pushdown=pushed, enable_cache=False)["rows"]
            self.assertEqual(run("SELECT region AS x FROM user ORDER BY x LIMIT 1"), [{"x": "10"}])
            self.assertEqual(run("SELECT DISTINCT readTimeLength AS x FROM user_read ORDER BY x DESC"),
                             [{"x": 80}, {"x": 30}, {"x": 10}, {"x": None}])

    def test_general_join_page_and_single_site_offset(self):
        q = "SELECT DISTINCT r.aid AS x" + self.join + " ORDER BY x LIMIT 1 OFFSET 1"
        for flags in ({"enable_colocated": False}, {"enable_pushdown": False}):
            self.assertEqual(self.engine.execute_sql(q, enable_cache=False, **flags)["rows"], [{"x": 8}])
        self.assertEqual(self.query("r.aid", " WHERE u.region='Beijing' ORDER BY r.aid LIMIT 1 OFFSET 2"),
                         [{"aid": 8}])

    def test_global_distinct(self):
        rows = self.engine.execute_sql("SELECT DISTINCT aid FROM user_read ORDER BY aid",
                                       enable_cache=False)["rows"]
        self.assertEqual(rows, [{"aid": 7}, {"aid": 8}])

    def test_hybrid_and_colocated_q4_agree_across_pages(self):
        from scripts.compare_q4 import SQL

        for site, db in self.sites.items():
            for col in "name gender email dept grade language role preferTags obtainedCredits".split():
                db.execute(f"ALTER TABLE user ADD COLUMN {col} TEXT")
            for col in "id timestamp agreeOrNot commentOrNot shareOrNot commentDetail".split():
                db.execute(f"ALTER TABLE user_read ADD COLUMN {col} TEXT")
            db.execute("ALTER TABLE article ADD COLUMN title TEXT")
            db.execute("UPDATE user_read SET agreeOrNot='1', id=? || rowid", (site,))
        for query, expected in [
            (SQL, ["dbms11", "dbms12", "dbms21"]),
            (SQL.replace("LIMIT 20", "LIMIT 1 OFFSET 2"), ["dbms21"]),
        ]:
            results = [self.engine.execute_sql(query, enable_cache=False, enable_colocated=flag)
                       for flag in (True, False)]
            self.assertEqual([r["plan"]["strategy"] for r in results],
                             ["REPLICA_AWARE_COLOCATED_3WAY_JOIN", "HYBRID_COLOCATED_SEMI_HASH_JOIN"])
            self.assertEqual(results[0]["rows"], results[1]["rows"])
            self.assertEqual([r["read_id"] for r in results[0]["rows"]], expected)

    def test_global_page(self):
        rows = self.engine.execute_sql("SELECT uid FROM user ORDER BY uid LIMIT 1 OFFSET 1",
                                       enable_cache=False)["rows"]
        self.assertEqual(rows, [{"uid": 2}])

    def test_join_distinct_page(self):
        self.assertEqual(self.query("DISTINCT r.aid", " ORDER BY aid LIMIT 1 OFFSET 1"), [{"aid": 8}])

    def test_no_pruning_projection(self):
        self.sites["dbms1"].execute("DELETE FROM article WHERE category='technology'")
        rows = self.engine.execute_sql("SELECT category FROM article ORDER BY category",
                                       enable_pruning=False, enable_cache=False)["rows"]
        self.assertEqual(rows, [{"category": "science"}, {"category": "technology"}])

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
