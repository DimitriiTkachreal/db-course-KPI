"""Вимірювання запитів sql/02_queries.sql у трьох станах індексування: без індексів, B-tree, BRIN.

Стани чергуються по колу ROUNDS разів, щоб коливання швидкодії процесора однаково впливали
на всі стани. У кожному колі: DDL стану, ANALYZE, прогрів, REPEAT запусків EXPLAIN (ANALYZE, BUFFERS).
Виводиться медіана і мінімум Execution Time, кількість буферів і вузли сканування плану.
"""

import os
import re
import statistics
import sys

import psycopg
from dotenv import load_dotenv

ROUNDS = 5
REPEAT = 3

DROP_ALL = [
    'DROP INDEX IF EXISTS "Orders_OrderDate_idx"',
    'DROP INDEX IF EXISTS "Orders_UserID_idx"',
    'DROP INDEX IF EXISTS "Users_CreationDate_idx"',
    'DROP INDEX IF EXISTS "Orders_OrderDate_brin"',
    'DROP INDEX IF EXISTS "Users_CreationDate_brin"',
]

STAGES = [
    ("Без додаткових індексів", []),
    ("B-tree", [
        'CREATE INDEX "Orders_OrderDate_idx" ON "Orders" USING btree ("OrderDate")',
        'CREATE INDEX "Orders_UserID_idx" ON "Orders" USING btree ("UserID")',
        'CREATE INDEX "Users_CreationDate_idx" ON "Users" USING btree ("CreationDate")',
    ]),
    ("BRIN", [
        'CREATE INDEX "Orders_OrderDate_brin" ON "Orders" USING brin ("OrderDate") WITH (pages_per_range = 16)',
        'CREATE INDEX "Users_CreationDate_brin" ON "Users" USING brin ("CreationDate") WITH (pages_per_range = 16)',
        'CREATE INDEX "Orders_UserID_idx" ON "Orders" USING btree ("UserID")',
    ]),
]


def load_queries(path):
    text = open(path, encoding="utf-8").read()
    text = re.sub(r"--[^\n]*", "", text)
    stmts = [s.strip() for s in text.split(";") if s.strip()]
    return [s.replace("EXPLAIN (ANALYZE, BUFFERS)", "").strip() for s in stmts]


def nodes(plan):
    name = plan["Node Type"]
    if "Index Name" in plan:
        name += f' [{plan["Index Name"]}]'
    return [name] + [n for p in plan.get("Plans", []) for n in nodes(p)]


def explain(conn, query):
    return conn.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query).fetchone()[0][0]


def setup(conn, ddl):
    for stmt in DROP_ALL + ddl:
        conn.execute(stmt)
    conn.execute('ANALYZE "Orders"')
    conn.execute('ANALYZE "Users"')


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv()
    conn = psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"), port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "postgres"), user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""), autocommit=True,
    )
    # Паралельні плани вимкнено: у Windows запуск процесів-виконавців додає десятки мілісекунд
    # і маскує вплив індексу.
    conn.execute("SET max_parallel_workers_per_gather = 0")
    queries = load_queries(os.path.join(os.path.dirname(__file__), "sql", "02_queries.sql"))

    times = {(s, q): [] for s in range(len(STAGES)) for q in range(len(queries))}
    plans = {}
    for _ in range(ROUNDS):
        for s, (_, ddl) in enumerate(STAGES):
            setup(conn, ddl)
            for q, query in enumerate(queries):
                explain(conn, query)
                for _ in range(REPEAT):
                    result = explain(conn, query)
                    times[s, q].append(result["Execution Time"])
                plans[s, q] = result["Plan"]

    for table, column in (("Orders", "OrderDate"), ("Users", "CreationDate")):
        corr = conn.execute(
            "SELECT correlation FROM pg_stats WHERE tablename = %s AND attname = %s", (table, column)
        ).fetchone()[0]
        print(f"correlation({table}.{column}) = {corr:.3f}")
    print(f"Запусків на кожну пару стан/запит: {ROUNDS * REPEAT}")

    for s, (title, ddl) in enumerate(STAGES):
        setup(conn, ddl)
        sizes = conn.execute(
            "SELECT indexrelname, pg_size_pretty(pg_relation_size(indexrelid)) FROM pg_stat_user_indexes "
            "WHERE indexrelname IN ('Orders_OrderDate_idx', 'Orders_UserID_idx', 'Users_CreationDate_idx', "
            "'Orders_OrderDate_brin', 'Users_CreationDate_brin') ORDER BY 1"
        ).fetchall()
        print(f"\n=== {title}: " + (", ".join(f"{n} {sz}" for n, sz in sizes) or "індексів немає"))
        for q in range(len(queries)):
            t = times[s, q]
            plan = plans[s, q]
            buffers = plan["Shared Hit Blocks"] + plan["Shared Read Blocks"]
            scans = [n for n in nodes(plan) if "Scan" in n]
            print(f"Q{q + 1}: медіана {statistics.median(t):7.3f} мс, мін {min(t):7.3f} мс, "
                  f"buffers {buffers:5d}, {', '.join(scans)}")
    conn.close()


if __name__ == "__main__":
    main()
