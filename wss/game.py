"""Set up a Wilderness Survival game and resolve one player action per turn."""

from __future__ import annotations

import random
from collections.abc import Callable
from copy import copy
from typing import TYPE_CHECKING, Literal, Optional, Union

from wss.items.offer import Offer
from wss.items.trade_decision import TradeDecision
from wss.items.trader import Trader
from wss.player.move import Move
from wss.player.player import Player
from wss.world.difficulty import Difficulty
from wss.world.game_map import Map

if TYPE_CHECKING:
    from wss.brain.brain import Brain
    from wss.vision.vision import Vision


TurnAction = Union[Move, Literal["rest"]]
TradeHandler = Callable[[Player, Trader, int], None]


def prompt_action(player: Player) -> TurnAction:
    """Show the current map and read a legal move or rest from the keyboard."""
    print(f"\nTurn {player.turn + 1}")
    print(player.game_map.render(player_position=player.position))
    print(f"Strength {player.strength} | Water {player.water} | "
          f"Food {player.food} | Gold {player.gold}")

    # Accept "ne", "north_east", or "northeast" for each direction.
    directions = {}
    for move in Move:
        name = move.name.lower()
        for spelling in (move.abbreviation, name, name.replace("_", "")):
            directions[spelling] = move
    while True:
        command = input("Move [N/NE/E/SE/S/SW/W/NW] or [R]est: ").strip().lower()
        if command in ("r", "rest"):
            return "rest"
        direction = directions.get(command)
        if direction is None:
            print("Enter a direction such as N, NE, or E, or R to rest.")
        elif not player.can_afford(direction):
            print("That move is off the map or costs more than you have.")
        else:
            return direction


RESOURCES = ("gold", "water", "food")


def _prompt_amount(message: str) -> int:
    while True:
        answer = input(message).strip()
        if answer.isdigit():
            return int(answer)
        print("Enter a whole number (0 for none).")


def prompt_trade(player: Player, trader: Trader, turn: int) -> None:
    """Let a human player negotiate with a trader from the keyboard."""
    if input("\nThere is a trader here. Trade? [y/N]: ").strip().lower() not in ("y", "yes"):
        return
    print(f"You have Gold {player.gold} | Water {player.water} | Food {player.food}")
    while True:
        print("What do you want? (0 for none)")
        request = {f"request_{r}": _prompt_amount(f"  {r}: ") for r in RESOURCES}
        print("What will you give? (0 for none)")
        give = {f"give_{r}": _prompt_amount(f"  {r}: ") for r in RESOURCES}
        try:
            offer = Offer(**give, **request)
        except ValueError as error:
            print(f"  {error}")
            continue
        break

    while True:
        decision, counter = trader.trade(player, offer, turn)
        if decision == TradeDecision.ACCEPT:
            print("Trader accepts! "
                  f"Now Gold {player.gold} | Water {player.water} | Food {player.food}")
            return
        if decision != TradeDecision.COUNTER or counter is None:
            print(f"Trader says: {decision.value}. No trade this turn.")
            return
        print("Trader counters: you give "
              f"{counter.give_gold} gold, {counter.give_water} water, {counter.give_food} food "
              f"for {counter.request_gold} gold, {counter.request_water} water, "
              f"{counter.request_food} food.")
        if input("Accept the counteroffer? [y/N]: ").strip().lower() not in ("y", "yes"):
            trader.end_negotiation()
            print("You walk away.")
            return
        offer = counter


