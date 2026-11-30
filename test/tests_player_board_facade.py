"""Unit tests for PlayerBoardFacade."""

from __future__ import annotations

import unittest
from typing import Sequence
from unittest.mock import create_autospec

from power_grid.interfaces import (
    InterfacePowerPlantMarketPlayerBoardFacade,
    InterfaceTownsPlayerBoardFacade,
)
from power_grid.player_board_facade import PlayerBoardFacade
from power_grid.player_money import PlayerMoney
from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.player_resources import PlayerResources
from power_grid.simple_types import (
    PlayerColor,
    PowerPlant,
    PowerPlantNumber,
    RequestError,
    Resource,
)


class PlayerBoardFacadeTests(unittest.TestCase):
    """Tests for PlayerBoardFacade coordinating concrete player components."""

    def setUp(self) -> None:
        self.color = PlayerColor.RED
        self.money = create_autospec(PlayerMoney, instance=True)
        self.power_plants = create_autospec(PlayerPowerPlants, instance=True)
        self.resources = create_autospec(PlayerResources, instance=True)
        self.market = create_autospec(
            InterfacePowerPlantMarketPlayerBoardFacade, instance=True
        )
        self.towns = create_autospec(
            InterfaceTownsPlayerBoardFacade, instance=True
        )

        self.money.current_money = 50
        self.resources.get_resources.return_value = []
        self.facade = PlayerBoardFacade(
            color=self.color,
            money=self.money,
            power_plants=self.power_plants,
            resources=self.resources,
            power_plant_market=self.market,
            towns=self.towns,
        )

    def test_best_power_plant_number(self) -> None:
        """Returns the highest owned PowerPlantNumber."""
        plant_number = PowerPlantNumber(12)
        self.power_plants.best_power_plant.return_value = plant_number

        self.assertEqual(self.facade.best_power_plant_number(), plant_number)

    def test_best_power_plant_number_when_none_owned(self) -> None:
        """Returns PowerPlantNumber(0) when the player owns no plants."""
        self.power_plants.best_power_plant.return_value = None

        self.assertEqual(
            self.facade.best_power_plant_number(), PowerPlantNumber(0)
        )

    def test_outstanding_money(self) -> None:
        """Returns the player's current Elektro balance."""
        self.assertEqual(self.facade.outstanding_money(), 50)

    def test_has_enough_money(self) -> None:
        """Delegates affordability check to PlayerMoney."""
        self.money.has_enough_money.return_value = True

        self.assertTrue(self.facade.has_enough_money(25))
        self.money.has_enough_money.assert_called_once_with(25)

    def test_spend_money(self) -> None:
        """Delegates deduction to PlayerMoney."""
        self.facade.spend_money(10)

        self.money.spend_money.assert_called_once_with(10)

    def test_number_of_connectable_cities(self) -> None:
        """Returns generation capacity from PlayerResources."""
        self.resources.number_of_connectable_cities.return_value = 4

        self.assertEqual(self.facade.number_of_connectable_cities(), 4)
        self.resources.number_of_connectable_cities.assert_called_once_with()

    def test_receive_power_plant(self) -> None:
        """Spends money, takes the plant from market, and adds it to PlayerPowerPlants."""
        plant_number = PowerPlantNumber(12)
        plant = PowerPlant(
            number=plant_number,
            resource_amount=2,
            number_of_cities=3,
            accepted_resources=[Resource.COAL],
        )
        self.market.take_power_plant.return_value = plant
        self.power_plants.receive_power_plant.return_value = True

        result = self.facade.receive_power_plant(plant_number, 20)

        self.assertTrue(result)
        self.money.spend_money.assert_called_once_with(20)
        self.market.take_power_plant.assert_called_once_with(plant_number)
        self.power_plants.receive_power_plant.assert_called_once_with(plant)

    def test_remove_power_plant_delegates_to_player_resources(self) -> None:
        """Delegates plant removal and resource discarding to PlayerResources."""
        plant_number = PowerPlantNumber(12)
        removed_resources: Sequence[Resource] = [Resource.COAL]
        self.resources.remove_power_plant.return_value = None

        result = self.facade.remove_power_plant(plant_number, removed_resources)

        self.assertIsNone(result)
        self.resources.remove_power_plant.assert_called_once_with(
            plant_number, removed_resources
        )

    def test_remove_power_plant_propagates_error(self) -> None:
        """Returns RequestError from PlayerResources on invalid removal."""
        plant_number = PowerPlantNumber(12)
        removed_resources: Sequence[Resource] = []
        error = RequestError("Cannot remove plant.")
        self.resources.remove_power_plant.return_value = error

        result = self.facade.remove_power_plant(plant_number, removed_resources)

        self.assertIs(result, error)

    def test_buy_resources_delegates_to_player_resources(self) -> None:
        """Delegates resource purchase validation and execution to PlayerResources."""
        resources_to_buy: Sequence[Resource] = [Resource.COAL, Resource.OIL]
        self.resources.buy_resources.return_value = None

        result = self.facade.buy_resources(resources_to_buy)

        self.assertIsNone(result)
        self.resources.buy_resources.assert_called_once_with(resources_to_buy)

    def test_use_power_plants_returns_error_without_paying(self) -> None:
        """Does not award income when PlayerResources.use_power_plant fails."""
        plant_numbers: Sequence[PowerPlantNumber] = [PowerPlantNumber(12)]
        resources_to_burn: Sequence[Resource] = [Resource.COAL]
        error = RequestError("Cannot burn those resources.")
        self.resources.use_power_plant.return_value = error

        result = self.facade.use_power_plants(plant_numbers, resources_to_burn)

        self.assertIs(result, error)
        self.towns.get_number_of_houses.assert_not_called()
        self.money.receive_money.assert_not_called()

    def test_use_power_plants_pays_for_owned_cities(self) -> None:
        """Pays for owned cities when plant capacity exceeds owned cities."""
        plant_numbers: Sequence[PowerPlantNumber] = [PowerPlantNumber(12)]
        resources_to_burn: Sequence[Resource] = [Resource.COAL]
        self.resources.use_power_plant.return_value = 3
        self.towns.get_number_of_houses.return_value = 2

        result = self.facade.use_power_plants(plant_numbers, resources_to_burn)

        self.assertIsNone(result)
        self.money.receive_money.assert_called_once_with(2)

    def test_use_power_plants_caps_payment_at_supplied_capacity(self) -> None:
        """Caps paid cities at plant generation capacity when player owns more cities."""
        plant_numbers: Sequence[PowerPlantNumber] = [PowerPlantNumber(12)]
        self.resources.use_power_plant.return_value = 2
        self.towns.get_number_of_houses.return_value = 5

        result = self.facade.use_power_plants(plant_numbers, [])

        self.assertIsNone(result)
        self.money.receive_money.assert_called_once_with(2)

    def test_state_formats_board_summary(self) -> None:
        """Formats player color, balance, best plant number, and resource names."""
        self.power_plants.best_power_plant.return_value = PowerPlantNumber(15)
        self.resources.get_resources.return_value = [
            Resource.COAL,
            Resource.URANIUM,
        ]

        state = self.facade.state()

        self.assertEqual(
            state,
            "PlayerBoard(color=RED, money=50, best_pp=15, resources=['COAL', 'URANIUM'])",
        )


if __name__ == "__main__":
    unittest.main()
