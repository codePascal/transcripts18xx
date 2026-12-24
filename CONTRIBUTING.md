Contributing
============

Thank you for your interest in contributing to transcripts18xx! This guide
explains how to propose a change and what a pull request needs to be merged.

Before you start: talk to us first
----------------------------------

**Please comment on an existing issue, or open a new one, before you start
working on a change.** Wait for a reply before opening a pull request.

This helps to:

* avoid duplicate work, e.g. when someone is already working on the issue,
* agree on the approach before you invest time,
* keep pull requests small and focused.

Issues that are assigned to someone are already being worked on. Pull requests
without prior discussion may be closed, even if they are well done.

Small fixes such as typos in the documentation are welcome without an issue.

Reporting bugs and requesting features
--------------------------------------

Use the [issue templates](https://github.com/codePascal/transcripts18xx/issues/new/choose).
For bugs, please include a minimal example to reproduce the problem, e.g. the
relevant lines of the transcript, the game type and the command you ran.
Please remove or replace player names you do not want to share.

Development setup
-----------------

Python 3.11 or newer and [Poetry](https://python-poetry.org/) are required.

```shell
git clone https://github.com/codePascal/transcripts18xx.git
cd transcripts18xx
poetry install
```

This installs the package with its development tools (pytest, coverage,
pylint and Sphinx) in the versions locked in `poetry.lock`.

Making a change
---------------

1. Fork the repository and create a branch from `main`.
2. Make your change and add or update tests for it.
3. Run the checks below.
4. Add an entry to `CHANGELOG.md` under `[unreleased]`, in the matching
   section (`Added`, `Changed`, `Removed` or `Fixed`), referencing the issue,
   e.g. `(#42)`. Entries within a section are not separated by empty lines.
5. Open a pull request against `main` and link the issue, e.g.
   `Fixes #42`.

### Checks

Run the tests:

```shell
poetry run pytest
```

Run the tests with a coverage report:

```shell
poetry run python run_all_tests.py --coverage
```

Lint the code; the score must be 10/10:

```shell
poetry run pylint transcripts18xx main.py --fail-under=10
```

If you changed the documentation, build it and check for warnings:

```shell
poetry run sphinx-build -W docs/source docs/build
```

Note that running the tests rewrites the parsed results in `tests/resources`.
Only commit changes there if your change is meant to alter the parser output.

### Updating dependencies

Dependencies are locked in `poetry.lock`. `requirements.txt` is exported from
it and used by CI, and `docs/requirements.txt` pins the documentation build on
Read the Docs. After changing `pyproject.toml` or updating the lock file,
regenerate `requirements.txt` and update `docs/requirements.txt` to match:

```shell
poetry lock --no-update
poetry export --without-hashes --without dev -f requirements.txt -o requirements.txt
```

With Poetry 2, use `poetry lock` instead of `poetry lock --no-update`, and
install the `poetry-plugin-export` plugin for `poetry export`. The
`poetry-auto-export` plugin configured in `pyproject.toml` does the export
automatically and adds a header with the hash of `poetry.lock`. CI compares the dependencies in both files and fails if they
differ. Dependabot pull requests that update only one of them need the same
fix before merging.

The development tools in CI (pytest, coverage, pylint) are installed in the
versions locked in `poetry.lock`.

### Pull request requirements

`main` is protected. A pull request can only be merged when:

* all CI checks pass: tests on Python 3.11 to 3.13 with the locked pandas
  version and with pandas 2, pylint with a score of 10, a check that
  `poetry.lock` and `requirements.txt` are up to date, and a check that the
  built package installs and runs `trx`,
* the branch is up to date with `main`.

Please keep the parser output unchanged unless the change is intended, and
describe any change in behaviour in the pull request.

Code style
----------

* Follow the existing style: [PEP 8](https://peps.python.org/pep-0008/),
  lines of preferably at most 79 characters (pylint allows up to 100), type
  hints and Google style docstrings for public classes and functions.
* Keep player names anonymized in all output, see `TranscriptParser`.

License
-------

By contributing, you agree that your contributions are licensed under the
[MIT License](LICENSE) of this project.
