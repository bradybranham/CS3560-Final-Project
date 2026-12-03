"""A proposed exchange between the player and a trader."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from wss.player.player import Player


@dataclass(frozen=True)
class Offer:
    """Trade amounts, always expressed from the player's perspective.

    give_* is paid by the player; request_* is received by the player.
    Creating or checking an offer does not change any resources.
    """

    give_gold: int = 0
    give_water: int = 0
    give_food: int = 0
    request_gold: int = 0
    request_water: int = 0
    request_food: int = 0

    def __post_init__(self) -> None:
        amounts = (
            self.give_gold, self.give_water, self.give_food,
            self.request_gold, self.request_water, self.request_food,
        )

        if any(type(amount) is not int for amount in amounts):
            raise TypeError("Trade amounts must be whole numbers.")

        if any(amount < 0 for amount in amounts):
            raise ValueError("Trade amounts cannot be negative.")

        if not any(amounts[:3]) or not any(amounts[3:]):
            raise ValueError("Both sides must contribute to a trade.")

    def can_afford(self, player: Player) -> bool:
        """Check payment before considering incoming resources."""
        return (
            player.gold >= self.give_gold
            and player.water >= self.give_water
            and player.food >= self.give_food
        )