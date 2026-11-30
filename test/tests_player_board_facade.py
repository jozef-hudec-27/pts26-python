"""Unit tests for PlayerBoardFacade.

This module uses unittest.mock so the tests do not depend on concrete
implementations of the facade's collaborators.
"""

from __future__ import annotations

import unittest
from typing import Sequence
from unittest.mock import Mock

from player_board_facade import PlayerBoardFacade
from simple_types import PlayerColor, PowerPlantNumber, RequestError, Resource


class PlayerBoardFacadeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.color = next(iter(PlayerColor))
        self.plant_number = PowerPlantNumber(3)
        self.resource = next(iter(Resource))

        self.money = Mock()
        self.money.current_money = 50
        self.money.has_enough_money.return_value = True

        self.power_plants = Mock()
        self.power_plants.best_power_plant.return_value = self.plant_number
        self.power_plants.receive_power_plant.return_value = True
        self.power_plants.can_store_resources.return_value = True
        self.power_plants.use_power_plant.return_value = 3
        self.power_plants.remove_power_plant.return_value = None

        self.resources = Mock()
        self.resources.resources = []
        self.resources.buy_resources.return_value = None
        self.resources.remove_power_plant.return_value = None
        self.resources.use_power_plant.return_value = None

        self.market = Mock()
        self.market.take_power_plant.return_value = Mock()

        self.towns = Mock()
        self.towns.get_number_of_houses.return_value = 4

        self.facade = PlayerBoardFacade(
            color=self.color,
            money=self.money,
            power_plants=self.power_plants,
            resources=self.resources,
            power_plant_market=self.market,
            towns=self.towns,
        )

    def test_best_power_plant_number_returns_power_plant_value(self) -> None:
        self.assertEqual(
            self.facade.best_power_plant_number(),
            self.plant_number,
        )
        self.power_plants.best_power_plant.assert_called_once_with()

    def test_best_power_plant_number_returns_none_when_no_plants(self) -> None:
        self.power_plants.best_power_plant.return_value = None

        self.assertIsNone(self.facade.best_power_plant_number())

    def test_outstanding_money_returns_current_balance(self) -> None:
        self.assertEqual(self.facade.outstanding_money(), 50)

    def test_has_enough_money_delegates_to_money_facade(self) -> None:
        self.assertTrue(self.facade.has_enough_money(25))
        self.money.has_enough_money.assert_called_once_with(25)

    def test_spend_money_delegates_to_money_facade(self) -> None:
        self.facade.spend_money(12)
        self.money.spend_money.assert_called_once_with(12)

    def test_number_of_connectable_cities_uses_player_color(self) -> None:
        self.assertEqual(self.facade.number_of_connectable_cities(), 4)
        self.towns.get_number_of_houses.assert_called_once_with(self.color)

    def test_receive_power_plant_spends_money_takes_plant_and_adds_it(self) -> None:
        market_plant = Mock()
        self.market.take_power_plant.return_value = market_plant
        self.power_plants.receive_power_plant.return_value = True

        result = self.facade.receive_power_plant(self.plant_number, 20)

        self.assertTrue(result)
        self.money.spend_money.assert_called_once_with(20)
        self.market.take_power_plant.assert_called_once_with(self.plant_number)
        self.power_plants.receive_power_plant.assert_called_once_with(market_plant)

    def test_receive_power_plant_returns_false_when_player_must_remove_a_plant(
        self,
    ) -> None:
        self.power_plants.receive_power_plant.return_value = False

        result = self.facade.receive_power_plant(self.plant_number, 20)

        self.assertFalse(result)

    def test_remove_power_plant_returns_power_plant_error_without_removing_resources(
        self,
    ) -> None:
        error = RequestError("Cannot remove power plant.")
        self.power_plants.remove_power_plant.return_value = error
        removed_resources: Sequence[Resource] = [self.resource]

        result = self.facade.remove_power_plant(
            self.plant_number,
            removed_resources,
        )

        self.assertIs(result, error)
        self.power_plants.remove_power_plant.assert_called_once_with(
            self.plant_number,
            removed_resources,
        )
        self.resources.remove_power_plant.assert_not_called()

    def test_remove_power_plant_delegates_to_resource_facade_on_success(
        self,
    ) -> None:
        removed_resources: Sequence[Resource] = [self.resource]

        result = self.facade.remove_power_plant(
            self.plant_number,
            removed_resources,
        )

        self.assertIsNone(result)
        self.resources.remove_power_plant.assert_called_once_with(
            self.plant_number,
            removed_resources,
        )

    def test_buy_resources_checks_existing_and_requested_resources(self) -> None:
        existing_resource = self.resource
        requested_resource = next(
            resource for resource in Resource if resource != existing_resource
        )
        self.resources.resources = [existing_resource]
        requested_resources: Sequence[Resource] = [requested_resource]

        result = self.facade.buy_resources(requested_resources)

        self.assertIsNone(result)
        self.power_plants.can_store_resources.assert_called_once_with(
            [existing_resource, requested_resource]
        )
        self.resources.buy_resources.assert_called_once_with(requested_resources)

    def test_use_power_plants_returns_power_plant_error_without_burning_resources(
        self,
    ) -> None:
        error = RequestError("Invalid power plant selection.")
        ppns: Sequence[PowerPlantNumber] = [self.plant_number]
        resources_to_burn: Sequence[Resource] = [self.resource]
        self.power_plants.use_power_plant.return_value = error

        result = self.facade.use_power_plants(ppns, resources_to_burn)

        self.assertIs(result, error)
        self.resources.use_power_plant.assert_not_called()
        self.money.receive_money.assert_not_called()

    def test_use_power_plants_returns_resource_error_without_payment(self) -> None:
        error = RequestError("Insufficient resources.")
        ppns: Sequence[PowerPlantNumber] = [self.plant_number]
        resources_to_burn: Sequence[Resource] = [self.resource]
        self.resources.use_power_plant.return_value = error

        result = self.facade.use_power_plants(ppns, resources_to_burn)

        self.assertIs(result, error)
        self.money.receive_money.assert_not_called()

    def test_use_power_plants_pays_for_cities_actually_owned(self) -> None:
        ppns: Sequence[PowerPlantNumber] = [self.plant_number]
        resources_to_burn: Sequence[Resource] = [self.resource]
        self.power_plants.use_power_plant.return_value = 3
        self.towns.get_number_of_houses.return_value = 5

        result = self.facade.use_power_plants(ppns, resources_to_burn)

        self.assertIsNone(result)
        self.resources.use_power_plant.assert_called_once_with(
            ppns,
            resources_to_burn,
        )
        self.money.receive_money.assert_called_once_with(3)

    def test_use_power_plants_does_not_pay_for_more_than_supplied_capacity(
        self,
    ) -> None:
        ppns: Sequence[PowerPlantNumber] = [self.plant_number]
        resources_to_burn: Sequence[Resource] = [self.resource]
        self.power_plants.use_power_plant.return_value = 6
        self.towns.get_number_of_houses.return_value = 2

        result = self.facade.use_power_plants(ppns, resources_to_burn)

        self.assertIsNone(result)
        self.money.receive_money.assert_called_once_with(2)

    def test_state_includes_player_details_and_best_plant(self) -> None:
        self.resources.resources = [self.resource]
        expected = (
            f"PlayerBoard(color={self.color.name}, "
            f"money=50, "
            f"best_pp={self.plant_number}, "
            f"resources={[self.resource.name]})"
        )

        self.assertEqual(self.facade.state(), expected)

    def test_state_handles_no_power_plants(self) -> None:
        self.power_plants.best_power_plant.return_value = None
        self.resources.resources = []

        expected = (
            f"PlayerBoard(color={self.color.name}, "
            f"money=50, "
            f"best_pp=, "
            f"resources={[]})"
        )

        self.assertEqual(self.facade.state(), expected)


if __name__ == "__main__":
    unittest.main()

