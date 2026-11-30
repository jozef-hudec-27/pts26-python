from typing import Sequence

from power_grid.building_houses import BuildingHouses
from power_grid.determine_player_order import DeterminePlayerOrder
from power_grid.interfaces import (
    InterfaceAuctionPowerPlantsGameController,
    InterfaceBureaucracyGameController,
    InterfaceBuyingResourcesGameController,
)
from power_grid.player_board_facade import PlayerBoardFacade
from power_grid.simple_types import (
    GamePhase,
    PhaseStatus,
    PlayerColor,
    PowerPlantNumber,
    RequestError,
    Resource,
)

class GameController:  # pylint: disable=too-many-instance-attributes
    """Coordinates the phases of a Power Grid game.

    Owns the game state (is_first_turn, game_phase) and the phase objects.
    It is the only class that changes game_phase.
    """

    def __init__(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        self,
        player_boards: dict[PlayerColor, PlayerBoardFacade],
        determine_order: DeterminePlayerOrder,
        auction: InterfaceAuctionPowerPlantsGameController,
        buying_resources: InterfaceBuyingResourcesGameController,
        building_houses: BuildingHouses,
        bureaucracy: InterfaceBureaucracyGameController,
    ) -> None:
        self.is_first_turn: bool = True
        self.game_phase: GamePhase = GamePhase.AUCTION_POWER_PLANTS
        self._player_boards: dict[PlayerColor, PlayerBoardFacade] = player_boards
        self._determine_order: DeterminePlayerOrder = determine_order
        self._auction: InterfaceAuctionPowerPlantsGameController = auction
        self._buying_resources: InterfaceBuyingResourcesGameController = (
            buying_resources
        )
        self._building_houses: BuildingHouses = building_houses
        self._bureaucracy: InterfaceBureaucracyGameController = bureaucracy

        self._player_order: Sequence[PlayerColor] = []
        self._start_round()

    def select_power_plant_to_bid(
        self, player: PlayerColor, ppn: PowerPlantNumber, first_bid: int
    ) -> RequestError | None:
        """A selector of a power plant to bid in the auction, returns None or a RequestError.
        Return RequestError if: the GamePhase isn't AUCTION or if
        AuctionPowerPlants says that the power plant isn't up to auction,
        the bid isn't high enough, etc."""
        if self.game_phase is not GamePhase.AUCTION_POWER_PLANTS:
            return RequestError(
                "The game is not in the Auction Power Plants phase."
            )
        status = self._auction.select_power_plant_to_bid(
            player, ppn, first_bid
        )
        if isinstance(status, RequestError):
            return status
        self._advance_if_needed(status)
        return None

    def do_not_want_power_plant(
        self, player: PlayerColor
    ) -> RequestError | None:
        """The player does not want this power plant to be selected. Returns RequestError or None
        Return RequestError if: the GamePhase isn't AUCTION or if
        AuctionPowerPlants says that there is an error."""
        if self.game_phase is not GamePhase.AUCTION_POWER_PLANTS:
            return RequestError(
                "The game is not in the Auction Power Plants phase."
            )
        status = self._auction.do_not_want_power_plant(player)
        if isinstance(status, RequestError):
            return status
        self._advance_if_needed(status)
        return None

    def bid_for_current_power_plant(
        self, player: PlayerColor, bid: int
    ) -> RequestError | None:
        """The player chooses to bid the bid. Returns RequestError or None.
        Return RequestError if: the GamePhase isn't AUCTION or if
        AuctionPowerPlants says that there is an error."""
        if self.game_phase is not GamePhase.AUCTION_POWER_PLANTS:
            return RequestError(
                "The game is not in the Auction Power Plants phase."
            )
        status = self._auction.bid_for_current_power_plant(player.value, bid)
        if isinstance(status, RequestError):
            return status
        self._advance_if_needed(status)
        return None

    def do_not_bid_for_current_power_plant(
        self, player: PlayerColor
    ) -> RequestError | None:
        """The player chooses to not bid the bid. Returns RequestError or None.
        Return RequestError if: the GamePhase isn't AUCTION, or if
        AuctionPowerPlants says that there is an error."""
        if self.game_phase is not GamePhase.AUCTION_POWER_PLANTS:
            return RequestError(
                "The game is not in the Auction Power Plants phase."
            )
        status = self._auction.do_not_bid_for_current_power_plant(player.value)
        if isinstance(status, RequestError):
            return status
        self._advance_if_needed(status)
        return None

    def remove_power_plant(
        self,
        player: PlayerColor,
        ppn: PowerPlantNumber,
        resources: Sequence[Resource],
    ) -> RequestError | None:
        """Remove power plant in case the player has too many after winning in Auction phase
        or in the game when the player must discard a power plant. Returns RequestError or None.
        Returns RequestError if: the GamePhase isn't AUCTION, or if it's not
        allowed to remove the power plant right now."""
        if self.game_phase is not GamePhase.AUCTION_POWER_PLANTS:
            return RequestError(
                "The game is not in the Auction Power Plants phase."
            )
        status = self._auction.remove_power_plant(player, ppn, resources)
        if isinstance(status, RequestError):
            return status
        self._advance_if_needed(status)
        return None

    def buy_resources(
        self, player: PlayerColor, resources: Sequence[Resource]
    ) -> RequestError | None:
        """Buy resources from the resource market. Returns RequestError or None.
        Returns RequestError if: the GamePhase isn't BUY RESOURCES or if
        BuyingResources says there is an error."""
        if self.game_phase is not GamePhase.BUY_RESOURCES:
            return RequestError("The game is not in the Buy Resources phase.")
        status = self._buying_resources.buy_resources(player, resources)
        if isinstance(status, RequestError):
            return status
        if status is not None:
            self._advance_if_needed(status)
        return None

    def buy_houses(
        self, player: PlayerColor, town_names: Sequence[str]
    ) -> RequestError | None:
        """Build houses in the cities. Returns RequestError or None.
        Returns RequestError if: the GamePhase isn't BUY HOUSES or if
        BuildingHouses says there is an error."""
        if self.game_phase is not GamePhase.BUY_HOUSES:
            return RequestError("The game is not in the Buy Houses phase.")
        status = self._building_houses.buy_houses(player, town_names)
        if isinstance(status, RequestError):
            return status
        self._advance_if_needed(status)
        return None

    def use_power_plants(
        self,
        player: PlayerColor,
        ppns: Sequence[PowerPlantNumber],
        resources_to_burn: Sequence[Resource],
    ) -> RequestError | None:
        """Cities are powered by power plants. Returns RequestError or None.
        Returns RequestError if: the GamePhase isn't BUREAUCRACY or if
        Bureaucracy says there is an error."""
        if self.game_phase is not GamePhase.BUREAUCRACY:
            return RequestError("The game is not in the Bureaucracy phase.")
        status = self._bureaucracy.use_power_plants(
            player, ppns, resources_to_burn
        )
        if isinstance(status, RequestError):
            return status
        if status is not None:
            self._advance_if_needed(status)
        return None

    def _start_round(self) -> None:
        """We start the round with determining the player order
        and than going to AUCTION GamePhase. Returns None."""
        self._player_order = self._determine_order.reorder()
        self.game_phase = GamePhase.AUCTION_POWER_PLANTS
        self._auction.is_first_round = self.is_first_turn
        self._auction.start_phase(self._player_order)

    def _advance_if_needed(self, status: PhaseStatus) -> None:
        """Advances the GamePhase when needed. Relies on Phases Status. Returns None."""
        if status is PhaseStatus.PHASE_CONTINUES:
            return

        if status is PhaseStatus.GAME_ENDS:
            self.game_phase = GamePhase.GAME_END
            return

        if self.game_phase is GamePhase.AUCTION_POWER_PLANTS:
            if self.is_first_turn:
                self._player_order = self._determine_order.reorder()
            self.game_phase = GamePhase.BUY_RESOURCES
            self._buying_resources.start_phase(self._player_order)

        elif self.game_phase is GamePhase.BUY_RESOURCES:
            self.game_phase = GamePhase.BUY_HOUSES
            self._building_houses.start_phase(self._player_order)

        elif self.game_phase is GamePhase.BUY_HOUSES:
            # At the end of Phase 4, BuildingHouses (or GameController via CheckAndBumpStep)
            # checks if a player reached the Step 2 city threshold, or if Step 3 was drawn.
            self.game_phase = GamePhase.BUREAUCRACY
            self._bureaucracy.start_phase(self._player_order)

        elif self.game_phase is GamePhase.BUREAUCRACY:
            # End of the round: Bureaucracy refills the resource market and updates the
            # power plant market. Now we start the next round.
            self.is_first_turn = False
            self._start_round()

    def get_state(self) -> str:
        """Returns a str with an entire game's state."""
        if self.game_phase is GamePhase.AUCTION_POWER_PLANTS:
            phase_state = self._auction.get_state()
        elif self.game_phase is GamePhase.BUY_RESOURCES:
            phase_state = self._buying_resources.get_state()
        elif self.game_phase is GamePhase.BUY_HOUSES:
            phase_state = self._building_houses.get_state()
        elif self.game_phase is GamePhase.BUREAUCRACY:
            phase_state = self._bureaucracy.get_state()
        else:
            winners = [
                players.name for players in self._determine_order.game_result()
            ]
            phase_state = f"GameEnd(winners={winners})"

        boards_state = {
            color.name: board.state()
            for color, board in self._player_boards.items()
        }
        return (
            f"phase={self.game_phase.name};"
            f"first_turn={self.is_first_turn};"
            f"phase_detail={phase_state};"
            f"boards={boards_state}"
        )
