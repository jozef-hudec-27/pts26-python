#pylint: disable=line-too-long

from __future__ import annotations

from typing import Protocol, Sequence

from .simple_types import RequestError, SerializedGameState

class PowerGridRulesGameInterface(Protocol):
    """Accept player IDs, plant numbers, and resource strings."""

    def select_power_plant_to_bid(self, player_id: int, power_plant_number: int, first_bid: int) -> SerializedGameState | RequestError:
        """Starts bidding on the selected plant."""
        ...

    def do_not_want_power_plant(self, player_id: int) -> SerializedGameState | RequestError:
        """Passes on buying a plant when allowed"""
        ...

    def bid_for_current_power_plant(self, player_id: int, bid: int) -> SerializedGameState | RequestError:
        """Places a bid on the current plant."""
        ...

    def do_not_bid_for_current_power_plant(self, player_id: int) -> SerializedGameState | RequestError:
        """Withdraws from the current auction."""
        ...

    def remove_power_plant(self, player_id: int, power_plant_number: int, removed_resources: str) -> SerializedGameState | RequestError:
        """Discards the old plant and resources encoded with C, O, G, and U"""
        ...

    def buy_resources(self, player_id: int, resources: str) -> SerializedGameState | RequestError:
        """Buys resources encoded with C, O, G, and U."""
        ...

    def buy_houses(self, player_id: int, town_names: Sequence[str]) -> SerializedGameState | RequestError:
        """Builds houses or passes with an empty town list."""
        ...

    def use_power_plants(self, player_id: int, power_plant_numbers: Sequence[int], resources_to_burn: str) -> SerializedGameState | RequestError:
        """Runs the selected plants using the encoded fuel."""
        ...
