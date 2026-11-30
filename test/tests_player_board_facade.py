"""Unit tests for PlayerBoardFacade.
"""

from __future__ import annotations

import unittest
from typing import Sequence, cast
from unittest.mock import create_autospec

from power_grid.interfaces import (
    InterfacePlayerMoneyPlayerBoardFacade,
    InterfacePlayerResourcesPlayerBoardFacade,
    InterfacePowerPlantMarketPlayerBoardFacade,
    InterfaceTownsPlayerBoardFacade,
)
from power_grid.player_board_facade import PlayerBoardFacade
from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.simple_types import PlayerColor, PowerPlantNumber, RequestError, Resource


class PlayerBoardFacadeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.color = next(iter(PlayerColor))
        self.money = create_autospec(
            InterfacePlayerMoneyPlayerBoardFacade, instance=True
        )
        self.power_plants = create_autospec(PlayerPowerPlants, instance=True)
        self.resources = create_autospec(
            InterfacePlayerResourcesPlayerBoardFacade, instance=True
        )
        self.market = create_autospec(
            InterfacePowerPlantMarketPlayerBoardFacade, instance=True
        )
        self.towns = create_autospec(
            InterfaceTownsPlayerBoardFacade, instance=True
        )

        self.money.current_money = 50
        self.resources.resources = []
        self.facade = PlayerBoardFacade(
            color=self.color,
            money=self.money,
            power_plants=self.power_plants,
            resources=self.resources,
            power_plant_market=self.market,
            towns=self.towns,
        )

    def test_best_power_plant_number(self) -> None:
        plant_number = cast(PowerPlantNumber, 12)
        self.power_plants.best_power_plant.return_value = plant_number

        self.assertEqual(self.facade.best_power_plant_number(), plant_number)

    def test_best_power_plant_number_when_none_owned(self) -> None:
        self.power_plants.best_power_plant.return_value = None

        self.assertIsNone(self.facade.best_power_plant_number())

    def test_outstanding_money(self) -> None:
        self.assertEqual(self.facade.outstanding_money(), 50)

    def test_has_enough_money(self) -> None:
        self.money.has_enough_money.return_value = True

        self.assertTrue(self.facade.has_enough_money(25))
        self.money.has_enough_money.assert_called_once_with(25)

    def test_spend_money(self) -> None:
        self.facade.spend_money(10)

        self.money.spend_money.assert_called_once_with(10)

    def test_number_of_connectable_cities(self) -> None:
        self.towns.get_number_of_houses.return_value = 4

        self.assertEqual(self.facade.number_of_connectable_cities(), 4)
        self.towns.get_number_of_houses.assert_called_once_with(self.color)

    def test_receive_power_plant(self) -> None:
        plant_number = cast(PowerPlantNumber, 12)
        plant = cast(object, object())
        self.market.take_power_plant.return_value = plant
        self.power_plants.receive_power_plant.return_value = True

        result = self.facade.receive_power_plant(plant_number, 20)

        self.assertTrue(result)
        self.money.spend_money.assert_called_once_with(20)
        self.market.take_power_plant.assert_called_once_with(plant_number)
        self.power_plants.receive_power_plant.assert_called_once_with(plant)

    def test_remove_power_plant_stops_on_plant_error(self) -> None:
        plant_number = cast(PowerPlantNumber, 12)
        removed_resources: Sequence[Resource] = []
        error = RequestError("Cannot remove plant.")

        self.power_plants.remove_power_plant.return_value = error

        result = self.facade.remove_power_plant(plant_number, removed_resources)

        self.assertIs(result, error)
        self.resources.remove_power_plant.assert_not_called()

    def test_remove_power_plant_updates_resources_after_success(self) -> None:
        plant_number = cast(PowerPlantNumber, 12)
        removed_resources: Sequence[Resource] = []
        self.power_plants.remove_power_plant.return_value = None
        self.resources.remove_power_plant.return_value = None

        result = self.facade.remove_power_plant(plant_number, removed_resources)

        self.assertIsNone(result)
        self.power_plants.remove_power_plant.assert_called_once_with(
            plant_number, removed_resources
        )
        self.resources.remove_power_plant.assert_called_once_with(
            plant_number, removed_resources
        )

    def test_buy_resources_rejects_unstorable_resources(self) -> None:
        resource = cast(Resource, object())
        resources_to_buy: Sequence[Resource] = [resource]
        self.resources.resources = []
        self.power_plants.can_store_resources.return_value = False

        result = self.facade.buy_resources(resources_to_buy)

        self.assertIsInstance(result, RequestError)
        self.assertEqual(
            str(result),
            "Cannot store these resources on the player's power plants.",
        )
        self.resources.buy_resources.assert_not_called()

    def test_buy_resources_delegates_when_storable(self) -> None:
        resource = cast(Resource, object())
        resources_to_buy: Sequence[Resource] = [resource]
        self.resources.resources = []
        self.power_plants.can_store_resources.return_value = True
        self.resources.buy_resources.return_value = None

        result = self.facade.buy_resources(resources_to_buy)

        self.assertIsNone(result)
        self.power_plants.can_store_resources.assert_called_once_with([resource])
        self.resources.buy_resources.assert_called_once_with(resources_to_buy)

    def test_use_power_plants_returns_power_plant_error(self) -> None:
        plant_number = cast(PowerPlantNumber, 12)
        resource = cast(Resource, object())
        plant_numbers: Sequence[PowerPlantNumber] = [plant_number]
        resources_to_burn: Sequence[Resource] = [resource]
        error = RequestError("Invalid plant selection.")
        self.power_plants.use_power_plant.return_value = error

        result = self.facade.use_power_plants(plant_numbers, resources_to_burn)

        self.assertIs(result, error)
        self.resources.use_power_plant.assert_not_called()
        self.money.receive_money.assert_not_called()

    def test_use_power_plants_returns_resource_error(self) -> None:
        plant_number = cast(PowerPlantNumber, 12)
        resource = cast(Resource, object())
        plant_numbers: Sequence[PowerPlantNumber] = [plant_number]
        resources_to_burn: Sequence[Resource] = [resource]
        error = RequestError("Cannot burn those resources.")
        self.power_plants.use_power_plant.return_value = 3
        self.resources.use_power_plant.return_value = error

        result = self.facade.use_power_plants(plant_numbers, resources_to_burn)

        self.assertIs(result, error)
        self.money.receive_money.assert_not_called()

    def test_use_power_plants_pays_for_owned_cities(self) -> None:
        plant_number = cast(PowerPlantNumber, 12)
        resource = cast(Resource, object())
        plant_numbers: Sequence[PowerPlantNumber] = [plant_number]
        resources_to_burn: Sequence[Resource] = [resource]
        self.power_plants.use_power_plant.return_value = 3
        self.resources.use_power_plant.return_value = None
        self.towns.get_number_of_houses.return_value = 2

        result = self.facade.use_power_plants(plant_numbers, resources_to_burn)

        self.assertIsNone(result)
        self.money.receive_money.assert_called_once_with(2)

    def test_use_power_plants_caps_payment_at_supplied_capacity(self) -> None:
        plant_number = cast(PowerPlantNumber, 12)
        plant_numbers: Sequence[PowerPlantNumber] = [plant_number]
        self.power_plants.use_power_plant.return_value = 2
        self.resources.use_power_plant.return_value = None
        self.towns.get_number_of_houses.return_value = 5

        result = self.facade.use_power_plants(plant_numbers, [])

        self.assertIsNone(result)
        self.money.receive_money.assert_called_once_with(2)

    def test_state_with_power_plant(self) -> None:
        plant_number = cast(PowerPlantNumber, 12)
        resource = next(iter(Resource))
        self.power_plants.best_power_plant.return_value = plant_number
        self.resources.resources = [resource]

        result = self.facade.state()

        self.assertEqual(
            result,
            "PlayerBoard("
            f"color={self.color.name}, "
            "money=50, "
            f"best_pp={plant_number}, "
            f"resources={[resource.name]})",
        )

    def test_state_without_power_plant(self) -> None:
        self.power_plants.best_power_plant.return_value = None
        self.resources.resources = []

        result = self.facade.state()

        self.assertEqual(
            result,
            f"PlayerBoard(color={self.color.name}, money=50, best_pp=, resources=[])",
        )


if __name__ == "__main__":
    unittest.main()
