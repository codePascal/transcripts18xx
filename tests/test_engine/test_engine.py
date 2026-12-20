#!/usr/bin/env python
# -*- coding: utf-8 -*-
import unittest
import unittest.mock

import pandas as pd

from transcripts18xx.engine import engine


class TestEngineSteps(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.pattern = engine.EngineSteps()

    def test__patterns(self):
        subclasses = self.pattern._patterns()
        self.assertEqual(69, len(subclasses))

    def test_patterns(self):
        subclasses = self.pattern.patterns()
        self.assertEqual(67, len(subclasses))


class TestLineParser(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.matcher = engine.LineParser()

    def test__select(self):
        search = [None, None, dict(key=1, name='Mario'), None, None]
        result = self.matcher._select(search, str())
        self.assertIsInstance(result, dict)
        self.assertEqual(dict(key=1, name='Mario'), result)

    def test__select_exception(self):
        search = [None, None, dict(key=1), None, dict(key=2)]
        with self.assertRaises(ValueError) as e:
            self.matcher._select(search, 'example line')
        expected = str(
            "Multiple matches found for line `example line`:\n"
            "{'key': 1}\n"
            "{'key': 2}"
        )
        self.assertEqual(expected, e.exception.__str__())

    def test__search_action(self):
        line = 'player1 buys a 20% share of B&O from the IPO for $200'
        result = self.matcher._search(line)
        self.assertEqual(1, len([r for r in result if isinstance(r, dict)]))

    def test__search_event(self):
        line = "B&O's share price moves right from $67 to $70"
        result = self.matcher._search(line)
        self.assertEqual(1, len([r for r in result if isinstance(r, dict)]))

    def test_run_action(self):
        line = 'player1 buys a 20% share of B&O from the IPO for $200'
        expected = dict(
            parent='Action',
            type='BuyShare',
            player='player1',
            percentage='20',
            company='B&O',
            source='IPO',
            amount='200',
        )
        result = self.matcher.run(line)
        self.assertEqual(expected, result)

    def test_run_event(self):
        line = "B&O's share price moves right from $67 to $70"
        expected = dict(
            parent='Event',
            type='SharePriceMoves',
            company='B&O',
            direction='right',
            share_price='70'
        )
        result = self.matcher.run(line)
        self.assertEqual(expected, result)

    def test_run_pass(self):
        line = 'player1 passes on Mohawk & Hudson'
        expected = dict(
            parent='Action',
            type='Pass',
            entity='player1',
        )
        result = self.matcher.run(line)
        self.assertEqual(expected, result)


class TestStepMapper(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.mapper = engine.StepMapper()

    def test__search(self):
        step = self.mapper._search(engine.step.StepType.PayOut)
        self.assertEqual(1, len(step))

        step = self.mapper._search(engine.step.StepType.SellShares)
        self.assertEqual(3, len(step))

        step = self.mapper._search(engine.step.StepType.Pass)
        self.assertEqual(8, len(step))

        step = self.mapper._search(engine.step.StepType.BuyPrivate)
        self.assertEqual(5, len(step))

        step = self.mapper._search(engine.step.StepType.NewPhase)
        self.assertEqual(1, len(step))

    def test__select_from_single(self):
        step = self.mapper._search(engine.step.StepType.PayOut)
        result = self.mapper._select(step)
        self.assertEqual(result, engine.actions.PayOut)

    def test__select_from_inherited(self):
        step = self.mapper._search(engine.step.StepType.Pass)
        result = self.mapper._select(step)
        self.assertEqual(result, engine.actions.Pass)

        step = self.mapper._search(engine.step.StepType.SellShares)
        result = self.mapper._select(step)
        self.assertEqual(result, engine.actions.SellShare)

        step = self.mapper._search(engine.step.StepType.Skip)
        result = self.mapper._select(step)
        self.assertEqual(result, engine.actions.Skip)

        step = self.mapper._search(engine.step.StepType.BuyPrivate)
        result = self.mapper._select(step)
        self.assertEqual(result, engine.actions.BuyPrivate)

    def test_run(self):
        step = engine.step.StepType.Withhold
        result = self.mapper.run(step)
        self.assertEqual(result, engine.actions.Withhold)

    def test_map_type(self):
        name = 'Withhold'
        result = self.mapper.map_type(name)
        self.assertEqual(engine.step.StepType.Withhold, result)

        name = 'TrainsRust'
        result = self.mapper.map_type(name)
        self.assertEqual(engine.step.StepType.TrainsRust, result)

        # This shall throw an error
        with self.assertRaises(KeyError) as e:
            self.mapper.map_type('Unknown')
        self.assertEqual(
            "'No matching engine step found: Unknown'", str(e.exception)
        )


class TestGameState(unittest.TestCase):
    class Dummy18xx(engine.Game18xx):

        def __init__(self):
            super().__init__()

            self.companies = {'c1', 'c2', 'c3'}
            self.privates = {'pr': 100, 'pr2': 150, 'pr3': 400, 'pr4': 80}
            self.trains = {'2', '3', '4', '5', '6'}
            self.start_capital[3] = 300

    @classmethod
    def setUpClass(cls) -> None:
        cls.gs = engine.GameState(['p1', 'p2', 'p3'], cls.Dummy18xx())

    def test_view(self):
        view = self.gs.view()
        self.assertIsInstance(view, pd.Series)
        self.assertEqual(7 * 3 + 11 * 3, view.shape[0])

        self.assertEqual(300, view.p1_cash)
        self.assertEqual('{}', view.p1_privates)
        self.assertEqual(300, view.p1_value)
        self.assertEqual(0, view.p1_shares_c1)
        self.assertEqual(0, view.p1_shares_c2)
        self.assertEqual(0, view.p1_shares_c3)
        self.assertFalse(view.p1_priority_deal)

        self.assertEqual(0, view.c1_cash)
        self.assertEqual('{}', view.c1_privates)
        self.assertEqual(0, view.c1_trains_2)
        self.assertEqual(0, view.c1_trains_3)
        self.assertEqual(0, view.c1_trains_4)
        self.assertEqual(0, view.c1_trains_5)
        self.assertEqual(0, view.c1_trains_6)
        self.assertEqual(10, view.c1_ipo)
        self.assertEqual(0, view.c1_market)
        self.assertIsNone(view.c1_president)
        self.assertEqual(0, view.c1_share_price)


class TestStepMapperDeterministic(unittest.TestCase):

    # Plain classes: subclassing EngineStep would register them as engine
    # steps for every other test, as these are found via __subclasses__().
    class _Base:
        def _update(self, row, players, companies, privates):
            pass

    class _Child(_Base):
        pass

    class _Other:
        pass

    class _Override(_Base):
        def _update(self, row, players, companies, privates):
            pass

    def test_select_is_independent_of_order(self):
        mapper = engine.StepMapper()
        for step_type in engine.step.StepType:
            result = mapper._search(step_type)
            with self.subTest(step_type=step_type.name):
                self.assertEqual(
                    mapper._select(result), mapper._select(result[::-1])
                )

    def test_every_step_type_has_engine(self):
        mapper = engine.StepMapper()
        for step_type in engine.step.StepType:
            with self.subTest(step_type=step_type.name):
                self.assertTrue(
                    issubclass(mapper.run(step_type), engine.step.EngineStep)
                )

    def test_select_base_class(self):
        self.assertIs(self._Base,
                      engine.StepMapper._select([self._Child, self._Base]))

    def test_select_without_common_base_raises(self):
        with self.assertRaisesRegex(TypeError, 'no unique common base'):
            engine.StepMapper._select([self._Base, self._Other])

    def test_select_override_raises(self):
        with self.assertRaisesRegex(TypeError, 'overrides the state update'):
            engine.StepMapper._select([self._Override, self._Base])


class TestLineParserReusesSteps(unittest.TestCase):

    def test_steps_are_instances(self):
        parser = engine.LineParser()
        for st in parser._steps:
            self.assertIsInstance(st, engine.step.EngineStep)

    def test_no_instantiation_per_line(self):
        parser = engine.LineParser()
        with unittest.mock.patch.object(
                engine.step.EngineStep, '__init__', autospec=True,
                side_effect=AssertionError('step instantiated per line')
        ):
            parser.run('mpcoyne bids $165 for Camden & Amboy')
            parser.run('mpcoyne passes')

    def test_reused_steps_match_like_fresh_steps(self):
        # Matching must not change a step: a reused parser gives the same
        # result as a fresh parser for every line of a transcript.
        from tests import context
        lines = context.transcript_1830().read_text(
            encoding='utf-8').splitlines()
        reused = engine.LineParser()
        first = [reused.run(line[8:]) for line in lines]
        second = [reused.run(line[8:]) for line in lines]
        self.assertEqual(first, second)
        fresh = [engine.LineParser().run(lines[i][8:]) for i in (1, 500)]
        self.assertEqual([first[1], first[500]], fresh)


class TestGameStateFlat(unittest.TestCase):

    def test_flat_matches_view(self):
        from transcripts18xx.games import Game1830
        game_state = engine.GameState(['Al', 'Bob', 'Cy'], Game1830())
        flat = game_state.flat()
        self.assertEqual(flat, game_state.view().to_dict())
        self.assertEqual(800, flat['Al_cash'])  # 3 players in 1830
        self.assertEqual(10, flat['PRR_ipo'])
        expected = {}
        for st in game_state.players.states + game_state.companies.states:
            expected.update(st.flatten().to_dict())
        self.assertEqual(expected, flat)
        self.assertEqual(list(expected), list(flat))
