import tempfile
import unittest
from unittest.mock import Mock, patch

from coordinator.cluster_manager import ClusterManager


class HATest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = tmp.name
        self.cluster = ClusterManager(state_dir=tmp.name)

    def test_simulation_reports_promotion_and_restores_endpoint(self):
        with patch("coordinator.cluster_manager.pymysql.connect") as connect:
            primary, replica = Mock(), Mock()
            connect.side_effect = [primary, replica]
            primary.cursor.return_value = self.cursor({"watermark": "uuid:1"})
            standby = self.cursor((0,), ("Yes", 0, "uuid:1"), (0,))
            cur = standby.__enter__.return_value
            cur.description = [(k,) for k in ("Replica_SQL_Running", "Last_SQL_Errno", "Retrieved_Gtid_Set")]
            cur.fetchall.return_value = []
            replica.cursor.return_value = standby
            result = self.cluster.simulate_node_failure("dbms1")
            self.assertEqual(result["mode"], "simulation")
            self.assertIsNone(result["first_miss_to_promotion_start_ms"])
            self.assertEqual(result["promotion_ms"], result["failover_ms"])
            self.assertNotIn("total_detection_and_switch_ms", result)
            restarted = ClusterManager(state_dir=self.state)
            self.assertEqual(restarted.resolve_shard_endpoint("dbms1")[2], "dbms1_standby")

    @staticmethod
    def cursor(*responses):
        from unittest.mock import MagicMock
        cm = MagicMock()
        cm.__enter__.return_value.fetchone.side_effect = responses
        return cm

    def test_no_route_change_on_timeout(self):
        with patch("coordinator.cluster_manager.pymysql.connect") as connect:
            primary, replica = Mock(), Mock()
            connect.side_effect = [primary, replica]
            primary.cursor.return_value = self.cursor({"watermark": "uuid:1"})
            replica.cursor.return_value = self.cursor((1,))
            with self.assertRaisesRegex(RuntimeError, "GTID wait"):
                self.cluster.simulate_node_failure("dbms1")
            self.assertEqual(self.cluster.resolve_shard_endpoint("dbms1")[2], "dbms1")
            self.assertFalse(self.cluster.simulated_down)

    def test_heartbeat_requires_two_misses_after_health(self):
        stop = self.cluster._stop_hb = Mock()
        stop.is_set.side_effect = [False, False, False, True]
        self.cluster.ping_physical = Mock(side_effect=[
            (ok, 0, None) for ok in [True, True, False, True, False, True]
        ])
        self.cluster.promote_standby = Mock()
        self.cluster._heartbeat_loop()
        self.cluster.promote_standby.assert_called_once_with("dbms1", "Two missed probes", mode="heartbeat")
