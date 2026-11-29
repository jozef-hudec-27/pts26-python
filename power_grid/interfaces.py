# pylint: disable=unused-argument, duplicate-code, line-too-long
from typing import Sequence, Protocol
from power_grid.simple_types import Resource, PlayerColor, RequestError, PowerPlantNumber


class InterfaceResourcePoolResourceMarket:
    def can_take_resources_from_storage_space(self, resources: Sequence[Resource]) -> bool:
        assert False

    def get_from_storage_space(self, resources: Sequence[Resource]) -> None:
        assert False

    def take_resources(self, resources: Sequence[Resource]) -> list[Resource]:
        assert False

    def to_string(self) -> str:
        assert False

class InterfaceTownsBuildingHouses:
    def buy_houses(
        self, player: PlayerColor, town_names: Sequence[str], max_money: int
    ) -> int | RequestError:
        """Builds the requested houses and returns their total price.

        Return RequestError without changing houses if the request is invalid
        or exceeds max_money. The price includes houses and connections.
        """
        raise NotImplementedError

    def get_max_number_of_houses(self) -> int:
        """Returns the largest number of houses owned by any player."""
        raise NotImplementedError

class InterfacePlayerBoardBuildingHouses:
    def outstanding_money(self) -> int:
        """Returns the player's available money."""
        raise NotImplementedError

    def spend_money(self, amount: int) -> None:
        """Deducts a nonnegative amount within the player's available money."""
        raise NotImplementedError

class InterfacePlayerMoneyPlayerBoardFacade(Protocol):
    """Describes the player's money used by the facade."""

    color: PlayerColor
    current_money: int

    def has_enough_money(self, amount: int) -> bool:
        """Checks whether the player can afford the given amount."""
        ...

    def receive_money(self, number_of_towns: int) -> None:
        """Pays the income for the supplied number of towns."""
        ...

    def spend_money(self, amount: int) -> None:
        """Deducts an affordable nonnegative amount."""
        ...

class InterfacePlayerResourcesPlayerBoardFacade(Protocol):
    """Describes resource operations used by the facade."""

    resources: list[Resource]

    def remove_power_plant(self, ppn: PowerPlantNumber, removed_resources: Sequence[Resource]) -> RequestError | None:
        """Removes a plant and discards resources, preserving state on error"""
        ...

    def number_of_connectable_cities(self) -> int:
        """Returns maximum production without consuming resources."""
        ...

    def buy_resources(self, resources: Sequence[Resource]) -> RequestError | None:
        """Checks storage and takes resources from the market automatically."""
        ...

    def use_power_plant(self, ppns: Sequence[PowerPlantNumber], resources_to_burn: Sequence[Resource]) -> int | RequestError:
        """Consumes valid fuel and returns production, preserving state on error."""
        ...

class InterfaceTownsPlayerBoardFacade(Protocol):
    """Describes the house count used by the facade."""

    def get_number_of_houses(self, player: PlayerColor) -> int:
        """Returns the number of houses belonging to the player."""
        ...

class InterfaceResourceMarketPlayerBoardFacade(Protocol):
    """Describes resource prices used by the facade."""

    def get_price(self, desired: list[Resource]) -> int | None:
        """Quotes the resources without buying them, or returns None."""
        ...
