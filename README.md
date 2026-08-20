# pg-schema-assessor

A dependency-free CLI that scores PostgreSQL schema files on the things that
separate production-grade schemas from tutorial-grade ones — and compares two
schemas side by side.

## What it does and why

LLM-generated SQL often "technically runs" while missing decades of Postgres
evolution: legacy `SERIAL` instead of `GENERATED ALWAYS AS IDENTITY`, no
partial or expression indexes, missing `CHECK` constraints and foreign keys,
no `NULLS NOT DISTINCT`, and generic table names. Tools like
[timescale/pg-aiguide](https://github.com/timescale/pg-aiguide) attack the
cause by giving AI assistants version-aware Postgres documentation at
inference time; this project attacks the measurement side: given two schema
dumps (say, one generated with doc-aware tooling and one without), it
quantifies the difference the way an A/B assessment would — index counts,
constraint counts, automation (functions + triggers), and modern-feature
usage.

## Code map

| File | Responsibility |
| --- | --- |
| `assessor.py` | Regex-based static analysis of one schema file → `SchemaReport` (tables, indexes incl. partial/expression, CHECK/FK/UNIQUE/NOT NULL, functions, triggers, IDENTITY vs SERIAL, `NULLS NOT DISTINCT`, generic-name warnings). |
| `compare.py` | CLI: assesses two files, prints a metric-by-metric table with % changes, flags legacy patterns, optional `--json` export. |
| `examples/naive_schema.sql` | An e-commerce schema the way a quick tutorial writes it. |
| `examples/hardened_schema.sql` | The same domain with modern Postgres practice. |

```mermaid
flowchart LR
    A[baseline.sql] --> P1[assessor.py]
    B[candidate.sql] --> P2[assessor.py]
    P1 --> R1[SchemaReport]
    P2 --> R2[SchemaReport]
    R1 --> C[compare.py<br/>diff + % change]
    R2 --> C
    C --> OUT[terminal table<br/>+ optional JSON]
```

## Run it

```bash
python compare.py examples/naive_schema.sql examples/hardened_schema.sql
# or with a JSON report:
python compare.py examples/naive_schema.sql examples/hardened_schema.sql --json report.json
```

Python 3.10+, standard library only. The parser is intentionally static —
point it at any `pg_dump --schema-only` output.
