# pylint: disable=bad-indentation, line-too-long
"""Checks player balances, payment validation, and city income."""

import unittest

from power_grid.player_money import PlayerMoney
from power_grid.simple_types import PlayerColor


class TestPlayerMoney(unittest.TestCase):
    """Tests money without depending on other game components."""

    def test_default_and_custom_starting_money(self) -> None:
        """Keeps the player's color and allows an explicit starting balance."""
        money = PlayerMoney(PlayerColor.RED)
        self.assertEqual(money.color, PlayerColor.RED)
        self.assertEqual(money.current_money, 50)
        self.assertEqual(PlayerMoney(PlayerColor.BLUE, 0).current_money, 0)
        with self.assertRaises(ValueError):
            PlayerMoney(PlayerColor.RED, -1)

    def test_affordability_includes_zero_and_exact_balance(self) -> None:
        """Accepts affordable nonnegative payments only."""
        money = PlayerMoney(PlayerColor.RED, 20)
        self.assertTrue(money.has_enough_money(0))
        self.assertTrue(money.has_enough_money(20))
        self.assertFalse(money.has_enough_money(21))
        self.assertFalse(money.has_enough_money(-1))

    def test_spending_deducts_the_exact_amount(self) -> None:
        """Allows several payments and spending the entire remaining balance."""
        money = PlayerMoney(PlayerColor.RED, 20)
        money.spend_money(7)
        self.assertEqual(money.current_money, 13)
        money.spend_money(0)
        money.spend_money(13)
        self.assertEqual(money.current_money, 0)

    def test_invalid_payment_preserves_balance(self) -> None:
        """Rejects negative and excessive payments before changing money."""
        money = PlayerMoney(PlayerColor.RED, 20)
        for amount in (-1, 21):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    money.spend_money(amount)
                self.assertEqual(money.current_money, 20)

    def test_income_uses_payment_table_and_caps_at_twenty(self) -> None:
        """Checks minimum income, a rulebook example, and the maximum payment."""
        for number_of_towns, income in ((0, 10), (1, 22), (6, 73), (19, 148), (20, 150), (22, 150)):
            with self.subTest(number_of_towns=number_of_towns):
                money = PlayerMoney(PlayerColor.RED, 5)
                money.receive_money(number_of_towns)
                self.assertEqual(money.current_money, 5 + income)

    def test_income_is_added_to_existing_money_each_round(self) -> None:
        """Preserves the balance when income arrives in later rounds."""
        money = PlayerMoney(PlayerColor.RED, 5)
        money.receive_money(1)
        money.receive_money(0)
        self.assertEqual(money.current_money, 37)

    def test_negative_city_count_preserves_balance(self) -> None:
        """Rejects an invalid number of supplied cities without changing money."""
        money = PlayerMoney(PlayerColor.RED)
        with self.assertRaises(ValueError):
            money.receive_money(-1)
        self.assertEqual(money.current_money, 50)


if __name__ == "__main__":
    unittest.main()
