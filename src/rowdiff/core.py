"""Keyed comparison of UTF-8 CSV files."""

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO


class DataError(ValueError):
    """The input cannot be compared unambiguously."""


@dataclass
class Table:
    columns: tuple[str, ...]
    rows: dict[str, dict[str, str]]


@dataclass
class CellChange:
    column: str
    before: str
    after: str


@dataclass
class Difference:
    added: dict[str, dict[str, str]]
    removed: dict[str, dict[str, str]]
    changed: dict[str, list[CellChange]]


def _read(stream: TextIO, source: Path, key: str) -> Table:
    reader = csv.reader(stream, strict=True)
    try:
        columns = tuple(next(reader, ()))
        if not columns or any(not name.strip() for name in columns):
            raise DataError(f"{source}: expected a header with nonblank column names")
        if len(set(columns)) != len(columns):
            raise DataError(f"{source}: duplicate column name in header")
        if key not in columns:
            raise DataError(f"{source}: key column {key!r} missing from header")

        key_index = columns.index(key)
        rows = {}
        first_lines = {}
        while True:
            start = reader.line_num + 1
            fields = next(reader, None)
            if fields is None:
                break
            if len(fields) != len(columns):
                raise DataError(
                    f"{source}:{start}: expected {len(columns)} fields, got {len(fields)}"
                )
            identifier = fields[key_index]
            if not identifier.strip():
                raise DataError(f"{source}:{start}: blank key in column {key!r}")
            if identifier in rows:
                raise DataError(
                    f"{source}:{start}: duplicate key {identifier!r} "
                    f"(first seen on line {first_lines[identifier]})"
                )
            rows[identifier] = dict(zip(columns, fields))
            first_lines[identifier] = start
    except csv.Error as exc:
        raise DataError(f"{source}:{reader.line_num}: {exc}") from exc
    return Table(columns, rows)


def _load(path: Path, key: str) -> Table:
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return _read(stream, path, key)
    except UnicodeDecodeError as exc:
        raise DataError(f"{path}: expected a UTF-8 CSV file") from exc


def compare(before: str | Path, after: str | Path, *, key: str) -> Difference:
    """Compare two CSV files; return records in key order and cells in column order."""
    old = _load(Path(before), key)
    new = _load(Path(after), key)
    old_columns, new_columns = set(old.columns), set(new.columns)
    if old_columns != new_columns:
        added = sorted(new_columns - old_columns)
        missing = sorted(old_columns - new_columns)
        raise DataError(f"columns differ: added {added!r}, missing {missing!r}")

    added_rows = {k: new.rows[k] for k in sorted(new.rows.keys() - old.rows.keys())}
    removed_rows = {k: old.rows[k] for k in sorted(old.rows.keys() - new.rows.keys())}
    changed = {}
    columns = sorted(old_columns - {key})
    for identifier in sorted(old.rows.keys() & new.rows.keys()):
        previous, current = old.rows[identifier], new.rows[identifier]
        cells = [
            CellChange(name, previous[name], current[name])
            for name in columns if previous[name] != current[name]
        ]
        if cells:
            changed[identifier] = cells
    return Difference(added_rows, removed_rows, changed)
