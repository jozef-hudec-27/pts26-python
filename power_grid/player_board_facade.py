# pylint: disable=line-too-long

"""Coordinates the money, power plants and resources of one player"""

import json
from typing import Sequence

from power_grid.interfaces import (InterfacePlayerBoardBuildingHouses, InterfacePlayerMoneyPlayerBoardFacade,
                                   InterfacePlayerResourcesPlayerBoardFacade, InterfaceResourceMarketPlayerBoardFacade,
                                   InterfaceTownsPlayerBoardFacade)
from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.simple_types import PowerPlant, PowerPlantNumber, RequestError, Resource

class PlayerBoardFacade(InterfacePlayerBoardBuildingHouses):
    """Provides one interface to the state and actions of a player"""

    def __init__(self, player_money: InterfacePlayerMoneyPlayerBoardFacade, player_power_plants: PlayerPowerPlants,
                 player_resources: InterfacePlayerResourcesPlayerBoardFacade, towns: InterfaceTownsPlayerBoardFacade,
                 resource_market: InterfaceResourceMarketPlayerBoardFacade) -> None:
        """Shares the player's components and the common towns and market."""
        self._player_money = player_money
        self._player_power_plants = player_power_plants
        self._player_resources = player_resources
        self._towns = towns
        self._resource_market = resource_market

    def best_power_plant_number(self) -> PowerPlantNumber | None:
        """Returns the highest owned plant number, or None without plants"""
        return self._player_power_plants.best_power_plant()

    def outstanding_money(self) -> int:
        """Returns the player's available money."""
        return self._player_money.current_money

    def spend_money(self, amount: int) -> None:
        """Deducts an affordable nonnegative amount from the player"""
        if amount < 0 or not self.has_enough_money(amount):
            raise ValueError("The payment must be nonnegative and affordable")
        self._player_money.spend_money(amount)

    def number_of_connectable_cities(self) -> int:
        """Returns how many owned towns can be supplied with available fuel"""
        number_of_houses = self._towns.get_number_of_houses(self._player_money.color)
        return min(number_of_houses, self._player_resources.number_of_connectable_cities())

    def has_enough_money(self, amount: int) -> bool:
        """Checks whether the player can pay a nonnegative amount."""
        return amount >= 0 and self._player_money.has_enough_money(amount)

    def receive_power_plant(self, power_plant: PowerPlant, price: int) -> bool:
        """Pays for a plant and returns whether the plant limit is respected."""
        if not self.has_enough_money(price):
            raise ValueError("The power plant price must be nonnegative and affordable")

        within_limit = self._player_power_plants.receive_power_plant(power_plant)
        self._player_money.spend_money(price)
        return within_limit

    def remove_power_plant(self, ppn: PowerPlantNumber, removed_resources: Sequence[Resource]) -> RequestError | None:
        """Removes a plant and the requested fuel through the resource component."""
        return self._player_resources.remove_power_plant(ppn, removed_resources)

    def buy_resources(self, resources: Sequence[Resource]) -> RequestError | None:
        """Checks the price and pays only after a successful resource purchase."""
        price = self._resource_market.get_price(list(resources))
        if price is None:
            return RequestError("The requested resources are not available.")
        if not self.has_enough_money(price):
            return RequestError("Not enough money to buy the requested resource.")

        error = self._player_resources.buy_resources(resources)
        if error is not None:
            return error
        self._player_money.spend_money(price)
        return None

    def use_power_plants(self, ppns: Sequence[PowerPlantNumber], resources_to_burn: Sequence[Resource]) -> RequestError | None:
        """Burns valid fuel and collects income for the supplied owned towns"""
        result = self._player_resources.use_power_plant(ppns, resources_to_burn)
        if isinstance(result, RequestError):
            return result

        number_of_houses = self._towns.get_number_of_houses(self._player_money.color)
        self._player_money.receive_money(min(number_of_houses, result))
        return None

    def state(self) -> str:
        """Returns the player's public state as JSON"""
        power_plants: list[dict[str, int | list[str]]] = []
        for power_plant in self._player_power_plants.get_power_plants():
            power_plant_state: dict[str, int | list[str]] = {
                "number": power_plant.number.number,
                "resource_amount": power_plant.resource_amount,
                "number_of_cities": power_plant.number_of_cities,
                "accepted_resources": [resource.name for resource in power_plant.accepted_resources],
            }
            power_plants.append(power_plant_state)

        state = {
            "color": self._player_money.color.name,
            "money": self.outstanding_money(),
            "power_plants": power_plants,
            "resources": [resource.name for resource in self._player_resources.resources],
            "number_of_houses": self._towns.get_number_of_houses(self._player_money.color),
            "number_of_connectable_cities": self.number_of_connectable_cities(),
        }
        return json.dumps(state)
