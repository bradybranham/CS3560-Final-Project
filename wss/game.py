"""Set up a Wilderness Survival game and resolve one player action per turn."""

from __future__ import annotations

import random
from collections.abc import Callable
from copy import copy
from typing import Literal, Optional, Union

from wss.player.move import Move
from wss.player.player import Player
from wss.world.difficulty import Difficulty
from wss.world.game_map import Map


TurnAction = Union[Move, Literal["rest"]]


def prompt_action(player: Player) -> TurnAction:
    """Show the current map and read WASD movement or rest from the keyboard."""
    print(f"\nTurn {player.turn + 1}")
    print(player.game_map.render(player_position=player.position))
    print(f"Strength {player.strength} | Water {player.water} | "
          f"Food {player.food} | Gold {player.gold}")

    directions = {
        "w": Move.NORTH,
        "a": Move.WEST,
        "s": Move.SOUTH,
        "d": Move.EAST,
        "north": Move.NORTH,
        "west": Move.WEST,
        "south": Move.SOUTH,
        "east": Move.EAST,
    }
    while True:
        command = input("Move [W=up, A=left, S=down, D=right] or [R]est: ").strip().lower()
        if command in ("r", "rest"):
            return "rest"
        direction = directions.get(command)
        if direction is None:
            print("Enter W (up), A (left), S (down), D (right), or R (rest).")
        elif not player.can_afford(direction):
            print("That move is off the map or costs more than you have.")
        else:
            return direction


class Game:
    """Own the map and player. A custom action selector can drive an automated game."""

    def __init__(self, rng: Optional[random.Random] = None, *,
                 choose_action: Callable[[Player], TurnAction] = prompt_action) -> None:
        self.game_map = Map(rng)
        self.start_position: tuple[int, int] = (0, 0)
        self.player: Player | None = None
        self.choose_action = choose_action

    @property
    def turn_number(self) -> int:
        """Number of completed turns, shared with item and player logic."""
        return self.player.turn if self.player is not None else 0

    def setup(self, width: int, height: int, difficulty: Difficulty) -> None:
        """Generate a new map and start a fresh player on its west edge."""
        self.game_map.generate(width, height, difficulty)
        self.start_position = (0, self.game_map.random_start_row())
        self.player = Player(self.game_map, self.start_position)

    def _require_player(self) -> Player:
        if self.player is None:
            raise RuntimeError("Call Game.setup() before playing.")
        return self.player

    def start(self) -> None:
        """Play until the player crosses the east edge or can no longer move."""
        while not self.is_finished():
            self.run_turn()

    def run_turn(self, action: TurnAction | None = None) -> bool:
        """Resolve a move or a rest. Only a completed action advances the clock."""
        player = self._require_player()
        if self.is_finished():
            return False
        if action is None:
            action = self.choose_action(player)

        if action == "rest":
            player.rest()
        elif isinstance(action, Move):
            # Supply the current turn to item collection; we advance it below.
            if not player.move(action, turn=player.turn):
                return False
        else:
            raise ValueError("Choose a Move direction or 'rest'.")

        player.turn += 1
        return True

    def is_finished(self) -> bool:
        """End on crossing, or when no move is affordable even after resting."""
        player = self._require_player()
        if player.has_crossed():
            return True
        if not player.is_stuck():
            return False

        # Rest changes only the player's own resource counters. A shallow copy
        # can use the real rest and movement rules without changing the board.
        rested = copy(player)
        while rested.strength < rested.max_strength and rested.water > 0 and rested.food > 0:
            rested.rest()
            if not rested.is_stuck():
                return False
        return True
