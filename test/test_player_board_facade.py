# pylint: disable=bad-indentation, line-too-long
# Keep two-space indentation and single-line parameter lists.
"""Checks payments and resource coordination using real power plant storage."""

import json
import unittest
from typing import Sequence

from power_grid.player_board_facade import PlayerBoardFacade
from power_grid.player_power_plants import PlayerPowerPlants
from power_grid.simple_types import PlayerColor, PowerPlant, PowerPlantNumber, RequestError, Resource


class PlayerMoneyFake:
  """Keeps a balance and records the town counts passed to the income table."""

  def __init__(self) -> None:
    self.color = PlayerColor.RED
    self.current_money = 50
    self.payments: list[int] = []
    self.supplied_towns: list[int] = []

  def has_enough_money(self, amount: int) -> bool:
    return 0 <= amount <= self.current_money

  def spend_money(self, amount: int) -> None:
    if not self.has_enough_money(amount):
      raise ValueError("Invalid payment.")
    self.current_money -= amount
    self.payments.append(amount)

  def receive_money(self, number_of_towns: int) -> None:
    self.supplied_towns.append(number_of_towns)


class PlayerResourcesStub:  # pylint: disable=too-many-instance-attributes
  """Provides configurable results for inventory operations."""

  def __init__(self) -> None:
    self.resources = [Resource.COAL, Resource.COAL]
    self.connectable_cities = 4
    self.purchase_error: RequestError | None = None
    self.removal_error: RequestError | None = None
    self.use_result: int | RequestError = 4
    self.purchases: list[list[Resource]] = []
    self.removals: list[tuple[PowerPlantNumber, list[Resource]]] = []
    self.uses: list[tuple[list[PowerPlantNumber], list[Resource]]] = []

  def remove_power_plant(self, ppn: PowerPlantNumber, removed_resources: Sequence[Resource]) -> RequestError | None:
    self.removals.append((ppn, list(removed_resources)))
    return self.removal_error

  def number_of_connectable_cities(self) -> int:
    return self.connectable_cities

  def buy_resources(self, resources: Sequence[Resource]) -> RequestError | None:
    self.purchases.append(list(resources))
    if self.purchase_error is None:
      self.resources.extend(resources)
    return self.purchase_error

  def use_power_plant(self, ppns: Sequence[PowerPlantNumber], resources_to_burn: Sequence[Resource]) -> int | RequestError:
    self.uses.append((list(ppns), list(resources_to_burn)))
    return self.use_result


class TownsStub:
  """Supplies the number of houses of the test player."""

  def __init__(self) -> None:
    self.number_of_houses = 2

  def get_number_of_houses(self, player: PlayerColor) -> int:
    return self.number_of_houses if player == PlayerColor.RED else 0


class ResourceMarketStub:
  """Provides a configurable quote without changing market inventory."""

  def __init__(self) -> None:
    self.price: int | None = 6
    self.requests: list[list[Resource]] = []

  def get_price(self, desired: list[Resource]) -> int | None:
    self.requests.append(list(desired))
    return self.price


