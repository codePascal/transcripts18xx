#!/usr/bin/env python
# -*- coding: utf-8 -*-
import tempfile
import unittest
import unittest.mock

from pathlib import Path

from transcripts18xx.engine import engine
from transcripts18xx.pipe import parsing
from transcripts18xx.games import Game1830

AMBIGUOUS = 'Alice does something ambiguous'


class TestAmbiguousLines(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.transcript = Path(self.tmp.name).joinpath('1830_1.txt')
        self.transcript.write_text(
            'Alice bids $165 for Camden & Amboy\n'
            f'{AMBIGUOUS}\n'
            'Bob bids $75 for Delaware & Hudson\n',
            encoding='utf-8'
        )
        original_run = engine.LineParser.run

        def run(parser, line):
            if line.strip() == AMBIGUOUS:
                raise engine.AmbiguousMatchError(
                    line, [{'type': 'Bid'}, {'type': 'Pass'}]
                )
            return original_run(parser, line)

        self.patch = unittest.mock.patch.object(
            engine.LineParser, 'run', autospec=True, side_effect=run
        )
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_ambiguous_line_is_collected_and_parsing_continues(self):
        gtp = parsing.GameTranscriptProcessor(Game1830())
        with self.assertLogs('transcripts18xx.pipe.parsing', 'WARNING') as log:
            df = gtp.parse_transcript(self.transcript)
        self.assertEqual(['Alice', 'Bob'], df.player.tolist())
        self.assertEqual([AMBIGUOUS], gtp.ambiguous_lines())
        self.assertEqual([], gtp.unprocessed_lines())
        self.assertIn("['Bid', 'Pass']", log.output[0])

    def test_strict_raises(self):
        gtp = parsing.GameTranscriptProcessor(Game1830(), strict=True)
        with self.assertRaises(engine.AmbiguousMatchError) as e:
            gtp.parse_transcript(self.transcript)
        self.assertEqual(AMBIGUOUS, e.exception.line.strip())
        self.assertEqual(2, len(e.exception.matches))

    def test_ambiguous_lines_reset_per_parse(self):
        gtp = parsing.GameTranscriptProcessor(Game1830())
        with self.assertLogs('transcripts18xx.pipe.parsing', 'WARNING'):
            gtp.parse_transcript(self.transcript)
            gtp.parse_transcript(self.transcript)
        self.assertEqual([AMBIGUOUS], gtp.ambiguous_lines())


class TestAmbiguousMatchError(unittest.TestCase):

    def test_is_value_error(self):
        self.assertTrue(issubclass(engine.AmbiguousMatchError, ValueError))

    def test_line_parser_select_raises(self):
        with self.assertRaises(engine.AmbiguousMatchError) as e:
            engine.LineParser._select([{'a': 1}, None, {'b': 2}], 'line')
        self.assertEqual('line', e.exception.line)
        self.assertEqual([{'a': 1}, {'b': 2}], e.exception.matches)


if __name__ == '__main__':
    unittest.main()
