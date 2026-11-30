# pylint: disable=bad-indentation, line-too-long
"""Checks shared resource supply and the optional coal storage."""

import json
import unittest

from power_grid.resource_pool import ResourcePool
from power_grid.simple_types import Resource


class TestResourcePool(unittest.TestCase):
    """Tests complete storage requests and partial market replenishment."""

    def test_empty_supply_and_json_counts(self) -> None:
        """Starts empty by default and includes every resource in its state."""
        pool = ResourcePool()
        self.assertEqual(json.loads(pool.to_string()), {"coal": 0, "oil": 0, "garbage": 0, "uranium": 0})
        self.assertEqual(pool.take_resources([Resource.COAL]), [])
        self.assertTrue(pool.can_take_resources_from_storage_space([]))
        pool.get_from_storage_space([])

    def test_constructor_copies_supplied_tokens(self) -> None:
        """Keeps an independent inventory when the initial list changes."""
        resources = [Resource.COAL, Resource.OIL]
        pool = ResourcePool(resources)
        resources.clear()
        self.assertEqual(pool.take_resources([Resource.COAL, Resource.OIL]), [Resource.COAL, Resource.OIL])

    def test_take_returns_only_available_tokens_in_request_order(self) -> None:
        """Handles repeated and unavailable resources without consuming other tokens."""
        pool = ResourcePool([Resource.COAL, Resource.COAL, Resource.OIL, Resource.URANIUM])
        requested = [Resource.GARBAGE, Resource.COAL, Resource.OIL, Resource.COAL, Resource.COAL]
        self.assertEqual(pool.take_resources(requested), [Resource.COAL, Resource.OIL, Resource.COAL])
        self.assertEqual(len(requested), 5)
        self.assertEqual(json.loads(pool.to_string()), {"coal": 0, "oil": 0, "garbage": 0, "uranium": 1})

    def test_put_returns_tokens_for_later_refill(self) -> None:
        """Adds returned tokens while preserving the caller's collection."""
        pool = ResourcePool([Resource.OIL])
        resources = [Resource.COAL, Resource.COAL]
        pool.put_resources(resources)
        resources.clear()
        self.assertEqual(pool.take_resources([Resource.COAL, Resource.COAL, Resource.OIL]), [Resource.COAL,
                                                                                             Resource.COAL,
                                                                                             Resource.OIL])

    def test_germany_does_not_sell_from_storage(self) -> None:
        """Rejects direct storage sales while allowing ordinary replenishment."""
        pool = ResourcePool([Resource.COAL])
        self.assertFalse(pool.can_take_resources_from_storage_space([Resource.COAL]))
        with self.assertRaises(ValueError):
            pool.get_from_storage_space([Resource.COAL])
        self.assertEqual(pool.take_resources([Resource.COAL]), [Resource.COAL])

    def test_usa_storage_requires_coal_and_enough_tokens(self) -> None:
        """Checks multiplicities and refuses other resource types in storage."""
        pool = ResourcePool([Resource.COAL, Resource.COAL, Resource.OIL], coal_storage_enabled=True)
        self.assertTrue(pool.can_take_resources_from_storage_space([Resource.COAL, Resource.COAL]))
        self.assertFalse(pool.can_take_resources_from_storage_space([Resource.COAL, Resource.COAL, Resource.COAL]))
        self.assertFalse(pool.can_take_resources_from_storage_space([Resource.COAL, Resource.OIL]))

    def test_invalid_storage_request_leaves_all_tokens_unchanged(self) -> None:
        """Rejects the whole request before removing any requested coal."""
        pool = ResourcePool([Resource.COAL, Resource.OIL], coal_storage_enabled=True)
        before = pool.to_string()
        for resources in ([Resource.COAL, Resource.COAL], [Resource.COAL, Resource.OIL]):
            with self.subTest(resources=resources):
                with self.assertRaises(ValueError):
                    pool.get_from_storage_space(resources)
                self.assertEqual(pool.to_string(), before)

    def test_usa_sales_and_refill_share_the_same_supply(self) -> None:
        """Prevents sold coal from being used a second time during replenishment."""
        pool = ResourcePool([Resource.COAL, Resource.COAL, Resource.OIL], coal_storage_enabled=True)
        pool.get_from_storage_space([Resource.COAL])
        self.assertEqual(pool.take_resources([Resource.COAL, Resource.COAL]), [Resource.COAL])
        pool.put_resources([Resource.COAL])
        self.assertTrue(pool.can_take_resources_from_storage_space([Resource.COAL]))
        self.assertEqual(json.loads(pool.to_string()), {"coal": 1, "oil": 1, "garbage": 0, "uranium": 0})


if __name__ == "__main__":
    unittest.main()
