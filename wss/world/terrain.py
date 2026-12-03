"""Terrain types for the WSS map.

Every square on the map has exactly one terrain. Each terrain has three
costs that the player pays when ENTERING a square of that terrain:
movement (strength), water, and food.

Cost reasoning:
    Plains   - open, easy ground. Cheapest in every way.
    Forest   - slower going through trees, but shade keeps water cost low.
    Swamp    - very slow, and wading is tiring, so food cost is high.
    Desert   - moderate to walk, but the heat makes water very expensive.
    Mountain - the hardest climb; costs the most strength.
"""

from __future__ import annotations

import random
from abc import ABC


class Terrain(ABC):
    """Abstract base class for all terrain types.

    Subclasses only need to pass their costs, name, and map symbol to
    this constructor. Terrain is abstract because a square should always
    hold a specific kind of terrain, never a generic one.
    """

    def __init__(self, name: str, symbol: str,
                 movement_cost: int, water_cost: int, food_cost: int) -> None:
        self.name = name
        self.symbol = symbol  # Single character used when printing the map
        self.movement_cost = movement_cost
        self.water_cost = water_cost
        self.food_cost = food_cost

    # Story text shown when the player enters this terrain. Each subclass
    # lists a few so the game doesn't repeat itself every time.
    DESCRIPTIONS: tuple[str, ...] = ()

    def describe(self) -> str:
        """Return one random description of entering this terrain."""
        if not self.DESCRIPTIONS:
            return f"You enter the {self.name.lower()}."
        return random.choice(self.DESCRIPTIONS)

    def __repr__(self) -> str:
        return (f"{self.name}(move={self.movement_cost}, "
                f"water={self.water_cost}, food={self.food_cost})")


class Plains(Terrain):
    """Open grassland: the cheapest terrain to cross."""

    DESCRIPTIONS = (
        "You step out onto the plains. Tall grass ripples in the wind, and for once the walking is easy.",
        "The land opens into wide, rolling plains. The sky feels enormous, and the horizon finally looks reachable.",
        "You enter the plains. Grasshoppers scatter ahead of each step as a warm breeze carries the smell of dry hay.",
    )

    def __init__(self) -> None:
        super().__init__("Plains", ".", movement_cost=1, water_cost=1, food_cost=1)


class Forest(Terrain):
    """Wooded area: slower to move through, but shaded."""

    DESCRIPTIONS = (
        "You enter the forest. The canopy closes overhead, and the air turns cool and green.",
        "Pine needles crunch underfoot as you push into the trees. Somewhere above, a bird calls once and goes quiet.",
        "The forest swallows the light. Roots and fallen branches slow every step, but the shade is a mercy.",
    )

    def __init__(self) -> None:
        super().__init__("Forest", "F", movement_cost=2, water_cost=1, food_cost=1)


class Swamp(Terrain):
    """Wet, muddy ground: slow and tiring."""

    DESCRIPTIONS = (
        "You wade into the swamp. Mud pulls at your boots, and the air hangs thick with the hum of insects.",
        "Black water rises to your knees. Something shifts beneath the surface, and you decide not to find out what.",
        "You enter the swamp. Every step is a fight against the muck, and the stench of rot clings to your clothes.",
    )

    def __init__(self) -> None:
        super().__init__("Swamp", "S", movement_cost=3, water_cost=1, food_cost=2)


class Desert(Terrain):
    """Hot, dry sand: water is the main cost."""

    DESCRIPTIONS = (
        "You enter the desert. It is barren as far as the eye stretches. Sand hits your cheek as you try to find the nearest source of water.",
        "The ground turns to cracked earth and shifting dunes. The sun presses down on you like a weight.",
        "Heat shimmers over the sand ahead. Your mouth is already dry, and there is no shade in sight.",
    )

    def __init__(self) -> None:
        super().__init__("Desert", "D", movement_cost=2, water_cost=3, food_cost=1)


class Mountain(Terrain):
    """Steep, rocky ground: the most strength to cross."""

    DESCRIPTIONS = (
        "You begin to climb. The mountain path is steep and loose, and the wind bites harder with every step.",
        "Jagged rock rises around you. Your legs burn as you haul yourself up another ledge.",
        "You enter the mountains. The air thins, the trail narrows, and one wrong step could send stones clattering into the valley below.",
    )

    def __init__(self) -> None:
        super().__init__("Mountain", "M", movement_cost=4, water_cost=2, food_cost=2)
