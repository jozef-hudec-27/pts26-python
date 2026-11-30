from typing import Sequence
from power_grid.simple_types import PlayerColor, PowerPlantNumber, Resource,  RequestError
from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.interfaces import InterfacePowerPlantMarketPlayerBoardFacade, InterfaceTownsPlayerBoardFacade, InterfacePlayerResourcesPlayerBoardFacade, InterfacePlayerMoneyPlayerBoardFacade

class PlayerBoardFacade:
    """Facade over a single player's money, power plants, and resource storage."""

    def __init__(
        self,
        color: PlayerColor,
        money: InterfacePlayerMoneyPlayerBoardFacade,
        power_plants: PlayerPowerPlants,
        resources: InterfacePlayerResourcesPlayerBoardFacade,
        power_plant_market: InterfacePowerPlantMarketPlayerBoardFacade,
        towns: InterfaceTownsPlayerBoardFacade,
    ) -> None:
        self._color: PlayerColor = color
        self._money: InterfacePlayerMoneyPlayerBoardFacade = money
        self._power_plants: PlayerPowerPlants = power_plants
        self._resources: InterfacePlayerResourcesPlayerBoardFacade = resources
        self._market: InterfacePowerPlantMarketPlayerBoardFacade = power_plant_market
        self._towns: InterfaceTownsPlayerBoardFacade = towns

    def best_power_plant_number(self) -> PowerPlantNumber | None:
        """Returns the highest-numbered power plant owned by the player (for tie-breaking order)."""
        return self._power_plants.best_power_plant()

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
        """Returns how many cities the player owns on the map (or can power)."""
        return self._towns.get_number_of_houses(self._color)

    def receive_power_plant(self, ppn: PowerPlantNumber, price: int) -> bool:
        """Buys the power plant from the market, deducts `price`, and adds it to the player's board.

        Returns False if the player is now above the power plant limit (and must call remove_power_plant).
        """
        self._money.spend_money(price)
        plant = self._market.take_power_plant(ppn)
        return self._power_plants.receive_power_plant(plant)

    def remove_power_plant(
        self, ppn: PowerPlantNumber, removed_resources: Sequence[Resource]
    ) -> RequestError | None:
        """Removes a power plant and discards `removed_resources` that no longer fit on remaining plants."""
        error = self._power_plants.remove_power_plant(ppn, removed_resources)
        if error is not None:
            return error
        return self._resources.remove_power_plant(ppn, removed_resources)

    def buy_resources(self, resources: Sequence[Resource]) -> RequestError | None:
        """Checks if the player's plants can store the combined resources, then stores them."""
        combined = list(self._resources.resources) + list(resources)
        if not self._power_plants.can_store_resources(combined):
            return RequestError("Cannot store these resources on the player's power plants.")
        return self._resources.buy_resources(resources)

    def use_power_plants(
        self,
        ppns: Sequence[PowerPlantNumber],
        resources_to_burn: Sequence[Resource],
    ) -> RequestError | None:
        """Phase 5 (Bureaucracy): burns resources on the selected power plants and pays the player."""
        result = self._power_plants.use_power_plant(ppns, resources_to_burn)
        if isinstance(result, RequestError):
            return result

        # result is the number of cities the selected plants can power
        supplied_capacity: int = result
        err = self._resources.use_power_plant(ppns, resources_to_burn)
        if isinstance(err, RequestError):
            return err

        # A player only gets paid for min(supplied_capacity, cities actually owned on the board)
        owned_cities = self._towns.get_number_of_houses(self._color)
        powered_cities = min(supplied_capacity, owned_cities)
        self._money.receive_money(powered_cities)
        return None

    def state(self) -> str:
        """Returns a string representation of the player's board state."""
        if isinstance(self._power_plants.best_power_plant(), PowerPlantNumber):
            return (
                f"PlayerBoard(color={self._color.name}, "
                f"money={self._money.current_money}, "
                f"best_pp={self._power_plants.best_power_plant()}, "
                f"resources={[r.name for r in self._resources.resources]})"
            )
        else:
            return (
                    f"PlayerBoard(color={self._color.name}, "
                    f"money={self._money.current_money}, "
                    f"best_pp=, "
                    f"resources={[r.name for r in self._resources.resources]})"
                    )
