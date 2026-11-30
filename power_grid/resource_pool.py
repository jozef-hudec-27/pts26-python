# pylint: disable=bad-indentation, line-too-long
"""Stores resource tokens outside the market and players power plants."""

import json
from collections import Counter
from typing import Sequence

from power_grid.interfaces import InterfaceResourcePoolResourceMarket
from power_grid.simple_types import Resource


class ResourcePool(InterfaceResourcePoolResourceMarket):
    """Provides the shared supply and optional coal storage."""

    def __init__(self, resources: Sequence[Resource] = (), coal_storage_enabled: bool = False) -> None:
        """Copies the supplied tokens and selects whether direct coal sales are allowed."""
        self._resources = list(resources)
        self._coal_storage_enabled = coal_storage_enabled

    def can_take_resources_from_storage_space(self, resources: Sequence[Resource]) -> bool:
        """Checks whether every requested token can be bought from coal storage."""
        if not resources:
            return True
        if not self._coal_storage_enabled:
            return False
        available = Counter(self._resources)
        requested = Counter(resources)
        return all(
            resource == Resource.COAL and amount <= available[resource] for resource, amount in requested.items())

    def get_from_storage_space(self, resources: Sequence[Resource]) -> None:
        """Removes the complete storage request, leaving the supply unchanged on error."""
        if not self.can_take_resources_from_storage_space(resources):
            raise ValueError("The requested resources are not available in coal storage.")
        self.take_resources(resources)

    def take_resources(self, resources: Sequence[Resource]) -> list[Resource]:
        """Removes and returns available requested tokens in request order."""
        taken_resources: list[Resource] = []
        for resource in resources:
            if resource in self._resources:
                self._resources.remove(resource)
                taken_resources.append(resource)
        return taken_resources

    def put_resources(self, resources: Sequence[Resource]) -> None:
        """Returns burned or discarded tokens to the shared supply."""
        self._resources.extend(resources)

    def to_string(self) -> str:
        """Serializes the supply counts as JSON."""
        counts = Counter(self._resources)
        return json.dumps({resource.name.lower(): counts[resource] for resource in Resource})
