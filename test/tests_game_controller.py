"""Unit tests for GameController."""

from __future__ import annotations

import unittest
from typing import Sequence
from unittest.mock import MagicMock, create_autospec

from power_grid.building_houses import BuildingHouses
from power_grid.buying_resources import BuyingResources
from power_grid.determine_player_order import DeterminePlayerOrder
from power_grid.game_controller import GameController
from power_grid.interfaces import (
    InterfaceAuctionPowerPlantsGameController,
    InterfaceBureaucracyGameController,
)
from power_grid.player_board_facade import PlayerBoardFacade
from power_grid.simple_types import (
    GamePhase,
    PhaseStatus,
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
)


class GameControllerTestCase(unittest.TestCase):
    """Common setup: every collaborator is an autospecced mock."""

    def setUp(self) -> None:
        red_board = create_autospec(PlayerBoardFacade, instance=True)
        blue_board = create_autospec(PlayerBoardFacade, instance=True)
        red_board.state.return_value = "red_state"
        blue_board.state.return_value = "blue_state"
        self.player_boards: dict[PlayerColor, PlayerBoardFacade] = {
            PlayerColor.RED: red_board,
            PlayerColor.BLUE: blue_board,
        }

        self.determine_order = create_autospec(
            DeterminePlayerOrder, instance=True
        )
        self.determine_order.reorder.return_value = list(self.player_boards)
        self.auction = create_autospec(
            InterfaceAuctionPowerPlantsGameController, instance=True
        )
        self.buying_resources = create_autospec(BuyingResources, instance=True)
        self.building_houses = create_autospec(BuildingHouses, instance=True)
        self.bureaucracy = create_autospec(
            InterfaceBureaucracyGameController, instance=True
        )

        self.controller = self._create_controller(self.auction)
        self.determine_order.reset_mock()
        self.auction.reset_mock()

    def _create_controller(self, auction: MagicMock) -> GameController:
        return GameController(
            self.player_boards,
            self.determine_order,
            auction,
            self.buying_resources,
            self.building_houses,
            self.bureaucracy,
        )

    def _set_phase(self, phase: GamePhase) -> None:
        self.controller.game_phase = phase


class TestInit(GameControllerTestCase):
    """Tests for GameController initialization."""

    def test_initial_state(self) -> None:
        """Starts on the first turn in the auction phase."""
        self.assertTrue(self.controller.is_first_turn)
        self.assertIs(
            self.controller.game_phase, GamePhase.AUCTION_POWER_PLANTS
        )

    def test_init_starts_round(self) -> None:
        """Determines initial player order and starts the auction phase."""
        expected_order = list(self.player_boards)
        self.determine_order.reorder.return_value = expected_order
        auction = create_autospec(
            InterfaceAuctionPowerPlantsGameController, instance=True
        )
        self._create_controller(auction)
        self.determine_order.reorder.assert_called_once_with()
        self.assertTrue(auction.is_first_round)
        auction.start_phase.assert_called_once_with(expected_order)


