# Rowdiff

Rowdiff compares two CSV files by a unique key column. If someone sorts the rows, moves a column, and corrects one value, the report shows the one correction. It runs locally with Python 3.10 or newer and uses only the standard library at runtime.

## Try the enrollment example

From a terminal with Git and Python installed:

```sh
git clone --branch v0.1.0 https://github.com/Sleeksss/rowdiff.git
cd rowdiff
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
rowdiff examples/enrollment-old.csv examples/enrollment-new.csv --key department
```

On Windows PowerShell, create the environment with `py -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1`.

```text
Changed  Economics  enrollment: 240 → 248
Added    Public Policy  enrollment: 85

1 added · 0 removed · 1 changed
```

The files contain fictional enrollment counts. Mathematics moves to a different row, and both columns move. Neither change affects the result.

## Compare your own files

Run `rowdiff old.csv new.csv --key id`, replacing `id` with the exact header of your identifier column. The [release page](https://github.com/Sleeksss/rowdiff/releases/tag/v0.1.0) also offers a standalone wheel for installation with pip.

- Supply comma-separated UTF-8 files with a header. Quoted commas, quoted newlines, and a leading UTF-8 byte-order mark are supported.
- Each key must be unique within its file. Blank keys and duplicate keys produce an error with the filename and physical line number. Changing a key appears as a removal and an addition.
- Row order and column order can change. Column names and cell values are case-sensitive and compared as text, including spaces and leading zeros.
- When columns differ, the comparison stops and reports the added and missing columns. Rows with the wrong number of fields also stop the comparison.
- The report lists changed, added, then removed records, sorted by key within each group. The summary counts records. A completed comparison exits with code 0, including when differences exist. Invalid input exits with code 2.
- Both tables are held in memory. This release supports one key column and Python's default CSV field size limit.

## Use from Python

```python
from rowdiff import compare

diff = compare("examples/enrollment-old.csv", "examples/enrollment-new.csv", key="department")
change = diff.changed["Economics"][0]
print(change.column, change.before, change.after)  # enrollment 240 248
```

Added and removed records map keys to full rows. Changed records map keys to lists of changed cells. Invalid data raises `rowdiff.DataError`. File access errors raise `OSError`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and tests. Rowdiff is available under the [MIT License](LICENSE).
