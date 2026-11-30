# pylint: disable=line-too-long

"""Checks player turns and end-of-round effects during bureaucracy."""

import unittest
from unittest.mock import Mock, call, create_autospec

from power_grid.bureaucracy import Bureaucracy
from power_grid.check_and_bump_step import CheckAndBumpStep
from power_grid.interfaces import InterfaceBureaucracyGameController, InterfacePowerPlantMarketBureaucracy
from power_grid.player_board_facade import PlayerBoardFacade
from power_grid.resource_market import ResourceMarket
from power_grid.simple_types import (
    PhaseStatus,
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
)


class TestBureaucracy(unittest.TestCase):
    """Checks turn handling and ordered calls to phase dependencies."""

    def setUp(self) -> None:
        """Creates two player boards and records interactions with dependencies."""
        mock_options = {"instance": True, "spec_set": True}
        self.red_board = create_autospec(PlayerBoardFacade, **mock_options)
        self.blue_board = create_autospec(PlayerBoardFacade, **mock_options)
        self.red_board.use_power_plants.return_value = None
        self.blue_board.use_power_plants.return_value = None
        self.resource_market = create_autospec(ResourceMarket, **mock_options)
        self.power_plant_market = create_autospec(InterfacePowerPlantMarketBureaucracy, **mock_options)
        self.step_checker = create_autospec(CheckAndBumpStep, **mock_options)
        player_boards = {PlayerColor.RED: self.red_board, PlayerColor.BLUE: self.blue_board}
        dependencies = (
            player_boards,
            self.resource_market,
            self.power_plant_market,
            self.step_checker,
        )
        self.phase = Bureaucracy(*dependencies)
        self.effects = Mock()
        self.effects.attach_mock(self.red_board, "red_board")
        self.effects.attach_mock(self.blue_board, "blue_board")
        self.effects.attach_mock(self.resource_market, "resource_market")
        self.effects.attach_mock(self.power_plant_market, "power_plant_market")
        self.effects.attach_mock(self.step_checker, "step_checker")

    def test_start_checks_steps_in_order_and_reports_first_player(self) -> None:
        """Applies pending Step 3 before Step 2 and keeps the supplied player order."""
        initial_state = "Status: NOT_STARTED\nCurrent player: None\nRemaining players: None"
        self.assertEqual(self.phase.get_state(), initial_state)
        self.assertIsInstance(self.phase, InterfaceBureaucracyGameController)
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        expected_calls = [
            call.step_checker.check_and_bump_to_step_3(),
            call.step_checker.check_and_bump_to_step_2(),
        ]
        self.assertEqual(self.effects.mock_calls, expected_calls)
        active_state = "Status: PHASE_CONTINUES\nCurrent player: RED\nRemaining players: RED, BLUE"
        self.assertEqual(self.phase.get_state(), active_state)

    def test_forward_turns_delegate_empty_selection_and_finish_once(self) -> None:
        """Runs each board once and performs round effects only after the final player."""
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.effects.reset_mock()
        plant_numbers = [PowerPlantNumber(4)]
        resources_to_burn = [Resource.COAL, Resource.COAL]
        result = self.phase.use_power_plants(PlayerColor.RED, plant_numbers, resources_to_burn)
        self.assertEqual(result, PhaseStatus.PHASE_CONTINUES)
        self.resource_market.refill.assert_not_called()
        self.power_plant_market.prepare_next_turn.assert_not_called()
        self.assertEqual(self.phase.use_power_plants(PlayerColor.BLUE, [], []), PhaseStatus.PHASE_ENDS)
        expected_calls = [
            call.red_board.use_power_plants(plant_numbers, resources_to_burn),
            call.blue_board.use_power_plants([], []),
            call.resource_market.refill(),
            call.power_plant_market.prepare_next_turn(),
            call.step_checker.check_and_bump_to_step_3(),
        ]
        self.assertEqual(self.effects.mock_calls, expected_calls)
        ended_state = "Status: PHASE_ENDS\nCurrent player: None\nRemaining players: None"
        self.assertEqual(self.phase.get_state(), ended_state)
        self.assertIsInstance(self.phase.use_power_plants(PlayerColor.BLUE, [], []), RequestError)
        self.assertEqual(self.effects.mock_calls, expected_calls)

    def test_board_error_preserves_turn_and_allows_retry(self) -> None:
        """Returns the original error without advancing or performing round effects."""
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.effects.reset_mock()
        original_state = self.phase.get_state()
        error = RequestError("The player does not own the requested fuel.")
        self.red_board.use_power_plants.side_effect = [error, None]
        self.assertIs(self.phase.use_power_plants(PlayerColor.RED, [], []), error)
        self.assertEqual(self.phase.get_state(), original_state)
        self.blue_board.use_power_plants.assert_not_called()
        self.resource_market.refill.assert_not_called()
        result = self.phase.use_power_plants(PlayerColor.RED, [], [])
        self.assertEqual(result, PhaseStatus.PHASE_CONTINUES)
        expected_calls = [call.red_board.use_power_plants([], [])] * 2
        self.assertEqual(self.effects.mock_calls, expected_calls)
        self.assertIn("Current player: BLUE", self.phase.get_state())

    def test_inactive_wrong_unknown_and_repeated_players_are_rejected(self) -> None:
        """Rejects invalid turns without calling a board or changing phase state."""
        self.assertIsInstance(self.phase.use_power_plants(PlayerColor.RED, [], []), RequestError)
        self.assertEqual(self.effects.mock_calls, [])
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.effects.reset_mock()
        original_state = self.phase.get_state()
        for player in (PlayerColor.BLUE, PlayerColor.GREEN):
            with self.subTest(player=player):
                self.assertIsInstance(self.phase.use_power_plants(player, [], []), RequestError)
                self.assertEqual(self.phase.get_state(), original_state)
        self.assertEqual(self.effects.mock_calls, [])
        self.phase.use_power_plants(PlayerColor.RED, [], [])
        original_state = self.phase.get_state()
        self.assertIsInstance(self.phase.use_power_plants(PlayerColor.RED, [], []), RequestError)
        self.assertEqual(self.phase.get_state(), original_state)
        self.red_board.use_power_plants.assert_called_once_with([], [])
        self.blue_board.use_power_plants.assert_not_called()

    def test_invalid_orders_do_not_start_phase_or_update_steps(self) -> None:
        """Rejects missing, duplicate, unknown and extra players before any side effects."""
        invalid_orders = [
            [],
            [PlayerColor.RED],
            [PlayerColor.RED, PlayerColor.RED],
            [PlayerColor.RED, PlayerColor.GREEN],
            [PlayerColor.RED, PlayerColor.BLUE, PlayerColor.GREEN],
        ]
        original_state = self.phase.get_state()
        for player_order in invalid_orders:
            with self.subTest(player_order=player_order):
                with self.assertRaises(ValueError):
                    self.phase.start_phase(player_order)
        self.assertEqual(self.phase.get_state(), original_state)
        self.assertEqual(self.effects.mock_calls, [])

    def test_active_phase_restart_preserves_remaining_turn(self) -> None:
        """Rejects a restart without repeating step changes or resetting player progress."""
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.phase.use_power_plants(PlayerColor.RED, [], [])
        original_state = self.phase.get_state()
        original_calls = self.effects.mock_calls.copy()
        with self.assertRaises(ValueError):
            self.phase.start_phase([PlayerColor.BLUE, PlayerColor.RED])
        self.assertEqual(self.phase.get_state(), original_state)
        self.assertEqual(self.effects.mock_calls, original_calls)
        self.assertEqual(self.phase.use_power_plants(PlayerColor.BLUE, [], []), PhaseStatus.PHASE_ENDS)

    def test_input_mapping_and_order_are_copied(self) -> None:
        """Preserves boards and turn order after the caller clears its collections."""
        player_boards = {PlayerColor.RED: self.red_board, PlayerColor.BLUE: self.blue_board}
        dependencies = (
            player_boards,
            self.resource_market,
            self.power_plant_market,
            self.step_checker,
        )
        phase = Bureaucracy(*dependencies)
        player_boards.clear()
        player_order = [PlayerColor.RED, PlayerColor.BLUE]
        phase.start_phase(player_order)
        player_order.clear()
        result = phase.use_power_plants(PlayerColor.RED, [], [])
        self.assertEqual(result, PhaseStatus.PHASE_CONTINUES)
        self.red_board.use_power_plants.assert_called_once_with([], [])
        self.assertEqual(phase.use_power_plants(PlayerColor.BLUE, [], []), PhaseStatus.PHASE_ENDS)

    def test_completed_phase_can_restart_with_a_new_order(self) -> None:
        """Starts the next round with fresh effects and the newly supplied first player."""
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.phase.use_power_plants(PlayerColor.RED, [], [])
        self.phase.use_power_plants(PlayerColor.BLUE, [], [])
        self.effects.reset_mock()
        self.phase.start_phase([PlayerColor.BLUE, PlayerColor.RED])
        result = self.phase.use_power_plants(PlayerColor.BLUE, [], [])
        self.assertEqual(result, PhaseStatus.PHASE_CONTINUES)
        self.assertEqual(self.phase.use_power_plants(PlayerColor.RED, [], []), PhaseStatus.PHASE_ENDS)
        expected_calls = [
            call.step_checker.check_and_bump_to_step_3(),
            call.step_checker.check_and_bump_to_step_2(),
            call.blue_board.use_power_plants([], []),
            call.red_board.use_power_plants([], []),
            call.resource_market.refill(),
            call.power_plant_market.prepare_next_turn(),
            call.step_checker.check_and_bump_to_step_3(),
        ]
        self.assertEqual(self.effects.mock_calls, expected_calls)


if __name__ == "__main__":
    unittest.main()
