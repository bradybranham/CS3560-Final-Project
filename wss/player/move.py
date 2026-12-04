"""Directions the player can move on the map."""

from enum import Enum


class Move(Enum):
    """One step from the current square, including diagonals.

    The value is (dx, dy): x grows to the east and y grows to the south.
    """

    NORTH = (0, -1)
    NORTH_EAST = (1, -1)
    EAST = (1, 0)
    SOUTH_EAST = (1, 1)
    SOUTH = (0, 1)
    SOUTH_WEST = (-1, 1)
    WEST = (-1, 0)
    NORTH_WEST = (-1, -1)

    @property
    def dx(self) -> int:
        """Horizontal coordinate change."""
        return self.value[0]

    @property
    def dy(self) -> int:
        """Vertical coordinate change."""
        return self.value[1]

    @property
    def abbreviation(self) -> str:
        """Short name typed by the player, such as "n" or "ne"."""
        return "".join(part[0] for part in self.name.lower().split("_"))

    @property
    def is_diagonal(self) -> bool:
        """True for NE, SE, SW, and NW."""
        return self.dx != 0 and self.dy != 0