class TestAuctionPhase(GameControllerTestCase):
    """Tests for the auction phase in GameController."""

    def test_select_power_plant_to_bid_success(self) -> None:
        """Forwards valid plant selection to auction."""
        plant_number = PowerPlantNumber(10)
        self.auction.select_power_plant_to_bid.return_value = (
            PhaseStatus.PHASE_CONTINUES
        )
        result = self.controller.select_power_plant_to_bid(
            PlayerColor.RED, plant_number, 10
        )
        self.assertIsNone(result)
        self.auction.select_power_plant_to_bid.assert_called_once_with(
            PlayerColor.RED, plant_number, 10
        )
        self.assertIs(
            self.controller.game_phase, GamePhase.AUCTION_POWER_PLANTS
        )

    def test_select_power_plant_to_bid_wrong_phase(self) -> None:
        """Rejects plant selection outside the auction phase."""
        plant_number = PowerPlantNumber(10)
        self._set_phase(GamePhase.BUY_RESOURCES)
        result = self.controller.select_power_plant_to_bid(
            PlayerColor.RED, plant_number, 10
        )
        self.assertIsInstance(result, RequestError)
        self.auction.select_power_plant_to_bid.assert_not_called()

    def test_select_power_plant_to_bid_error_from_auction(self) -> None:
        """Propagates RequestError returned by auction."""
        plant_number = PowerPlantNumber(10)
        error = RequestError("Not on the market.")
        self.auction.select_power_plant_to_bid.return_value = error
        result = self.controller.select_power_plant_to_bid(
            PlayerColor.RED, plant_number, 10
        )
        self.assertIs(result, error)
        self.assertIs(
            self.controller.game_phase, GamePhase.AUCTION_POWER_PLANTS
        )

    def test_do_not_want_power_plant_success(self) -> None:
        """Forwards pass on selecting a plant to auction."""
        self.auction.do_not_want_power_plant.return_value = (
            PhaseStatus.PHASE_CONTINUES
        )
        self.assertIsNone(
            self.controller.do_not_want_power_plant(PlayerColor.RED)
        )
        self.auction.do_not_want_power_plant.assert_called_once_with(
            PlayerColor.RED
        )

    def test_do_not_want_power_plant_wrong_phase(self) -> None:
        """Rejects auction skip outside the auction phase."""
        self._set_phase(GamePhase.BUREAUCRACY)
        result = self.controller.do_not_want_power_plant(PlayerColor.RED)
        self.assertIsInstance(result, RequestError)
        self.auction.do_not_want_power_plant.assert_not_called()

    def test_do_not_want_power_plant_error_from_auction(self) -> None:
        """Propagates skip errors from auction."""
        error = RequestError("Cannot skip.")
        self.auction.do_not_want_power_plant.return_value = error
        self.assertIs(
            self.controller.do_not_want_power_plant(PlayerColor.RED), error
        )

    def test_bid_for_current_power_plant_success(self) -> None:
        """Forwards player value and bid amount to auction."""
        self.auction.bid_for_current_power_plant.return_value = (
            PhaseStatus.PHASE_CONTINUES
        )
        self.assertIsNone(
            self.controller.bid_for_current_power_plant(PlayerColor.RED, 15)
        )
        self.auction.bid_for_current_power_plant.assert_called_once_with(
            PlayerColor.RED.value, 15
        )

    def test_bid_for_current_power_plant_wrong_phase(self) -> None:
        """Rejects bids outside the auction phase."""
        self._set_phase(GamePhase.BUY_HOUSES)
        result = self.controller.bid_for_current_power_plant(
            PlayerColor.RED, 15
        )
        self.assertIsInstance(result, RequestError)
        self.auction.bid_for_current_power_plant.assert_not_called()

    def test_bid_for_current_power_plant_error_from_auction(self) -> None:
        """Propagates bid errors from auction."""
        error = RequestError("Bid too low.")
        self.auction.bid_for_current_power_plant.return_value = error
        self.assertIs(
            self.controller.bid_for_current_power_plant(PlayerColor.RED, 1),
            error,
        )

    def test_do_not_bid_for_current_power_plant_success(self) -> None:
        """Forwards pass on current auction to auction."""
        self.auction.do_not_bid_for_current_power_plant.return_value = (
            PhaseStatus.PHASE_CONTINUES
        )
        self.assertIsNone(
            self.controller.do_not_bid_for_current_power_plant(PlayerColor.RED)
        )
        self.auction.do_not_bid_for_current_power_plant.assert_called_once_with(
            PlayerColor.RED.value
        )

    def test_do_not_bid_for_current_power_plant_wrong_phase(self) -> None:
        """Rejects bidding pass outside the auction phase."""
        self._set_phase(GamePhase.GAME_END)
        result = self.controller.do_not_bid_for_current_power_plant(
            PlayerColor.RED
        )
        self.assertIsInstance(result, RequestError)
        self.auction.do_not_bid_for_current_power_plant.assert_not_called()

    def test_do_not_bid_for_current_power_plant_error_from_auction(
        self,
    ) -> None:
        """Propagates bidding pass errors from auction."""
        error = RequestError("Not your turn.")
        self.auction.do_not_bid_for_current_power_plant.return_value = error
        self.assertIs(
            self.controller.do_not_bid_for_current_power_plant(
                PlayerColor.RED
            ),
            error,
        )

    def test_remove_power_plant_success(self) -> None:
        """Forwards excess power plant removal to auction."""
        plant_number = PowerPlantNumber(3)
        self.auction.remove_power_plant.return_value = (
            PhaseStatus.PHASE_CONTINUES
        )
        resources: Sequence[Resource] = [Resource.COAL]
        result = self.controller.remove_power_plant(
            PlayerColor.RED, plant_number, resources
        )
        self.assertIsNone(result)
        self.auction.remove_power_plant.assert_called_once_with(
            PlayerColor.RED, plant_number, resources
        )

    def test_remove_power_plant_wrong_phase(self) -> None:
        """Rejects plant removal outside the auction phase."""
        plant_number = PowerPlantNumber(3)
        empty_resources: Sequence[Resource] = []
        self._set_phase(GamePhase.BUY_RESOURCES)
        result = self.controller.remove_power_plant(
            PlayerColor.RED, plant_number, empty_resources
        )
        self.assertIsInstance(result, RequestError)
        self.auction.remove_power_plant.assert_not_called()

    def test_remove_power_plant_error_from_auction(self) -> None:
        """Propagates plant removal errors from auction."""
        plant_number = PowerPlantNumber(3)
        empty_resources: Sequence[Resource] = []
        error = RequestError("Nothing to remove.")
        self.auction.remove_power_plant.return_value = error
        result = self.controller.remove_power_plant(
            PlayerColor.RED, plant_number, empty_resources
        )
        self.assertIs(result, error)


