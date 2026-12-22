"""Refresh only the article IDs touched by a Read mutation, in the same transaction."""
from collections import defaultdict

from coordinator.schema import TABLE_COLUMNS


def refresh_articles(cluster, cursors, aids):
    if not aids:
        return
    ordered = sorted(aids)
    events = defaultdict(list)
    for site in cluster.get_owners_for_table("user_read"):
        cur = cursors[site]
        for i in range(0, len(ordered), 500):
            batch = ordered[i:i + 500]
            marks = ",".join(["%s"] * len(batch))
            cur.execute("SELECT aid, uid, `timestamp`, commentOrNot, agreeOrNot, shareOrNot "
                        f"FROM user_read WHERE aid IN ({marks}) ORDER BY id", tuple(batch))
            for row in cur.fetchall():
                events[str(row["aid"])].append(row)

    batches = defaultdict(list)
    for aid in ordered:
        category = cluster.get_article_category(aid)
        if category not in ("science", "technology"):
            raise ValueError(f"Unknown article {aid}. Cannot route Be-Read.")
        rows = events[aid]
        record = [f"br{aid}", max((r["timestamp"] for r in rows), default=0), aid]
        for flag in (None, "commentOrNot", "agreeOrNot", "shareOrNot"):
            users = [str(r["uid"]) for r in rows if flag is None or r[flag] == 1]
            record.extend([len(users), ",".join(users)])
        for site in cluster.get_owners_for_fragment("beread_" + category):
            batches[site].append(tuple(record))
    cols = TABLE_COLUMNS["be_read"]
    names = ",".join(f"`{c}`" for c in cols)
    marks = ",".join(["%s"] * len(cols))
    for site, batch in batches.items():
        cursors[site].executemany(f"REPLACE INTO be_read ({names}) VALUES ({marks})", batch)
