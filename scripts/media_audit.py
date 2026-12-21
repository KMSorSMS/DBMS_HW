"""Compare every manifest reference to WebHDFS. Use --fill-missing to create absent files."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sys

from coordinator.config import DATA_DIR
from coordinator.hdfs_client import HDFSClient


def manifest(root):
    paths = {}
    with (root / "article.dat").open(encoding="utf-8") as source:
        for line in source:
            if not line.strip():
                continue
            rec = json.loads(line)
            aid = str(rec["aid"])
            if not aid.isdigit() or not rec.get("text"):
                raise ValueError("Invalid article manifest entry")
            for kind in ("text", "image", "video"):
                for name in filter(None, map(str.strip, (rec.get(kind) or "").split(","))):
                    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", name):
                        raise ValueError(f"Unsafe filename {name!r}")
                    paths[f"article{aid}/{name}"] = kind
    if not paths:
        raise ValueError("Empty article manifest")
    return paths


def audit(root, client, fill=False, workers=8):
    paths = manifest(root)

    def check(path):
        local = root / "articles" / path
        remote = f"{client.base_dir}/{path}"
        try:
            if not local.is_file():
                return "missing_local", 0
            data = local.read_bytes()
            created = False
            try:
                found = client.download_bytes(remote)
            except FileNotFoundError:
                if not fill:
                    return "missing_hdfs", 0
                client.upload_bytes(remote, data, overwrite=False)
                created = True
                found = client.download_bytes(remote)
            if hashlib.sha256(data).digest() != hashlib.sha256(found).digest():
                return "mismatch", 0
            return ("created" if created else "matched"), len(data)
        except Exception as exc:
            return f"error_{type(exc).__name__}", 0

    statuses = Counter()
    failures = {}
    total_bytes = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for path, (status, size) in zip(paths, pool.map(check, paths)):
            statuses[status] += 1
            total_bytes += size
            if status not in ("created", "matched"):
                failures[path] = status
    return dict(expected=len(paths), by_kind=dict(Counter(paths.values())), verified_bytes=total_bytes,
                statuses=dict(statuses), failures=failures, complete=not failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(DATA_DIR))
    parser.add_argument("--fill-missing", action="store_true")
    parser.add_argument("--manifest-only", action="store_true")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    if args.manifest_only:
        paths = manifest(args.root)
        print(json.dumps(dict(expected=len(paths), by_kind=dict(Counter(paths.values())))))
    else:
        result = audit(args.root, HDFSClient(), args.fill_missing, args.workers)
        print(json.dumps(result, indent=2))
        sys.exit(0 if result["complete"] else 1)
