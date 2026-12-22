"""Read-only observer for an operator-controlled primary stop on a disposable cluster."""
import argparse
import json
import os
import time

import requests


def observe(base, shard, timeout=120):
    url = base.rstrip("/")
    region = {"dbms1": "Beijing", "dbms2": "Hong Kong"}[shard]
    payload = dict(sql=f"SELECT COUNT(*) AS n FROM user WHERE region='{region}'", enable_cache=False)
    with requests.Session() as session:
        def topology():
            response = session.get(url + "/api/topology", timeout=5)
            response.raise_for_status()
            return response.json()

        def read():
            response = session.post(url + "/api/query", json=payload, timeout=5)
            response.raise_for_status()
            return response.json()["rows"]

        node = topology()["nodes"][shard]
        if node["active_node_id"] != shard or node["simulated_down"]:
            raise RuntimeError("Expected the original primary online")
        reference = read()
        print("Observer ready. Waiting for an independently initiated outage.", flush=True)
        start = time.monotonic()
        failed = None
        while time.monotonic() - start < timeout:
            before = time.monotonic()
            try:
                rows = read()
                now = time.monotonic()
                if rows != reference:
                    raise RuntimeError(f"Unexpected count after cutover: {rows}")
            except requests.RequestException:
                if failed is None:
                    failed = before
                time.sleep(.1)
                continue
            state = topology()
            if state["nodes"][shard]["active_node_id"] != shard:
                # The preceding read may have completed shortly before the flip.
                if read() != reference:
                    raise RuntimeError("Post-promotion probe mismatch")
                now = time.monotonic()
                event = next(e["extra"] for e in state["recent_events"]
                             if e["type"] == "FAILOVER" and e["extra"]["shard_id"] == shard)
                if event["mode"] != "heartbeat":
                    raise RuntimeError("Discarding manual or simulated trial")
                interval = round((now - failed) * 1000, 2) if failed is not None else None
                return dict(event=event, first_failed_request_to_verified_read_ms=interval,
                            count=reference[0]["n"])
            time.sleep(.1)
    raise TimeoutError("No verified heartbeat promotion during observation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shard", choices=["dbms1", "dbms2"])
    args = parser.parse_args()
    print(json.dumps(observe(os.getenv("DDB_URL", "http://localhost:28080"), args.shard), indent=2))
