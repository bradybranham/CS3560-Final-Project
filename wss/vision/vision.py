"""The Vision classes: decide which squares the player can see.

The Vision base class does most of the work (path finding and the
closest-item searches). Each subclass only defines its own vision range
in visible_squares().
"""

from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from typing import Optional

from wss.items.bonus import FoodBonus, GoldBonus, WaterBonus
from wss.items.trader import Trader
from wss.player.move import Move
from wss.player.path import Path
from wss.world.game_map import Map


class Vision(ABC):
    """Determines what the player can see within the game."""

    def __init__(self, game_map: Map) -> None:
        self.game_map = game_map

    @abstractmethod
    def visible_squares(self, position: tuple[int, int]) -> set[tuple[int, int]]:
        """Return the (x, y) squares this vision type can see from position."""

    # ------------------------------------------------------------------
    # Path searches
    # ------------------------------------------------------------------

    # Look through squares within player's vision range
    # Mark path with least cost
    def easiest_path(self, position: tuple[int, int]) -> Optional[Path]:
        """Return the path to the visible square with the least movement
        cost, or None. Ties go to the cheaper water + food, then furthest east.
        """
        best: Optional[tuple[tuple[int, int, int], Path]] = None
        for destination in self.visible_squares(position):
            path = self._find_path(position, destination)
            if path is None:
                continue
            key = (path.movement_cost, path.water_cost + path.food_cost, -destination[0])
            if best is None or key < best[0]:
                best = (key, path)
        return best[1] if best else None

    def easiest_path_east(self, position: tuple[int, int]) -> Optional[Path]:
        """Return the cheapest path to a visible square east of position.

        "Cheapest" means the lowest movement + water + food per square
        gained to the east, so a far square is fairly compared to a near one.
        Ties go to the square furthest east.
        """
        best: Optional[tuple[tuple[float, int], Path]] = None
        for destination in self.visible_squares(position):
            gain = destination[0] - position[0]
            if gain <= 0:
                continue
            path = self._find_path(position, destination)
            if path is None:
                continue
            key = (sum(path.total_cost) / gain, -destination[0])
            if best is None or key < best[0]:
                best = (key, path)
        return best[1] if best else None

    # Look through squares within the player's vision range
    # Mark where the closest food/water/gold/trader is
    def closest_food(self, player_x: int, player_y: int) -> Optional[Path]:
        return self._closest_with(FoodBonus, player_x, player_y, rank=0)

    def closest_gold(self, player_x: int, player_y: int) -> Optional[Path]:
        return self._closest_with(GoldBonus, player_x, player_y, rank=0)

    def closest_water(self, player_x: int, player_y: int) -> Optional[Path]:
        return self._closest_with(WaterBonus, player_x, player_y, rank=0)

    def closest_trader(self, player_x: int, player_y: int) -> Optional[Path]:
        return self._closest_with(Trader, player_x, player_y, rank=0)

    def second_closest_food(self, player_x: int, player_y: int) -> Optional[Path]:
        return self._closest_with(FoodBonus, player_x, player_y, rank=1)

    def second_closest_gold(self, player_x: int, player_y: int) -> Optional[Path]:
        return self._closest_with(GoldBonus, player_x, player_y, rank=1)

    def second_closest_water(self, player_x: int, player_y: int) -> Optional[Path]:
        return self._closest_with(WaterBonus, player_x, player_y, rank=1)

    def second_closest_trader(self, player_x: int, player_y: int) -> Optional[Path]:
        return self._closest_with(Trader, player_x, player_y, rank=1)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _closest_with(self, item_class: type, x: int, y: int,
                      rank: int) -> Optional[Path]:
        """Return the path to the visible square with item_class that ranks
        `rank` by distance (0 = closest, 1 = second closest), or None.

        "Closest" means fewest moves. Ties go to the smaller movement cost,
        then to the square furthest east (as the assignment specifies).
        """
        candidates = []
        for destination in self.visible_squares((x, y)):
            square = self.game_map.get_square(*destination)
            if square is None or not square.has_item_of_type(item_class):
                continue
            path = self._find_path((x, y), destination)
            if path is not None:
                candidates.append((len(path.moves), path.movement_cost, -destination[0], path))
        candidates.sort(key=lambda c: c[:3])
        return candidates[rank][3] if rank < len(candidates) else None

    def _find_path(self, start: tuple[int, int],
                   destination: tuple[int, int]) -> Optional[Path]:
        """Find the cheapest route from start to destination.

        The player moves one square at a time in any of 8 directions. The
        search stays inside the rectangle that holds both squares, and adds
        up the terrain costs of every square entered. Routes are compared by
        movement cost first, then by water + food.
        """
        if start == destination or not self.game_map.in_bounds(*destination):
            return None

        min_x, max_x = sorted((start[0], destination[0]))
        min_y, max_y = sorted((start[1], destination[1]))

        # Dijkstra's algorithm. Each heap entry: (total cost, tiebreak, square, path)
        counter = 0
        frontier = [((0, 0), counter, start, Path())]
        best_cost = {start: (0, 0)}
        while frontier:
            cost, _, (cx, cy), path = heapq.heappop(frontier)
            if (cx, cy) == destination:
                return path
            if cost > best_cost.get((cx, cy), cost):
                continue
            for move in Move:
                nx, ny = cx + move.dx, cy + move.dy
                if not (min_x <= nx <= max_x and min_y <= ny <= max_y):
                    continue
                square = self.game_map.get_square(nx, ny)
                if square is None:
                    continue
                terrain = square.terrain
                new_cost = (cost[0] + terrain.movement_cost,
                            cost[1] + terrain.water_cost + terrain.food_cost)
                if (nx, ny) not in best_cost or new_cost < best_cost[(nx, ny)]:
                    best_cost[(nx, ny)] = new_cost
                    new_path = Path(list(path.moves), path.movement_cost,
                                    path.water_cost, path.food_cost)
                    new_path.add(move, terrain.movement_cost,
                                 terrain.water_cost, terrain.food_cost)
                    counter += 1
                    heapq.heappush(frontier, (new_cost, counter, (nx, ny), new_path))
        return None

    def _in_view(self, squares: set[tuple[int, int]]) -> set[tuple[int, int]]:
        """Drop any squares that are off the map."""
        return {square for square in squares if self.game_map.in_bounds(*square)}


