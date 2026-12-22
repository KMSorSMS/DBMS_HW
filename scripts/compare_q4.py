"""Read-only paired comparison of two pushed SQL plans. Run against a stable dataset."""
import json
import os
import statistics
import time

import requests

# Stable tie-breaker on the globally unique generator read ID.
SQL = """SELECT u.uid, u.name, a.aid, a.title, a.category, r.id AS read_id
FROM user u JOIN user_read r ON u.uid=r.uid JOIN article a ON r.aid=a.aid
WHERE a.category='science' AND r.agreeOrNot=1 ORDER BY read_id LIMIT 20"""


def compare(base, runs=10):
    samples = {"hybrid": [], "colocated": []}
    reference = None
    strategies = {}
    with requests.Session() as client:
        for trial in range(runs + 1):  # discard one warm-up pair
            for mode in (list(samples) if trial % 2 == 0 else list(reversed(samples))):
                payload = dict(sql=SQL, enable_cache=False, enable_pruning=True,
                               enable_pushdown=True, enable_colocated=mode == "colocated")
                start = time.perf_counter()
                response = client.post(base.rstrip("/") + "/api/query", json=payload, timeout=180)
                response.raise_for_status()
                answer = response.json()
                elapsed = (time.perf_counter() - start) * 1000
                plan = answer["plan"]
                expected = ("REPLICA_AWARE_COLOCATED_3WAY_JOIN" if mode == "colocated"
                            else "HYBRID_COLOCATED_SEMI_HASH_JOIN")
                if plan["strategy"] != expected or plan["cache_hit"]:
                    raise RuntimeError(f"Unexpected {mode} plan: {plan['strategy']}")
                strategies[mode] = expected
                if reference is None:
                    reference = answer["rows"]
                if len(reference) != 20 or answer["rows"] != reference:
                    raise RuntimeError("Expected identical ordered top 20. Refusing to report a speedup.")
                if trial:
                    samples[mode].append(round(elapsed, 4))
    medians = {k: statistics.median(v) for k, v in samples.items()}
    return dict(sql=SQL, strategies=strategies, rows_verified=len(reference),
                median_http_ms=medians, samples_ms=samples,
                hybrid_over_colocated=round(medians["hybrid"] / medians["colocated"], 3))


if __name__ == "__main__":
    print(json.dumps(compare(os.getenv("DDB_URL", "http://localhost:28080")), indent=2))
