"""Adapter translating external primitive inputs to internal Power Grid types."""

from typing import Final, Sequence

from power_grid.game_controller import GameController
from power_grid.interfaces import PowerGridGameService
from power_grid.simple_types import (
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
    SerializedGameState,
)


class PowerGridGameAdapter(PowerGridGameService):
    """Adapter converting external primitive types into internal GameController types."""

    _RESOURCE_MAP: Final[dict[str, Resource]] = {
        "C": Resource.COAL,
        "O": Resource.OIL,
        "G": Resource.GARBAGE,
        "U": Resource.URANIUM,
    }

    def __init__(self, game_controller: GameController) -> None:
        self._game_controller: GameController = game_controller

    def select_power_plant_to_bid(
        self, player_id: int, power_plant_number: int, first_bid: int
    ) -> SerializedGameState | RequestError:
        """Selects a power plant for auction and places the initial bid."""
        player = self._to_player_color(player_id)
        if isinstance(player, RequestError):
            return player

        ppn = self._to_power_plant_number(power_plant_number)
        if isinstance(ppn, RequestError):
            return ppn

        error = self._game_controller.select_power_plant_to_bid(
            player, ppn, first_bid
        )
        return self._to_response(error)

    def do_not_want_power_plant(
        self, player_id: int
    ) -> SerializedGameState | RequestError:
        """Opts the player out of selecting or bidding on power plants for this round."""
        player = self._to_player_color(player_id)
        if isinstance(player, RequestError):
            return player

        error = self._game_controller.do_not_want_power_plant(player)
        return self._to_response(error)

    def bid_for_current_power_plant(
        self, player_id: int, bid: int
    ) -> SerializedGameState | RequestError:
        """Places a bid on the power plant currently being auctioned."""
        player = self._to_player_color(player_id)
        if isinstance(player, RequestError):
            return player

        error = self._game_controller.bid_for_current_power_plant(player, bid)
        return self._to_response(error)

    def do_not_bid_for_current_power_plant(
        self, player_id: int
    ) -> SerializedGameState | RequestError:
        """Passes on the power plant currently being auctioned."""
        player = self._to_player_color(player_id)
        if isinstance(player, RequestError):
            return player

        error = self._game_controller.do_not_bid_for_current_power_plant(player)
        return self._to_response(error)

    def remove_power_plant(
        self, player_id: int, power_plant_number: int, resources: str
    ) -> SerializedGameState | RequestError:
        """Removes an owned power plant and discards excess encoded resources."""
        player = self._to_player_color(player_id)
        if isinstance(player, RequestError):
            return player

        ppn = self._to_power_plant_number(power_plant_number)
        if isinstance(ppn, RequestError):
            return ppn

        parsed_resources = self._to_resources(resources)
        if isinstance(parsed_resources, RequestError):
            return parsed_resources

        error = self._game_controller.remove_power_plant(
            player, ppn, parsed_resources
        )
        return self._to_response(error)

    def buy_resources(
        self, player_id: int, resources: str
    ) -> SerializedGameState | RequestError:
        """Buys the encoded resources from the resource market."""
        player = self._to_player_color(player_id)
        if isinstance(player, RequestError):
            return player

        parsed_resources = self._to_resources(resources)
        if isinstance(parsed_resources, RequestError):
            return parsed_resources

        error = self._game_controller.buy_resources(player, parsed_resources)
        return self._to_response(error)

    def buy_houses(
        self, player_id: int, town_names: Sequence[str]
    ) -> SerializedGameState | RequestError:
        """Builds houses in the specified towns (empty sequence passes)."""
        player = self._to_player_color(player_id)
        if isinstance(player, RequestError):
            return player

        error = self._game_controller.buy_houses(player, town_names)
        return self._to_response(error)

    def use_power_plants(
        self,
        player_id: int,
        power_plant_numbers: Sequence[int],
        resources_to_burn: str,
    ) -> SerializedGameState | RequestError:
        """Powers cities using the specified plants and encoded fuel tokens."""
        player = self._to_player_color(player_id)
        if isinstance(player, RequestError):
            return player

        ppns: list[PowerPlantNumber] = []
        for raw_ppn in power_plant_numbers:
            ppn = self._to_power_plant_number(raw_ppn)
            if isinstance(ppn, RequestError):
                return ppn
            ppns.append(ppn)

        parsed_resources = self._to_resources(resources_to_burn)
        if isinstance(parsed_resources, RequestError):
            return parsed_resources

        error = self._game_controller.use_power_plants(
            player, ppns, parsed_resources
        )
        return self._to_response(error)

    def _to_player_color(self, player_id: int) -> PlayerColor | RequestError:
        try:
            return PlayerColor(player_id)
        except ValueError:
            return RequestError(f"Invalid player ID: {player_id}")

    def _to_power_plant_number(
        self, number: int
    ) -> PowerPlantNumber | RequestError:
        try:
            return PowerPlantNumber(number)
        except ValueError as exc:
            return RequestError(str(exc))

    def _to_resources(
        self, encoded_resources: str
    ) -> list[Resource] | RequestError:
        resources: list[Resource] = []
        for symbol in encoded_resources:
            resource = self._RESOURCE_MAP.get(symbol)
            if resource is None:
                return RequestError(f"Invalid resource symbol: '{symbol}'")
            resources.append(resource)
        return resources

    def _to_response(
        self, error: RequestError | None
    ) -> SerializedGameState | RequestError:
        if error is not None:
            return error
        return SerializedGameState(self._game_controller.get_state())
