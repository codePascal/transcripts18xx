#!/usr/bin/env python
# -*- coding: utf-8 -*-
import tempfile
import unittest

from pathlib import Path

from transcripts18xx.pipe import parsing
from transcripts18xx.games import Game1830


class TestGameTranscriptProcessorReuse(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.transcript = Path(self.tmp.name).joinpath('1830_1.txt')
        self.transcript.write_text(
            '-- 2025-01-01 --\n'
            'Alice bids $165 for Camden & Amboy\n'
            'this line matches no step\n',
            encoding='utf-8'
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_line_collections_reset_per_parse(self):
        gtp = parsing.GameTranscriptProcessor(Game1830())
        gtp.parse_transcript(self.transcript)
        self.assertEqual(['2025-01-01 --'], gtp.skipped_lines())
        self.assertEqual(['this line matches no step'],
                         gtp.unprocessed_lines())

        gtp.parse_transcript(self.transcript)
        self.assertEqual(['2025-01-01 --'], gtp.skipped_lines())
        self.assertEqual(['this line matches no step'],
                         gtp.unprocessed_lines())


if __name__ == '__main__':
    unittest.main()
