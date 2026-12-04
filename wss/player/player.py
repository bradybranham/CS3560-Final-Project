"""The player's survival resources and movement rules."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from wss.player.move import Move

if TYPE_CHECKING:
    from wss.brain.brain import Brain
    from wss.items.item import Item
    from wss.vision.vision import Vision
    from wss.world.game_map import Map


class Player:
    """A player who spends resources to cross the map.

    Each player has a Vision (what it can see) and a Brain (how it decides).
    A keyboard player has neither, and the Game asks the user instead.

    Subclasses are player types that differ only in their maximum values,
    set by DEFAULT_MAXES as (strength, water, food).
    """

    DEFAULT_MAXES: tuple[int, int, int] = (10, 10, 10)
    TYPE_NAME = "Balanced"
    DESCRIPTION = "Balanced strength, water, and food."

    def __init__(
        self,
        game_map: Map,
        position: tuple[int, int] = (0, 0),
        max_strength: Optional[int] = None,
        max_water: Optional[int] = None,
        max_food: Optional[int] = None,
        *,
        vision: Optional[Vision] = None,
        brain: Optional[Brain] = None,
    ) -> None:
        if not game_map.in_bounds(*position):
            raise ValueError("Player position must be on the map.")

        default_strength, default_water, default_food = self.DEFAULT_MAXES
        max_strength = default_strength if max_strength is None else max_strength
        max_water = default_water if max_water is None else max_water
        max_food = default_food if max_food is None else max_food

        self.game_map = game_map
        self.position = position
        self.vision = vision
        self.brain = brain

        self.max_strength = max_strength
        self.max_water = max_water
        self.max_food = max_food

        self.strength = max_strength
        self.water = max_water
        self.food = max_food
        self.gold = 0
        self.turn = 0

    @property
    def current_strength(self) -> int:
        return self.strength

    @property
    def current_water(self) -> int:
        return self.water

    @property
    def current_food(self) -> int:
        return self.food

    def can_afford(self, square_or_move: object) -> bool:
        """Return whether the player can enter a square or make a move."""

        square = square_or_move

        if isinstance(square_or_move, Move):
            x, y = self.position
            square = self.game_map.get_square(
                x + square_or_move.dx,
                y + square_or_move.dy,
            )

        if square is None or not hasattr(square, "terrain"):
            return False

        terrain = square.terrain

        return (
            self.strength >= terrain.movement_cost
            and self.water >= terrain.water_cost
            and self.food >= terrain.food_cost
        )

    def move(self, move: Move, turn: int | None = None) -> bool:
        """Move to an adjacent square and collect available items."""

        collection_turn = self.turn if turn is None else turn

        destination = self.game_map.get_square(
            self.position[0] + move.dx,
            self.position[1] + move.dy,
        )

        if not self.can_afford(destination):
            return False

        terrain = destination.terrain

        self.strength -= terrain.movement_cost
        self.water -= terrain.water_cost
        self.food -= terrain.food_cost

        self.position = (destination.x, destination.y)

        self.collect(destination.items, collection_turn)

        if turn is None:
            self.turn += 1

        return True

    def rest_costs(self) -> tuple[int, int]:
        """Return the (water, food) used by resting on the current square.

        Resting uses water and food at half the square's normal rate,
        rounded up so resting is never completely free.
        """
        terrain = self.game_map.get_square(*self.position).terrain
        return (terrain.water_cost + 1) // 2, (terrain.food_cost + 1) // 2

    def rest(self) -> None:
        """Stay in place for a turn: regain 2 strength, and use water and
        food at half the current square's rate."""
        water_cost, food_cost = self.rest_costs()
        self.strength = min(self.max_strength, self.strength + 2)
        self.water = max(0, self.water - water_cost)
        self.food = max(0, self.food - food_cost)

    def collect(self, items: list[Item], turn: int | None = None) -> int:
        """Collect all usable items."""

        if turn is None:
            turn = self.turn

        collected = 0

        for item in list(items):
            if item.interact(self, turn):
                collected += 1

        return collected

    def add_strength(self, amount: int) -> None:
        self.strength = max(
            0,
            min(self.max_strength, self.strength + amount),
        )

    def add_water(self, amount: int) -> None:
        self.water = max(
            0,
            min(self.max_water, self.water + amount),
        )

    def add_food(self, amount: int) -> None:
        self.food = max(
            0,
            min(self.max_food, self.food + amount),
        )

    def add_gold(self, amount: int) -> None:
        self.gold = max(0, self.gold + amount)

    def has_crossed(self) -> bool:
        """Return True when the player reaches the east edge."""

        return self.position[0] == self.game_map.width - 1

    def is_stuck(self) -> bool:
        """Return True when no adjacent square is affordable."""

        return not any(
            self.can_afford(move)
            for move in Move
        )


class Athlete(Player):
    """Strong legs, but carries less water and food."""

    TYPE_NAME = "Athlete"
    DEFAULT_MAXES = (14, 8, 8)
    DESCRIPTION = "High strength, low water and food."


class Nomad(Player):
    """Used to dry country: carries extra water."""

    TYPE_NAME = "Nomad"
    DEFAULT_MAXES = (8, 14, 8)
    DESCRIPTION = "High water, low strength and food."


class Hunter(Player):
    """Lives off the land: carries extra food."""

    TYPE_NAME = "Hunter"
    DEFAULT_MAXES = (8, 8, 14)
    DESCRIPTION = "High food, low strength and water."


# Used by main.py to build menus. Player itself is the balanced type.
PLAYER_TYPES: list[type[Player]] = [Player, Athlete, Nomad, Hunter]
