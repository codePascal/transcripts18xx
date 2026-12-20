"""The line pre-processing of the transcript parser."""

from transcripts18xx.pipe.parsing import GameTranscriptProcessor


def processor() -> GameTranscriptProcessor:
    # Only the two currency attributes are used by _preprocess_line.
    instance = object.__new__(GameTranscriptProcessor)
    instance._default_currency = '$'
    instance._game_currency = '$'
    return instance


def test_a_timestamp_of_any_width_is_cut():
    preprocess = processor()._preprocess_line
    assert preprocess('[9:05] Alice passes') == 'Alice passes'
    assert preprocess('[10:05] Alice passes') == 'Alice passes'
    assert preprocess('[10:05:33] Alice passes') == 'Alice passes'


def test_a_line_without_a_timestamp_is_kept():
    preprocess = processor()._preprocess_line
    assert preprocess('Alice passes') == 'Alice passes'
    assert preprocess('  Alice passes') == 'Alice passes'
    assert preprocess('-- Alice passes') == 'Alice passes'
