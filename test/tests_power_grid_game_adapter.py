"""Unit tests for PowerGridGameAdapter."""

from __future__ import annotations

import unittest
from unittest.mock import create_autospec

from power_grid.game_controller import GameController
from power_grid.power_grid_game_adapter import PowerGridGameAdapter
from power_grid.simple_types import (
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
    SerializedGameState,
)


class PowerGridGameAdapterTests(unittest.TestCase):
    """Tests primitive-to-domain conversion and error handling in PowerGridGameAdapter."""

    def setUp(self) -> None:
        self.controller = create_autospec(GameController, instance=True)
        self.controller.get_state.return_value = "serialized_state"
        self.adapter = PowerGridGameAdapter(self.controller)

    def test_select_power_plant_to_bid_success(self) -> None:
        """Converts player_id and plant number and returns SerializedGameState."""
        self.controller.select_power_plant_to_bid.return_value = None

        result = self.adapter.select_power_plant_to_bid(
            PlayerColor.RED.value, 10, 12
        )

        self.assertEqual(result, SerializedGameState("serialized_state"))
        self.controller.select_power_plant_to_bid.assert_called_once_with(
            PlayerColor.RED, PowerPlantNumber(10), 12
        )

    def test_select_power_plant_to_bid_invalid_player_id(self) -> None:
        """Returns RequestError without calling controller for unknown player_id."""
        result = self.adapter.select_power_plant_to_bid(999, 10, 12)

        self.assertIsInstance(result, RequestError)
        self.controller.select_power_plant_to_bid.assert_not_called()

    def test_select_power_plant_to_bid_propagates_controller_error(self) -> None:
        """Forwards RequestError returned by GameController."""
        error = RequestError("Wrong phase.")
        self.controller.select_power_plant_to_bid.return_value = error

        result = self.adapter.select_power_plant_to_bid(
            PlayerColor.RED.value, 10, 12
        )

        self.assertIs(result, error)

    def test_do_not_want_power_plant_success(self) -> None:
        """Converts player_id and returns SerializedGameState on success."""
        self.controller.do_not_want_power_plant.return_value = None

        result = self.adapter.do_not_want_power_plant(PlayerColor.BLUE.value)

        self.assertEqual(result, SerializedGameState("serialized_state"))
        self.controller.do_not_want_power_plant.assert_called_once_with(
            PlayerColor.BLUE
        )

    def test_bid_for_current_power_plant_success(self) -> None:
        """Forwards bid and returns SerializedGameState on success."""
        self.controller.bid_for_current_power_plant.return_value = None

        result = self.adapter.bid_for_current_power_plant(
            PlayerColor.GREEN.value, 22
        )

        self.assertEqual(result, SerializedGameState("serialized_state"))
        self.controller.bid_for_current_power_plant.assert_called_once_with(
            PlayerColor.GREEN, 22
        )

    def test_do_not_bid_for_current_power_plant_success(self) -> None:
        """Forwards pass on current auction and returns SerializedGameState."""
        self.controller.do_not_bid_for_current_power_plant.return_value = None

        result = self.adapter.do_not_bid_for_current_power_plant(
            PlayerColor.YELLOW.value
        )

        self.assertEqual(result, SerializedGameState("serialized_state"))
        self.controller.do_not_bid_for_current_power_plant.assert_called_once_with(
            PlayerColor.YELLOW
        )

    def test_remove_power_plant_decodes_resources_and_succeeds(self) -> None:
        """Decodes resource string symbols and forwards removal to controller."""
        self.controller.remove_power_plant.return_value = None

        result = self.adapter.remove_power_plant(
            PlayerColor.PURPLE.value, 4, "COGU"
        )

        self.assertEqual(result, SerializedGameState("serialized_state"))
        self.controller.remove_power_plant.assert_called_once_with(
            PlayerColor.PURPLE,
            PowerPlantNumber(4),
            [Resource.COAL, Resource.OIL, Resource.GARBAGE, Resource.URANIUM],
        )

    def test_remove_power_plant_invalid_resource_symbol(self) -> None:
        """Returns RequestError when an unknown resource character is provided."""
        result = self.adapter.remove_power_plant(
            PlayerColor.RED.value, 4, "CX"
        )

        self.assertIsInstance(result, RequestError)
        self.controller.remove_power_plant.assert_not_called()

    def test_buy_resources_success_and_empty_string(self) -> None:
        """Handles empty encoded resource string as passing the turn."""
        self.controller.buy_resources.return_value = None

        result = self.adapter.buy_resources(PlayerColor.BLACK.value, "")

        self.assertEqual(result, SerializedGameState("serialized_state"))
        self.controller.buy_resources.assert_called_once_with(
            PlayerColor.BLACK, []
        )

    def test_buy_houses_success(self) -> None:
        """Forwards town names and returns SerializedGameState."""
        self.controller.buy_houses.return_value = None
        towns = ["Essen", "Dortmund"]

        result = self.adapter.buy_houses(PlayerColor.RED.value, towns)

        self.assertEqual(result, SerializedGameState("serialized_state"))
        self.controller.buy_houses.assert_called_once_with(
            PlayerColor.RED, towns
        )

    def test_use_power_plants_success(self) -> None:
        """Converts plant numbers and encoded fuel string before calling controller."""
        self.controller.use_power_plants.return_value = None

        result = self.adapter.use_power_plants(
            PlayerColor.BLUE.value, [7, 11], "CCU"
        )

        self.assertEqual(result, SerializedGameState("serialized_state"))
        self.controller.use_power_plants.assert_called_once_with(
            PlayerColor.BLUE,
            [PowerPlantNumber(7), PowerPlantNumber(11)],
            [Resource.COAL, Resource.COAL, Resource.URANIUM],
        )

    def test_use_power_plants_invalid_player_or_resource(self) -> None:
        """Returns RequestError on invalid player_id or invalid fuel symbol."""
        bad_player = self.adapter.use_power_plants(-1, [7], "C")
        bad_fuel = self.adapter.use_power_plants(
            PlayerColor.RED.value, [7], "Z"
        )

        self.assertIsInstance(bad_player, RequestError)
        self.assertIsInstance(bad_fuel, RequestError)
        self.controller.use_power_plants.assert_not_called()


if __name__ == "__main__":
    unittest.main()
