# pylint: disable=unused-argument, duplicate-code, line-too-long
"""Interfaces for Power Grid components and external game service."""

from typing import Sequence

from power_grid.simple_types import (
    PhaseStatus,
    PlayerColor,
    PowerPlant,
    PowerPlantNumber,
    RequestError,
    Resource,
    SerializedGameState,
)


class InterfaceResourcePoolResourceMarket:
    """Interface for ResourcePool operations used by ResourceMarket."""

    def can_take_resources_from_storage_space(
        self, resources: Sequence[Resource]
    ) -> bool:
        """Checks whether the requested resources can be taken from coal storage."""
        raise NotImplementedError

    def get_from_storage_space(self, resources: Sequence[Resource]) -> None:
        """Removes the requested resources from coal storage."""
        raise NotImplementedError

    def take_resources(self, resources: Sequence[Resource]) -> list[Resource]:
        """Takes available resources from the pool."""
        raise NotImplementedError

    def to_string(self) -> str:
        """Serializes the pool state."""
        raise NotImplementedError


class InterfaceTownsBuildingHouses:
    """Interface for Towns operations used by BuildingHouses."""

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
    """Interface for PlayerBoard operations used by BuildingHouses."""

    def outstanding_money(self) -> int:
        """Returns the player's available money."""
        raise NotImplementedError

    def spend_money(self, amount: int) -> None:
        """Deducts a nonnegative amount within the player's available money."""
        raise NotImplementedError


class InterfacePlayerBoardBuyingResources:
    """Provides resource purchases for the buying phase."""

    def buy_resources(self, resources: Sequence[Resource]) -> RequestError | None:
        """Buys resources or returns an error without changing the game state."""
        raise NotImplementedError


class InterfacePlayerBoardDeterminingPlayerOrder:
    """Interface for PlayerBoard operations used by DeterminePlayerOrder."""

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
    """Interface for Towns operations used by DeterminePlayerOrder."""

    def get_number_of_houses(self, player: PlayerColor) -> int:
        """Returns the number of houses built by the player."""
        raise NotImplementedError


class InterfaceTownsCheckAndBumpStep:
    """Interface for Towns operations used by CheckAndBumpStep."""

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
    """Interface for PowerPlantMarket operations used by CheckAndBumpStep."""

    def is_step_3_start(self) -> bool:
        """Return whether the Step 3 card has been drawn."""
        raise NotImplementedError

    def start_step_2(self) -> None:
        """Remove the smallest power plant and draw its replacement."""
        raise NotImplementedError

    def start_step_3(self) -> None:
        """Apply the Step 3 power plant market changes."""
        raise NotImplementedError

class InterfacePowerPlantMarketBureaucracy:
    """Provides the power plant market update used after production."""

    def prepare_next_turn(self) -> None:
        """Prepares the power plant market for the next round."""
        raise NotImplementedError


class InterfaceBureaucracyGameController:
    """Interface for Bureaucracy phase operations used by GameController."""

    def start_phase(self, player_order: Sequence[PlayerColor]) -> None:
        """Starts the bureaucracy phase."""
        raise NotImplementedError

    def get_state(self) -> str:
        """Returns a string representation of the bureaucracy phase state."""
        raise NotImplementedError

    def use_power_plants(
        self,
        player: PlayerColor,
        ppns: Sequence[PowerPlantNumber],
        resources_to_burn: Sequence[Resource],
    ) -> PhaseStatus | RequestError | None:
        """Powers cities for the given player and advances phase state."""
        raise NotImplementedError


class InterfaceAuctionPowerPlantsGameController:
    """Interface for AuctionPowerPlants phase operations used by GameController."""

    is_first_round: bool

    def start_phase(self, player_order: Sequence[PlayerColor]) -> None:
        """Starts the auction phase."""
        raise NotImplementedError

    def select_power_plant_to_bid(
        self, player: PlayerColor, ppn: PowerPlantNumber, first_bid: int
    ) -> PhaseStatus | RequestError:
        """Selects a power plant to auction and places the opening bid."""
        raise NotImplementedError

    def do_not_want_power_plant(
        self, player: PlayerColor
    ) -> PhaseStatus | RequestError:
        """Opts the player out of the auction phase for this round."""
        raise NotImplementedError

    def bid_for_current_power_plant(
        self, player_id: int, bid: int
    ) -> PhaseStatus | RequestError:
        """Places a higher bid on the current power plant."""
        raise NotImplementedError

    def do_not_bid_for_current_power_plant(
        self, player_id: int
    ) -> PhaseStatus | RequestError:
        """Passes on the current power plant auction."""
        raise NotImplementedError

    def remove_power_plant(
        self,
        player: PlayerColor,
        ppn: PowerPlantNumber,
        resources: Sequence[Resource],
    ) -> PhaseStatus | RequestError:
        """Removes an excess power plant after winning an auction."""
        raise NotImplementedError

    def get_state(self) -> str:
        """Returns a string representation of the auction phase state."""
        raise NotImplementedError


class InterfacePowerPlantMarketPlayerBoardFacade:
    """Interface for PowerPlantMarket operations used by PlayerBoardFacade."""

    def take_power_plant(self, ppn: PowerPlantNumber) -> PowerPlant:
        """Removes and returns the specified power plant from the market."""
        raise NotImplementedError


class InterfaceTownsPlayerBoardFacade:
    """Interface for Towns operations used by PlayerBoardFacade."""

    def get_number_of_houses(self, player: PlayerColor) -> int:
        """Returns the number of houses built by the player."""
        raise NotImplementedError


class PowerGridGameService:
    """External service interface exposing Power Grid actions using primitive types."""

    def select_power_plant_to_bid(
        self, player_id: int, power_plant_number: int, first_bid: int
    ) -> SerializedGameState | RequestError:
        """Selects a power plant for auction and places the initial bid."""
        raise NotImplementedError

    def do_not_want_power_plant(
        self, player_id: int
    ) -> SerializedGameState | RequestError:
        """Opts the player out of selecting or bidding on power plants for this round."""
        raise NotImplementedError

    def bid_for_current_power_plant(
        self, player_id: int, bid: int
    ) -> SerializedGameState | RequestError:
        """Places a bid on the power plant currently being auctioned."""
        raise NotImplementedError

    def do_not_bid_for_current_power_plant(
        self, player_id: int
    ) -> SerializedGameState | RequestError:
        """Passes on the power plant currently being auctioned."""
        raise NotImplementedError

    def remove_power_plant(
        self, player_id: int, power_plant_number: int, resources: str
    ) -> SerializedGameState | RequestError:
        """Removes an owned power plant and discards excess encoded resources."""
        raise NotImplementedError

    def buy_resources(
        self, player_id: int, resources: str
    ) -> SerializedGameState | RequestError:
        """Buys the encoded resources from the resource market."""
        raise NotImplementedError

    def buy_houses(
        self, player_id: int, town_names: Sequence[str]
    ) -> SerializedGameState | RequestError:
        """Builds houses in the specified towns (empty sequence passes)."""
        raise NotImplementedError

    def use_power_plants(
        self,
        player_id: int,
        power_plant_numbers: Sequence[int],
        resources_to_burn: str,
    ) -> SerializedGameState | RequestError:
        """Powers cities using the specified plants and encoded fuel tokens."""
        raise NotImplementedError
