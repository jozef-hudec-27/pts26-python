"""Facade coordinating a single player's money, power plants, and resources."""

from typing import Sequence

from power_grid.interfaces import (
    InterfacePlayerBoardBuildingHouses,
    InterfacePlayerBoardBuyingResources,
    InterfacePlayerBoardDeterminingPlayerOrder,
    InterfacePowerPlantMarketPlayerBoardFacade,
    InterfaceTownsPlayerBoardFacade,
)
from power_grid.player_money import PlayerMoney
from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.player_resources import PlayerResources
from power_grid.simple_types import (
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
)


class PlayerBoardFacade(
    InterfacePlayerBoardBuildingHouses,
    InterfacePlayerBoardBuyingResources,
    InterfacePlayerBoardDeterminingPlayerOrder,
):
    """Facade over a single player's money, power plants, and resource storage."""

    def __init__(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        self,
        color: PlayerColor,
        money: PlayerMoney,
        power_plants: PlayerPowerPlants,
        resources: PlayerResources,
        power_plant_market: InterfacePowerPlantMarketPlayerBoardFacade,
        towns: InterfaceTownsPlayerBoardFacade,
    ) -> None:
        self._color: PlayerColor = color
        self._money: PlayerMoney = money
        self._power_plants: PlayerPowerPlants = power_plants
        self._resources: PlayerResources = resources
        self._market: InterfacePowerPlantMarketPlayerBoardFacade = (
            power_plant_market
        )
        self._towns: InterfaceTownsPlayerBoardFacade = towns

    def best_power_plant_number(self) -> PowerPlantNumber:
        """Returns the highest-numbered power plant owned by the player."""
        best_plant = self._power_plants.best_power_plant()
        if best_plant is None:
            return PowerPlantNumber(0)
        return best_plant

    def outstanding_money(self) -> int:
        """Returns the player's current Elektro balance."""
        return self._money.current_money

    def has_enough_money(self, amount: int) -> bool:
        """Checks if the player has at least `amount` Elektro."""
        return self._money.has_enough_money(amount)

    def spend_money(self, amount: int) -> None:
        """Deducts `amount` Elektro from the player's balance."""
        self._money.spend_money(amount)

    def number_of_connectable_cities(self) -> int:
        """Returns the maximum number of cities the player can power with owned fuel."""
        return self._resources.number_of_connectable_cities()

    def receive_power_plant(self, ppn: PowerPlantNumber, price: int) -> bool:
        """Buys the power plant from the market, deducts `price`,
        and adds it to the player's board.

        Returns False if the player is now above the power plant limit
        (and must call remove_power_plant).
        """
        self._money.spend_money(price)
        plant = self._market.take_power_plant(ppn)
        return self._power_plants.receive_power_plant(plant)

    def remove_power_plant(
        self, ppn: PowerPlantNumber, removed_resources: Sequence[Resource]
    ) -> RequestError | None:
        """Removes a power plant and returns `removed_resources` to the pool."""
        return self._resources.remove_power_plant(ppn, removed_resources)

    def buy_resources(self, resources: Sequence[Resource]) -> RequestError | None:
        """Buys the requested resources if affordable and storable."""
        return self._resources.buy_resources(resources)

    def use_power_plants(
        self,
        ppns: Sequence[PowerPlantNumber],
        resources_to_burn: Sequence[Resource],
    ) -> RequestError | None:
        """Phase 5 (Bureaucracy): burns resources on the selected power plants
        and pays the player for powered cities."""
        result = self._resources.use_power_plant(ppns, resources_to_burn)
        if isinstance(result, RequestError):
            return result

        owned_cities = self._towns.get_number_of_houses(self._color)
        powered_cities = min(result, owned_cities)
        self._money.receive_money(powered_cities)
        return None

    def state(self) -> str:
        """Returns a string representation of the player's board state."""
        best_pp = self._power_plants.best_power_plant()
        best_pp_str = str(best_pp.number) if best_pp is not None else ""
        resource_names = [r.name for r in self._resources.get_resources()]
        return (
            f"PlayerBoard(color={self._color.name}, "
            f"money={self._money.current_money}, "
            f"best_pp={best_pp_str}, "
            f"resources={resource_names})"
        )
