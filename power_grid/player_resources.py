#pylint: disable=bad-indentation, line-too-long
"""Manages a player's fuel purchases, storage, and discards."""

from typing import Sequence

from power_grid.player_money import PlayerMoney
from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.resource_market import ResourceMarket
from power_grid.resource_pool import ResourcePool
from power_grid.simple_types import PowerPlantNumber, RequestError, Resource

class PlayerResources:
    """Connects owned resources with power plants, money and the resource market."""

    def __init__(self, power_plants: PlayerPowerPlants, resource_market: ResourceMarket, resource_pool: ResourcePool,
                 player_money: PlayerMoney, resources: Sequence[Resource] = ()) -> None:
        """Creates a resource inventory that fits the player's current power plants."""
        if not power_plants.can_store_resources(resources):
            raise ValueError("The power plants cannot store the initial resources.")

        self._power_plants = power_plants
        self._resource_market = resource_market
        self._resource_pool = resource_pool
        self._player_money = player_money
        self._resources = list(resources)

    def _remaining_resources(self, resources: Sequence[Resource]) -> list[Resource] | RequestError:
        """Checks ownership and prepares the inventory after removing resources."""
        remaining_resources = self._resources.copy()
        for resource in resources:
            if resource not in remaining_resources:
                return RequestError("The player does not own all requested resources.")
            remaining_resources.remove(resource)
        return remaining_resources

    def get_resources(self) -> list[Resource]:
        """Returns a copy of the player's current resource inventory."""
        return self._resources.copy()

    def remove_power_plant(self, ppn: PowerPlantNumber, removed_resources: Sequence[Resource]) -> RequestError | None:
        """Removes a plant and returns the specified discarded fuel to the pool."""
        remaining_resources = self._remaining_resources(removed_resources)
        if isinstance(remaining_resources, RequestError):
            return remaining_resources

        error = self._power_plants.remove_power_plant(ppn, remaining_resources)
        if error is not None:
            return error

        self._resources = remaining_resources
        self._resource_pool.put_resources(removed_resources)
        return None

    def number_of_connectable_cities(self) -> int:
        """Returns the maximumm generation capacity with the currently owned fuel."""
        return self._power_plants.number_of_connectable_cities(self._resources)

    def buy_resources(self, resources: Sequence[Resource]) -> RequestError | None:
        """Checks capacity, availability and money before completing a purchase."""
        purchased_resources = list(resources)
        remaining_resources = self._resources + purchased_resources
        if not self._power_plants.can_store_resources(remaining_resources):
            return RequestError("The power plant cannot store tese resources.")

        price = self._resources_market.get_price(purchased_resources)
        if price is None:
            return RequestError("The power planst cannot store these resources.")

        price = self._resource_market.get_price(purchased_resources)
        if price is None:
            return RequestError("The requested resources are not available.")
        if not self._player_money.has_enough_money(price):
            return RequestError("The player does not have enough money.")

        self._resource_market.take_resources(purchased_resources)
        self._player_money.spend_money(price)
        self._resources = remaining_resources
        return None

    def use_power_plant(self, ppns: Sequence[PowerPlantNumber],
                        resources_to_burn: Sequence[Resource]) -> int | RequestError:
        """Runs selected plants once, returns their capacity and consumes their fuel."""
        remaining_resources = self._remaining_resources(resources_to_burn)
        if isinstance(remaining_resources, RequestError):
            return remaining_resources

        number_of_cities = self._power_plants.use_power_plant(ppns, resources_to_burn)
        if isinstance(number_of_cities, RequestError):
            return number_of_cities

        self._resources = remaining_resources
        self._resource_pool.put_resources(resources_to_burn)
        return number_of_cities