"""Unit tests for GameController.

Save this file beside game_controller.py and run:

These tests focus on constructor behavior, phase guards, delegation, and error
propagation for the methods shown in the supplied GameController code. 
"""

import unittest
from unittest.mock import Mock

from power_grid.game_controller import GameController
from power_grid.simple_types import GamePhase, PlayerColor, RequestError


class GameControllerTests(unittest.TestCase):
    def setUp(self):
        self.players = list(PlayerColor)
        self.boards = {
            player: Mock(name=f"board_{player}") for player in self.players
        }

        self.determine_order = Mock(name="determine_order")
        self.determine_order.determine_player_order.return_value = self.players

        self.auction = Mock(name="auction")
        self.buying_resources = Mock(name="buying_resources")
        self.building_houses = Mock(name="building_houses")
        self.bureaucracy = Mock(name="bureaucracy")

        self.controller = GameController(
            player_boards=self.boards,
            determine_order=self.determine_order,
            auction=self.auction,
            buying_resources=self.buying_resources,
            building_houses=self.building_houses,
            bureaucracy=self.bureaucracy,
        )

    def test_initializes_in_auction_phase_and_starts_round(self):
        self.assertIs(self.controller.game_phase, GamePhase.AUCTION_POWER_PLANTS)
        self.assertIs(self.controller.is_first_turn, True)

    def test_select_power_plant_rejects_wrong_phase(self):
        self.controller.game_phase = GamePhase.BUY_RESOURCES

        result = self.controller.select_power_plant_to_bid(
            self.players[0], 3, 10
        )

        self.assertIsInstance(result, RequestError)
        self.auction.select_power_plant_to_bid.assert_not_called()

    def test_select_power_plant_delegates_and_returns_none_on_success(self):
        player = self.players[0]
        power_plant_number = 3
        self.auction.select_power_plant_to_bid.return_value = None

        result = self.controller.select_power_plant_to_bid(
            player, power_plant_number, 10
        )

        self.assertIsNone(result)
        self.auction.select_power_plant_to_bid.assert_called_once_with(
            player, power_plant_number, 10
        )

    def test_select_power_plant_propagates_request_error(self):
        player = self.players[0]
        expected = RequestError("invalid bid")
        self.auction.select_power_plant_to_bid.return_value = expected

        result = self.controller.select_power_plant_to_bid(player, 3, 10)

        self.assertIs(result, expected)

    def test_do_not_want_power_plant_rejects_wrong_phase(self):
        self.controller.game_phase = GamePhase.BUY_RESOURCES
        player = self.players[0]

        result = self.controller.do_not_want_power_plant(player)

        self.assertIsInstance(result, RequestError)
        self.auction.do_not_want_power_plant.assert_not_called()

    def test_do_not_want_power_plant_delegates_and_returns_none(self):
        player = self.players[0]
        self.auction.do_not_want_power_plant.return_value = None

        result = self.controller.do_not_want_power_plant(player)

        self.assertIsNone(result)
        self.auction.do_not_want_power_plant.assert_called_once_with(player)

    def test_do_not_want_power_plant_propagates_request_error(self):
        expected = RequestError("auction rejected the action")
        self.auction.do_not_want_power_plant.return_value = expected

        result = self.controller.do_not_want_power_plant(self.players[0])

        self.assertIs(result, expected)

    def test_bid_for_current_power_plant_rejects_wrong_phase(self):
        self.controller.game_phase = GamePhase.BUY_RESOURCES

        result = self.controller.bid_for_current_power_plant(
            self.players[0], 12
        )

        self.assertIsInstance(result, RequestError)
        self.auction.bid_for_current_power_plant.assert_not_called()

    def test_bid_for_current_power_plant_passes_player_value_to_auction(self):
        player = self.players[0]
        self.auction.bid_for_current_power_plant.return_value = None

        result = self.controller.bid_for_current_power_plant(player, 12)

        self.assertIsNone(result)
        self.auction.bid_for_current_power_plant.assert_called_once_with(
            player.value, 12
        )

    def test_bid_for_current_power_plant_propagates_request_error(self):
        expected = RequestError("bid rejected")
        self.auction.bid_for_current_power_plant.return_value = expected

        result = self.controller.bid_for_current_power_plant(
            self.players[0], 12
        )

        self.assertIs(result, expected)

    def test_do_not_bid_rejects_wrong_phase(self):
        self.controller.game_phase = GamePhase.BUY_RESOURCES

        result = self.controller.do_not_bid_for_current_power_plant(
            self.players[0]
        )

        self.assertIsInstance(result, RequestError)
        self.auction.do_not_bid_for_current_power_plant.assert_not_called()

    def test_remove_power_plant_rejects_wrong_phase(self):
        self.controller.game_phase = GamePhase.BUY_RESOURCES

        result = self.controller.remove_power_plant(
            self.players[0], 3, []
        )

        self.assertIsInstance(result, RequestError)
        self.auction.remove_power_plant.assert_not_called()

    def test_do_not_bid_passes_player_value_to_auction(self):
        player = self.players[0]
        self.auction.do_not_bid_for_current_power_plant.return_value = None

        result = self.controller.do_not_bid_for_current_power_plant(player)

        self.assertIsNone(result)
        self.auction.do_not_bid_for_current_power_plant.assert_called_once_with(
            player.value
        )

    def test_remove_power_plant_delegates_arguments(self):
        player = self.players[0]
        resources = []
        self.auction.remove_power_plant.return_value = None

        result = self.controller.remove_power_plant(player, 3, resources)

        self.assertIsNone(result)
        self.auction.remove_power_plant.assert_called_once_with(
            player, 3, resources
        )

    def test_auction_error_does_not_advance_phase(self):
        expected = RequestError("auction rejected the action")
        self.auction.do_not_want_power_plant.return_value = expected
        original_phase = self.controller.game_phase

        result = self.controller.do_not_want_power_plant(self.players[0])

        self.assertIs(result, expected)
        self.assertIs(self.controller.game_phase, original_phase)

    def test_buy_resources_rejects_wrong_phase(self):
        self.controller.game_phase = GamePhase.AUCTION_POWER_PLANTS

        result = self.controller.buy_resources(self.players[0], [])

        self.assertIsInstance(result, RequestError)
        self.buying_resources.buy_resources.assert_not_called()

    def test_buy_resources_delegates_when_in_buy_resources_phase(self):
        self.controller.game_phase = GamePhase.BUY_RESOURCES
        player = self.players[0]
        resources = []
        self.buying_resources.buy_resources.return_value = None

        result = self.controller.buy_resources(player, resources)

        self.assertIsNone(result)
        self.buying_resources.buy_resources.assert_called_once_with(
            player, resources
        )

    def test_buy_resources_propagates_request_error(self):
        self.controller.game_phase = GamePhase.BUY_RESOURCES
        expected = RequestError("resource purchase rejected")
        self.buying_resources.buy_resources.return_value = expected

        result = self.controller.buy_resources(self.players[0], [])

        self.assertIs(result, expected)

    def test_buy_resources_error_does_not_advance_phase(self):
        self.controller.game_phase = GamePhase.BUY_RESOURCES
        self.buying_resources.buy_resources.return_value = RequestError(
            "not enough money"
        )

        result = self.controller.buy_resources(self.players[0], [])

        self.assertIsInstance(result, RequestError)
        self.assertIs(self.controller.game_phase, GamePhase.BUY_RESOURCES)


if __name__ == "__main__":
    unittest.main()
