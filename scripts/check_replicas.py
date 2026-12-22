"""Deployment check. Use a quiet test cluster with Be-Read freshly populated.

Read both physical copies directly. Insert and remove one unique Read via the API.
"""
from contextlib import closing
import os
import uuid

import pymysql
import requests

from coordinator.config import MYSQL_DATABASE, MYSQL_USER, MYSQL_PASSWORD

BASE = os.getenv("DDB_URL", "http://localhost:28080").rstrip("/")


def sql(query):
    response = requests.post(BASE + "/api/query", json={"sql": query, "enable_cache": False}, timeout=90)
    response.raise_for_status()
    return response.json()


def site(name, query, args=None):
    response = requests.get(BASE + "/api/topology", timeout=10)
    response.raise_for_status()
    node = response.json()["nodes"][name]
    with closing(pymysql.connect(host=node["active_host"], port=node["active_port"], user=MYSQL_USER,
                                password=MYSQL_PASSWORD, database=MYSQL_DATABASE,
                                connect_timeout=5, read_timeout=30, cursorclass=pymysql.cursors.DictCursor)) as conn:
        with conn.cursor() as cur:
            cur.execute(query, args)
            return list(cur.fetchall())


def snapshot(aid):
    result = [site(node, "SELECT * FROM be_read WHERE aid=%s", (aid,)) for node in ("dbms1", "dbms2")]
    if len(result[0]) != 1 or result[0] != result[1]:
        raise RuntimeError("Missing or divergent Be-Read copies")
    return result[0][0]


def main():
    for node in ("dbms1", "dbms2"):
        for left, right in (("article", "be_read"), ("be_read", "article")):
            missing = site(node, f"SELECT a.aid FROM {left} a LEFT JOIN {right} b ON a.aid=b.aid "
                                 "WHERE b.aid IS NULL LIMIT 1")
            if missing:
                raise RuntimeError(f"Unmatched {left} key at {node}: {missing}")
    aid = site("dbms1", "SELECT aid FROM article WHERE category='science' ORDER BY aid LIMIT 1")[0]["aid"]
    uid = site("dbms2", "SELECT uid FROM `user` ORDER BY uid LIMIT 1")[0]["uid"]
    if not (aid.isdigit() and uid.isdigit()):
        raise ValueError("Run against the generated numeric IDs")
    rid = "qa" + uuid.uuid4().hex[:14]
    before = snapshot(aid)
    insert = ("INSERT INTO user_read (timestamp,id,uid,aid,agreeOrNot,commentOrNot,shareOrNot) "
              f"VALUES (1900000000000,'{rid}','{uid}','{aid}',1,1,0)")
    print(f"Checking science aid={aid}, probe id={rid}", flush=True)
    sql(insert)
    try:
        after = snapshot(aid)
        for field, delta in (("readNum", 1), ("agreeNum", 1), ("commentNum", 1), ("shareNum", 0)):
            if after[field] != before[field] + delta:
                raise RuntimeError(f"Wrong {field} after Read insert")
        for field in ("readUidList", "agreeUidList", "commentUidList"):
            count = lambda row: (row[field] or "").split(",").count(uid)
            if count(after) != count(before) + 1:
                raise RuntimeError(f"Wrong UID count for {field}")
    finally:
        sql(f"DELETE FROM user_read WHERE id='{rid}'")
    restored = snapshot(aid)
    for field in ("readNum", "agreeNum", "commentNum", "shareNum"):
        if before[field] != restored[field]:
            raise RuntimeError(f"Cleanup failed for {field}")
    print("Article and Be-Read keys match. Both science copies reflected the probe and cleanup.")


if __name__ == "__main__":
    main()
