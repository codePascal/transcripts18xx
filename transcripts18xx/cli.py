#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Command line interface to parse and process a game transcript from 18xx.games.

Features
--------
* Parses a transcript file for a specified 18xx game (e.g. 1830, 1889).
* Optionally runs full verification of the final game state based on a ground
truth file.

Usage
-----
$ trx G1830 transcript.txt [--skip-verify] [--log-file FILE] [--debug]

Args
----
* game              The game identifier used to select game rules.
* transcript        Path to the text file containing the transcript.
* --skip-verify     Skips final game state verification.
* --log-file        Also write the log to this file.
* --debug           Enable debug output in logger.
"""
import argparse
import json
import logging

from pathlib import Path

from . import games
from .transcript import TranscriptParser, full_verification


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    """Parses the command line arguments.

    Args:
        argv: The arguments to parse. Defaults to `sys.argv[1:]` if None.

    Returns:
        The parsed arguments.
    """
    parser = argparse.ArgumentParser(
        description='Process a game transcript from 18xx.games'
    )
    parser.add_argument(
        'game',
        type=games.Games.argparse,
        choices=games.Games,
        help='Game type of transcript, e.g. G1830',
    )
    parser.add_argument(
        'transcript',
        type=Path,
        help='Path to the game transcript'
    )
    parser.add_argument(
        '--skip-verify',
        action='store_true',
        help='Skip the verification of the final state'
    )
    parser.add_argument(
        '--log-file',
        type=Path,
        default=None,
        help='Also write the log to this file (overwritten)'
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug output of logger'
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Runs the transcript parser from the command line.

    Args:
        argv: The arguments to parse. Defaults to `sys.argv[1:]` if None.
    """
    args = parse_arguments(argv)

    level = logging.INFO
    if args.debug:
        level = logging.DEBUG
    handlers = [logging.StreamHandler()]
    if args.log_file is not None:
        handlers.append(logging.FileHandler(args.log_file, mode='w'))
    logging.basicConfig(
        level=level,
        format='%(asctime)s [%(threadName)s] %(levelname)s: %(message)s',
        handlers=handlers
    )

    game = args.game.select()
    parser = TranscriptParser(args.transcript, game)
    result = parser.parse()
    print(json.dumps(result, indent=2))
    if not args.skip_verify:
        full_verification(args.transcript)


if __name__ == '__main__':
    main()
