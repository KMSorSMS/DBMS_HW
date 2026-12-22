"""Distributed SQL Query Parser, Optimizer & Execution Engine (powered by sqlglot)."""

from __future__ import annotations

import re
import time
from decimal import Decimal
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Set, Tuple

import sqlglot
from sqlglot import exp

from coordinator.cache_manager import CacheManager
from coordinator.cluster_manager import ClusterManager
from coordinator.config import normalize_region, normalize_table_name
from coordinator.read_stats import refresh_articles
from coordinator.schema import PRIMARY_KEYS, TABLE_COLUMNS


def _preprocess_sql(sql: str) -> str:
    """Normalize table aliases (Be-Read, Popular-Rank, Read) and common spec typos before parsing."""
    s = sql.strip().rstrip(";")
    # Replace hyphenated table names from course PDF with canonical underscore names
    s = re.sub(r"\bBe-Read\b", "be_read", s, flags=re.IGNORECASE)
    s = re.sub(r"\bPopular-Rank\b", "popular_rank", s, flags=re.IGNORECASE)
    # Replace standalone table name `Read` after FROM / JOIN / INTO / UPDATE
    s = re.sub(r"(\b(?:FROM|JOIN|INTO|UPDATE)\s+)(`?read`?)\b", r"\1`user_read`", s, flags=re.IGNORECASE)
    # Fix PDF typo aggreeOrNot -> agreeOrNot
    s = re.sub(r"\baggreeOrNot\b", "agreeOrNot", s, flags=re.IGNORECASE)
    return s


def _eval_literal(node: exp.Expression) -> Any:
    if isinstance(node, exp.Literal):
        if node.is_string:
            return node.this
        try:
            return int(node.this)
        except ValueError:
            try:
                return float(node.this)
            except ValueError:
                return node.this
    if isinstance(node, exp.Neg) and isinstance(node.this, exp.Literal):
        return -_eval_literal(node.this)
    if isinstance(node, exp.Null):
        return None
    if isinstance(node, exp.Boolean):
        return bool(node.this)
    return node.sql(dialect="mysql").strip("'\"")


def _extract_conjuncts(where_expr: Optional[exp.Expression]) -> List[exp.Expression]:
    """Flatten top-level AND predicates into a list of conjunct expressions."""
    if where_expr is None:
        return []
    inner = where_expr.this if isinstance(where_expr, exp.Where) else where_expr
    result: List[exp.Expression] = []

    def _walk(node: exp.Expression) -> None:
        if isinstance(node, exp.And):
            _walk(node.left)
            _walk(node.right)
        elif isinstance(node, exp.Paren):
            _walk(node.this)
        else:
            result.append(node)

    _walk(inner)
    return result


def _extract_eq_predicates(conjuncts: List[exp.Expression]) -> Dict[str, Set[str]]:
    """Extract column -> set of literal values from col = val and col IN (...) conjuncts."""
    preds: Dict[str, Set[str]] = defaultdict(set)
    for c in conjuncts:
        if isinstance(c, exp.EQ):
            col_node, val_node = None, None
            if isinstance(c.left, exp.Column) and isinstance(c.right, (exp.Literal, exp.Identifier)):
                col_node, val_node = c.left, c.right
            elif isinstance(c.right, exp.Column) and isinstance(c.left, (exp.Literal, exp.Identifier)):
                col_node, val_node = c.right, c.left
            if col_node is not None and val_node is not None:
                val = str(_eval_literal(val_node))
                preds[col_node.name.lower()].add(val)
        elif isinstance(c, exp.In) and isinstance(c.this, exp.Column):
            col_name = c.this.name.lower()
            for item in c.expressions:
                preds[col_name].add(str(_eval_literal(item)))
    return preds


def _eval_predicate_row(expr: exp.Expression, row: Dict[str, Any]) -> bool:
    """Evaluate a simple SQL boolean predicate against an in-memory row dict (case-insensitive keys)."""
    row_ci = {k.lower(): v for k, v in row.items()}

    def _val(node: exp.Expression) -> Any:
        if isinstance(node, exp.Column):
            # Support both alias.col and bare col
            if node.table:
                k_full = f"{node.table.lower()}.{node.name.lower()}"
                if k_full in row_ci:
                    return row_ci[k_full]
            return row_ci.get(node.name.lower())
        if isinstance(node, (exp.Literal, exp.Neg, exp.Null, exp.Boolean)):
            return _eval_literal(node)
        if isinstance(node, exp.Paren):
            return _val(node.this)
        return str(node.sql(dialect="mysql")).strip("'\"")

    def _cmp(a: Any, b: Any, op: str) -> bool:
        if a is None or b is None:
            return False
        # Try numeric comparison if both numeric-like
        try:
            fa, fb = float(a), float(b)
            a_cmp, b_cmp = fa, fb
        except (ValueError, TypeError):
            a_cmp, b_cmp = str(a), str(b)
        if op == "=":
            return a_cmp == b_cmp
        if op == "!=":
            return a_cmp != b_cmp
        if op == ">":
            return a_cmp > b_cmp
        if op == ">=":
            return a_cmp >= b_cmp
        if op == "<":
            return a_cmp < b_cmp
        if op == "<=":
            return a_cmp <= b_cmp
        return False

    if isinstance(expr, exp.Paren):
        return _eval_predicate_row(expr.this, row)
    if isinstance(expr, exp.And):
        return _eval_predicate_row(expr.left, row) and _eval_predicate_row(expr.right, row)
    if isinstance(expr, exp.Or):
        return _eval_predicate_row(expr.left, row) or _eval_predicate_row(expr.right, row)
    if isinstance(expr, exp.Not):
        return not _eval_predicate_row(expr.this, row)
    if isinstance(expr, exp.EQ):
        return _cmp(_val(expr.left), _val(expr.right), "=")
    if isinstance(expr, exp.NEQ):
        return _cmp(_val(expr.left), _val(expr.right), "!=")
    if isinstance(expr, exp.GT):
        return _cmp(_val(expr.left), _val(expr.right), ">")
    if isinstance(expr, exp.GTE):
        return _cmp(_val(expr.left), _val(expr.right), ">=")
    if isinstance(expr, exp.LT):
        return _cmp(_val(expr.left), _val(expr.right), "<")
    if isinstance(expr, exp.LTE):
        return _cmp(_val(expr.left), _val(expr.right), "<=")
    if isinstance(expr, exp.In):
        lv = str(_val(expr.this))
        return any(lv == str(_val(e)) for e in expr.expressions)
    if isinstance(expr, exp.Like):
        lv = str(_val(expr.this) or "")
        pat = str(_val(expr.expression) or "")
        regex = "^" + re.escape(pat).replace(r"\%", ".*").replace(r"\_", ".") + "$"
        return bool(re.match(regex, lv, flags=re.IGNORECASE))
    return True


