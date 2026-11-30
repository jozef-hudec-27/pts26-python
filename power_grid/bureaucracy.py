# pylint: disable=line-too-long

"""Coordinates electricity production and the end of each round."""

from typing import Mapping, Sequence

from power_grid.check_and_bump_step import CheckAndBumpStep
from power_grid.interfaces import InterfaceBureaucracyGameController, InterfacePowerPlantMarketBureaucracy
from power_grid.player_board_facade import PlayerBoardFacade
from power_grid.resource_market import ResourceMarket
from power_grid.simple_types import PhaseStatus, PlayerColor, PowerPlantNumber, RequestError, Resource


class Bureaucracy(InterfaceBureaucracyGameController):
    """Lets every player produce electricity before updating the markets."""

    def __init__(self, player_boards: Mapping[PlayerColor, PlayerBoardFacade], resource_market: ResourceMarket, power_plant_market: InterfacePowerPlantMarketBureaucracy, check_and_bump_step: CheckAndBumpStep) -> None:
        """Copies player boards and keeps the shared markets and step tracker."""
        if not 2 <= len(player_boards) <= 6:
            raise ValueError("The game requires two to six players.")

        self._player_boards = dict(player_boards)
        self._resource_market = resource_market
        self._power_plant_market = power_plant_market
        self._check_and_bump_step = check_and_bump_step
        self._remaining_players: list[PlayerColor] = []
        self._status: PhaseStatus | None = None

    def start_phase(self, player_order: Sequence[PlayerColor]) -> None:
        """Starts production in the normal player order, from first to last."""
        if self._status == PhaseStatus.PHASE_CONTINUES:
            raise ValueError("Cannot start a new phase while the current phase continues.")
        if len(player_order) != len(self._player_boards) or set(player_order) != set(self._player_boards):
            raise ValueError("Player order must contain every player exactly once.")

        # Apply an earlier Step 3 card before Step 2 can draw a new one.
        self._check_and_bump_step.check_and_bump_to_step_3()
        self._check_and_bump_step.check_and_bump_to_step_2()
        self._remaining_players = list(player_order)
        self._status = PhaseStatus.PHASE_CONTINUES

    def use_power_plants(self, player: PlayerColor, ppns: Sequence[PowerPlantNumber], resources_to_burn: Sequence[Resource]) -> PhaseStatus | RequestError:
        """Produces electricity once per player and finishes the round."""
        if self._status != PhaseStatus.PHASE_CONTINUES:
            return RequestError("The bureaucracy phase is not active.")
        if player != self._remaining_players[0]:
            return RequestError("It is not this player's turn.")

        # Empty production still earns the income for zero powered cities.
        error = self._player_boards[player].use_power_plants(ppns, resources_to_burn)
        if isinstance(error, RequestError):
            return error

        self._remaining_players.pop(0)
        if not self._remaining_players:
            self._resource_market.refill()
            self._power_plant_market.prepare_next_turn()
            # A Step 3 card drawn in this phase applies after its resource refill.
            self._check_and_bump_step.check_and_bump_to_step_3()
            self._status = PhaseStatus.PHASE_ENDS
        return self._status

    def get_state(self) -> str:
        """Describes the phase status and remaining production order."""
        status = self._status.name if self._status is not None else "NOT_STARTED"
        current_player = self._remaining_players[0].name if self._remaining_players else "None"
        remaining_players = ", ".join(player.name for player in self._remaining_players) or "None"
        return f"Status: {status}\nCurrent player: {current_player}\nRemaining players: {remaining_players}"
