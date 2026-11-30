"""Unit tests for GameController."""

from __future__ import annotations

import unittest
from typing import Sequence, cast
from unittest.mock import create_autospec

from power_grid.building_houses import BuildingHouses
from power_grid.determine_player_order import DeterminePlayerOrder
from power_grid.game_controller import GameController
from power_grid.interfaces import (
    InterfaceAuctionPowerPlantsGameController,
    InterfaceBureaucracyGameController,
    InterfaceBuyingResourcesGameController,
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
        self.order: list[PlayerColor] = [PlayerColor.RED, PlayerColor.BLUE]
        self.determine_order = create_autospec(
            DeterminePlayerOrder, instance=True
        )
        self.determine_order.reorder.return_value = self.order
        self.auction = create_autospec(
            InterfaceAuctionPowerPlantsGameController, instance=True
        )
        self.buying_resources = create_autospec(
            InterfaceBuyingResourcesGameController, instance=True
        )
        self.building_houses = create_autospec(BuildingHouses, instance=True)
        self.bureaucracy = create_autospec(
            InterfaceBureaucracyGameController, instance=True
        )
        self.red_board = create_autospec(PlayerBoardFacade, instance=True)
        self.blue_board = create_autospec(PlayerBoardFacade, instance=True)
        self.red_board.state.return_value = "red_state"
        self.blue_board.state.return_value = "blue_state"
        self.player_boards: dict[PlayerColor, PlayerBoardFacade] = {
            PlayerColor.RED: self.red_board,
            PlayerColor.BLUE: self.blue_board,
        }
        self.controller = GameController(
            self.player_boards,
            self.determine_order,
            self.auction,
            self.buying_resources,
            self.building_houses,
            self.bureaucracy,
        )
        # Forget the calls made during construction.
        self.determine_order.reset_mock()
        self.auction.reset_mock()

    def _set_phase(self, phase: GamePhase) -> None:
        self.controller.game_phase = phase


class TestInit(GameControllerTestCase):
    """Tests for GameController initialization."""

    def test_initial_state(self) -> None:
        self.assertTrue(self.controller.is_first_turn)
        self.assertIs(
            self.controller.game_phase, GamePhase.AUCTION_POWER_PLANTS
        )

    def test_init_starts_round(self) -> None:
        self.determine_order.reorder.return_value = self.order
        auction = create_autospec(
            InterfaceAuctionPowerPlantsGameController, instance=True
        )
        GameController(
            self.player_boards,
            self.determine_order,
            auction,
            self.buying_resources,
            self.building_houses,
            self.bureaucracy,
        )
        self.determine_order.reorder.assert_called_once_with()
        self.assertTrue(auction.is_first_round)
        auction.start_phase.assert_called_once_with(self.order)


class TestAuctionPhase(GameControllerTestCase):
    """Tests for the auction phase in GameController."""

    def test_select_power_plant_to_bid_success(self) -> None:
        plant_number = cast(PowerPlantNumber, 10)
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
        plant_number = cast(PowerPlantNumber, 10)
        self._set_phase(GamePhase.BUY_RESOURCES)
        result = self.controller.select_power_plant_to_bid(
            PlayerColor.RED, plant_number, 10
        )
        self.assertIsInstance(result, RequestError)
        self.auction.select_power_plant_to_bid.assert_not_called()

    def test_select_power_plant_to_bid_error_from_auction(self) -> None:
        plant_number = cast(PowerPlantNumber, 10)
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
        self._set_phase(GamePhase.BUREAUCRACY)
        result = self.controller.do_not_want_power_plant(PlayerColor.RED)
        self.assertIsInstance(result, RequestError)
        self.auction.do_not_want_power_plant.assert_not_called()

    def test_do_not_want_power_plant_error_from_auction(self) -> None:
        error = RequestError("Cannot skip.")
        self.auction.do_not_want_power_plant.return_value = error
        self.assertIs(
            self.controller.do_not_want_power_plant(PlayerColor.RED), error
        )

    def test_bid_for_current_power_plant_success(self) -> None:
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
        self._set_phase(GamePhase.BUY_HOUSES)
        result = self.controller.bid_for_current_power_plant(
            PlayerColor.RED, 15
        )
        self.assertIsInstance(result, RequestError)
        self.auction.bid_for_current_power_plant.assert_not_called()

    def test_bid_for_current_power_plant_error_from_auction(self) -> None:
        error = RequestError("Bid too low.")
        self.auction.bid_for_current_power_plant.return_value = error
        self.assertIs(
            self.controller.bid_for_current_power_plant(PlayerColor.RED, 1),
            error,
        )

    def test_do_not_bid_for_current_power_plant_success(self) -> None:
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
        self._set_phase(GamePhase.GAME_END)
        result = self.controller.do_not_bid_for_current_power_plant(
            PlayerColor.RED
        )
        self.assertIsInstance(result, RequestError)
        self.auction.do_not_bid_for_current_power_plant.assert_not_called()

    def test_do_not_bid_for_current_power_plant_error_from_auction(
        self,
    ) -> None:
        error = RequestError("Not your turn.")
        self.auction.do_not_bid_for_current_power_plant.return_value = error
        self.assertIs(
            self.controller.do_not_bid_for_current_power_plant(
                PlayerColor.RED
            ),
            error,
        )

    def test_remove_power_plant_success(self) -> None:
        plant_number = cast(PowerPlantNumber, 3)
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
        plant_number = cast(PowerPlantNumber, 3)
        empty_resources: Sequence[Resource] = []
        self._set_phase(GamePhase.BUY_RESOURCES)
        result = self.controller.remove_power_plant(
            PlayerColor.RED, plant_number, empty_resources
        )
        self.assertIsInstance(result, RequestError)
        self.auction.remove_power_plant.assert_not_called()

    def test_remove_power_plant_error_from_auction(self) -> None:
        plant_number = cast(PowerPlantNumber, 3)
        empty_resources: Sequence[Resource] = []
        error = RequestError("Nothing to remove.")
        self.auction.remove_power_plant.return_value = error
        result = self.controller.remove_power_plant(
            PlayerColor.RED, plant_number, empty_resources
        )
        self.assertIs(result, error)


if __name__ == "__main__":
    unittest.main()