class TestSubsequentPhases(GameControllerTestCase):
    """Tests for Buy Resources, Buy Houses, Bureaucracy, and transitions."""

    def test_buy_resources_success_and_advances_to_buy_houses(self) -> None:
        """Advances to BUY_HOUSES when BuyingResources ends."""
        self._set_phase(GamePhase.BUY_RESOURCES)
        resources: Sequence[Resource] = [Resource.COAL, Resource.OIL]
        self.buying_resources.buy_resources.return_value = (
            PhaseStatus.PHASE_ENDS
        )

        result = self.controller.buy_resources(PlayerColor.RED, resources)

        self.assertIsNone(result)
        self.buying_resources.buy_resources.assert_called_once_with(
            PlayerColor.RED, resources
        )
        self.assertIs(self.controller.game_phase, GamePhase.BUY_HOUSES)
        self.building_houses.start_phase.assert_called_once_with(
            list(self.player_boards)
        )

    def test_buy_resources_wrong_phase(self) -> None:
        """Rejects resource purchases outside BUY_RESOURCES."""
        result = self.controller.buy_resources(
            PlayerColor.RED, [Resource.COAL]
        )
        self.assertIsInstance(result, RequestError)
        self.buying_resources.buy_resources.assert_not_called()

    def test_buy_resources_error(self) -> None:
        """Propagates RequestError from BuyingResources."""
        self._set_phase(GamePhase.BUY_RESOURCES)
        error = RequestError("Not enough money.")
        self.buying_resources.buy_resources.return_value = error

        result = self.controller.buy_resources(
            PlayerColor.RED, [Resource.COAL]
        )

        self.assertIs(result, error)
        self.assertIs(self.controller.game_phase, GamePhase.BUY_RESOURCES)

    def test_buy_houses_game_ends(self) -> None:
        """Transitions to GAME_END when BuildingHouses returns GAME_ENDS."""
        self._set_phase(GamePhase.BUY_HOUSES)
        self.building_houses.buy_houses.return_value = PhaseStatus.GAME_ENDS

        result = self.controller.buy_houses(PlayerColor.RED, ["Berlin"])

        self.assertIsNone(result)
        self.assertIs(self.controller.game_phase, GamePhase.GAME_END)

    def test_use_power_plants_ends_round_and_clears_first_turn(self) -> None:
        """Starts next round and sets is_first_turn to False after Bureaucracy."""
        self._set_phase(GamePhase.BUREAUCRACY)
        ppns = [PowerPlantNumber(4)]
        fuel = [Resource.COAL, Resource.COAL]
        self.bureaucracy.use_power_plants.return_value = PhaseStatus.PHASE_ENDS

        result = self.controller.use_power_plants(PlayerColor.RED, ppns, fuel)

        self.assertIsNone(result)
        self.assertFalse(self.controller.is_first_turn)
        self.assertIs(
            self.controller.game_phase, GamePhase.AUCTION_POWER_PLANTS
        )
        self.determine_order.reorder.assert_called_once_with()
        self.auction.start_phase.assert_called_once_with(
            list(self.player_boards)
        )

    def test_get_state_at_game_end(self) -> None:
        """Includes winners and serialized player boards when game has ended."""
        self._set_phase(GamePhase.GAME_END)
        self.determine_order.game_result.return_value = [
            PlayerColor.BLUE,
            PlayerColor.RED,
        ]

        state = self.controller.get_state()

        self.assertIn("phase=GAME_END", state)
        self.assertIn("GameEnd(winners=['BLUE', 'RED'])", state)
        self.assertIn("RED", state)
        self.assertIn("BLUE", state)


if __name__ == "__main__":
    unittest.main()
