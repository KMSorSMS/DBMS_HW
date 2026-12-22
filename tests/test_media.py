import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from coordinator.hdfs_client import HDFSClient
from scripts.media_audit import audit


class MediaTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "article.dat").write_text(json.dumps(dict(aid="5", text="t.txt", image="i.jpg,", video="")))
        self.folder = self.root / "articles/article5"
        self.folder.mkdir(parents=True)
        (self.folder / "t.txt").write_bytes(b"abcdef")
        self.client = HDFSClient()
        self.addCleanup(self.client.session.close)
        self.client.allow_local = False

    def test_fallback_policy(self):
        with patch("coordinator.hdfs_client.DATA_DIR", self.root):
            self.client.download_bytes = Mock(side_effect=FileNotFoundError)
            with self.assertRaises(FileNotFoundError):
                self.client.read_article_file("5", "t.txt")
            self.client.allow_local = True
            with self.assertLogs(level="WARNING"):
                self.assertEqual(self.client.read_article_file("5", "t.txt"), (b"abcdef", "local_fallback"))
            self.client.download_bytes.side_effect = requests.Timeout()
            with self.assertRaises(requests.Timeout):
                self.client.read_article_file("5", "t.txt")

    def test_audit_and_create_only(self):
        remote = {}
        def download(path):
            if path not in remote:
                raise FileNotFoundError(path)
            return remote[path]

        def upload(path, data, overwrite):
            self.assertFalse(overwrite)
            self.assertNotIn(path, remote)
            remote[path] = data

        self.client.download_bytes = download
        self.client.upload_bytes = upload
        report = audit(self.root, self.client)
        self.assertEqual(report["statuses"], {"missing_local": 1, "missing_hdfs": 1})
        self.assertFalse(report["complete"])
        (self.folder / "i.jpg").write_bytes(b"xyz")
        report = audit(self.root, self.client, fill=True)
        self.assertTrue(report["complete"])
        self.assertEqual(report["verified_bytes"], 9)
        self.assertEqual(audit(self.root, self.client, fill=True)["statuses"], {"matched": 2})
        remote[self.client.base_dir + "/article5/i.jpg"] = b"zyx"
        report = audit(self.root, self.client, fill=True)
        self.assertFalse(report["complete"])
        self.assertEqual(report["failures"], {"article5/i.jpg": "mismatch"})

    def test_error_is_not_missing(self):
        self.client.session.get = Mock(return_value=Mock(status_code=503))
        self.client.session.get.return_value.raise_for_status.side_effect = requests.HTTPError()
        self.client.upload_bytes = Mock()
        report = audit(self.root, self.client, fill=True)
        self.assertFalse(report["complete"])
        self.client.upload_bytes.assert_not_called()
