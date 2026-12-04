"""Run the profile-table skill's checks locally with DuckDB.

This is a local stand-in for Snowflake, used only to show what the skill
produces. It applies the queries and flag rules written in
plugin/retail-analytics/skills/profile-table/SKILL.md, steps 3 to 5.

Input: the Parquet output of the lab's seed_data_generator.
Usage: python3 profile_local.py <generator output/parquet dir> > report.md
"""
import re
import sys
import pathlib
import duckdb

src = pathlib.Path(sys.argv[1])
con = duckdb.connect()

# Load into the column types used in REAL-PROJECT.md step 4.
con.execute(f"""
CREATE TABLE customers AS SELECT
    customer_id::INT AS customer_id, first_name::VARCHAR(50) AS first_name,
    last_name::VARCHAR(50) AS last_name, email::VARCHAR(100) AS email,
    phone::VARCHAR(20) AS phone, address::VARCHAR(200) AS address,
    city::VARCHAR(50) AS city, state::VARCHAR(2) AS state,
    zip_code::VARCHAR(10) AS zip_code, registration_date::DATE AS registration_date,
    customer_segment::VARCHAR(20) AS customer_segment
FROM read_parquet('{src}/customers.parquet');
CREATE TABLE orders AS SELECT
    order_id, customer_id::INT AS customer_id, order_date::TIMESTAMP AS order_date,
    order_status, total_amount::DECIMAL(12,2) AS total_amount,
    discount_percent::DECIMAL(5,2) AS discount_percent,
    shipping_cost::DECIMAL(8,2) AS shipping_cost
FROM read_parquet('{src}/orders_*.parquet');
CREATE TABLE order_items AS SELECT
    order_item_id, order_id, product_id::INT AS product_id, product_name,
    product_category, quantity::INT AS quantity,
    unit_price::DECIMAL(10,2) AS unit_price, line_total::DECIMAL(12,2) AS line_total
FROM read_parquet('{src}/order_items_*.parquet');
""")

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")  # SKILL.md step 1
NULL_THRESHOLD = 0.05
PLACEHOLDERS = "('n/a','na','null','none','unknown','-','?')"


def kind(t):
    t = t.upper()
    if t.startswith(("VARCHAR", "CHAR", "TEXT")): return "TEXT"
    if t.startswith(("DECIMAL", "INT", "BIGINT", "DOUBLE", "FLOAT", "NUMERIC")): return "NUMBER"
    if t.startswith(("DATE", "TIMESTAMP")): return "DATE"
    if t.startswith("BOOL"): return "BOOLEAN"
    return "OTHER"


def fmt(v):
    if v is None: return ""
    if isinstance(v, int): return f"{v:,}"
    if isinstance(v, float): return f"{v:,.2f}"
    return str(v)


