# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres
to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [unreleased] - yyyy-mm-dd

### Added

### Changed

### Removed

### Fixed

## [4.1.0] - 2026-12-24

### Added

- `CONTRIBUTING.md` and a pull request template. Changes should be discussed
  in an issue before opening a pull request.
- `SECURITY.md` with the supported versions and how to report a vulnerability
  privately (#34).
- Dependabot version updates for the Python dependencies and GitHub Actions
  (#32).
- `ambiguous_lines` field in the metadata. Lines that match multiple steps
  are logged as a warning and collected there instead of aborting the parse.
  `GameTranscriptProcessor(game, strict=True)` keeps the old behaviour and
  raises the new `AmbiguousMatchError`, a subclass of `ValueError` (#13).

### Changed

- CI runs once per pull request instead of twice: pushes only trigger it on
  `main`.
- Updated all dependencies to their latest versions that support Python
  3.11, including pandas 3.1, pytest 9, pylint 4, Sphinx 9 and myst-parser 5.
  The locked pandas version is now 3; CI tests the locked versions and the
  latest pandas 2. The parsed output is unchanged.
- CI installs pytest, coverage and pylint in the versions locked in
  `poetry.lock`, and checks that `poetry.lock` and `requirements.txt` are up
  to date.
- Dependabot groups all updates of an ecosystem into one monthly pull
  request, and security updates into one more.
- CI: GitHub Actions are pinned to full commit SHAs (#35).
- `trx` no longer writes `main.log` to the working directory. Use the new
  `--log-file FILE` option to also write the log to a file (#20).
- Faster line matching: the engine steps are instantiated once per
  `LineParser` instead of once per line and step (#16).
- Faster game state generation: the states are collected as dicts and the
  DataFrame is built once, and the entity mapping is vectorized. Parsing the
  reference transcripts is about 4x faster overall (#17).
- New `flat()` methods on the states and `GameState` return the flattened
  state as a dict. `flatten()` and `view()` still return a `pd.Series` (#17).
- Code quality: `EngineStep.type` and `parent` default to `None` instead of
  a `typing.Type` object, `States.as_dict` copies the state attributes
  instead of round-tripping them through `repr()`, and the remaining pylint
  messages are resolved or explicitly justified (#18).
- README and installation docs: install URLs in the standard form
  (`git+https://github.com/...`), which also works with pip, a pip install
  command, the supported Python and pandas versions, the transcript filename
  convention and the missing `Path` import in the examples (#19).
- Small cleanups: the game ending is the last ending step before the game
  over; a tie for the win is logged; timestamps are only stripped if they
  match `[hh:mm]`; `Games.argparse` explains unknown games; stale TODO and
  misleading comments removed (#20).
- CI runs on pushes and pull requests, tests Python 3.11 to 3.13 with the
  locked pandas and pandas 3, reports coverage, runs pylint and checks that
  the installed wheel's `trx` command parses a transcript (#11).
- Moved the command line interface from `main.py` into the package
  (`transcripts18xx.cli`). `main.py` remains as a thin wrapper.
- Supports pandas 3: the dependency constraint is widened to
  `pandas >=2.2.3,<4`. The parsed output is identical with pandas 2 and 3.
  Note that with pandas 3, missing values in text columns of the in-memory
  DataFrame are `NaN` instead of `None` (#10).

### Fixed

- The `trx` console script failed with `ModuleNotFoundError` when the package
  was installed, because `main.py` was not part of the package (#5).
- Player anonymization replaced substrings, corrupting keys, values and
  columns when a player name was part of another player name, a company name
  or an anonymized name (e.g. `Al` and `Alice`, or a player named `B`).
  Names are now only replaced on exact matches, in a single pass (#6).
- `TranscriptParser.parse` now raises `FileNotFoundError` for a missing
  transcript before writing any output. Previously the check never triggered,
  a metadata file was written and `parse_result` was set to `2` (#7).
- Parsing errors are now logged with their traceback and recorded in the
  metadata as `<ErrorType>: <message>`. Previously only `e.args[0]` was
  stored (e.g. an errno), and an exception without arguments crashed the
  error handler with an `IndexError` (#8).
- Transcript filenames with additional underscores, e.g.
  `1830_201210_copy.txt`, are now accepted. Other invalid filenames raise a
  `ValueError` that describes the expected format `<game>_<id>[_<suffix>]`
  instead of an unpacking error (#9).
- Player names were not anonymized in text columns with pandas 3, because
  these use the `str` dtype instead of `object` (#10).
- Post-processing used index labels as positions, so it relied on a default
  index, and a contribution in the last step raised an `IndexError`. It now
  uses positions and raises a descriptive `ValueError` (#12).
- The engine for a step type shared by several engine steps depended on the
  order of `__subclasses__()`. It is now the common base class of these
  steps, resolved once per `StepMapper`, and inconsistent definitions raise a
  `TypeError` (#14).
- `GameTranscriptProcessor` did not reset the skipped lines between parses,
  and `States.get` raised `StopIteration` for an unknown name instead of a
  `KeyError` (#15).

## [4.0.2] - 2025-11-10

### Added

- The base classes for 18xx games (18xx, 1830, 1889) are now directly accessible
  using the import of the package.

### Changed

- Polished the documentation and updated README.

## [4.0.1] - 2025-11-09

### Added

- GitHub workflow to run tests upon push
- Issue templates for bug reports and feature requests.
- readthedocs configuration file and requirements.

## [4.0.0] - 2025-10-28

### Added

- Detection for decrease of minimum bid during auction.
- Detection for declining placing a token (1830: Delaware & Hudson)
- The parse result or error received during parsing is written to the metadata.
- The metadata will be written in any case: Function added to verify validity
  of the record.
- Functions to retrieve relevant data from metadata, e.g., number of players,
  game ending, parse and verification results.
- Entry point for package with user accessible modules.
- Transcript context that contains relevant data about parsed transcript.
- Column `major_round` depicting major stock and operating rounds.
- Poetry script called `trx` to have main script available after installation.

### Removed

- Public functions to access metadata information. Moved to transcript context.

## [3.0.0] - 2025-09-14

### Added

- Detection of games manually ended by player.
- Post-processing of transcript adds expected columns before running pipe.
- Detection of private exchange of player for shares from company.
- Support for game Shikoku 1889.
- Games with different currency now supported: Game currency is replaced in
  transcript lines with default currency ($).
- Detection of master modes, consent confirmations and date entries, these will
  be detected but not added to the final result.

### Changed

- Start capital of Games18xx denote starting capital of each player and not the
  sum that is divided.

### Fixed

- Regex pattern for GameOver: Detects everything up to the next comma (including
  spaces, hyphens, special letters, etc.)
- Missing columns are added in post-processing step.
- State verification of player values in game state and transcript result.
- Regex pattern for PlayerGoesBankrupt: Detect special characters as well.
- Sold shares when bankrupt do not add up to a players cash.
- If game over was found, game ending must be from a known list.

## [2.0.0] - 2025-06-09

### Added

- Function to retrieve game name from game enum, e.g., `G1830` -> `1830`.
- Functions to retrieve transcript identifier and ID from filename.

### Changed

- Made package `pipe` consisting of parsing and verification module.
- Parsed result expands the player and company states, including shares and
  train dictionaries
- Private dicts in parsed result are dumped to a json string.
- Invoking parse function will save the results and run minimal verification in
  any case.
- Full verification can be invoked as standalone.
- Metadata includes now final state, game ending, result and winner, unprocessed
  lines during parsing, and verification result of player values.

### Removed

- Option to flatten the result: Parsed result flattens the states now.
- Option to serialize the result.

### Fixed

- Initialization of the company game states: Takes the listed companies of the
  base game instead of companies from the transcript. This way, companies not
  floated during the game will show up as well.

## [1.0.0] - 2025-05-21

### Added

- First version of transcripts18xx.