class DistributedQueryEngine:
    """Distributed SQL optimizer and execution engine with ablation toggles."""

    def __init__(self, cluster: ClusterManager, cache: CacheManager):
        self.cluster = cluster
        self.cache = cache

    # ------------------------------------------------------------------
    # Main Entrypoint
    # ------------------------------------------------------------------

    def execute_sql(
        self,
        sql: str,
        enable_cache: bool = True,
        enable_pruning: bool = True,
        enable_pushdown: bool = True,
        enable_colocated: bool = True,
    ) -> Dict[str, Any]:
        t_start = time.perf_counter()
        cleaned_sql = _preprocess_sql(sql)

        t_parse = time.perf_counter()
        try:
            ast = sqlglot.parse_one(cleaned_sql, read="mysql")
        except Exception as exc:
            raise ValueError(f"SQL syntax error: {exc}")
        parse_ms = round((time.perf_counter() - t_parse) * 1000, 3)

        with self.cluster.tx.gate.access(write=not isinstance(ast, exp.Select)):
            if isinstance(ast, exp.Select):
                res = self._execute_select(
                    ast,
                    raw_sql=cleaned_sql,
                    enable_cache=enable_cache,
                    enable_pruning=enable_pruning,
                    enable_colocated=enable_colocated,
                    enable_pushdown=enable_pushdown,
                    parse_ms=parse_ms,
                    t_start=t_start,
                )
                return res
            if isinstance(ast, exp.Insert):
                return self._execute_insert(ast, parse_ms=parse_ms, t_start=t_start)
            if isinstance(ast, exp.Update):
                return self._execute_update(ast, parse_ms=parse_ms, t_start=t_start)
            if isinstance(ast, exp.Delete):
                return self._execute_delete(ast, parse_ms=parse_ms, t_start=t_start)

        raise ValueError(f"Unsupported SQL statement type: {type(ast).__name__}")

    # ------------------------------------------------------------------
    # Shard Selection with Partition Pruning & Replica-Aware Deduplication
    # ------------------------------------------------------------------

    def _select_shards_for_table(
        self,
        table: str,
        eq_preds: Dict[str, Set[str]],
        enable_pruning: bool = True,
    ) -> Tuple[List[str], List[str], bool]:
        """
        Return (target_shards, pruned_shards, replica_dedup_applied).
        Uses dynamic fragment catalog so scale-out (DBMS3) and failover work transparently!
        """
        all_owners = self.cluster.get_owners_for_table(table)
        frags = self.cluster.get_fragments_for_table(table)

        if not enable_pruning:
            # No pruning: still deduplicate replicated table reads only if needed at merge time
            return all_owners, [], False

        matched_frags = list(frags)

        if table == "user":
            if "region" in eq_preds:
                regs = {normalize_region(r) for r in eq_preds["region"]}
                matched_frags = [f for f in frags if f.shard_key_value in regs]
            elif "uid" in eq_preds:
                regs = set()
                all_known = True
                for u in eq_preds["uid"]:
                    reg = self.cluster.get_user_region(u)
                    if reg:
                        regs.add(reg)
                    else:
                        all_known = False
                if all_known and regs:
                    matched_frags = [f for f in frags if f.shard_key_value in regs]

        elif table == "user_read":
            if "region" in eq_preds:
                regs = {normalize_region(r) for r in eq_preds["region"]}
                matched_frags = [f for f in frags if f.shard_key_value in regs]
            elif "uid" in eq_preds:
                regs = set()
                all_known = True
                for u in eq_preds["uid"]:
                    reg = self.cluster.get_user_region(u)
                    if reg:
                        regs.add(reg)
                    else:
                        all_known = False
                if all_known and regs:
                    matched_frags = [f for f in frags if f.shard_key_value in regs]

        elif table in ("article", "be_read"):
            if "category" in eq_preds:
                cats = {c.lower() for c in eq_preds["category"]}
                matched_frags = [f for f in frags if f.shard_key_value in cats]
            elif "aid" in eq_preds:
                cats = set()
                all_known = True
                for a in eq_preds["aid"]:
                    cat = self.cluster.get_article_category(a)
                    if cat:
                        cats.add(cat)
                    else:
                        all_known = False
                if all_known and cats:
                    matched_frags = [f for f in frags if f.shard_key_value in cats]

        elif table == "popular_rank":
            if "temporalgranularity" in eq_preds:
                grans = {g.lower() for g in eq_preds["temporalgranularity"]}
                matched_frags = [f for f in frags if f.shard_key_value in grans]

        if not matched_frags:
            return [], all_owners, False

        # Replica-aware set-cover: pick minimum number of shards covering all matched_frags!
        # E.g. for article full scan when dbms2 holds both science & technology, just query dbms2!
        uncovered = list(matched_frags)
        chosen: List[str] = []
        replica_dedup = False
        while uncovered:
            # Count how many uncovered fragments each shard covers
            counts: Dict[str, int] = defaultdict(int)
            for f in uncovered:
                if len(f.owners) > 1:
                    replica_dedup = True
                for o in f.owners:
                    counts[o] += 1
            best_shard = max(counts.keys(), key=lambda s: (counts[s], s == "dbms1"))
            chosen.append(best_shard)
            uncovered = [f for f in uncovered if best_shard not in f.owners]

        pruned = [s for s in all_owners if s not in chosen]
        return chosen, pruned, replica_dedup

    # ------------------------------------------------------------------
    # SELECT Execution (Single-Table & Multi-Table Distributed JOIN)
    # ------------------------------------------------------------------

    def _execute_select(
        self,
        ast: exp.Select,
        raw_sql: str,
        enable_cache: bool,
        enable_pruning: bool,
        enable_colocated: bool,
        enable_pushdown: bool,
        parse_ms: float,
        t_start: float,
    ) -> Dict[str, Any]:
        # Identify referenced tables & aliases
        tables_info: List[Tuple[str, str]] = []  # (canonical_table, alias)
        from_clause = ast.args.get("from_") or ast.args.get("from")
        if from_clause is not None:
            t_node = from_clause.this
            if isinstance(t_node, exp.Table):
                cname = normalize_table_name(t_node.name)
                alias = t_node.alias or cname
                tables_info.append((cname, alias))
        for j in ast.args.get("joins") or []:
            t_node = j.this
            if isinstance(t_node, exp.Table):
                cname = normalize_table_name(t_node.name)
                alias = t_node.alias or cname
                tables_info.append((cname, alias))

        table_names = [t for t, _ in tables_info]
        if not table_names:
            raise ValueError("SELECT query must specify at least one table")

        # Cache check
        cache_sig = f"v3|c={int(enable_colocated)}|{raw_sql}|p={int(enable_pruning)}|d={int(enable_pushdown)}"
        if enable_cache:
            cached = self.cache.get("sql", cache_sig, table_names)
            if cached is not None:
                cached["plan"]["cache_hit"] = True
                cached["timing_ms"]["total_ms"] = round((time.perf_counter() - t_start) * 1000, 3)
                return cached

        if len(tables_info) == 1:
            result = self._exec_single_table_select(
                ast,
                table=tables_info[0][0],
                alias=tables_info[0][1],
                enable_pruning=enable_pruning,
                enable_pushdown=enable_pushdown,
                parse_ms=parse_ms,
                t_start=t_start,
            )
        else:
            result = self._exec_join_select(
                ast,
                tables_info=tables_info,
                enable_pruning=enable_pruning,
                enable_colocated=enable_colocated,
                enable_pushdown=enable_pushdown,
                parse_ms=parse_ms,
                t_start=t_start,
            )

        if enable_cache:
            self.cache.set("sql", cache_sig, table_names, result, ttl=300)
        return result

    def _has_aggregates(self, ast: exp.Select) -> bool:
        return bool(list(ast.find_all(exp.AggFunc))) or ast.args.get("group") is not None

    @staticmethod
    def _scatter_sql(ast: exp.Select) -> str:
        # OFFSET and DISTINCT apply to the union. Fetch all candidates in
        # those cases, retaining the local top-k fast path for simple LIMIT.
        local = ast.copy()
        if local.args.get("offset") or local.args.get("distinct"):
            local.set("limit", None)
            local.set("offset", None)
        return local.sql(dialect="mysql")

    @staticmethod
    def _global_page(rows: List[Dict[str, Any]], ast: exp.Select) -> List[Dict[str, Any]]:
        if ast.args.get("distinct"):
            seen = set()
            unique = []
            for row in rows:
                key = tuple(row.values())
                if key not in seen:
                    unique.append(row)
                    seen.add(key)
            rows = unique
        skip = int(ast.args["offset"].expression.this) if ast.args.get("offset") else 0
        take = int(ast.args["limit"].expression.this) if ast.args.get("limit") else None
        return rows[skip:skip + take if take is not None else None]

    def _exec_single_table_select(
        self,
        ast: exp.Select,
        table: str,
        alias: str,
        enable_pruning: bool,
        enable_pushdown: bool,
        parse_ms: float,
        t_start: float,
    ) -> Dict[str, Any]:
        t_plan = time.perf_counter()
        where_expr = ast.args.get("where")
        conjuncts = _extract_conjuncts(where_expr)
        eq_preds = _extract_eq_predicates(conjuncts)

        # Normalize HongKong -> Hong Kong in AST string literals for MySQL matching
        ast_copy = ast.copy()
        for lit in ast_copy.find_all(exp.Literal):
            if lit.is_string and lit.this.lower().replace(" ", "") == "hongkong":
                lit.set("this", "Hong Kong")

        is_agg = self._has_aggregates(ast_copy)
        count_label = None
        if is_agg and not enable_pushdown:
            # The baseline pulls whole rows. COUNT(*) is well-defined after
            # replica removal and filtering, even when no rows match.
            field = ast_copy.expressions[0]
            fn = field.unalias()
            if (len(ast_copy.expressions) != 1 or not isinstance(fn, exp.Count)
                    or not isinstance(fn.this, exp.Star) or fn.expressions
                    or any(ast_copy.args.get(k) for k in ("group", "having", "qualify"))):
                raise ValueError("Only plain COUNT(*) is supported for aggregates without pushdown")
            count_label = field.alias or fn.sql(dialect="mysql")

        # With predicate pruning off, still choose one copy of each fragment
        # before projections can hide the replica key or aggregates can sum it.
        cover = enable_pushdown and table in ("article", "be_read")
        target_shards, pruned_shards, replica_dedup = self._select_shards_for_table(
            table, eq_preds if enable_pruning else {}, enable_pruning=enable_pruning or cover
        )
        if not target_shards and is_agg:
            # Let the normal aggregate path supply COUNT=0, SUM=NULL, etc.
            target_shards, pruned_shards, replica_dedup = self._select_shards_for_table(table, {})
        plan_ms = round((time.perf_counter() - t_plan) * 1000, 3)

        if not target_shards:
            return {
                "type": "SELECT",
                "columns": [],
                "rows": [],
                "row_count": 0,
                "plan": {
                    "strategy": "EMPTY_PRUNED",
                    "tables": [table],
                    "target_shards": [],
                    "pruned_shards": pruned_shards,
                    "cache_hit": False,
                    "optimizations": {"pruning": enable_pruning, "pushdown": enable_pushdown, "replica_dedup": replica_dedup},
                },
                "timing_ms": {"parse_ms": parse_ms, "plan_ms": plan_ms, "db_ms": 0.0, "merge_ms": 0.0, "total_ms": round((time.perf_counter() - t_start) * 1000, 3)},
            }

        order_node = ast_copy.args.get("order")

        # Case 1: Single shard -> push exact SQL directly!
        if len(target_shards) == 1 and enable_pushdown:
            shard_sql = ast_copy.sql(dialect="mysql")
            t_db = time.perf_counter()
            rows = self.cluster.execute_on_shard(target_shards[0], shard_sql)
            db_ms = round((time.perf_counter() - t_db) * 1000, 3)
            cols = list(rows[0].keys()) if rows else []
            return {
                "type": "SELECT",
                "columns": cols,
                "rows": rows,
                "row_count": len(rows),
                "plan": {
                    "strategy": "SINGLE_SHARD_PUSHDOWN",
                    "tables": [table],
                    "target_shards": target_shards,
                    "pruned_shards": pruned_shards,
                    "pushed_sql": {target_shards[0]: shard_sql},
                    "cache_hit": False,
                    "optimizations": {"pruning": enable_pruning, "pushdown": enable_pushdown, "replica_dedup": replica_dedup},
                },
                "timing_ms": {
                    "parse_ms": parse_ms,
                    "plan_ms": plan_ms,
                    "db_ms": db_ms,
                    "merge_ms": 0.0,
                    "total_ms": round((time.perf_counter() - t_start) * 1000, 3),
                },
            }

        # Case 2: Multi-shard Aggregation Pushdown (COUNT / SUM / MIN / MAX / AVG with optional GROUP BY)
        if is_agg and enable_pushdown:
            return self._exec_distributed_aggregation(
                ast_copy,
                target_shards=target_shards,
                pruned_shards=pruned_shards,
                replica_dedup=replica_dedup,
                parse_ms=parse_ms,
                plan_ms=plan_ms,
                t_start=t_start,
            )

        # Case 3: Multi-shard Scatter-Gather (with or without predicate pushdown)
        pushed_sql_map: Dict[str, str] = {}
        t_db = time.perf_counter()
        if enable_pushdown:
            shard_sql = self._scatter_sql(ast_copy)
            for s in target_shards:
                pushed_sql_map[s] = shard_sql
            strategy = "SCATTER_GATHER_PUSHDOWN"
        else:
            # Baseline without predicate pushdown: pull full table and filter on Coordinator
            base_sql = f"SELECT * FROM `{table}`"
            for s in target_shards:
                pushed_sql_map[s] = base_sql
            strategy = "SCATTER_GATHER_NO_PUSHDOWN"

        with ThreadPoolExecutor(max_workers=len(target_shards)) as pool:
            futs = {s: pool.submit(self.cluster.execute_on_shard, s, pushed_sql_map[s]) for s in target_shards}
            shard_results = {s: fut.result() for s, fut in futs.items()}
        db_ms = round((time.perf_counter() - t_db) * 1000, 3)

        t_merge = time.perf_counter()
        merged: List[Dict[str, Any]] = []
        pk = PRIMARY_KEYS.get(table)
        seen_pks: Set[Any] = set()
        needs_dedup = not enable_pushdown and table in ("article", "be_read") and len(target_shards) > 1

        for s in target_shards:
            for r in shard_results[s]:
                if needs_dedup and pk and pk in r:
                    if r[pk] in seen_pks:
                        continue
                    seen_pks.add(r[pk])
                merged.append(r)

        if not enable_pushdown and where_expr is not None:
            merged = [r for r in merged if _eval_predicate_row(where_expr.this, r)]

        if count_label is not None:
            merged = [{count_label: len(merged)}]
        else:
            if order_node is not None and merged:
                merged = self._sort_rows(merged, order_node, ast_copy, projected=enable_pushdown)
            if not enable_pushdown and merged:
                merged = self._project_rows(merged, ast_copy)

        merged = self._global_page(merged, ast_copy)

        merge_ms = round((time.perf_counter() - t_merge) * 1000, 3)
        cols = list(merged[0].keys()) if merged else []
        return {
            "type": "SELECT",
            "columns": cols,
            "rows": merged,
            "row_count": len(merged),
            "plan": {
                "strategy": strategy,
                "tables": [table],
                "target_shards": target_shards,
                "pruned_shards": pruned_shards,
                "pushed_sql": pushed_sql_map,
                "cache_hit": False,
                "optimizations": {"pruning": enable_pruning, "pushdown": enable_pushdown, "replica_dedup": replica_dedup},
            },
            "timing_ms": {
                "parse_ms": parse_ms,
                "plan_ms": plan_ms,
                "db_ms": db_ms,
                "merge_ms": merge_ms,
                "total_ms": round((time.perf_counter() - t_start) * 1000, 3),
            },
        }

    def _exec_distributed_aggregation(
        self,
        ast: exp.Select,
        target_shards: List[str],
        pruned_shards: List[str],
        replica_dedup: bool,
        parse_ms: float,
        plan_ms: float,
        t_start: float,
    ) -> Dict[str, Any]:
        """Two-phase distributed aggregation: push partial GROUP BY + aggregates to shards, merge at Coordinator."""
        # Name grouping keys independently of the projection. A query can group by
        # a hidden column or by two columns and return only one of them.
        if any(ast.args.get(k) for k in ("having", "distinct", "qualify")) or ast.find(exp.Window, exp.Distinct):
            raise ValueError("Distributed aggregates do not support HAVING, DISTINCT or windows")
        group = ast.args.get("group")
        if group and any(group.args.get(k) for k in ("rollup", "cube", "grouping_sets")):
            raise ValueError("Distributed GROUP BY requires simple keys")
        partial_ast = ast.copy()
        for clause in ("limit", "offset", "order"):
            partial_ast.set(clause, None)
        expressions = [s.this if isinstance(s, exp.Alias) else s for s in ast.expressions]
        cols = [s.alias or (e.name if isinstance(e, exp.Column) else e.sql(dialect="mysql"))
                for s, e in zip(ast.expressions, expressions)]
        if len(set(cols)) != len(cols):
            raise ValueError("Give aggregate output columns distinct aliases")

        def resolve(e):
            if isinstance(e, exp.Literal) and e.is_int and 1 <= int(e.this) <= len(cols):
                return expressions[int(e.this) - 1]
            if isinstance(e, exp.Column) and not e.table and e.name in cols:
                return expressions[cols.index(e.name)]
            return e

        keys = [resolve(e) for e in (group.expressions if group else [])]
        if any(not isinstance(e, exp.Column) for e in keys):
            raise ValueError("Distributed GROUP BY requires column keys")
        if group:
            partial_ast.set("group", exp.Group(expressions=[e.copy() for e in keys]))
        selects = [exp.alias_(key.copy(), f"__key{i}") for i, key in enumerate(keys)]
        specs = []
        for i, e in enumerate(expressions):
            alias = f"__agg{i}"
            if isinstance(e, (exp.Count, exp.Sum, exp.Min, exp.Max, exp.Avg)):
                if isinstance(e, exp.Avg):
                    selects.append(exp.alias_(exp.Sum(this=e.this.copy()), alias))
                    selects.append(exp.alias_(exp.Count(this=e.this.copy()), alias + "_n"))
                else:
                    selects.append(exp.alias_(e.copy(), alias))
                specs.append((e.key, alias))
            elif e in keys:
                specs.append(("key", f"__key{keys.index(e)}"))
            else:
                raise ValueError("Select GROUP BY keys or simple COUNT, SUM, MIN, MAX or AVG")
        partial_ast.set("expressions", selects)
        partial_sql = partial_ast.sql(dialect="mysql")

        t_db = time.perf_counter()
        with ThreadPoolExecutor(max_workers=len(target_shards)) as pool:
            futs = {s: pool.submit(self.cluster.execute_on_shard, s, partial_sql) for s in target_shards}
            partials = [fut.result() for fut in futs.values()]
        db_ms = round((time.perf_counter() - t_db) * 1000, 3)

        t_merge = time.perf_counter()
        groups = defaultdict(list)
        for rows in partials:
            for row in rows:
                key = tuple(row[f"__key{i}"] for i in range(len(keys)))
                groups[key].append(row)

        out_rows = []
        for rows in groups.values():
            result = {}
            for name, (fn, alias) in zip(cols, specs):
                values = [r[alias] for r in rows if r[alias] is not None]
                if fn == "key":
                    value = rows[0][alias]
                elif fn == "count":
                    value = sum(values)
                elif not values:
                    value = None
                elif fn == "avg":
                    n = sum(r[alias + "_n"] for r in rows)
                    value = round(sum(values) / n, 4) if n else None
                else:
                    value = {"sum": sum, "min": min, "max": max}[fn](values)
                if isinstance(value, Decimal):
                    value = int(value) if value == value.to_integral_value() else float(value)
                result[name] = value
            out_rows.append(result)

        order = ast.args.get("order")
        if order:
            for term in reversed(order.expressions):
                expr = resolve(term.this)
                if expr not in expressions:
                    raise ValueError("Distributed ORDER BY requires a projected column or aggregate")
                name = cols[expressions.index(expr)]
                # MySQL sorts NULL before non-NULL in ascending order.
                out_rows.sort(key=lambda r: (r[name] is not None, r[name]), reverse=bool(term.args.get("desc")))
        skip = int(ast.args["offset"].expression.this) if ast.args.get("offset") else 0
        take = int(ast.args["limit"].expression.this) if ast.args.get("limit") else None
        out_rows = out_rows[skip:None if take is None else skip + take]
        merge_ms = round((time.perf_counter() - t_merge) * 1000, 3)
        return {
            "type": "SELECT",
            "columns": cols,
            "rows": out_rows,
            "row_count": len(out_rows),
            "plan": {
                "strategy": "TWO_PHASE_AGGREGATION_PUSHDOWN",
                "tables": [normalize_table_name(t.name) for t in ast.find_all(exp.Table)],
                "target_shards": target_shards,
                "pruned_shards": pruned_shards,
                "pushed_sql": {s: partial_sql for s in target_shards},
                "cache_hit": False,
                "optimizations": {"pruning": True, "pushdown": True, "replica_dedup": replica_dedup},
            },
            "timing_ms": {
                "parse_ms": parse_ms,
                "plan_ms": plan_ms,
                "db_ms": db_ms,
                "merge_ms": merge_ms,
                "total_ms": round((time.perf_counter() - t_start) * 1000, 3),
            },
        }

    # ------------------------------------------------------------------
    # Multi-Table Distributed JOIN Execution
    # ------------------------------------------------------------------

    def _is_colocated_join(self, table_set: Set[str], eq_preds: Dict[str, Set[str]]) -> Tuple[bool, List[str], str]:
        """
        Check whether the entire multi-table join can be pushed down locally to each DBMS shard!
        1) {user, user_read}: ALWAYS co-located by region (DBMS1=Beijing, DBMS2=Hong Kong)!
        2) {article, be_read}: ALWAYS co-located by category!
        3) {user, user_read, article} (+ optional be_read):
           - If category='science': co-located on BOTH DBMS1 and DBMS2 (since science is replicated on both)!
           - If region='Hong Kong' AND dbms2 holds both science & technology: 100% co-located on DBMS2!
        """
        if table_set == {"user", "user_read"}:
            shards, _, _ = self._select_shards_for_table("user", eq_preds, enable_pruning=True)
            return True, shards, "COLOCATED_USER_READ_JOIN_PUSHDOWN"

        if table_set == {"article", "be_read"}:
            shards, _, _ = self._select_shards_for_table("article", eq_preds, enable_pruning=True)
            return True, shards, "COLOCATED_ARTICLE_BEREAD_JOIN_PUSHDOWN"

        if table_set.issubset({"user", "user_read", "article", "be_read"}) and {"user", "article"}.issubset(table_set):
            # If filtered to science, all science articles & be_read exist on both DBMS1 & DBMS2
            if "category" in eq_preds and {c.lower() for c in eq_preds["category"]} == {"science"}:
                shards, _, _ = self._select_shards_for_table("user", eq_preds, enable_pruning=True)
                sci_owners = set(self.cluster.get_owners_for_fragment("article_science"))
                if all(s in sci_owners for s in shards):
                    return True, shards, "REPLICA_AWARE_COLOCATED_3WAY_JOIN"
            # If filtered to Hong Kong and DBMS2 owns all articles
            if "region" in eq_preds and {normalize_region(r) for r in eq_preds["region"]} == {"Hong Kong"}:
                hk_shard = self.cluster.get_owners_for_fragment("user_hongkong")[0]
                if hk_shard in self.cluster.get_owners_for_fragment("article_science") and hk_shard in self.cluster.get_owners_for_fragment("article_technology"):
                    return True, [hk_shard], "SINGLE_SHARD_COLOCATED_3WAY_JOIN"

        return False, [], ""

    def _exec_join_select(
        self,
        ast: exp.Select,
        tables_info: List[Tuple[str, str]],
        enable_pruning: bool,
        enable_colocated: bool,
        enable_pushdown: bool,
        parse_ms: float,
        t_start: float,
    ) -> Dict[str, Any]:
        t_plan = time.perf_counter()
        ast_copy = ast.copy()
        for lit in ast_copy.find_all(exp.Literal):
            if lit.is_string and lit.this.lower().replace(" ", "") == "hongkong":
                lit.set("this", "Hong Kong")

        where_expr = ast_copy.args.get("where")
        conjuncts = _extract_conjuncts(where_expr)
        eq_preds = _extract_eq_predicates(conjuncts)
        table_set = {t for t, _ in tables_info}
        alias_to_table = {alias.lower(): t for t, alias in tables_info}
        for t, _ in tables_info:
            alias_to_table[t.lower()] = t

        order_node = ast_copy.args.get("order")

        # Fast Path 1: Fully Co-located Local Join Pushdown (Zero Cross-Node Shuffle!)
        if enable_pushdown and enable_pruning and enable_colocated:
            is_coloc, coloc_shards, strat_name = self._is_colocated_join(table_set, eq_preds)
            if is_coloc and coloc_shards:
                plan_ms = round((time.perf_counter() - t_plan) * 1000, 3)
                all_shards = list(dict.fromkeys(s for t in table_set for s in self.cluster.get_owners_for_table(t)))
                pruned = [s for s in all_shards if s not in coloc_shards]

                if self._has_aggregates(ast_copy) and len(coloc_shards) > 1:
                    result = self._exec_distributed_aggregation(
                        ast_copy, coloc_shards, pruned,
                        "article" in table_set, parse_ms, plan_ms, t_start,
                    )
                    result["plan"]["optimizations"]["colocated_join"] = True
                    result["plan"]["join_strategy"] = strat_name
                    return result

                sql_str = self._scatter_sql(ast_copy) if len(coloc_shards) > 1 else ast_copy.sql(dialect="mysql")
                t_db = time.perf_counter()
                with ThreadPoolExecutor(max_workers=len(coloc_shards)) as pool:
                    futs = {s: pool.submit(self.cluster.execute_on_shard, s, sql_str) for s in coloc_shards}
                    shard_rows = [fut.result() for fut in futs.values()]
                db_ms = round((time.perf_counter() - t_db) * 1000, 3)

                t_merge = time.perf_counter()
                merged = [r for rows in shard_rows for r in rows]
                if len(coloc_shards) > 1:
                    if order_node is not None and merged:
                        merged = self._sort_rows(merged, order_node, ast_copy, projected=True)
                    merged = self._global_page(merged, ast_copy)
                merge_ms = round((time.perf_counter() - t_merge) * 1000, 3)
                return {
                    "type": "SELECT",
                    "columns": list(merged[0].keys()) if merged else [],
                    "rows": merged,
                    "row_count": len(merged),
                    "plan": {
                        "strategy": strat_name,
                        "tables": list(table_set),
                        "target_shards": coloc_shards,
                        "pruned_shards": pruned,
                        "pushed_sql": {s: sql_str for s in coloc_shards},
                        "cache_hit": False,
                        "optimizations": {"pruning": enable_pruning, "pushdown": enable_pushdown, "colocated_join": True},
                    },
                    "timing_ms": {
                        "parse_ms": parse_ms,
                        "plan_ms": plan_ms,
                        "db_ms": db_ms,
                        "merge_ms": merge_ms,
                        "total_ms": round((time.perf_counter() - t_start) * 1000, 3),
                    },
                }

        if self._has_aggregates(ast_copy):
            raise ValueError("Aggregate joins require a co-located plan and pushdown")

        # Fast Path 2: Hybrid Co-located Pushdown + Semi-Join / Broadcast Hash Join
        # For (user ⋈ user_read) ⋈ article (and optionally be_read) across both Beijing & Hong Kong!
        if enable_pushdown and {"user", "user_read", "article"}.issubset(table_set):
            return self._exec_hybrid_3way_join(
                ast_copy,
                tables_info=tables_info,
                conjuncts=conjuncts,
                eq_preds=eq_preds,
                alias_to_table=alias_to_table,
                enable_pruning=enable_pruning,
                parse_ms=parse_ms,
                t_plan=t_plan,
                t_start=t_start,
            )

        # General Path (also used as Baseline when enable_pushdown=False):
        # Fetch participating tables (with per-table predicate pushdown if enabled), then Hash Join in Coordinator
        return self._exec_general_hash_join(
            ast_copy,
            tables_info=tables_info,
            conjuncts=conjuncts,
            eq_preds=eq_preds,
            alias_to_table=alias_to_table,
            enable_pruning=enable_pruning,
            enable_pushdown=enable_pushdown,
            parse_ms=parse_ms,
            t_plan=t_plan,
            t_start=t_start,
        )

    def _partition_predicates_by_table(
        self,
        conjuncts: List[exp.Expression],
        alias_to_table: Dict[str, str],
        tables_info: List[Tuple[str, str]],
    ) -> Dict[str, List[exp.Expression]]:
        """Assign single-table predicates to their owning table for pushdown."""
        col_to_tables: Dict[str, List[str]] = defaultdict(list)
        for t, _ in tables_info:
            for c in TABLE_COLUMNS.get(t, []):
                col_to_tables[c.lower()].append(t)

        by_table: Dict[str, List[exp.Expression]] = defaultdict(list)
        for pred in conjuncts:
            cols = list(pred.find_all(exp.Column))
            referenced: Set[str] = set()
            for col in cols:
                if col.table:
                    t = alias_to_table.get(col.table.lower())
                    if t:
                        referenced.add(t)
                else:
                    owners = col_to_tables.get(col.name.lower(), [])
                    if len(owners) == 1:
                        referenced.add(owners[0])
                    else:
                        referenced.update(owners)
            if len(referenced) == 1:
                by_table[next(iter(referenced))].append(pred)
        return by_table

    def _rewrite_pred_strip_alias(self, pred: exp.Expression) -> str:
        p = pred.copy()
        for col in p.find_all(exp.Column):
            col.set("table", None)
        return p.sql(dialect="mysql")

    def _exec_hybrid_3way_join(
        self,
        ast: exp.Select,
        tables_info: List[Tuple[str, str]],
        conjuncts: List[exp.Expression],
        eq_preds: Dict[str, Set[str]],
        alias_to_table: Dict[str, str],
        enable_pruning: bool,
        parse_ms: float,
        t_plan: float,
        t_start: float,
    ) -> Dict[str, Any]:
        """
        Optimized 3-way Join (User ⋈ Read ⋈ Article):
        1) Push User ⋈ Read + User/Read predicates locally onto each pruned User/Read shard!
        2) Fetch matching Article (+ optional Be-Read) rows with pushed-down Article predicates (Semi-Join / Small-Table Broadcast)!
        3) Hash-join on aid at Coordinator, sort, project, and limit!
        """
        by_table = self._partition_predicates_by_table(conjuncts, alias_to_table, tables_info)
        user_read_shards, pruned_ur, _ = self._select_shards_for_table("user", eq_preds, enable_pruning=enable_pruning)
        art_shards, pruned_art, _ = self._select_shards_for_table("article", eq_preds, enable_pruning=enable_pruning)

        # Build pushed Article query (only 10K rows max -> blazing fast with pushed predicates!)
        art_preds = [self._rewrite_pred_strip_alias(p) for p in by_table.get("article", [])]
        art_where = (" WHERE " + " AND ".join(art_preds)) if art_preds else ""
        art_sql = f"SELECT * FROM `article`{art_where}"

        # Build pushed User ⋈ Read local join query per shard
        ur_preds: List[str] = []
        for p in by_table.get("user", []):
            pc = p.copy()
            for col in pc.find_all(exp.Column):
                col.set("table", exp.to_identifier("u"))
            ur_preds.append(pc.sql(dialect="mysql"))
        for p in by_table.get("user_read", []):
            pc = p.copy()
            for col in pc.find_all(exp.Column):
                col.set("table", exp.to_identifier("r"))
            ur_preds.append(pc.sql(dialect="mysql"))

        limit_node = ast.args.get("limit")
        limit_val = int(limit_node.expression.this) if limit_node and isinstance(limit_node.expression, exp.Literal) else None
        order_node = ast.args.get("order")

        # If article has selective predicates, fetch article aids first for semi-join pushdown!
        plan_ms = round((time.perf_counter() - t_plan) * 1000, 3)
        t_db = time.perf_counter()

        with ThreadPoolExecutor(max_workers=len(art_shards) + len(user_read_shards)) as pool:
            art_futs = {s: pool.submit(self.cluster.execute_on_shard, s, art_sql) for s in art_shards}
            art_map: Dict[str, Dict[str, Any]] = {}
            for fut in art_futs.values():
                for r in fut.result():
                    art_map[str(r["aid"])] = r

            # A fixed overfetch can miss every qualifying article. Only
            # cap plain, unordered reads without a post-join filter.
            ur_limit_clause = ""
            if (limit_val is not None and not order_node and not art_preds
                    and not ast.args.get("offset") and not ast.args.get("distinct")):
                ur_limit_clause = f" LIMIT {limit_val}"

            if art_preds and 0 < len(art_map) <= 1000:
                aid_in = ",".join(f"'{a}'" for a in art_map.keys())
                ur_preds.append(f"r.aid IN ({aid_in})")

            ur_where = (" WHERE " + " AND ".join(ur_preds)) if ur_preds else ""
            ur_sql = (
                "SELECT u.uid, u.name, u.gender, u.email, u.dept, u.grade, u.language AS user_language, "
                "u.region, u.role, u.preferTags, u.obtainedCredits, "
                "r.id AS read_id, r.timestamp AS read_timestamp, r.aid, r.readTimeLength, "
                "r.agreeOrNot, r.commentOrNot, r.shareOrNot, r.commentDetail "
                f"FROM `user` u INNER JOIN `user_read` r ON u.uid = r.uid{ur_where}{ur_limit_clause}"
            )

            ur_futs = {s: pool.submit(self.cluster.execute_on_shard, s, ur_sql) for s in user_read_shards}
            ur_rows = [r for fut in ur_futs.values() for r in fut.result()]
        db_ms = round((time.perf_counter() - t_db) * 1000, 3)

        # Hash Join on aid at Coordinator
        t_merge = time.perf_counter()
        joined: List[Dict[str, Any]] = []
        for ur in ur_rows:
            art = art_map.get(str(ur["aid"]))
            if art is None:
                continue
            combined = {}
            # Populate both bare and table-qualified keys for accurate projection/filtering
            for k, v in art.items():
                combined[k] = v
                combined[f"article.{k}"] = v
            for k, v in ur.items():
                combined[k] = v
                if k in TABLE_COLUMNS["user"]:
                    combined[f"user.{k}"] = v
                if k in TABLE_COLUMNS["user_read"]:
                    combined[f"user_read.{k}"] = v
            # Map user aliases too
            for t, al in tables_info:
                if t == "user":
                    for k in TABLE_COLUMNS["user"]:
                        if k in ur:
                            combined[f"{al}.{k}"] = ur[k]
                elif t == "user_read":
                    combined[f"{al}.id"] = ur["read_id"]
                    combined[f"{al}.timestamp"] = ur["read_timestamp"]
                    for k in TABLE_COLUMNS["user_read"]:
                        if k in ur and k not in ("id", "timestamp"):
                            combined[f"{al}.{k}"] = ur[k]
                elif t == "article":
                    for k in TABLE_COLUMNS["article"]:
                        if k in art:
                            combined[f"{al}.{k}"] = art[k]
            joined.append(combined)

        if order_node is not None and joined:
            joined = self._sort_rows(joined, order_node, ast)

        projected = self._project_rows(joined, ast)
        projected = self._global_page(projected, ast)
        merge_ms = round((time.perf_counter() - t_merge) * 1000, 3)

        pushed_sql = {f"user_read@{s}": ur_sql for s in user_read_shards}
        for s in art_shards:
            pushed_sql[f"article@{s}"] = art_sql

        return {
            "type": "SELECT",
            "columns": list(projected[0].keys()) if projected else [],
            "rows": projected,
            "row_count": len(projected),
            "plan": {
                "strategy": "HYBRID_COLOCATED_SEMI_HASH_JOIN",
                "tables": [t for t, _ in tables_info],
                "target_shards": list(dict.fromkeys(user_read_shards + art_shards)),
                "pruned_shards": list(dict.fromkeys(pruned_ur + pruned_art)),
                "pushed_sql": pushed_sql,
                "cache_hit": False,
                "optimizations": {
                    "pruning": enable_pruning,
                    "pushdown": True,
                    "colocated_user_read": True,
                    "semi_join_broadcast": True,
                },
            },
            "timing_ms": {
                "parse_ms": parse_ms,
                "plan_ms": plan_ms,
                "db_ms": db_ms,
                "merge_ms": merge_ms,
                "total_ms": round((time.perf_counter() - t_start) * 1000, 3),
            },
        }

    def _exec_general_hash_join(
        self,
        ast: exp.Select,
        tables_info: List[Tuple[str, str]],
        conjuncts: List[exp.Expression],
        eq_preds: Dict[str, Set[str]],
        alias_to_table: Dict[str, str],
        enable_pruning: bool,
        enable_pushdown: bool,
        parse_ms: float,
        t_plan: float,
        t_start: float,
    ) -> Dict[str, Any]:
        """General Coordinator-Side Distributed Hash Join (also serves as no-pushdown baseline)."""
        by_table = self._partition_predicates_by_table(conjuncts, alias_to_table, tables_info)
        table_shards: Dict[str, List[str]] = {}
        pruned_all: List[str] = []
        pushed_sql: Dict[str, str] = {}

        for t, _ in tables_info:
            shards, pruned, _ = self._select_shards_for_table(t, eq_preds, enable_pruning=enable_pruning)
            table_shards[t] = shards
            pruned_all.extend(pruned)

        plan_ms = round((time.perf_counter() - t_plan) * 1000, 3)
        t_db = time.perf_counter()

        table_data: Dict[str, List[Dict[str, Any]]] = {}
        with ThreadPoolExecutor(max_workers=8) as pool:
            futs = []
            for t, _ in tables_info:
                preds = [self._rewrite_pred_strip_alias(p) for p in by_table.get(t, [])] if enable_pushdown else []
                where_sql = (" WHERE " + " AND ".join(preds)) if preds else ""
                sql_t = f"SELECT * FROM `{t}`{where_sql}"
                for s in table_shards[t]:
                    pushed_sql[f"{t}@{s}"] = sql_t
                    futs.append((t, s, pool.submit(self.cluster.execute_on_shard, s, sql_t)))
            for t, s, fut in futs:
                table_data.setdefault(t, []).extend(fut.result())

        # Deduplicate replicated tables
        for t in ("article", "be_read"):
            if t in table_data and len(table_shards.get(t, [])) > 1:
                pk = PRIMARY_KEYS[t]
                seen: Set[Any] = set()
                deduped = []
                for r in table_data[t]:
                    if r[pk] not in seen:
                        seen.add(r[pk])
                        deduped.append(r)
                table_data[t] = deduped
        db_ms = round((time.perf_counter() - t_db) * 1000, 3)

        # Perform sequential in-memory Hash Joins following JOIN clauses
        t_merge = time.perf_counter()
        first_t, first_al = tables_info[0]
        current_rows: List[Dict[str, Any]] = []
        for r in table_data.get(first_t, []):
            row = dict(r)
            for k, v in r.items():
                row[f"{first_al}.{k}"] = v
                row[f"{first_t}.{k}"] = v
            current_rows.append(row)

        joins = ast.args.get("joins") or []
        for idx, j in enumerate(joins):
            right_t, right_al = tables_info[idx + 1]
            on_expr = j.args.get("on")
            left_key, right_key = self._extract_join_keys(on_expr, right_t, right_al)

            # Build hash table on smaller side (right_t)
            ht: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
            for rr in table_data.get(right_t, []):
                kv = str(rr.get(right_key))
                ht[kv].append(rr)

            next_rows: List[Dict[str, Any]] = []
            for lr in current_rows:
                lk = str(lr.get(left_key))
                matches = ht.get(lk)
                if not matches:
                    continue
                for rr in matches:
                    merged = dict(lr)
                    for k, v in rr.items():
                        if k not in merged:
                            merged[k] = v
                        merged[f"{right_al}.{k}"] = v
                        merged[f"{right_t}.{k}"] = v
                    next_rows.append(merged)
            current_rows = next_rows

        # Evaluate full WHERE filter at Coordinator if pushdown disabled or cross-table predicates exist
        where_expr = ast.args.get("where")
        if where_expr is not None:
            current_rows = [r for r in current_rows if _eval_predicate_row(where_expr.this, r)]

        order_node = ast.args.get("order")
        if order_node is not None and current_rows:
            current_rows = self._sort_rows(current_rows, order_node, ast)

        projected = self._project_rows(current_rows, ast)
        projected = self._global_page(projected, ast)
        merge_ms = round((time.perf_counter() - t_merge) * 1000, 3)

        target_shards = list(dict.fromkeys(s for sl in table_shards.values() for s in sl))
        return {
            "type": "SELECT",
            "columns": list(projected[0].keys()) if projected else [],
            "rows": projected,
            "row_count": len(projected),
            "plan": {
                "strategy": "COORDINATOR_HASH_JOIN" if enable_pushdown else "BASELINE_FULL_PULL_HASH_JOIN",
                "tables": [t for t, _ in tables_info],
                "target_shards": target_shards,
                "pruned_shards": list(dict.fromkeys(pruned_all)),
                "pushed_sql": pushed_sql,
                "cache_hit": False,
                "optimizations": {"pruning": enable_pruning, "pushdown": enable_pushdown, "colocated_join": False},
            },
            "timing_ms": {
                "parse_ms": parse_ms,
                "plan_ms": plan_ms,
                "db_ms": db_ms,
                "merge_ms": merge_ms,
                "total_ms": round((time.perf_counter() - t_start) * 1000, 3),
            },
        }

    def _extract_join_keys(self, on_expr: Optional[exp.Expression], right_t: str, right_al: str) -> Tuple[str, str]:
        if isinstance(on_expr, exp.EQ) and isinstance(on_expr.left, exp.Column) and isinstance(on_expr.right, exp.Column):
            lcol, rcol = on_expr.left, on_expr.right
            if rcol.table and rcol.table.lower() in (right_t.lower(), right_al.lower()):
                lkey = f"{lcol.table}.{lcol.name}" if lcol.table else lcol.name
                return lkey, rcol.name
            if lcol.table and lcol.table.lower() in (right_t.lower(), right_al.lower()):
                rkey = f"{rcol.table}.{rcol.name}" if rcol.table else rcol.name
                return rkey, lcol.name
            return lcol.name, rcol.name
        # Fallback to common natural join keys
        if right_t in ("article", "be_read"):
            return "aid", "aid"
        return "uid", "uid"

    @staticmethod
    def _sort_rows(rows: List[Dict[str, Any]], order_node: exp.Order, ast: exp.Select,
                   *, projected: bool = False) -> List[Dict[str, Any]]:
        """Resolve output aliases on either side of projection before global paging."""
        result = list(rows)
        aliases = {s.alias: s.this for s in ast.expressions if isinstance(s, exp.Alias)}
        for ordered in reversed(order_node.expressions):
            key = ordered.this
            if isinstance(key, exp.Literal) and key.is_int and 1 <= int(key.this) <= len(ast.expressions):
                key = ast.expressions[int(key.this) - 1].unalias()
            if isinstance(key, exp.Column) and not key.table and key.name in aliases:
                key = aliases[key.name]
            if not isinstance(key, exp.Column):
                raise ValueError("Distributed ORDER BY requires a column or column alias")
            names = [f"{key.table}.{key.name}", key.name] if key.table else [key.name]
            if projected:
                names = [alias for alias, col in aliases.items() if col == key] + names
            name = next((n for n in names if n in result[0]), None)
            if name is None:
                raise ValueError("Include the distributed ORDER BY column in the projection")
            # Keep VARCHAR IDs lexical and BIGINTs exact. MySQL puts NULL first
            # in ascending order, and last in descending order.
            result.sort(key=lambda r: (r[name] is not None, r[name]), reverse=bool(ordered.args.get("desc")))
        return result

    def _project_rows(self, rows: List[Dict[str, Any]], ast: exp.Select) -> List[Dict[str, Any]]:
        selects = ast.expressions
        if len(selects) == 1 and isinstance(selects[0], exp.Star):
            # Strip internal table.col helper keys
            return [{k: v for k, v in r.items() if "." not in k} for r in rows]

        projected: List[Dict[str, Any]] = []
        for r in rows:
            out: Dict[str, Any] = {}
            for sel in selects:
                if isinstance(sel, exp.Star):
                    for k, v in r.items():
                        if "." not in k:
                            out[k] = v
                elif isinstance(sel, exp.Alias):
                    alias_name = sel.alias
                    col = sel.this
                    if isinstance(col, exp.Column):
                        full_k = f"{col.table}.{col.name}" if col.table else col.name
                        out[alias_name] = r.get(full_k, r.get(col.name))
                    else:
                        out[alias_name] = r.get(alias_name)
                elif isinstance(sel, exp.Column):
                    full_k = f"{sel.table}.{sel.name}" if sel.table else sel.name
                    out_key = sel.name if sel.name not in out else full_k
                    out[out_key] = r.get(full_k, r.get(sel.name))
            projected.append(out)
        return projected

    # ------------------------------------------------------------------
    # Distributed DML: INSERT / UPDATE / DELETE
    # ------------------------------------------------------------------

    def _participants(self, table, targets):
        if table == "user_read":
            return self.cluster.get_owners_for_table("user_read") + self.cluster.get_owners_for_table("be_read")
        return targets

    def _mutate(self, table, ast, targets):
        if not targets:
            return {}
        sql = ast.sql(dialect="mysql")
        counts, aids = {}, set()
        with self.cluster.tx.write(self._participants(table, targets)) as cursors:
            for site in targets:
                cur = cursors[site]
                if table == "user_read":
                    if ast.args.get("limit") or ast.this.alias or ast.this.args.get("joins"):
                        raise ValueError("Use a simple Read UPDATE or DELETE with a WHERE predicate")
                    where = ast.args.get("where")
                    predicate = where.sql(dialect="mysql") if where else ""
                    cur.execute(f"SELECT aid FROM user_read {predicate} FOR UPDATE")
                    aids.update(str(r["aid"]) for r in cur.fetchall())
                cur.execute(sql)
                counts[site] = cur.rowcount
            refresh_articles(self.cluster, cursors, aids)
        if table == "user":
            self.cluster.uid_region_map.clear()
        elif table == "article" and isinstance(ast, exp.Delete):
            self.cluster.aid_category_map.clear()
        return counts

    def _execute_insert(self, ast: exp.Insert, parse_ms: float, t_start: float) -> Dict[str, Any]:
        t_plan = time.perf_counter()
        schema_node = ast.this
        if isinstance(schema_node, exp.Schema):
            table = normalize_table_name(schema_node.this.name)
            canonical = {c.lower(): c for c in TABLE_COLUMNS.get(table, [])}
            if any(c.name.lower() not in canonical for c in schema_node.expressions):
                raise ValueError("Unknown INSERT column")
            cols = [canonical[c.name.lower()] for c in schema_node.expressions]
        else:
            table = normalize_table_name(schema_node.name)
            cols = list(TABLE_COLUMNS[table])

        values_expr = ast.expression
        if not isinstance(values_expr, exp.Values):
            raise ValueError("Only INSERT ... VALUES (...) is supported")

        records: List[Dict[str, Any]] = []
        for tup in values_expr.expressions:
            vals = [_eval_literal(v) for v in tup.expressions]
            if len(vals) != len(cols):
                raise ValueError(f"Column count ({len(cols)}) does not match value count ({len(vals)})")
            records.append(dict(zip(cols, vals)))

        # Route each record to its target shard(s)
        shard_batches: Dict[str, List[Tuple[Any, ...]]] = defaultdict(list)
        for rec in records:
            target_shards = self._route_insert_record(table, rec)
            row_tuple = tuple(rec[c] for c in cols)
            for s in target_shards:
                shard_batches[s].append(row_tuple)

        plan_ms = round((time.perf_counter() - t_plan) * 1000, 3)
        col_list = ", ".join(f"`{c}`" for c in cols)
        ph = ", ".join(["%s"] * len(cols))
        sql = f"INSERT INTO `{table}` ({col_list}) VALUES ({ph})"
        t_db = time.perf_counter()
        shard_counts = {s: len(batch) for s, batch in shard_batches.items()}
        with self.cluster.tx.write(self._participants(table, shard_counts)) as cursors:
            if table == "user_read":
                ids = tuple(str(r["id"]) for r in records)
                if len(ids) != len(set(ids)):
                    raise ValueError("Duplicate Read ID")
                marks = ",".join(["%s"] * len(ids))
                for site in self.cluster.get_owners_for_table(table):
                    cur = cursors[site]
                    cur.execute(f"SELECT id FROM user_read WHERE id IN ({marks}) FOR UPDATE", ids)
                    if cur.fetchone():
                        raise ValueError("Read ID already exists")
            for site, batch in shard_batches.items():
                cursors[site].executemany(sql, batch)
            if table == "user_read":
                refresh_articles(self.cluster, cursors, {str(r["aid"]) for r in records})
        # Never publish a route for an aborted transaction.
        if table == "user":
            self.cluster.uid_region_map.update({str(r["uid"]): r["region"] for r in records})
        elif table == "article":
            self.cluster.aid_category_map.update({str(r["aid"]): r["category"] for r in records})
        db_ms = round((time.perf_counter() - t_db) * 1000, 3)

        invalidated = [table, "be_read"] if table == "user_read" else [table]
        self.cache.invalidate_tables(invalidated)
        return {
            "type": "INSERT",
            "table": table,
            "rows_inserted": len(records),
            "shard_writes": shard_counts,
            "plan": {
                "strategy": "SHARDED_REPLICA_INSERT",
                "tables": [table],
                "target_shards": list(shard_batches.keys()),
                "cache_invalidated": invalidated,
            },
            "timing_ms": {
                "parse_ms": parse_ms,
                "plan_ms": plan_ms,
                "db_ms": db_ms,
                "total_ms": round((time.perf_counter() - t_start) * 1000, 3),
            },
        }

    def _route_insert_record(self, table: str, rec: Dict[str, Any]) -> List[str]:
        if table == "user":
            reg = normalize_region(str(rec.get("region", "Beijing")))
            rec["region"] = reg
            if reg not in ("Beijing", "Hong Kong"):
                raise ValueError("Unknown region")
            fid = "user_beijing" if reg == "Beijing" else "user_hongkong"
            return self.cluster.get_owners_for_fragment(fid)

        if table == "article":
            cat = str(rec.get("category", "technology")).strip().lower()
            rec["category"] = cat
            if cat not in ("science", "technology"):
                raise ValueError("Unknown category")
            fid = "article_science" if cat == "science" else "article_technology"
            return self.cluster.get_owners_for_fragment(fid)

        if table == "user_read":
            uid = str(rec.get("uid", ""))
            reg = self.cluster.get_user_region(uid)
            if reg is None:
                raise ValueError(f"Unknown user {uid}")
            fid = "read_beijing" if reg == "Beijing" else "read_hongkong"
            return self.cluster.get_owners_for_fragment(fid)

        if table == "be_read":
            aid = str(rec.get("aid", ""))
            cat = self.cluster.get_article_category(aid) or "technology"
            fid = "beread_science" if cat == "science" else "beread_technology"
            return self.cluster.get_owners_for_fragment(fid)

        if table == "popular_rank":
            gran = str(rec.get("temporalGranularity", "daily")).strip().lower()
            rec["temporalGranularity"] = gran
            return self.cluster.get_owners_for_fragment(f"popular_{gran}")

        return self.cluster.get_owners_for_table(table)

    def _execute_update(self, ast: exp.Update, parse_ms: float, t_start: float) -> Dict[str, Any]:
        t_plan = time.perf_counter()
        table = normalize_table_name(ast.this.name)
        where_expr = ast.args.get("where")
        conjuncts = _extract_conjuncts(where_expr)
        eq_preds = _extract_eq_predicates(conjuncts)

        # Check if shard key itself is being updated (e.g., user.region or article.category)
        set_map: Dict[str, Any] = {}
        for eq in ast.expressions:
            if isinstance(eq, exp.EQ) and isinstance(eq.left, exp.Column):
                set_map[eq.left.name.lower()] = _eval_literal(eq.right)

        fixed = {"user": {"uid"}, "user_read": {"id", "uid", "aid"},
                 "article": {"aid", "category"}, "be_read": {"aid"}}
        if fixed.get(table, set()).intersection(set_map):
            raise ValueError("Changing identity or partition keys requires a separate migration")
        if table == "user" and "region" in set_map and where_expr is None:
            raise ValueError("Use a WHERE predicate for region migration")
        # Handle cross-shard row migration if user.region is updated!
        if table == "user" and "region" in set_map and where_expr is not None:
            new_region = normalize_region(str(set_map["region"]))
            return self._migrate_user_on_region_update(ast, where_expr, set_map, new_region, parse_ms, t_plan, t_start)

        # Standard distributed update (must update ALL owning shards including replicas!)
        if table in ("article", "be_read"):
            # Write to ALL shards that might hold matching rows (preserving replica consistency!)
            target_shards = self.cluster.get_owners_for_table(table)
            if "category" in eq_preds:
                cats = {c.lower() for c in eq_preds["category"]}
                target_shards = list(
                    dict.fromkeys(
                        o
                        for f in self.cluster.get_fragments_for_table(table)
                        if f.shard_key_value in cats
                        for o in f.owners
                    )
                )
            elif "aid" in eq_preds:
                cats = {self.cluster.get_article_category(a) for a in eq_preds["aid"]} - {None}
                if cats:
                    target_shards = list(
                        dict.fromkeys(
                            o
                            for f in self.cluster.get_fragments_for_table(table)
                            if f.shard_key_value in cats
                            for o in f.owners
                        )
                    )
        else:
            target_shards, _, _ = self._select_shards_for_table(table, eq_preds, enable_pruning=True)

        plan_ms = round((time.perf_counter() - t_plan) * 1000, 3)
        t_db = time.perf_counter()
        shard_affected = self._mutate(table, ast, target_shards)
        db_ms = round((time.perf_counter() - t_db) * 1000, 3)

        invalidated = [table, "be_read"] if table == "user_read" else [table]
        self.cache.invalidate_tables(invalidated)
        return {
            "type": "UPDATE",
            "table": table,
            "shard_rows_affected": shard_affected,
            "total_rows_affected": sum(shard_affected.values()),
            "plan": {
                "strategy": "DISTRIBUTED_REPLICA_AWARE_UPDATE",
                "tables": [table],
                "target_shards": target_shards,
                "cache_invalidated": invalidated,
            },
            "timing_ms": {
                "parse_ms": parse_ms,
                "plan_ms": plan_ms,
                "db_ms": db_ms,
                "total_ms": round((time.perf_counter() - t_start) * 1000, 3),
            },
        }

    def _migrate_user_on_region_update(
        self,
        ast: exp.Update,
        where_expr: exp.Where,
        set_map: Dict[str, Any],
        new_region: str,
        parse_ms: float,
        t_plan: float,
        t_start: float,
    ) -> Dict[str, Any]:
        """Cross-shard migration when a User's region changes (migrates User + derived Read rows!)."""
        target_user_shard = self.cluster.get_owners_for_fragment(
            "user_beijing" if new_region == "Beijing" else "user_hongkong"
        )[0]
        target_read_shard = self.cluster.get_owners_for_fragment(
            "read_beijing" if new_region == "Beijing" else "read_hongkong"
        )[0]
        plan_ms = round((time.perf_counter() - t_plan) * 1000, 3)

        t_db = time.perf_counter()
        where_sql = where_expr.sql(dialect="mysql")
        migrated_users = 0
        migrated_reads = 0

        if new_region not in ("Beijing", "Hong Kong") or set(set_map) != {"region"}:
            raise ValueError("Use a separate UPDATE for other fields and a valid region")
        sites = self.cluster.get_owners_for_table("user")
        moved = []
        with self.cluster.tx.write(sites) as cursors:
            for site in sites:
                if site == target_user_shard:
                    continue
                src = cursors[site]
                src.execute(f"SELECT * FROM `user` {where_sql} FOR UPDATE")
                for user in src.fetchall():
                    uid = user["uid"]
                    user["region"] = new_region
                    src.execute("SELECT * FROM user_read WHERE uid=%s FOR UPDATE", (uid,))
                    reads = src.fetchall()
                    for name, target, rows in (("user", target_user_shard, [user]),
                                              ("user_read", target_read_shard, reads)):
                        if not rows:
                            continue
                        cols = TABLE_COLUMNS[name]
                        names = ",".join(f"`{c}`" for c in cols)
                        marks = ",".join(["%s"] * len(cols))
                        cursors[target].executemany(
                            f"INSERT INTO `{name}` ({names}) VALUES ({marks})",
                            [tuple(row[c] for c in cols) for row in rows])
                    src.execute("DELETE FROM user_read WHERE uid=%s", (uid,))
                    src.execute("DELETE FROM `user` WHERE uid=%s", (uid,))
                    moved.append(str(uid))
                    migrated_reads += len(reads)
        migrated_users = len(moved)
        self.cluster.uid_region_map.update(dict.fromkeys(moved, new_region))

        db_ms = round((time.perf_counter() - t_db) * 1000, 3)
        self.cache.invalidate_tables(["user", "user_read"])
        return {
            "type": "UPDATE_MIGRATE",
            "table": "user",
            "users_migrated": migrated_users,
            "derived_reads_migrated": migrated_reads,
            "new_region": new_region,
            "target_shard": target_user_shard,
            "plan": {
                "strategy": "CROSS_SHARD_MIGRATION_UPDATE",
                "tables": ["user", "user_read"],
                "target_shards": [target_user_shard],
                "cache_invalidated": ["user", "user_read"],
            },
            "timing_ms": {
                "parse_ms": parse_ms,
                "plan_ms": plan_ms,
                "db_ms": db_ms,
                "total_ms": round((time.perf_counter() - t_start) * 1000, 3),
            },
        }

    def _execute_delete(self, ast: exp.Delete, parse_ms: float, t_start: float) -> Dict[str, Any]:
        t_plan = time.perf_counter()
        table = normalize_table_name(ast.this.name)
        where_expr = ast.args.get("where")
        conjuncts = _extract_conjuncts(where_expr)
        eq_preds = _extract_eq_predicates(conjuncts)

        if table in ("article", "be_read"):
            target_shards = self.cluster.get_owners_for_table(table)
        else:
            target_shards, _, _ = self._select_shards_for_table(table, eq_preds, enable_pruning=True)

        plan_ms = round((time.perf_counter() - t_plan) * 1000, 3)
        t_db = time.perf_counter()
        shard_affected = self._mutate(table, ast, target_shards)
        db_ms = round((time.perf_counter() - t_db) * 1000, 3)

        invalidated = [table, "be_read"] if table == "user_read" else [table]
        self.cache.invalidate_tables(invalidated)
        return {
            "type": "DELETE",
            "table": table,
            "shard_rows_deleted": shard_affected,
            "total_rows_deleted": sum(shard_affected.values()),
            "plan": {
                "strategy": "DISTRIBUTED_DELETE",
                "tables": [table],
                "target_shards": target_shards,
                "cache_invalidated": invalidated,
            },
            "timing_ms": {
                "parse_ms": parse_ms,
                "plan_ms": plan_ms,
                "db_ms": db_ms,
                "total_ms": round((time.perf_counter() - t_start) * 1000, 3),
            },
        }
