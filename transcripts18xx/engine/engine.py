#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Engine algorithm for matching and processing

Module implements caller classes to run all step handlers on a specific
function or retrieve the members.
"""
from itertools import chain
from typing import Type

import pandas as pd

from .steps import step
# Imported to register the subclasses of EngineStep, see EngineSteps.
from .steps import actions, events  # noqa pylint: disable=unused-import
from .states import player, company
from ..games import Game18xx


class AmbiguousMatchError(ValueError):
    """AmbiguousMatchError

    Raised if multiple engine steps match the same line.

    Args:
        line: The line that matched multiple steps.
        matches: The processed matches of all steps that matched.

    Attributes:
        line: The line that matched multiple steps.
        matches: The processed matches of all steps that matched.
    """

    def __init__(self, line: str, matches: list[dict]):
        self.line = line
        self.matches = matches
        super().__init__(
            'Multiple matches found for line `{}`:\n{}'.format(
                line, '\n'.join(str(m) for m in matches)
            )
        )


class EngineSteps:
    """EngineSteps

    Class to retrieve all available engine steps, which are concrete subclasses
    of EngineStep.
    """

    def __init__(self):
        pass

    @staticmethod
    def _patterns(engine_step=step.EngineStep):
        # Searches subclasses iteratively.
        return list(chain.from_iterable(
            [list(chain.from_iterable([[x], EngineSteps._patterns(x)])) for x
             in engine_step.__subclasses__()])
        )

    @staticmethod
    def _is_abstract(engine_step):
        # Verifies if class is abstract.
        return bool(getattr(engine_step, '__abstractmethods__', False))

    def patterns(self):
        """Retrieves engine steps.

        Returns:
            Concrete subclasses of the parent class.
        """
        return [cls for cls in self._patterns() if not self._is_abstract(cls)]


class LineParser:
    """LineParser

    Class to retrieve and match a line to all engine steps.

    The engine steps are instantiated once and reused for every line. Matching
    a line does not change an engine step, so this is safe.

    Attributes:
        _steps: Instances of the engine steps to match.
    """

    def __init__(self):
        self._steps = [cls() for cls in EngineSteps().patterns()]

    def _search(self, line: str) -> list:
        # Invokes the pattern matching.
        return [st.match(line) for st in self._steps]

    @staticmethod
    def _select(result: list, line: str) -> dict | None:
        # Retrieves the match from the search result.
        matches = [ret for ret in result if ret is not None]
        if len(matches) > 1:
            raise AmbiguousMatchError(line, matches)
        if not matches:
            return None
        return matches[0]

    def run(self, line: str) -> dict | None:
        """Matches and processes the line to engine steps.

        Args:
            line: The line to compare to the steps.

        Returns:
            A dictionary with the found match processed, or None if no match
            was found.

        Raises:
            AmbiguousMatchError: If multiple steps matched to the line.
        """
        result = self._search(line)
        match = self._select(result, line)
        return match


class StepMapper:
    """StepMapper

    Class to match a step name to its engine.

    Several engine steps can share a step type, e.g. all pass variants are
    subclasses of `Pass`. They differ in the pattern they match, but share the
    state update of their common base class. The engine for a step type is
    therefore the base class of all engine steps of that type. This is
    resolved once and independent of the order in which the classes are
    declared or imported.

    Attributes:
        _steps: Engine steps and their step types.
        _engines: The engine for each step type.

    Raises:
        TypeError: If the engine steps of a step type do not have a unique
            common base class among them, or if a subclass overrides the state
            update of the base class, which would be ignored.
    """

    def __init__(self):
        self._steps = [(cls, cls().type) for cls in EngineSteps().patterns()]
        self._engines = {}
        for step_type in step.StepType:
            result = self._search(step_type)
            if result:
                self._engines[step_type] = self._select(result)

    def _search(self, step_type: step.StepType) -> list:
        # Retrieves the engine steps with the given step type.
        return [
            cls for cls, cls_type in self._steps if
            isinstance(cls_type, step.StepType) and
            cls_type.name == step_type.name
        ]

    @staticmethod
    def _select(result: list) -> Type[step.EngineStep]:
        # Selects the common base class of the engine steps.
        roots = [
            cls for cls in result if all(issubclass(o, cls) for o in result)
        ]
        if len(roots) != 1:
            raise TypeError(
                'Engine steps have no unique common base class: '
                f'{[cls.__name__ for cls in result]}'
            )
        root = roots[0]
        for cls in result:
            if cls is not root and '_update' in vars(cls):
                raise TypeError(
                    f'Engine step `{cls.__name__}` overrides the state update '
                    f'of `{root.__name__}`, which would be ignored'
                )
        return root

    def run(self, step_type: step.StepType) -> Type[step.EngineStep]:
        """Maps an engine to its step name.

        Args:
            step_type: Step to match.

        Returns:
            The engine for the step.
        """
        try:
            return self._engines[step.StepType[step_type.name]]
        except KeyError as e:
            raise AttributeError(f'Could not match step: {step_type}') from e

    @staticmethod
    def map_type(step_name: str) -> step.StepType:
        """Maps the step name to its enum member.

        Args:
            step_name: Name of the step.

        Returns:
            The matching enum member.
        """
        try:
            result = step.StepType[step_name]
        except KeyError as e:
            raise KeyError(f'No matching engine step found: {step_name}') from e
        return result


class GameState:
    """GameState

    Class maintains the game state of the players and companies.

    Args:
        players: Player names in the game.
        game: The underlying 18xx game.

    Attributes:
        players: The maintainer class for all players.
        companies: The maintainer class for all companies.
        privates: The available privates and their values.
    """

    def __init__(self, players: list[str], game: Game18xx):
        start_capital = game.start_capital[len(players)]
        companies = sorted(game.companies)
        trains = sorted(game.trains)
        self.players = player.Players(players, companies, start_capital)
        self.companies = company.Companies(companies, trains)
        self.privates = game.privates

    def update(self, row: pd.Series, engine: step.EngineStep) -> None:
        """Updates the game state using the step engine.

        Args:
            row: The parsed and processed line from the transcript.
            engine: The step engine to run the state update.
        """
        engine.state_update(row, self.players, self.companies, self.privates)

    def view(self) -> pd.Series:
        """Generates a series of the expanded game state.

        Returns:
            The game state with names of players and companies as keys and
            their representation as values.
        """
        return pd.Series(self.flat())

    def flat(self) -> dict:
        """Generates a flat dictionary of the expanded game state.

        Returns:
            The game state with names of players and companies as keys and
            their representation as values.
        """
        ret = {}
        for st in self.players.states + self.companies.states:
            ret.update(st.flat())
        return ret
