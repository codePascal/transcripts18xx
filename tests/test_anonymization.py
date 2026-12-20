#!/usr/bin/env python
# -*- coding: utf-8 -*-
import re
import shutil
import tempfile
import unittest

from pathlib import Path

import pandas as pd

from transcripts18xx import transcript
from transcripts18xx.games import Game1830

from tests import context


class TestReplace(unittest.TestCase):

    def setUp(self):
        self.mapping = {'Al': 'player1', 'Alice': 'player2'}

    def test_dict_keys_and_values_exact(self):
        obj = {'Alice': 5, 'Al': 3, 'winner': 'Alice', 'Alan': 'Al'}
        expected = {
            'player2': 5, 'player1': 3, 'winner': 'player2', 'Alan': 'player1'
        }
        self.assertEqual(expected, transcript._replace(obj, self.mapping))

    def test_nested_and_list(self):
        obj = {'players': {'Al': {'name': 'Al'}}, 'list': ['Alice', 'Alx', 1]}
        expected = {
            'players': {'player1': {'name': 'player1'}},
            'list': ['player2', 'Alx', 1]
        }
        self.assertEqual(expected, transcript._replace(obj, self.mapping))

    def test_no_chained_replacement(self):
        # A player literally named like an anonymized name must not be
        # replaced twice.
        mapping = {'player2': 'player1', 'Bob': 'player2'}
        obj = {'player2': 1, 'Bob': 2}
        expected = {'player1': 1, 'player2': 2}
        self.assertEqual(expected, transcript._replace(obj, mapping))

    def test_dataframe_values_exact(self):
        df = pd.DataFrame({'player': ['Al', 'Alice', 'Alan', None],
                           'amount': [1.0, 2.0, 3.0, 4.0]})
        result = transcript._replace(df, self.mapping)
        self.assertEqual(['player1', 'player2', 'Alan'],
                         result.player.tolist()[:3])
        self.assertTrue(pd.isna(result.player.iloc[3]))
        self.assertEqual([1.0, 2.0, 3.0, 4.0], result.amount.tolist())
        # Input is not modified.
        self.assertEqual('Al', df.player[0])


    def test_dataframe_string_dtype(self):
        # pandas 3 stores text in `str` columns instead of `object`.
        df = pd.DataFrame({'player': pd.Series(['Al', 'Alice', None],
                                               dtype='string')})
        result = transcript._replace(df, self.mapping)
        self.assertEqual(['player1', 'player2'], result.player.tolist()[:2])
        self.assertTrue(pd.isna(result.player.iloc[2]))


class TestRenamePlayerColumn(unittest.TestCase):

    def setUp(self):
        self.mapping = {'B': 'player1', 'Al': 'player2', 'Al_x': 'player3'}
        self.suffixes = transcript._player_state_suffixes(Game1830())

    def rename(self, column):
        return transcript._rename_player_column(
            column, self.mapping, self.suffixes
        )

    def test_player_columns(self):
        self.assertEqual('player1_cash', self.rename('B_cash'))
        self.assertEqual('player2_shares_B&M', self.rename('Al_shares_B&M'))
        self.assertEqual('player3_value', self.rename('Al_x_value'))

    def test_company_columns_untouched(self):
        self.assertEqual('B&M_cash', self.rename('B&M_cash'))
        self.assertEqual('B&O_president', self.rename('B&O_president'))

    def test_other_columns_untouched(self):
        self.assertEqual('player', self.rename('player'))
        self.assertEqual('Al_unknown', self.rename('Al_unknown'))

    def test_suffixes(self):
        expected = {'cash', 'privates', 'value', 'priority_deal'} | {
            f'shares_{c}' for c in Game1830().companies
        }
        self.assertEqual(expected, self.suffixes)


class TestAnonymizationOverlappingNames(unittest.TestCase):
    """Parse the 1830 transcript with player names that are substrings of
    each other, of company names and of anonymized names. The result must be
    identical to the parse with the original names."""

    names = {
        'mpcoyne': 'Al',
        'riverfiend': 'Alice',
        'leesin': 'B',
        'mpakfm': 'player1',
    }

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = Path(tempfile.mkdtemp())
        reference = cls.tmp.joinpath('1830_1.txt')
        renamed = cls.tmp.joinpath('1830_2.txt')
        shutil.copy(context.transcript_1830(), reference)
        text = context.transcript_1830().read_text(encoding='utf-8')
        pattern = re.compile(r'\b(' + '|'.join(cls.names) + r')\b')
        renamed.write_text(
            pattern.sub(lambda m: cls.names[m.group(1)], text),
            encoding='utf-8'
        )

        cls.ref_meta = transcript.TranscriptParser(
            reference, Game1830()
        ).parse()
        cls.meta = transcript.TranscriptParser(renamed, Game1830()).parse()
        cls.ref_df = pd.read_csv(transcript._dataframe_path(reference))
        cls.df = pd.read_csv(transcript._dataframe_path(renamed))

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp)

    def test_parse_success(self):
        self.assertEqual('SUCCESS', self.meta['parse_result'])

    def test_mapping(self):
        expected = {
            'Al': 'player1', 'Alice': 'player2', 'B': 'player3',
            'player1': 'player4'
        }
        self.assertEqual(expected, self.meta['mapping'])

    def test_dataframe_identical(self):
        pd.testing.assert_frame_equal(self.ref_df, self.df)

    def test_metadata_identical(self):
        ignore = {'id', 'mapping', 'unprocessed_lines'}
        for key in set(self.ref_meta) | set(self.meta):
            if key in ignore:
                continue
            self.assertEqual(self.ref_meta[key], self.meta[key], key)


if __name__ == '__main__':
    unittest.main()
