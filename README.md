18xx Transcript Parser
======================

![docs](https://img.shields.io/readthedocs/transcripts18xx)
![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/codePascal/transcripts18xx/test_pytest.yml)
![GitHub Tag](https://img.shields.io/github/v/tag/codePascal/transcripts18xx)

A Python package to parse and process game transcripts
from [18xx.games](https://18xx.games/).
It produces structured data suitable for analysis, modeling and visualization.

For a more enriched documentation, visit the project documentation on
readthedocs
[transcripts18xx documentation](https://transcripts18xx.readthedocs.io/).

Installation
------------

Python library can be installed with `poetry`. Run the following command:

```shell
poetry add git+https://github.com/codePascal/transcripts18xx.git
```

Or use ssh instead of https:

```shell
poetry add git+ssh://git@github.com/codePascal/transcripts18xx.git
```

See the [poetry documentation](https://python-poetry.org/docs/cli/#add) for more
information.

It can also be installed with `pip`:

```shell
pip install git+https://github.com/codePascal/transcripts18xx.git
```

Python 3.11 or newer is required. pandas 2.2.3 and newer, including pandas 3,
is supported.

Parsing a transcript
--------------------

After installation, single transcripts can be parsed by calling the
script `trx` from the command line, e.g.:

```bash
trx G1830 1830_123456.txt --skip-verify
```

Run the following command to see command line options:

```bash
trx --help
```

The transcript filename must follow `<game>_<id>.txt` with a numeric id, e.g.
`1830_123456.txt`, as downloaded from 18xx.games. An additional suffix is
allowed, e.g. `1830_123456_copy.txt`. Without `--skip-verify`, the final state
is verified against a ground truth file `<game>_<id>_truth.json` in the same
directory.

Quick references
----------------

### Transcript parser

The core of the library is the `TranscriptParser` class.
It implements a transcript parser that takes the path to the transcript and the
game type as argument and generates a parsed transcript in CSV format and
complementing metadata in JSON format.

```pycon
>>> from pathlib import Path
>>> import transcripts18xx as trx
>>> transcript_path = Path('1830_123456.txt')
>>> game_type = trx.Games.G1830.select()
>>> parser = trx.TranscriptParser(transcript_path, game_type)
>>> parser.parse()
```

This will create two new files within the transcript directory:

```
transcript_directory
├── 1830_123456.txt
├── 1830_123456_final.csv       --> The parsed final transcript data
└── 1830_123456_metadata.json   --> The metadata of the game
```

`parse()` returns the metadata as well. Errors during parsing are not raised
but recorded in the metadata as `parse_result`, e.g.
`AttributeError: No players found`; on success it is `SUCCESS`.

### Transcript context

To handle multiple parsed transcripts, the `TranscriptContext` is implemented.
It implements a dataclass that contains the relevant metadata as well as paths
to the raw transcript, final data and metadata. Further, it can be used to load
metadata or dataframe of the record.

```pycon
>>> from pathlib import Path
>>> import transcripts18xx as trx
>>> transcript_path = Path('1830_123456.txt')
>>> trx_ctx = trx.TranscriptContext.from_raw(transcript_path)
```

Contributing
------------

Here are some ways you can contribute to this project:

* You can [open an issue](https://github.com/codePascal/transcripts18xx/issues)
  if you would like to request a feature or report a bug/error.
* If you found a bug, please illustrate it with a minimal [reprex](https://tidyverse.org/help/#reprex)
* If you would like to contribute code, **please comment on an issue or open a
  new one before you start**, so we can coordinate and avoid duplicate work.
  See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup, the checks
  and what a pull request needs to be merged.


