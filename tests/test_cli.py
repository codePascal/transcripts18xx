#!/usr/bin/env python
# -*- coding: utf-8 -*-
import unittest

from transcripts18xx import cli
from transcripts18xx.games import Games


class TestCli(unittest.TestCase):

    def test_parse_arguments(self):
        args = cli.parse_arguments(['G1830', 'transcript.txt'])
        self.assertEqual(Games.G1830, args.game)
        self.assertEqual('transcript.txt', str(args.transcript))
        self.assertFalse(args.skip_verify)
        self.assertFalse(args.debug)

    def test_parse_arguments_flags(self):
        args = cli.parse_arguments(
            ['G1889', 'transcript.txt', '--skip-verify', '--debug']
        )
        self.assertEqual(Games.G1889, args.game)
        self.assertTrue(args.skip_verify)
        self.assertTrue(args.debug)

    def test_parse_arguments_unknown_game(self):
        with self.assertRaises(SystemExit):
            cli.parse_arguments(['G9999', 'transcript.txt'])

    def test_entry_point(self):
        # The console script `trx` must point to a module inside the package.
        import tomllib
        from pathlib import Path
        pyproject = Path(__file__).parents[1].joinpath('pyproject.toml')
        with open(pyproject, 'rb') as f:
            scripts = tomllib.load(f)['tool']['poetry']['scripts']
        self.assertEqual('transcripts18xx.cli:main', scripts['trx'])


if __name__ == '__main__':
    unittest.main()
