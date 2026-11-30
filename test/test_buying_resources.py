# pylint: disable=line-too-long, duplicate-code
"""Checks turn handling during resource purchases."""

from typing import Sequence
import unittest

from power_grid.interfaces import InterfacePlayerBoardBuyingResources
from power_grid.buying_resources import BuyingResources
from power_grid.simple_types import PhaseStatus, PlayerColor, RequestError, Resource


class ResourceBuyerFake(InterfacePlayerBoardBuyingResources):
    """Records purchases and returns a configurable error."""

    def __init__(self) -> None:
        """Creates an empty purchase history."""
        self.requests: list[list[Resource]] = []
        self.result: RequestError | None = None

    def buy_resources(self, resources: Sequence[Resource]) -> RequestError | None:
        """Records the supplied resources and returns the configured result."""
        self.requests.append(list(resources))
        return self.result


class TestBuyingResources(unittest.TestCase):
    """Tests successful turns and rejected requests."""

    def setUp(self) -> None:
        """Creates two boards and an inactive phase."""
        self.red_board = ResourceBuyerFake()
        self.blue_board = ResourceBuyerFake()
        self.boards = {PlayerColor.RED: self.red_board, PlayerColor.BLUE: self.blue_board}
        self.phase = BuyingResources(self.boards)

    def test_players_buy_once_in_reverse_order(self) -> None:
        """Uses the final player first and ends after the first player."""
        order = [PlayerColor.RED, PlayerColor.YELLOW, PlayerColor.BLUE]
        boards = {player: ResourceBuyerFake() for player in order}
        phase = BuyingResources(boards)
        phase.start_phase(order)
        self.assertEqual(phase.buy_resources(PlayerColor.BLUE, [Resource.COAL]), PhaseStatus.PHASE_CONTINUES)
        self.assertIsInstance(phase.buy_resources(PlayerColor.BLUE, [Resource.OIL]), RequestError)
        self.assertEqual(phase.buy_resources(PlayerColor.YELLOW, [Resource.OIL]), PhaseStatus.PHASE_CONTINUES)
        self.assertEqual(phase.buy_resources(PlayerColor.RED, [Resource.URANIUM]), PhaseStatus.PHASE_ENDS)
        self.assertEqual(boards[PlayerColor.BLUE].requests, [[Resource.COAL]])
        self.assertEqual(boards[PlayerColor.YELLOW].requests, [[Resource.OIL]])
        self.assertEqual(boards[PlayerColor.RED].requests, [[Resource.URANIUM]])

    def test_empty_request_passes_without_calling_board(self) -> None:
        """Accepts an empty list or tuple as a pass."""
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.assertEqual(self.phase.buy_resources(PlayerColor.BLUE, []), PhaseStatus.PHASE_CONTINUES)
        self.assertEqual(self.phase.buy_resources(PlayerColor.RED, ()), PhaseStatus.PHASE_ENDS)
        self.assertEqual(self.blue_board.requests, [])
        self.assertEqual(self.red_board.requests, [])

    def test_purchase_error_keeps_turn_for_retry(self) -> None:
        """Returns the original error without advancing to the next player."""
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        before = self.phase.get_state()
        error = RequestError("Not enough money.")
        self.blue_board.result = error
        self.assertIs(self.phase.buy_resources(PlayerColor.BLUE, [Resource.COAL]), error)
        self.assertEqual(self.phase.get_state(), before)
        self.blue_board.result = None
        self.assertEqual(self.phase.buy_resources(PlayerColor.BLUE, [Resource.COAL]), PhaseStatus.PHASE_CONTINUES)
        self.assertEqual(self.blue_board.requests, [[Resource.COAL], [Resource.COAL]])

    def test_wrong_or_unknown_player_cannot_buy_or_pass(self) -> None:
        """Rejects requests without calling any board or changing the turn."""
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        before = self.phase.get_state()
        for player in (PlayerColor.RED, PlayerColor.GREEN):
            for resources in ([], [Resource.COAL]):
                with self.subTest(player=player, resources=resources):
                    self.assertIsInstance(self.phase.buy_resources(player, resources), RequestError)
                    self.assertEqual(self.phase.get_state(), before)
        self.assertEqual(self.red_board.requests, [])
        self.assertEqual(self.blue_board.requests, [])

    def test_requests_before_start_and_after_end_are_rejected(self) -> None:
        """Requires an active phase even for passing."""
        self.assertIsInstance(self.phase.buy_resources(PlayerColor.BLUE, []), RequestError)
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.phase.buy_resources(PlayerColor.BLUE, [])
        self.phase.buy_resources(PlayerColor.RED, [])
        self.assertIsInstance(self.phase.buy_resources(PlayerColor.RED, [Resource.COAL]), RequestError)
        self.assertEqual(self.red_board.requests, [])

    def test_invalid_player_counts_are_rejected(self) -> None:
        """Rejects fewer than two players."""
        for count in (0, 1):
            with self.subTest(count=count):
                boards = {player: ResourceBuyerFake() for player in list(PlayerColor)[:count]}
                with self.assertRaises(ValueError):
                    BuyingResources(boards)

    def test_invalid_orders_leave_phase_unchanged(self) -> None:
        """Requires every known player exactly once."""
        orders = [[], [PlayerColor.RED], [PlayerColor.RED, PlayerColor.RED], [PlayerColor.RED, PlayerColor.GREEN],
                  [PlayerColor.RED, PlayerColor.BLUE, PlayerColor.GREEN]]
        before = self.phase.get_state()
        for order in orders:
            with self.subTest(order=order):
                with self.assertRaises(ValueError):
                    self.phase.start_phase(order)
                self.assertEqual(self.phase.get_state(), before)

    def test_active_phase_cannot_be_restarted(self) -> None:
        """Preserves a partially completed phase when a restart is rejected."""
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.phase.buy_resources(PlayerColor.BLUE, [])
        before = self.phase.get_state()
        with self.assertRaises(ValueError):
            self.phase.start_phase([PlayerColor.BLUE, PlayerColor.RED])
        self.assertEqual(self.phase.get_state(), before)
        self.assertEqual(self.phase.buy_resources(PlayerColor.RED, []), PhaseStatus.PHASE_ENDS)

    def test_completed_phase_can_restart_with_new_order(self) -> None:
        """Uses the new player order in the next round."""
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.phase.buy_resources(PlayerColor.BLUE, [])
        self.phase.buy_resources(PlayerColor.RED, [])
        self.phase.start_phase([PlayerColor.BLUE, PlayerColor.RED])
        self.assertEqual(self.phase.buy_resources(PlayerColor.RED, [Resource.COAL]), PhaseStatus.PHASE_CONTINUES)
        self.assertEqual(self.phase.buy_resources(PlayerColor.BLUE, []), PhaseStatus.PHASE_ENDS)

    def test_input_mapping_and_order_are_copied(self) -> None:
        """Keeps dependencies and turns after callers clear their collections."""
        order = [PlayerColor.RED, PlayerColor.BLUE]
        self.phase.start_phase(order)
        order.clear()
        self.boards.clear()
        resources = [Resource.COAL]
        self.assertEqual(self.phase.buy_resources(PlayerColor.BLUE, resources), PhaseStatus.PHASE_CONTINUES)
        self.assertEqual(resources, [Resource.COAL])
        self.assertEqual(self.blue_board.requests, [[Resource.COAL]])

    def test_state_describes_inactive_active_and_completed_phase(self) -> None:
        """Includes the current player and the remaining purchase order."""
        self.assertEqual(self.phase.get_state(), "Status: NOT_STARTED\nCurrent player: None\nRemaining players: None")
        self.phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.assertEqual(self.phase.get_state(), "Status: PHASE_CONTINUES\nCurrent player: BLUE\nRemaining players: BLUE, RED")
        self.phase.buy_resources(PlayerColor.BLUE, [])
        self.assertEqual(self.phase.get_state(), "Status: PHASE_CONTINUES\nCurrent player: RED\nRemaining players: RED")
        self.phase.buy_resources(PlayerColor.RED, [])
        self.assertEqual(self.phase.get_state(), "Status: PHASE_ENDS\nCurrent player: None\nRemaining players: None")


if __name__ == "__main__":
    unittest.main()
