#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Game transcript parser algorithm

Module implements classes that build the algorithm to parse a transcript from
18xx.games and map the current game state to each line. The algorithm consist
of a parser to handle the raw transcript, a processor that cleans and
post-processes the transcript and a mapper for the game state.
"""
import re
import logging

from pathlib import Path

import numpy as np
import pandas as pd

from ..games import Game18xx
from ..engine import engine
from ..engine.steps.step import StepType

logger = logging.getLogger(__name__)

# Timestamp at the start of a transcript line, e.g. `[23:29]`.
_TIMESTAMP = re.compile(r'^\[\d{1,2}:\d{2}(?::\d{2})?\]')


class GameTranscriptProcessor:
    """GameTranscriptProcessor

    Class to process and parse game transcripts. The class invokes a line parser
    that checks the lines against all step engines and finds the hopefully
    unique match. Lines that were not matched are logged and collected. Lines
    that matched multiple steps are logged and collected as well, unless
    `strict` is set, in which case parsing is aborted. The parsed lines are
    combined in a pandas Dataframe.

    Attributes:
        _engine: The line parser engine.
        _unprocessed_lines: The lines that could not be matched.
        _skipped_lines: The lines that were skipped by rules.
        _ambiguous_lines: The lines that matched multiple steps.
        _strict: Whether to abort on lines that matched multiple steps.
        _default_currency: The currency on which the parsing is set up with.
            If the currency differs, the currency sign will be replaced in the
            transcript lines.
        _game_currency: The currency used in the 18xx game variant.

    Args:
        game: The 18xx game variant to parse.
        strict: If True, raise `engine.AmbiguousMatchError` if a line matches
            multiple steps. Otherwise, the line is logged and collected.
    """

    def __init__(self, game: Game18xx, strict: bool = False):
        self._engine = engine.LineParser()
        self._unprocessed_lines = []
        self._skipped_lines = []
        self._ambiguous_lines = []
        self._strict = strict

        self._default_currency = '$'
        self._game_currency = game.currency

    def _process_line(self, idx: int, line: str, data: list) -> None:
        # Process the line with the engine.
        line = self._preprocess_line(line)
        try:
            parsed_data = self._engine.run(line)
        except engine.AmbiguousMatchError as e:
            if self._strict:
                raise
            types = [m.get('type') for m in e.matches]
            logger.warning('Ambiguous match %s: %s', types, line.strip())
            self._ambiguous_lines.append(line.strip())
            return
        if parsed_data:
            if self._process_match(idx, line, parsed_data):
                data.append(parsed_data)
            else:
                logger.debug('Skipped by rule: %s', line.strip())
                self._skipped_lines.append(line.strip())
        else:
            logger.debug('Unprocessed: %s', line.strip())
            self._unprocessed_lines.append(line.strip())

    @staticmethod
    def _process_match(idx: int, line: str, match: dict) -> bool:
        # Process the match of the engine.
        match['id'] = idx
        match['line'] = line
        skip_types = [
            StepType.ConfirmedConsent.name,
            StepType.MasterMode.name,
            StepType.DateEntry.name
        ]
        return match['type'] not in skip_types

    def _preprocess_line(self, line: str) -> str:
        # Sometimes there is a timestamp [hh:mm], cut it.
        line = _TIMESTAMP.sub('', line, count=1)
        line = line.lstrip()

        # Sometime two leading hyphen exist, cut it.
        # Why hyphens are added is up to now unknown...
        if line.startswith('--'):
            line = line[2:]
        line = line.lstrip()

        # Replace the currency to default
        if self._game_currency != self._default_currency:
            line = line.replace(self._game_currency, self._default_currency)

        return line

    @staticmethod
    def _read_transcript(transcript: Path) -> list[str]:
        # Read the raw game transcript.
        with open(transcript, 'r', encoding='utf-8') as file:
            lines = file.readlines()
        return lines

    def parse_transcript(self, transcript: Path) -> pd.DataFrame:
        """Reads and extracts actions and events from the game transcript.

        Args:
            transcript: The filepath to the transcript.

        Returns:
            The parsed transcript as pandas Dataframe.
        """
        data = []
        self._unprocessed_lines = []
        self._skipped_lines = []
        self._ambiguous_lines = []
        for i, line in enumerate(self._read_transcript(transcript)):
            self._process_line(i, line, data)
        return pd.DataFrame(data)

    def unprocessed_lines(self) -> list[str]:
        """Makes the unprocessed lines available.

        Returns:
            The lines that could not be matched as list.
        """
        return self._unprocessed_lines

    def ambiguous_lines(self) -> list[str]:
        """Makes the lines that matched multiple steps available.

        Returns:
            The lines that matched multiple steps and were not processed.
        """
        return self._ambiguous_lines

    def skipped_lines(self) -> list[str]:
        """Makes the skipped lines available.

        Returns:
            The lines that were skipped by rules.
        """
        return self._skipped_lines


class TranscriptPostProcessor:
    """TranscriptPostProcessor

    Class to post-process and clean parsed game transcripts. The class fills up
    the phase and round keys which are valid until the next key arrives. It
    further maps and renders columns which require the game context, given by
    the type of game and the whole parsed transcript.

    Attributes:
        _df: The parsed transcript.
        _game: The underlying 18xx game.
        _required_columns: Required columns for post-processing.

    Args:
        df: The parsed transcript.
        game: The underlying 18xx game.
    """

    def __init__(self, df: pd.DataFrame, game: Game18xx):
        self._df = df
        self._game = game

        self._required_columns = [
            'phase', 'type', 'parent', 'id', 'player', 'amount', 'private',
            'entity', 'source', 'percentage', 'company', 'share_price',
            'sequence', 'location', 'tile', 'rotation', 'direction', 'train',
            'route', 'per_share', 'old_train', 'new_train'
        ]

    def _add_missing_columns(self):
        missing_columns = set(self._required_columns) - (set(self._df.columns))
        self._df = self._df.reindex(
            columns=self._df.columns.union(missing_columns),
            fill_value=np.nan
        )

    def _map_phase(self):
        # Populates phase with forward propagation.
        self._df.phase = self._df.phase.ffill()

    def _map_rounds(self):
        # Populates rounds with forward propagation.
        if self._df.empty:
            return
        if pd.isna(self._df.sequence.iloc[0]):
            # Retrieves the initial round identifier from the game.
            self._df.sequence = self._df.sequence.astype(object)
            col = self._df.columns.get_loc('sequence')
            self._df.iloc[0, col] = self._game.initial_round
        self._df.sequence = self._df.sequence.ffill()

    def _map_major_round(self):
        # Map major round, e.g., OR 3.1 --> 3.
        self._df['major_round'] = self._df.sequence.apply(
            lambda x: x.split('.')[0]
        )

    def _remove_transcript_lines(self):
        # Removes the lines from the transcript.
        self._df = self._df.drop(columns='line')

    def _map_entity(self):
        # Maps the entity to the company column if it is a company of the
        # game, otherwise to the player column.
        entity = self._df.entity
        is_company = entity.isin(self._game.companies)
        is_player = entity.notna() & ~is_company
        self._df['company'] = entity.where(is_company, self._df.company)
        self._df['player'] = entity.where(is_player, self._df.player)
        self._df = self._df.drop(columns='entity')

    def _clean_locations(self):
        # Removes the location name from the location identifier.
        self._df.location = self._df.location.apply(self.clean_brackets)

    def _clean_companies(self):
        # Removes the location name from the location identifier.
        self._df.company = self._df.company.apply(self.clean_brackets)

    def _map_dtypes(self) -> None:
        self._df.amount = self._df.amount.astype(float)
        self._df.percentage = self._df.percentage.astype(float)
        self._df.share_price = self._df.share_price.astype(float)
        self._df.per_share = self._df.per_share.astype(float)

    def _set_contribute_target(self) -> None:
        # Maps the company receiving a contribution, which is the company
        # buying a train in the next step. Uses positions, not index labels.
        types = self._df['type']
        col = self._df.columns.get_loc('company')
        positions = np.flatnonzero(types == StepType.Contribute.name)
        for pos in positions:
            if pos + 1 >= len(self._df):
                raise ValueError(
                    'Can not set target for contribution: no step follows '
                    f'the contribution:\n{self._df.iloc[pos].to_string()}'
                )
            if types.iloc[pos + 1] != StepType.BuyTrain.name:
                raise ValueError(
                    f'Can not set target for contribution: '
                    f'{self._df.iloc[pos + 1].to_string()}'
                )
            self._df.iloc[pos, col] = self._df.iloc[pos + 1, col]

    def process(self) -> pd.DataFrame:
        """Processes and cleans the parsed transcript.

        Returns:
            The processed transcript data and the player mapping.
        """
        self._add_missing_columns()
        self._map_phase()
        self._map_rounds()
        self._map_major_round()
        self._remove_transcript_lines()
        self._map_entity()
        self._clean_locations()
        self._clean_companies()
        self._map_dtypes()
        self._set_contribute_target()
        return self._df

    @staticmethod
    def clean_brackets(bracket_string: str) -> str:
        """Removes the additional information from a string.

        Additional information is stored in brackets after the key string.
        E.g., in locations `E19 (Albany)` or in company names `C&O (D&H)`.

        Args:
            bracket_string: The string which can contain brackets.

        Returns:
            The key data from the string without the data in brackets.
        """
        if pd.isna(bracket_string):
            return bracket_string
        pattern = re.compile(r'(.*?) \(.*?\)')
        match = pattern.search(bracket_string)
        if match:
            return match.group(1)
        return bracket_string


class GameStateProcessor:
    """GameStateProcessor

    Class to map the game state to the cleaned and processed transcript. The
    game state consist of the player and company states at each entry of the
    transcript. Some columns in the processed transcript could become obsolete,
    but for completeness, these will not be removed.

    Attributes:
        _df: The cleaned and processed transcript.
        _game: The underlying 18xx game.

    Args:
        df: The cleaned and processed transcript.
        game: The underlying 18xx game.

    Raises:
        AttributeError: If there are no players to initiate the game state or
            the start capital for found players is not set.
    """

    def __init__(self, df: pd.DataFrame, game: Game18xx):
        self._df = df
        self._game = game

        players = list(df.player.dropna().unique())
        if not players:
            raise AttributeError('No players found')
        num_players = len(players)
        if num_players not in game.start_capital.keys():
            raise AttributeError(
                f'Start capital for `{num_players}` players not set'
            )
        logger.debug('Found players: %s', players)

        self._game_state = engine.GameState(players, game)
        self._steps = engine.StepMapper()

    def _update(self, row: pd.Series) -> dict:
        # Update a row with its step engine and return the game state.
        step_type = self._steps.map_type(row.type)
        step_engine = self._steps.run(step_type)
        self._game_state.update(row, step_engine())
        return self._game_state.flat()

    def generate(self) -> pd.DataFrame:
        """Generate and add the game state for each step.

        Returns:
            Final transcript with game state added.
        """
        # Collect the states as dicts and build the DataFrame once, which is
        # much faster than building and concatenating a Series per row.
        rows = [self._update(row) for _, row in self._df.iterrows()]
        state = pd.DataFrame(rows, index=self._df.index)
        self._df = pd.concat([self._df, state], axis=1)
        return self._df

    def final_state(self) -> dict:
        """Extracts the final state of players and companies.

        Returns:
            The dictionary representing states of players and companies.
        """
        return {
            'players': self._game_state.players.as_dict(),
            'companies': self._game_state.companies.as_dict()
        }
