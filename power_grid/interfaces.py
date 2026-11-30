# pylint: disable=unused-argument, duplicate-code, line-too-long
from typing import Sequence

from power_grid.simple_types import (
    PhaseStatus,
    PlayerColor,
    PowerPlant,
    PowerPlantNumber,
    RequestError,
    Resource,
)


class InterfaceResourcePoolResourceMarket:
    def can_take_resources_from_storage_space(
        self, resources: Sequence[Resource]
    ) -> bool:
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


class InterfacePlayerBoardBuyingResources:
    """Provides resource purchases for the buying phase."""

    def buy_resources(self, resources: Sequence[Resource]) -> RequestError | None:
        """Buys resources or return an error without changing the game state."""
        raise NotImplementedError


class InterfacePlayerBoardDeterminingPlayerOrder:
    def best_power_plant_number(self) -> PowerPlantNumber:
        """Returns the player's highest-numbered power plant."""
        raise NotImplementedError

    def number_of_connectable_cities(self) -> int:
        """Returns the number of cities the player can power with their resources."""
        raise NotImplementedError

    def outstanding_money(self) -> int:
        """Returns the player's available money."""
        raise NotImplementedError


class InterfaceTownsDeterminePlayerOrder:
    def get_number_of_houses(self, player: PlayerColor) -> int:
        """Returns the number of houses built by the player."""
        raise NotImplementedError


class InterfaceTownsCheckAndBumpStep:
    def get_max_number_of_houses(self) -> int:
        """Returns the largest number of houses owned by any player."""
        raise NotImplementedError

    def start_step_2(self) -> None:
        """Allow up to two players to build in each town."""
        raise NotImplementedError

    def start_step_3(self) -> None:
        """Allow up to three players to build in each town."""
        raise NotImplementedError


class InterfacePowerPlantMarketCheckAndBumpStep:
    def is_step_3_start(self) -> bool:
        """Return whether the Step 3 card has been drawn."""
        raise NotImplementedError

    def start_step_2(self) -> None:
        """Remove the smallest power plant and draw its replacement."""
        raise NotImplementedError

    def start_step_3(self) -> None:
        """Apply the Step 3 power plant market changes"""
        raise NotImplementedError


class InterfaceBureaucracyGameController:
    def start_phase(self, player_order: Sequence[PlayerColor]) -> None:
        raise NotImplementedError

    def get_state(self) -> str:
        raise NotImplementedError

    def use_power_plants(
        self,
        player: PlayerColor,
        ppns: Sequence[PowerPlantNumber],
        resources_to_burn: Sequence[Resource],
    ) -> PhaseStatus | RequestError | None:
        raise NotImplementedError


class InterfaceAuctionPowerPlantsGameController:
    is_first_round: bool

    def start_phase(self, player_order: Sequence[PlayerColor]) -> None:
        raise NotImplementedError

    def select_power_plant_to_bid(
        self, player: PlayerColor, ppn: PowerPlantNumber, first_bid: int
    ) -> PhaseStatus | RequestError:
        raise NotImplementedError

    def do_not_want_power_plant(
        self, player: PlayerColor
    ) -> PhaseStatus | RequestError:
        raise NotImplementedError

    def bid_for_current_power_plant(
        self, player_id: int, bid: int
    ) -> PhaseStatus | RequestError:
        raise NotImplementedError

    def do_not_bid_for_current_power_plant(
        self, player_id: int
    ) -> PhaseStatus | RequestError:
        raise NotImplementedError

    def remove_power_plant(
        self,
        player: PlayerColor,
        ppn: PowerPlantNumber,
        resources: Sequence[Resource],
    ) -> PhaseStatus | RequestError:
        raise NotImplementedError

    def get_state(self) -> str:
        raise NotImplementedError


class InterfaceBuyingResourcesGameController:
    def start_phase(self, player_order: Sequence[PlayerColor]) -> None:
        raise NotImplementedError

    def get_state(self) -> str:
        raise NotImplementedError

    def buy_resources(
        self, player: PlayerColor, removed_resources: Sequence[Resource]
    ) -> PhaseStatus | RequestError | None:
        raise NotImplementedError


class InterfacePowerPlantMarketPlayerBoardFacade:
    def take_power_plant(self, ppn: PowerPlantNumber) -> PowerPlant:
        raise NotImplementedError


class InterfaceTownsPlayerBoardFacade:
    def get_number_of_houses(self, player: PlayerColor) -> int:
        raise NotImplementedError


class InterfacePlayerResourcesPlayerBoardFacade:
    resources: Sequence[Resource]

    def preview_after_removal(
        self, removed_resources: Sequence[Resource]
    ) -> Sequence[Resource] | None:
        raise NotImplementedError

    def remove_power_plant(
        self, ppn: PowerPlantNumber, removed_resources: Sequence[Resource]
    ) -> RequestError | None:
        raise NotImplementedError

    def buy_resources(
        self, resources: Sequence[Resource]
    ) -> RequestError | None:
        raise NotImplementedError

    def use_power_plant(
        self,
        ppns: Sequence[PowerPlantNumber],
        resources_to_burn: Sequence[Resource],
    ) -> int | RequestError:
        raise NotImplementedError


class InterfacePlayerMoneyPlayerBoardFacade:
    current_money: int

    def has_enough_money(self, amount: int) -> bool:
        raise NotImplementedError

    def receive_money(self, number_of_towns: int) -> None:
        raise NotImplementedError

    def spend_money(self, amount: int) -> None:
        raise NotImplementedError