class TestPlayerBoardFacade(unittest.TestCase):  # pylint: disable=too-many-instance-attributes
  """Checks errors, payment order and the boundary between plants and towns."""

  def setUp(self) -> None:
    self.money = PlayerMoneyFake()
    self.plants = PlayerPowerPlants(1)
    self.resources = PlayerResourcesStub()
    self.towns = TownsStub()
    self.market = ResourceMarketStub()
    self.board = PlayerBoardFacade(self.money, self.plants, self.resources, self.towns, self.market)
    self.coal_plant = PowerPlant(PowerPlantNumber(4), 2, 1, [Resource.COAL])
    self.ecological_plant = PowerPlant(PowerPlantNumber(13), 0, 1)

  def test_receiving_above_limit_still_adds_and_pays_for_the_new_plant(self) -> None:
    self.assertIsNone(self.board.best_power_plant_number())
    self.assertTrue(self.board.receive_power_plant(self.coal_plant, 4))
    self.assertFalse(self.board.receive_power_plant(self.ecological_plant, 13))
    self.assertEqual(self.board.best_power_plant_number(), PowerPlantNumber(13))
    self.assertEqual(self.board.outstanding_money(), 33)
    self.assertEqual(self.money.payments, [4, 13])

  def test_invalid_plant_price_preserves_money_and_plants(self) -> None:
    for price in (-1, 51):
      with self.subTest(price=price):
        with self.assertRaises(ValueError):
          self.board.receive_power_plant(self.coal_plant, price)
        self.assertIsNone(self.board.best_power_plant_number())
        self.assertEqual(self.board.outstanding_money(), 50)
    self.assertEqual(self.money.payments, [])

  def test_duplicate_plant_does_not_charge_twice(self) -> None:
    self.board.receive_power_plant(self.coal_plant, 4)
    with self.assertRaises(ValueError):
      self.board.receive_power_plant(self.coal_plant, 4)
    self.assertEqual(self.board.outstanding_money(), 46)
    self.assertEqual(self.money.payments, [4])

  def test_resource_purchase_charges_exact_quote_once(self) -> None:
    requested = (Resource.COAL, Resource.OIL)
    self.assertIsNone(self.board.buy_resources(requested))
    self.assertEqual(self.board.outstanding_money(), 44)
    self.assertEqual(self.money.payments, [6])
    self.assertEqual(self.resources.resources, [Resource.COAL, Resource.COAL, Resource.COAL, Resource.OIL])
    self.assertEqual(self.market.requests, [[Resource.COAL, Resource.OIL]])
    self.assertEqual(requested, (Resource.COAL, Resource.OIL))

  def test_unavailable_or_unaffordable_resources_do_not_reach_inventory(self) -> None:
    for price in (None, 51):
      with self.subTest(price=price):
        self.market.price = price
        self.assertIsInstance(self.board.buy_resources([Resource.COAL]), RequestError)
    self.assertEqual(self.resources.purchases, [])
    self.assertEqual(self.resources.resources, [Resource.COAL, Resource.COAL])
    self.assertEqual(self.board.outstanding_money(), 50)
    self.assertEqual(self.money.payments, [])

  def test_inventory_error_preserves_money_and_can_be_retried(self) -> None:
    error = RequestError("Insufficient storage.")
    self.resources.purchase_error = error
    self.assertIs(self.board.buy_resources([Resource.OIL]), error)
    self.assertEqual(self.board.outstanding_money(), 50)
    self.assertEqual(self.resources.resources, [Resource.COAL, Resource.COAL])
    self.resources.purchase_error = None
    self.assertIsNone(self.board.buy_resources([Resource.COAL]))
    self.assertEqual(self.money.payments, [6])

  def test_production_and_income_are_limited_by_owned_houses(self) -> None:
    self.assertEqual(self.board.number_of_connectable_cities(), 2)
    self.assertIsNone(self.board.use_power_plants([PowerPlantNumber(4)], [Resource.COAL, Resource.COAL]))
    self.assertEqual(self.money.supplied_towns, [2])
    self.assertEqual(self.resources.uses, [([PowerPlantNumber(4)], [Resource.COAL, Resource.COAL])])
    self.resources.connectable_cities = 1
    self.assertEqual(self.board.number_of_connectable_cities(), 1)

  def test_failed_production_does_not_award_income(self) -> None:
    error = RequestError("Not enough coal.")
    self.resources.use_result = error
    self.assertIs(self.board.use_power_plants([PowerPlantNumber(4)], []), error)
    self.assertEqual(self.money.supplied_towns, [])

  def test_empty_production_requests_zero_city_income(self) -> None:
    self.resources.use_result = 0
    self.assertIsNone(self.board.use_power_plants([], []))
    self.assertEqual(self.money.supplied_towns, [0])

  def test_removal_errors_and_discarded_fuel_are_forwarded(self) -> None:
    error = RequestError("The remaining fuel cannot be stored.")
    self.resources.removal_error = error
    self.assertIs(self.board.remove_power_plant(PowerPlantNumber(4), (Resource.COAL,)), error)
    self.assertEqual(self.resources.removals, [(PowerPlantNumber(4), [Resource.COAL])])
    self.assertEqual(self.board.outstanding_money(), 50)

  def test_direct_payments_reject_negative_and_excessive_amounts(self) -> None:
    for amount in (-1, 51):
      with self.subTest(amount=amount):
        self.assertFalse(self.board.has_enough_money(amount))
        with self.assertRaises(ValueError):
          self.board.spend_money(amount)
    self.board.spend_money(50)
    self.assertEqual(self.board.outstanding_money(), 0)
    self.assertEqual(self.money.payments, [50])

  def test_state_contains_current_player_inventory_and_plant_details(self) -> None:
    self.board.receive_power_plant(self.coal_plant, 4)
    state = json.loads(self.board.state())
    self.assertEqual(state["color"], "RED")
    self.assertEqual(state["money"], 46)
    self.assertEqual(state["resources"], ["COAL", "COAL"])
    self.assertEqual(state["number_of_houses"], 2)
    self.assertEqual(state["number_of_connectable_cities"], 2)
    self.assertEqual(state["power_plants"], [{"number": 4, "resource_amount": 2, "number_of_cities": 1, "accepted_resources": ["COAL"]}])
    state["resources"].clear()
    state["power_plants"][0]["accepted_resources"].clear()
    self.assertEqual(self.resources.resources, [Resource.COAL, Resource.COAL])
    self.assertEqual(self.coal_plant.accepted_resources, [Resource.COAL])


if __name__ == "__main__":
  unittest.main()
