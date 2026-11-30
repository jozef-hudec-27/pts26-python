# pylint: disable=bad-indentation, line-too-long
"""Coordinates the resource-buying phase."""

from typing import Mapping, Sequence

from power_grid.interfaces import InterfacePlayerBoardBuyingResources
from power_grid.simple_types import PhaseStatus, PlayerColor, RequestError, Resource


class BuyingResources:
    """Lets players buy resources once in reverse player order."""

    def __init__(self, player_boards: Mapping[PlayerColor, InterfacePlayerBoardBuyingResources]) -> None:
        """Copies the boards for a game with two to six players."""
        if not 2 <= len(player_boards) <= 6:
            raise ValueError("The game requires two to six players.")

        self._player_boards = dict(player_boards)
        self._remaining_players: list[PlayerColor] = []
        self._status: PhaseStatus | None = None

    def start_phase(self, player_order: Sequence[PlayerColor]) -> None:
        """Starts a phase using the normal player order, from first to last."""
        if self._status == PhaseStatus.PHASE_CONTINUES:
            raise ValueError("Cannot start a new phase while the current phase continues.")
        if len(player_order) != len(self._player_boards) or set(player_order) != set(self._player_boards):
            raise ValueError("Player order must contain every player exactly once.")

        self._remaining_players = list(player_order)
        self._status = PhaseStatus.PHASE_CONTINUES

    def buy_resources(self, player: PlayerColor, resources: Sequence[Resource]) -> PhaseStatus | RequestError:
        """Processes one complete purchase, or passes for an empty request."""
        if self._status != PhaseStatus.PHASE_CONTINUES:
            return RequestError("The resource-buying phase is not active.")
        if player != self._remaining_players[-1]:
            return RequestError("It is not this player's turn.")

        if resources:
            error = self._player_boards[player].buy_resources(resources)
            if isinstance(error, RequestError):
                return error

        self._remaining_players.pop()
        if not self._remaining_players:
            self._status = PhaseStatus.PHASE_ENDS
        return self._status

    def get_state(self) -> str:
        """Describes the phase status and the remaining purchase order."""
        status = self._status.name if self._status is not None else "NOT_STARTED"
        current_player = self._remaining_players[-1].name if self._remaining_players else "None"
        remaining_players = ", ".join(player.name for player in reversed(self._remaining_players)) or "None"
        return f"Status: {status}\nCurrent player: {current_player}\nRemaining players: {remaining_players}"
