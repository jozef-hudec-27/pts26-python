# pylint: disable=bad-indentation, line-too-long
"""Checks resource purchases, consumption and refill across real components."""

import json
import unittest

from power_grid.buying_resources import BuyingResources
from power_grid.player_money import PlayerMoney
from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.player_resources import PlayerResources
from power_grid.resource_market import ResourceMarket
from power_grid.resource_pool import ResourcePool
from power_grid.simple_types import PhaseStatus, PlayerColor, PowerPlant, PowerPlantNumber, RequestError, Resource


class TestResourceBuyingIntegration(unittest.TestCase):
    """Checks the four contributed classes with the existing market and plants."""

    def test_purchase_production_income_and_refill(self) -> None:
        """Runs both players through buying and returns used resources to the market."""
        resource_pool = ResourcePool([Resource.OIL] * 6 + [Resource.GARBAGE] * 15 + [Resource.URANIUM] * 10)
        refilling_pattern = {step: {Resource.COAL: 3, Resource.OIL: 2, Resource.GARBAGE: 0, Resource.URANIUM: 0} for
                             step in (1, 2, 3)}
        resource_market = ResourceMarket(resource_pool, [Resource.COAL] * 24 + [Resource.OIL] * 18 + [
            Resource.GARBAGE] * 9 + [Resource.URANIUM] * 2, refilling_pattern)
        red_money = PlayerMoney(PlayerColor.RED)
        blue_money = PlayerMoney(PlayerColor.BLUE)
        red_plants = PlayerPowerPlants(3, [PowerPlant(PowerPlantNumber(4), 2, 1, [Resource.COAL])])
        blue_plants = PlayerPowerPlants(3, [PowerPlant(PowerPlantNumber(3), 2, 1, [Resource.OIL])])
        red_resources = PlayerResources(red_plants, resource_market, resource_pool, red_money)
        blue_resources = PlayerResources(blue_plants, resource_market, resource_pool, blue_money)
        phase = BuyingResources({PlayerColor.RED: red_resources, PlayerColor.BLUE: blue_resources})

        phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.assertIsInstance(phase.buy_resources(PlayerColor.RED, [Resource.COAL, Resource.COAL]), RequestError)
        self.assertEqual(phase.buy_resources(PlayerColor.BLUE, [Resource.OIL,
                                                                Resource.OIL]), PhaseStatus.PHASE_CONTINUES)
        self.assertEqual(phase.buy_resources(PlayerColor.RED, [Resource.COAL, Resource.COAL]), PhaseStatus.PHASE_ENDS)
        self.assertEqual((red_money.current_money, blue_money.current_money), (48, 44))
        self.assertEqual(red_resources.use_power_plant([PowerPlantNumber(4)], [Resource.COAL, Resource.COAL]), 1)
        self.assertEqual(blue_resources.use_power_plant([PowerPlantNumber(3)], [Resource.OIL, Resource.OIL]), 1)

        # Each player has one supplied city in this scenario.
        red_money.receive_money(1)
        blue_money.receive_money(1)
        self.assertEqual((red_money.current_money, blue_money.current_money), (70, 66))
        self.assertEqual((red_resources.get_resources(), blue_resources.get_resources()), ([], []))
        self.assertEqual(json.loads(resource_pool.to_string()), {"coal": 2, "oil": 8, "garbage": 15, "uranium": 10})
        resource_market.refill()
        state = json.loads(resource_market.to_string())
        self.assertEqual((state["coal"], state["oil"]), (24, 18))
        self.assertEqual(state["pool"], {"coal": 0, "oil": 6, "garbage": 15, "uranium": 10})

    def test_usa_storage_purchase_retry_and_shared_supply(self) -> None:
        """Buys coal from market and supply after an unavailable request is rejected."""
        resource_pool = ResourcePool([Resource.COAL], coal_storage_enabled=True)
        refilling_pattern = {step: {Resource.COAL: 1, Resource.OIL: 0, Resource.GARBAGE: 0, Resource.URANIUM: 0} for
                             step in (1, 2, 3)}
        resource_market = ResourceMarket(resource_pool, [Resource.COAL], refilling_pattern)
        red_money = PlayerMoney(PlayerColor.RED)
        red_plants = PlayerPowerPlants(3, [PowerPlant(PowerPlantNumber(4), 2, 1, [Resource.COAL])])
        blue_plants = PlayerPowerPlants(3, [PowerPlant(PowerPlantNumber(13), 0, 1)])
        red_resources = PlayerResources(red_plants, resource_market, resource_pool, red_money)
        blue_resources = PlayerResources(blue_plants, resource_market, resource_pool, PlayerMoney(PlayerColor.BLUE))
        phase = BuyingResources({PlayerColor.RED: red_resources, PlayerColor.BLUE: blue_resources})
        phase.start_phase([PlayerColor.RED, PlayerColor.BLUE])
        self.assertEqual(phase.buy_resources(PlayerColor.BLUE, []), PhaseStatus.PHASE_CONTINUES)
        before = (phase.get_state(), resource_market.to_string(), red_money.current_money)
        self.assertIsInstance(phase.buy_resources(PlayerColor.RED, [Resource.COAL] * 3), RequestError)
        self.assertEqual((phase.get_state(), resource_market.to_string(), red_money.current_money), before)
        self.assertEqual(phase.buy_resources(PlayerColor.RED, [Resource.COAL] * 2), PhaseStatus.PHASE_ENDS)
        self.assertEqual(red_money.current_money, 34)
        self.assertEqual(resource_market.get_price([Resource.COAL]), None)
        self.assertEqual(red_resources.use_power_plant([PowerPlantNumber(4)], [Resource.COAL] * 2), 1)
        resource_market.refill()
        state = json.loads(resource_market.to_string())
        self.assertEqual(state["coal"], 1)
        self.assertEqual(state["pool"]["coal"], 1)


if __name__ == "__main__":
    unittest.main()
