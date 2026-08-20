"""Static assessment of a PostgreSQL schema file.

Parses a schema-only SQL dump with regexes (no database needed) and counts
the things that separate a production-grade schema from a naive one:
indexes (including partial and expression indexes), constraints, automation
(functions and triggers), and modern Postgres features such as
``GENERATED ALWAYS AS IDENTITY`` and ``NULLS NOT DISTINCT``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict


@dataclass
class SchemaReport:
    path: str
    tables: int = 0
    indexes: int = 0
    partial_indexes: int = 0
    expression_indexes: int = 0
    check_constraints: int = 0
    foreign_keys: int = 0
    unique_constraints: int = 0
    not_null_columns: int = 0
    functions: int = 0
    triggers: int = 0
    identity_columns: int = 0
    serial_columns: int = 0
    nulls_not_distinct: int = 0
    generic_names: list[str] = field(default_factory=list)

    @property
    def constraints(self) -> int:
        return (self.check_constraints + self.foreign_keys
                + self.unique_constraints)

    @property
    def automation(self) -> int:
        return self.functions + self.triggers

    def to_dict(self) -> dict:
        d = asdict(self)
        d["constraints_total"] = self.constraints
        d["automation_total"] = self.automation
        return d


GENERIC_NAME = re.compile(r"^(data|info|value|item|record|temp|misc)\d*$", re.I)


def strip_comments(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", "", sql)
    return re.sub(r"/\*.*?\*/", "", sql, flags=re.S)


def assess(path: str) -> SchemaReport:
    with open(path, encoding="utf-8") as fh:
        sql = strip_comments(fh.read())

    r = SchemaReport(path=path)
    r.tables = len(re.findall(r"\bCREATE\s+TABLE\b", sql, re.I))
    r.functions = len(re.findall(r"\bCREATE\s+(?:OR\s+REPLACE\s+)?FUNCTION\b", sql, re.I))
    r.triggers = len(re.findall(r"\bCREATE\s+(?:OR\s+REPLACE\s+)?TRIGGER\b", sql, re.I))
    r.check_constraints = len(re.findall(r"\bCHECK\s*\(", sql, re.I))
    r.foreign_keys = len(re.findall(r"\bREFERENCES\b", sql, re.I))
    r.unique_constraints = len(re.findall(r"\bUNIQUE\b", sql, re.I))
    r.not_null_columns = len(re.findall(r"\bNOT\s+NULL\b", sql, re.I))
    r.identity_columns = len(re.findall(r"\bGENERATED\s+(?:ALWAYS|BY\s+DEFAULT)\s+AS\s+IDENTITY\b", sql, re.I))
    r.serial_columns = len(re.findall(r"\b(?:BIG|SMALL)?SERIAL\b", sql, re.I))
    r.nulls_not_distinct = len(re.findall(r"\bNULLS\s+NOT\s+DISTINCT\b", sql, re.I))

    for m in re.finditer(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:CONCURRENTLY\s+)?"
                         r"(?:IF\s+NOT\s+EXISTS\s+)?\S+\s+ON\s+[^;]+;", sql, re.I):
        stmt = m.group(0)
        r.indexes += 1
        if re.search(r"\bWHERE\b", stmt, re.I):
            r.partial_indexes += 1
        paren = stmt[stmt.index("("):]
        if re.search(r"\(\s*\w+\s*\(", paren):  # function call inside column list
            r.expression_indexes += 1

    for m in re.finditer(r"\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?\"?(\w+)\"?", sql, re.I):
        if GENERIC_NAME.match(m.group(1)):
            r.generic_names.append(m.group(1))

    return r
