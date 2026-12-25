# Contributing to Rowdiff

Clone the default branch, create a Python 3.10+ virtual environment, then run:

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

For a bug report, include two small fictional CSV files, the key column, the command, and the expected output. For a feature proposal, describe a comparison that is difficult to perform today. Open an issue to discuss changes to matching rules or output formats.

For a pull request, keep comparison behavior in `src/rowdiff/core.py` and terminal output in `src/rowdiff/cli.py`. Include a test for the behavior you changed. The tests run on Linux and Windows in GitHub Actions.
