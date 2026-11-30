# pylint: disable=bad-indentation, line-too-long
"""Tracks a player's money and income."""

from power_grid.simple_types import PlayerColor


class PlayerMoney:
    """Stores the balance and applies the standard payment table."""

    _INCOME = (10, 22, 33, 44, 54, 64, 73, 82, 90, 98, 105, 112, 118, 124, 129, 134, 138, 142, 145, 148, 150)

    def __init__(self, color: PlayerColor, current_money: int = 50) -> None:
        """Creates a player balance with an optional starting amount."""
        if current_money < 0:
            raise ValueError("Starting money cannot be negative.")
        self.color = color
        self.current_money = current_money

    def has_enough_money(self, amount: int) -> bool:
        """Checks whether the player has enough money."""
        return 0 <= amount <= self.current_money

    def receive_money(self, number_of_towns: int) -> None:
        """Adds income for supplied cities, capped at the payment for 20 cities."""
        if number_of_towns < 0:
            raise ValueError("The number of supplied cities cannot be negative.")
        self.current_money += self._INCOME[min(number_of_towns, len(self._INCOME) - 1)]

    def spend_money(self, amount: int) -> None:
        """Deducts an affordable nonnegative payment."""
        if not self.has_enough_money(amount):
            raise ValueError("The payment must be nonnegative and affordable.")
        self.current_money -= amount
