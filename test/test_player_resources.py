# pylint: disable=bad-indentation, line-too-long
"""Checks resource transactions with real money, plants, market and supply."""

import json
import unittest

from power_grid.player_money import PlayerMoney
from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.player_resources import PlayerResources
from power_grid.resource_market import ResourceMarket
from power_grid.resource_pool import ResourcePool
from power_grid.simple_types import PlayerColor, PowerPlant, PowerPlantNumber, RequestError, Resource


class TestPlayerResources(unittest.TestCase):
    """Checks successful operations and unchanged state after invalid requests."""

    def setUp(self) -> None:
        """Creates a player with coal, oil and ecological power plants."""
        plants = [PowerPlant(PowerPlantNumber(4), 2, 1, [Resource.COAL]),
                  PowerPlant(PowerPlantNumber(3), 2, 1, [Resource.OIL]), PowerPlant(PowerPlantNumber(13), 0, 1)]
        self.power_plants = PlayerPowerPlants(3, plants)
        self.resource_pool = ResourcePool([Resource.OIL] * 6 + [Resource.GARBAGE] * 15 + [Resource.URANIUM] * 10)
        refilling_pattern = {step: {resource: 0 for resource in Resource} for step in (1, 2, 3)}
        self.resource_market = ResourceMarket(self.resource_pool, [Resource.COAL] * 22 + [Resource.OIL] * 16 + [
            Resource.GARBAGE] * 9 + [Resource.URANIUM] * 2, refilling_pattern)
        self.player_money = PlayerMoney(PlayerColor.RED)
        self.player_resources = PlayerResources(self.power_plants, self.resource_market, self.resource_pool, self.player_money, [
            Resource.COAL, Resource.COAL, Resource.OIL, Resource.OIL])

    def snapshot(self) -> tuple[list[Resource], int, str]:
        """Captures inventory, money, market and its embedded supply state."""
        return self.player_resources.get_resources(), self.player_money.current_money, self.resource_market.to_string()

    def test_purchase_pays_exact_price_and_updates_inventory(self) -> None:
        """Buys two coal tokens costing one and two Elektro respectively."""
        requested = [Resource.COAL, Resource.COAL]
        self.assertIsNone(self.player_resources.buy_resources(requested))
        self.assertEqual(self.player_money.current_money, 47)
        self.assertEqual(self.player_resources.get_resources().count(Resource.COAL), 4)
        self.assertEqual(json.loads(self.resource_market.to_string())["coal"], 20)
        self.assertEqual(requested, [Resource.COAL, Resource.COAL])

    def test_capacity_and_resource_type_errors_preserve_state(self) -> None:
        """Includes existing fuel when checking capacity and rejects unusable fuel."""
        before = self.snapshot()
        for requested in ([Resource.COAL] * 3, [Resource.GARBAGE]):
            with self.subTest(requested=requested):
                self.assertIsInstance(self.player_resources.buy_resources(requested), RequestError)
                self.assertEqual(self.snapshot(), before)

    def test_unaffordable_purchase_preserves_state(self) -> None:
        """Rejects a three-Elektro purchase when only one Elektro remains."""
        self.player_money.spend_money(49)
        before = self.snapshot()
        self.assertIsInstance(self.player_resources.buy_resources([Resource.COAL, Resource.COAL]), RequestError)
        self.assertEqual(self.snapshot(), before)

    def test_unavailable_resources_preserve_state(self) -> None:
        """Rejects an otherwise affordable purchase from an empty market."""
        self.resource_market.take_resources([Resource.COAL] * 22)
        before = self.snapshot()
        self.assertIsInstance(self.player_resources.buy_resources([Resource.COAL]), RequestError)
        self.assertEqual(self.snapshot(), before)

    def test_initial_inventory_is_validated_and_copied(self) -> None:
        """Rejects excess initial fuel and prevents changes through caller lists."""
        resources = [Resource.COAL, Resource.COAL]
        player_resources = PlayerResources(self.power_plants, self.resource_market, self.resource_pool, self.player_money, resources)
        resources.clear()
        exported_resources = player_resources.get_resources()
        exported_resources.clear()
        self.assertEqual(player_resources.get_resources(), [Resource.COAL, Resource.COAL])
        with self.assertRaises(ValueError):
            PlayerResources(self.power_plants, self.resource_market, self.resource_pool, self.player_money, [
                Resource.COAL] * 5)

    def test_burning_fuel_returns_it_to_supply_without_paying_income(self) -> None:
        """Consumes exactly the selected fuel and reports the plant's capacity."""
        self.assertEqual(self.player_resources.number_of_connectable_cities(), 3)
        self.assertEqual(self.player_resources.use_power_plant([PowerPlantNumber(4)], [Resource.COAL,
                                                                                       Resource.COAL]), 1)
        self.assertEqual(self.player_resources.get_resources(), [Resource.OIL, Resource.OIL])
        self.assertEqual(json.loads(self.resource_pool.to_string())["coal"], 2)
        self.assertEqual(json.loads(self.resource_market.to_string())["coal"], 22)
        self.assertEqual(self.player_money.current_money, 50)
        self.assertEqual(self.player_resources.number_of_connectable_cities(), 2)
        before = self.snapshot()
        self.assertIsInstance(self.player_resources.use_power_plant([PowerPlantNumber(4)], [Resource.COAL,
                                                                                            Resource.COAL]), RequestError)
        self.assertEqual(self.snapshot(), before)

    def test_invalid_plant_selection_or_fuel_preserves_state(self) -> None:
        """Rejects unknown plants, repeated plants, wrong fuel and missing fuel."""
        requests = [([PowerPlantNumber(99)], []), ([PowerPlantNumber(13), PowerPlantNumber(13)], []),
                    ([PowerPlantNumber(4)], [Resource.OIL, Resource.OIL]), ([PowerPlantNumber(4)], [Resource.COAL]),
                    ([], [Resource.COAL])]
        before = self.snapshot()
        for ppns, resources in requests:
            with self.subTest(ppns=ppns, resources=resources):
                self.assertIsInstance(self.player_resources.use_power_plant(ppns, resources), RequestError)
                self.assertEqual(self.snapshot(), before)

    def test_empty_actions_and_ecological_plant_do_not_consume_fuel(self) -> None:
        """Allows passing and running a plant that needs no resources."""
        before = self.snapshot()
        self.assertIsNone(self.player_resources.buy_resources([]))
        self.assertEqual(self.player_resources.use_power_plant([], []), 0)
        self.assertEqual(self.player_resources.use_power_plant([PowerPlantNumber(13)], []), 1)
        self.assertEqual(self.snapshot(), before)

    def test_scrapping_passes_remaining_inventory_and_returns_discards(self) -> None:
        """Removes the oil plant while preserving coal stored in another plant."""
        self.assertIsNone(self.player_resources.remove_power_plant(PowerPlantNumber(3), [Resource.OIL, Resource.OIL]))
        self.assertEqual(self.player_resources.get_resources(), [Resource.COAL, Resource.COAL])
        self.assertEqual(json.loads(self.resource_pool.to_string())["oil"], 8)
        self.assertEqual(self.player_money.current_money, 50)
        self.assertIsInstance(self.power_plants.use_power_plant([PowerPlantNumber(3)], [Resource.OIL,
                                                                                        Resource.OIL]), RequestError)
        self.assertEqual(self.player_resources.number_of_connectable_cities(), 2)

    def test_invalid_scrapping_preserves_resources_and_plants(self) -> None:
        """Rejects nonexistent discards, an unknown plant and insufficient storage."""
        before = self.snapshot()
        for ppn, resources in ((PowerPlantNumber(3), [Resource.OIL] * 3), (PowerPlantNumber(99), [Resource.OIL] * 2),
                               (PowerPlantNumber(3), [Resource.OIL])):
            with self.subTest(ppn=ppn, resources=resources):
                self.assertIsInstance(self.player_resources.remove_power_plant(ppn, resources), RequestError)
                self.assertEqual(self.snapshot(), before)
                self.assertEqual(self.power_plants.use_power_plant([PowerPlantNumber(3)], [Resource.OIL,
                                                                                           Resource.OIL]), 1)

    def test_newly_received_plant_cannot_be_scrapped(self) -> None:
        """Keeps the newly bought plant when its purchase exceeds the plant limit."""
        self.assertFalse(self.power_plants.receive_power_plant(PowerPlant(PowerPlantNumber(18), 0, 2)))
        before = self.snapshot()
        self.assertIsInstance(self.player_resources.remove_power_plant(PowerPlantNumber(18), []), RequestError)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.power_plants.best_power_plant(), PowerPlantNumber(18))


if __name__ == "__main__":
    unittest.main()
