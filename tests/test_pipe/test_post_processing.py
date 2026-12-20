#!/usr/bin/env python
# -*- coding: utf-8 -*-
import unittest

import numpy as np
import pandas as pd

from transcripts18xx.pipe import parsing
from transcripts18xx.games import Game1830


def _steps(rows: list[dict], index=None) -> pd.DataFrame:
    # Minimal parsed transcript as produced by the GameTranscriptProcessor.
    df = pd.DataFrame(rows, index=index)
    df['line'] = ''
    return df


class TestTranscriptPostProcessorIndex(unittest.TestCase):

    def setUp(self):
        self.rows = [
            {'type': 'Bid', 'parent': 'Action', 'id': 0, 'player': 'A',
             'amount': 10, 'phase': '2'},
            {'type': 'OperatingRound', 'parent': 'Event', 'id': 1,
             'sequence': 'OR 1.1'},
            {'type': 'Contribute', 'parent': 'Action', 'id': 2,
             'player': 'A', 'amount': 50},
            {'type': 'BuyTrain', 'parent': 'Action', 'id': 3,
             'entity': 'PRR', 'train': '2', 'amount': 80},
        ]

    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        return parsing.TranscriptPostProcessor(df, Game1830()).process()

    def test_default_index(self):
        df = self.process(_steps(self.rows))
        self.assertEqual('ISR 1', df.sequence.iloc[0])
        self.assertEqual('PRR', df.company.iloc[2])

    def test_non_default_index(self):
        # Same result with an index that does not start at 0.
        index = [10, 11, 12, 13]
        df = self.process(_steps(self.rows, index=index))
        self.assertEqual(['ISR 1', 'OR 1.1', 'OR 1.1', 'OR 1.1'],
                         df.sequence.tolist())
        self.assertEqual('PRR', df.company.iloc[2])
        self.assertTrue(pd.isna(df.company.iloc[0]))

    def test_unordered_index(self):
        index = [3, 2, 1, 0]
        df = self.process(_steps(self.rows, index=index))
        self.assertEqual('ISR 1', df.sequence.iloc[0])
        self.assertEqual('PRR', df.company.iloc[2])

    def test_contribution_last_step(self):
        with self.assertRaisesRegex(ValueError, 'no step follows'):
            self.process(_steps(self.rows[:3]))

    def test_contribution_not_followed_by_train(self):
        rows = self.rows[:3] + [
            {'type': 'Pass', 'parent': 'Action', 'id': 3, 'entity': 'PRR'}
        ]
        with self.assertRaisesRegex(ValueError, 'Can not set target'):
            self.process(_steps(rows))

    def test_amounts_are_float(self):
        df = self.process(_steps(self.rows))
        self.assertEqual(np.float64, df.amount.dtype)


if __name__ == '__main__':
    unittest.main()


class TestMapEntity(unittest.TestCase):

    def test_entity_mapped_to_company_or_player(self):
        rows = [
            {'type': 'Pass', 'parent': 'Action', 'id': 0, 'entity': 'PRR'},
            {'type': 'Pass', 'parent': 'Action', 'id': 1, 'entity': 'Bob'},
            {'type': 'Bid', 'parent': 'Action', 'id': 2, 'player': 'Al',
             'amount': 10},
            {'type': 'Pass', 'parent': 'Action', 'id': 3, 'entity': 'B&O',
             'player': 'Al'},
        ]
        df = parsing.TranscriptPostProcessor(
            _steps(rows), Game1830()
        ).process()
        self.assertNotIn('entity', df.columns)
        self.assertEqual(['PRR', None, None, 'B&O'],
                         [None if pd.isna(v) else v for v in df.company])
        self.assertEqual([None, 'Bob', 'Al', 'Al'],
                         [None if pd.isna(v) else v for v in df.player])
