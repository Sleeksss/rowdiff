"""Terminal interface for Rowdiff."""

import argparse
import sys

from .core import DataError, Difference, compare


def display(value: str) -> str:
    if not value or not value.isprintable() or value != value.strip():
        return repr(value)
    return value


def report(diff: Difference, key: str):
    for identifier, cells in diff.changed.items():
        details = ", ".join(
            f"{display(c.column)}: {display(c.before)} → {display(c.after)}" for c in cells
        )
        yield f"Changed  {display(identifier)}  {details}"
    for label, records in [("Added", diff.added), ("Removed", diff.removed)]:
        for identifier, row in records.items():
            details = ", ".join(
                f"{display(name)}: {display(row[name])}" for name in sorted(row) if name != key
            )
            yield f"{label:<7}  {display(identifier)}" + (f"  {details}" if details else "")
    if diff.changed or diff.added or diff.removed:
        yield ""
    yield f"{len(diff.added)} added · {len(diff.removed)} removed · {len(diff.changed)} changed"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Compare two UTF-8 CSV files by a unique column.")
    parser.add_argument("before", metavar="OLD.csv")
    parser.add_argument("after", metavar="NEW.csv")
    parser.add_argument("--key", required=True, help="exact name of the unique key column")
    args = parser.parse_args(argv)
    try:
        diff = compare(args.before, args.after, key=args.key)
    except (OSError, DataError) as exc:
        print(f"rowdiff: {exc}", file=sys.stderr)
        return 2
    for line in report(diff, args.key):
        print(line)
    return 0
