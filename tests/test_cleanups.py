#!/usr/bin/env python
# -*- coding: utf-8 -*-
import shutil
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path

import pandas as pd

from transcripts18xx import cli, transcript
from transcripts18xx.games import Game1830, Games
from transcripts18xx.pipe import parsing

from tests import context

REPO = Path(__file__).parents[1]


class TestPreprocessLine(unittest.TestCase):

    def setUp(self):
        self.gtp = parsing.GameTranscriptProcessor(Game1830())

    def test_timestamps(self):
        for line in ['[23:29] Al passes', '[9:05] Al passes',
                     '[23:29:10] Al passes', '[23:29]Al passes',
                     'Al passes']:
            with self.subTest(line=line):
                self.assertEqual('Al passes',
                                 self.gtp._preprocess_line(line))

    def test_other_brackets_are_kept(self):
        self.assertEqual('[note] Al passes',
                         self.gtp._preprocess_line('[note] Al passes'))

    def test_leading_hyphens(self):
        self.assertEqual(
            'Phase 2 --', self.gtp._preprocess_line(' -- Phase 2 --')
        )


class TestEvaluateLastState(unittest.TestCase):

    def evaluate(self, types: list[str], result: dict) -> dict:
        parser = transcript.TranscriptParser(Path('1830_1.txt'), Game1830())
        parser._df = pd.DataFrame({
            'type': types,
            'result': [str(result) if t == 'GameOver' else None
                       for t in types],
        })
        return parser._evaluate_last_state()

    def test_not_finished(self):
        state = self.evaluate(['Bid', 'Pass'], {})
        self.assertEqual('NotFinished', state['finished'])
        self.assertEqual('', state['winner'])

    def test_last_ending_before_game_over(self):
        types = ['Bid', 'PlayerGoesBankrupt', 'BankBroke', 'GameOver']
        state = self.evaluate(types, {'A': 10, 'B': 20})
        self.assertEqual('BankBroke', state['finished'])
        self.assertEqual('B', state['winner'])
        self.assertEqual({'A': 10, 'B': 20}, state['result'])

    def test_ending_after_game_over_is_ignored(self):
        types = ['BankBroke', 'GameOver', 'GameEndedManually']
        state = self.evaluate(types, {'A': 10})
        self.assertEqual('BankBroke', state['finished'])

    def test_tie_is_logged(self):
        with self.assertLogs('transcripts18xx.transcript', 'WARNING') as log:
            state = self.evaluate(['BankBroke', 'GameOver'],
                                  {'A': 20, 'B': 20, 'C': 5})
        self.assertEqual('A', state['winner'])
        self.assertIn("['A', 'B']", log.output[0])


class TestGamesArgparse(unittest.TestCase):

    def test_unknown_game_message(self):
        with self.assertRaisesRegex(ValueError, 'Unknown game `G9999`'):
            Games.argparse('G9999')

    def test_known_game(self):
        self.assertEqual(Games.G1889, Games.argparse('G1889'))


class TestCliLogFile(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        shutil.copy(context.transcript_1830(), self.dir)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args: str) -> None:
        # Run in a subprocess, the logging configuration is process wide.
        subprocess.run(
            [sys.executable, str(REPO.joinpath('main.py')), 'G1830',
             '1830_201210.txt', '--skip-verify', *args],
            cwd=self.dir, check=True, capture_output=True,
            env={'PYTHONPATH': str(REPO)}
        )

    def test_parse_log_file_argument(self):
        args = cli.parse_arguments(['G1830', 't.txt', '--log-file', 'x.log'])
        self.assertEqual(Path('x.log'), args.log_file)
        self.assertIsNone(cli.parse_arguments(['G1830', 't.txt']).log_file)

    def test_no_log_file_by_default(self):
        self.run_cli()
        self.assertFalse(self.dir.joinpath('main.log').exists())
        self.assertTrue(self.dir.joinpath('1830_201210_final.csv').exists())

    def test_log_file(self):
        self.run_cli('--log-file', 'parse.log', '--debug')
        log = self.dir.joinpath('parse.log').read_text(encoding='utf-8')
        self.assertIn('Game transcript parsed', log)
        self.assertFalse(self.dir.joinpath('main.log').exists())


if __name__ == '__main__':
    unittest.main()