class Game:
    """Own the map and player. A custom action selector can drive an automated game."""

    def __init__(self, rng: Optional[random.Random] = None, *,
                 choose_action: Optional[Callable[[Player], TurnAction]] = None,
                 trade_with: Optional[TradeHandler] = None,
                 allow_trading: bool = True,
                 on_turn: Optional[Callable[[Player, TurnAction], None]] = None,
                 narrate: Optional[Callable[[str], None]] = None) -> None:
        """
        Args:
            rng: Optional random generator, for repeatable maps.
            choose_action: Picks each turn's action. If left out, the
                player's Brain decides, or the keyboard if it has no Brain.
            trade_with: Called at the start of a turn when the player is on
                a trader. If left out, the player's Brain trades, or the
                keyboard if it has no Brain.
            allow_trading: Set False to skip traders entirely.
            on_turn: Optional callback after each completed turn (for display).
            narrate: Optional function that shows story text, such as
                wss.ui.text.slow_print. Called with a terrain description
                at the start and whenever the player enters a new terrain.
        """
        self.game_map = Map(rng)
        self.start_position: tuple[int, int] = (0, 0)
        self.player: Player | None = None
        self.choose_action = choose_action
        self.trade_with = trade_with
        self.allow_trading = allow_trading
        self.on_turn = on_turn
        self.narrate = narrate

    @property
    def turn_number(self) -> int:
        """Number of completed turns, shared with item and player logic."""
        return self.player.turn if self.player is not None else 0

    def setup(self, width: int, height: int, difficulty: Difficulty,
              player_type: type[Player] = Player,
              vision_type: Optional[type[Vision]] = None,
              brain_type: Optional[type[Brain]] = None) -> None:
        """Generate a new map and start a fresh player on its west edge.

        Leave vision_type and brain_type out for a keyboard player.
        """
        self.game_map.generate(width, height, difficulty)
        self.start_position = (0, self.game_map.random_start_row())
        self.player = player_type(
            self.game_map, self.start_position,
            vision=vision_type(self.game_map) if vision_type else None,
            brain=brain_type() if brain_type else None,
        )

    def _require_player(self) -> Player:
        if self.player is None:
            raise RuntimeError("Call Game.setup() before playing.")
        return self.player

    def start(self, max_turns: Optional[int] = None) -> None:
        """Play until the player crosses the east edge or can no longer move.

        max_turns is a safety limit for automated players.
        """
        if self.narrate is not None and self.turn_number == 0:
            self.narrate(self._current_terrain().describe())
        while not self.is_finished():
            if max_turns is not None and self.turn_number >= max_turns:
                return
            self.run_turn()

    def _current_terrain(self):
        """Return the terrain of the square the player is standing on."""
        player = self._require_player()
        return self.game_map.get_square(*player.position).terrain

    def _choose_action(self, player: Player) -> TurnAction:
        if self.choose_action is not None:
            return self.choose_action(player)
        if player.brain is not None:
            return player.brain.make_move(player)
        return prompt_action(player)

    def _offer_trades(self, player: Player) -> None:
        """Give the trade handler a chance with each trader on this square."""
        if not self.allow_trading:
            return
        handler = self.trade_with
        if handler is None:
            handler = player.brain.trade if player.brain is not None else prompt_trade
        square = self.game_map.get_square(*player.position)
        if square is None:
            return
        for item in list(square.items):
            if isinstance(item, Trader):
                handler(player, item, player.turn)

    def run_turn(self, action: TurnAction | None = None) -> bool:
        """Resolve a move or a rest. Only a completed action advances the clock."""
        player = self._require_player()
        if self.is_finished():
            return False
        if action is None:
            self._offer_trades(player)
            action = self._choose_action(player)

        if action == "rest":
            player.rest()
        elif isinstance(action, Move):
            previous_terrain = type(self._current_terrain())
            # Supply the current turn to item collection; we advance it below.
            if not player.move(action, turn=player.turn):
                return False
            terrain = self._current_terrain()
            # Only describe a biome when the terrain type actually changes.
            if self.narrate is not None and type(terrain) is not previous_terrain:
                self.narrate(terrain.describe())
        else:
            raise ValueError("Choose a Move direction or 'rest'.")

        player.turn += 1
        if self.on_turn is not None:
            self.on_turn(player, action)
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
