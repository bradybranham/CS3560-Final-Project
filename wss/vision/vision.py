""" The Vision Class: decides player vision within the game.

    The Vision class does the majority of the work
    The other classes will only input their specific vision range."""
from abc import ABC, abstractmethod
from wss.world.game_map import Map
from wss.world.square import Square
from wss.player.path import Path

class Vision(ABC):
    """Determines what the player can see within the game."""
    def __init__(self, game_map: Map) -> None:
        self.game_map = game_map

    @abstractmethod
    def visibleSquares(self, position: tuple[int, int]) -> set[tuple[int, int]]:
        """Used to Define the different Vision types available."""
        pass

    """
    Look through squares within player's vision range
    Mark path with least cost
    """
    def easiest_path(self, position: tuple[int, int]) -> Path | None:
        possible_path = []
        for destination in self.visibleSquares(position):
            path = self._find_path(position, destination)

            if path is not None:
                possible_path.append(path)
        if not possible_path:
            return None
        return min(possible_path, key=lambda path: path.total_cost)

    def closest_food(self, player_x: int, player_y: int) -> Path | None:
        position = (player_x, player_y)
        path = Path()
        visible_squares = self.visibleSquares(position)
        for square in visible_squares:
            item_marker = self.game_map._item_marker(square)
            if item_marker == "f":
                path.moves.append(square)
                if path is not None:
                    return path
        return None

    def closest_gold(self, player_x: int, player_y: int) -> Path | None:
        position = (player_x, player_y)
        path = Path()
        visible_squares = self.visibleSquares(position)
        for square in visible_squares:
                item_marker = self.game_map._item_marker(square)
                if item_marker == "g":
                    path.moves.append(square)
                    if path is not None:
                        return path
        return None

    def closest_water(self, player_x: int, player_y: int) -> Path | None:
        position = (player_x, player_y)
        path = Path()
        visible_squares = self.visibleSquares(position)
        for square in visible_squares:
            item_marker = self.game_map._item_marker(square)
            if item_marker == "w":
                path.moves.append(square)
                if path is not None:
                    return path
        return None

    def closest_trader(self, player_x: int, player_y: int) -> Path | None:
        position = (player_x, player_y)
        path = Path()
        visible_squares = self.visibleSquares(position)
        for square in visible_squares:
            item_marker = self.game_map._item_marker(square)
            if item_marker == "t":
                path.moves.append(square)
                if path is not None:
                    return path
        return None

    def second_closest_food(self, player_x: int, player_y: int) -> Path | None:
        position = (player_x, player_y)
        path = Path()
        visible_squares = self.visibleSquares(position)
        food_squares = []
        for square in visible_squares:
            item_marker = self.game_map._item_marker(square)
            if item_marker == "f":
                food_squares.append(square)
        if len(food_squares) > 1:
            path.moves.append(food_squares[1])
            return path
        return None

    def second_closest_water(self, player_x: int, player_y: int) -> Path | None:
        position = (player_x, player_y)
        path = Path()
        visible_squares = self.visibleSquares(position)
        water_squares = []
        for square in visible_squares:
            item_marker = self.game_map._item_marker(square)
            if item_marker == "w":
                water_squares.append(square)
        if len(water_squares) > 1:
            path.moves.append(water_squares[1])
            return path
        return None

    def second_closest_gold(self, player_x: int, player_y: int) -> Path | None:
        position = (player_x, player_y)
        path = Path()
        visible_squares = self.visibleSquares(position)
        gold_squares = []
        for square in visible_squares:
            item_marker = self.game_map._item_marker(square)
            if item_marker == "g":
                gold_squares.append(square)
        if len(gold_squares) > 1:
            path.moves.append(gold_squares[1])
            return path
        return None

    def second_closest_trader(self, player_x: int, player_y: int) -> Path | None:
        position = (player_x, player_y)
        path = Path()
        visible_squares = self.visibleSquares(position)
        trader_squares = []
        for square in visible_squares:
            item_marker = self.game_map._item_marker(square)
            if item_marker == "t":
                trader_squares.append(square)
        if len(trader_squares) > 1:
            path.moves.append(trader_squares[1])
            return path
        return None

class Focused(Vision):
    #Look at the squares to the right of the player (NE, E, SE)
    def visibleSquares(self, position: tuple[int, int]) -> set[tuple[int, int]]:
        x, y = position

        squares = {
            (x+1, y-1),
            (x+1, y),
            (x+1, y+1)
        }
        return{
            square
            for square in squares
            if self.game_map.in_bounds(square)
        }

class Cautious(Vision):
    #Look at squares on top, below, and right of player (N, E, S)
    def visibleSquares(self, position: tuple[int, int]) -> set[tuple[int, int]]:
            x, y = position
            squares = {
                (x, y-1),
                (x+1, y),
                (x, y+1)
            }
            return {
                square
                for square in squares
                if self.game_map.in_bounds(square)
            }

class KeenEyed(Vision):
    #Look at squares on top, below, and right of plyaer +1 (N, NE, E+1, SE, S)
    def visibleSquares(self, position: tuple[int, int]) -> set[tuple[int, int]]:
            x, y = position
            squares = set()

            for dx in range(0, 2):
                for dy in range(-1, 2):
                    if dx != 0 or dy != 0:
                        square = (x + dx, y + dy)

                        if self.game_map.in_bounds(*square):
                            squares.add(square)
            return squares

class FarSighted(Vision):
    #Look far ahead, (N+1, NE+1, E+1, SE+1, S+1)
    def visibleSquares(self, position: tuple[int, int]) -> set[tuple[int, int]]:
        x, y = position
        squares = set()

        for dx in range(0, 2):
            for dy in range (-2, 2):
                if dx != 0 or dy != 0:
                    square = (x + dx, y + dy)
                    if self.game_map.in_bounds(*square):
                        squares.add(square)
        return squares