def profile(table):
    assert IDENT.match(table), "unsafe identifier"
    cols = con.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name = ? ORDER BY ordinal_position", [table]).fetchall()

    # Step 3: one pass over the table.
    exprs = ["COUNT(*) AS total_rows"]
    for c, t in cols:
        k = kind(t)
        exprs += [f'COUNT_IF({c} IS NULL) AS "{c}__nulls"',
                  f'APPROX_COUNT_DISTINCT({c}) AS "{c}__distinct"']
        if k == "TEXT":
            exprs += [f"COUNT_IF(TRIM({c}) = '') AS \"{c}__blanks\"",
                      f'COUNT_IF(LOWER(TRIM({c})) IN {PLACEHOLDERS}) AS "{c}__placeholders"',
                      f'MIN(LENGTH({c})) AS "{c}__min"', f'MAX(LENGTH({c})) AS "{c}__max"']
        elif k == "NUMBER":
            exprs += [f'MIN({c}) AS "{c}__min"', f'MAX({c}) AS "{c}__max"',
                      f'COUNT_IF({c} < 0) AS "{c}__negatives"', f'COUNT_IF({c} = 0) AS "{c}__zeros"']
        elif k == "DATE":
            exprs += [f'MIN({c}) AS "{c}__min"', f'MAX({c}) AS "{c}__max"',
                      f'COUNT_IF({c} > CURRENT_TIMESTAMP) AS "{c}__future"']
    cur = con.execute(f"SELECT {', '.join(exprs)} FROM {table}")
    r = dict(zip([d[0] for d in cur.description], cur.fetchone()))
    n = r["total_rows"]

    # Step 4: top values where distinct <= 20 (cap 15 columns).
    low = [c for c, _ in cols if r[f"{c}__distinct"] <= 20 and r[f"{c}__nulls"] < n][:15]
    top = {}
    if low:
        q = " UNION ALL ".join(
            f"SELECT '{c}' AS column_name, {c}::VARCHAR AS value, COUNT(*) AS cnt FROM {table} GROUP BY 2"
            for c in low)
        for c, v, cnt in con.execute(f"SELECT * FROM ({q}) ORDER BY column_name, cnt DESC").fetchall():
            top.setdefault(c, []).append(f"{v} ({cnt:,})")

    # Step 5: flags.
    flags, confirmed = [], []
    key_cols = [c for c, _ in cols if c.upper() == "ID" or c.upper().endswith(("_ID", "_KEY"))]
    for i, (c, t) in enumerate(cols):
        k, nulls, dist = kind(t), r[f"{c}__nulls"], r[f"{c}__distinct"]
        nonnull = n - nulls
        grain = c in key_cols and (i == 0 or len(key_cols) == 1 or dist >= 0.9 * n)
        if nulls == n:
            flags.append(("High", c, "All NULL", f"{nulls:,} of {n:,} rows"))
        if grain and nonnull and dist < 0.98 * nonnull:
            # Confirm with an exact count before flagging (SKILL.md step 5).
            dupes = con.execute(f"SELECT COUNT({c}) - COUNT(DISTINCT {c}) FROM {table}").fetchone()[0]
            if dupes > 0:
                flags.append(("High", c, "Key not unique", f"{dupes:,} duplicate rows (exact)"))
            else:
                confirmed.append((c, dist, nonnull))
        if grain and nulls > 0:
            flags.append(("High", c, "NULLs in likely key", f"{nulls:,} NULLs"))
        if n and nulls / n > NULL_THRESHOLD:
            flags.append(("Medium", c, "High NULL rate", f"{nulls/n:.2%}"))
        elif nulls > 0:
            flags.append(("Low", c, "Some NULLs", f"{nulls:,} ({nulls/n:.2%})"))
        if dist == 1:
            flags.append(("Medium", c, "Constant column", "1 distinct value"))
        if k == "DATE" and r[f"{c}__future"]:
            flags.append(("Medium", c, "Future-dated", f"{r[f'{c}__future']:,} rows"))
        if k == "TEXT" and r[f"{c}__blanks"] + r[f"{c}__placeholders"]:
            flags.append(("Medium", c, "Placeholder / blank text",
                          f"{r[f'{c}__blanks']:,} blank, {r[f'{c}__placeholders']:,} placeholder"))
        if k == "NUMBER" and r[f"{c}__negatives"] and re.search(r"amount|price|cost|quantity|qty|total", c, re.I):
            flags.append(("Low", c, "Negative values", f"{r[f'{c}__negatives']:,} rows"))
        if k == "TEXT" and c not in key_cols and n and dist >= 0.98 * n:
            flags.append(("Low", c, "Unexpected cardinality", "distinct ≈ row count (free text or ID stored as text)"))
        if k == "TEXT" and re.search(r"_(CATEGORY|STATUS|TYPE)$", c, re.I) and dist > 100:
            flags.append(("Low", c, "Unexpected cardinality", f"~{dist:,} distinct values"))
    order = {"High": 0, "Medium": 1, "Low": 2}
    flags.sort(key=lambda f: order[f[0]])

    out = [f"### Profile: {table}  (table, {n:,} rows; sampled: no)", "",
           "| Column | Type | NULLs | NULL % | Distinct (approx) | Min | Max | Notes |",
           "|---|---|---:|---:|---:|---|---|---|"]
    for c, t in cols:
        k = kind(t)
        note = {"TEXT": "length", "DATE": "", "NUMBER": ""}.get(k, "")
        mn, mx = r.get(f"{c}__min"), r.get(f"{c}__max")
        out.append(f"| {c} | {t} | {fmt(r[f'{c}__nulls'])} | {r[f'{c}__nulls']/n:.2%} | "
                   f"{fmt(r[f'{c}__distinct'])} | {fmt(mn)} | {fmt(mx)} | {note} |")
    if top:
        out += ["", "**Top values (low-cardinality columns)**", ""]
        out += [f"- `{c}`: " + ", ".join(v) for c, v in top.items()]
    for c, dist, nonnull in confirmed:
        out += ["", f"Confirmed unique key: `{c}`. The approximate count was ~{dist:,} of {nonnull:,}, "
                    "so the exact check ran and found 0 duplicates."]
    out += ["", f"**Potential data quality issues ({len(flags)})**", ""]
    out += [f"{i}. [{s}] `{c}`: {f}: {e}" for i, (s, c, f, e) in enumerate(flags, 1)] or \
           ["No potential issues found by these checks."]
    return "\n".join(out)


print("\n\n".join(profile(t) for t in ("customers", "orders", "order_items")))