class Focused(Vision):
    # Look at the squares to the right of the player (NE, E, SE)
    def visible_squares(self, position: tuple[int, int]) -> set[tuple[int, int]]:
        x, y = position
        return self._in_view({(x + 1, y - 1), (x + 1, y), (x + 1, y + 1)})


class Cautious(Vision):
    # Look at squares on top, below, and right of player (N, E, S)
    def visible_squares(self, position: tuple[int, int]) -> set[tuple[int, int]]:
        x, y = position
        return self._in_view({(x, y - 1), (x + 1, y), (x, y + 1)})


class KeenEyed(Vision):
    # Look at squares on top, below, and right of player, plus 2 east
    # (N, NE, E, E+1, SE, S)
    def visible_squares(self, position: tuple[int, int]) -> set[tuple[int, int]]:
        x, y = position
        squares = {(x + dx, y + dy)
                   for dx in range(0, 2)
                   for dy in range(-1, 2)
                   if dx != 0 or dy != 0}
        squares.add((x + 2, y))
        return self._in_view(squares)


class FarSighted(Vision):
    # Look 2 squares north and south in the player's column and the next
    # column, plus the 3 middle squares 2 columns east (see the diagram)
    def visible_squares(self, position: tuple[int, int]) -> set[tuple[int, int]]:
        x, y = position
        squares = {(x + dx, y + dy)
                   for dx in range(0, 2)
                   for dy in range(-2, 3)
                   if dx != 0 or dy != 0}
        squares |= {(x + 2, y + dy) for dy in range(-1, 2)}
        return self._in_view(squares)


# Used by main.py to build menus.
VISION_TYPES: list[type[Vision]] = [Cautious, Focused, KeenEyed, FarSighted]
