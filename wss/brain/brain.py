"""The Brain classes: decide what the player does each turn.

A Brain has one main method, make_move(player). It looks at the player's
current levels, asks the player's Vision what is nearby, and returns either
a Move or "rest". When the player stands on a trader, trade() negotiates.

Two strategies are provided:

    SurvivalBrain   - Keeps food and water topped up, and rests to recover
                      strength before pushing on.
    AggressiveBrain - Pushes east as fast as possible and only looks for
                      supplies when it is nearly out.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Literal, Optional, Union

from wss.items.offer import Offer
from wss.items.trade_decision import TradeDecision
from wss.player.move import Move

if TYPE_CHECKING:
    from wss.items.trader import Trader
    from wss.player.path import Path
    from wss.player.player import Player
    from wss.vision.vision import Vision

TurnAction = Union[Move, Literal["rest"]]

# Moves to try, in order, when the planned path is blocked.
FALLBACK_MOVES = (Move.EAST, Move.NORTH_EAST, Move.SOUTH_EAST,
                  Move.NORTH, Move.SOUTH,
                  Move.NORTH_WEST, Move.SOUTH_WEST, Move.WEST)


class Brain(ABC):
    """Base class for all strategies.

    Subclasses set the thresholds below and implement make_move().

    Attributes:
        low_fraction: A resource below this share of its maximum counts as
            low and is worth a detour or a trade.
        max_trade_rounds: How many offers the brain makes before giving up.
        last_reason: Short explanation of the last decision, for display.
    """

    low_fraction = 0.5
    max_trade_rounds = 5

    def __init__(self) -> None:
        self.last_reason = ""

    @abstractmethod
    def make_move(self, player: Player) -> TurnAction:
        """Choose this turn's action: a Move, or "rest" to stay in place."""

    # ------------------------------------------------------------------
    # Shared building blocks for subclasses
    # ------------------------------------------------------------------

    @staticmethod
    def _vision(player: Player) -> Vision:
        if player.vision is None:
            raise RuntimeError("An AI player needs a Vision.")
        return player.vision

    def _seek_supplies(self, player: Player, threshold: float) -> Optional[Move]:
        """If water or food is below threshold, step toward the closest
        visible source (lowest resource first). Falls back to the second
        closest source when the closest is not affordable."""
        vision = self._vision(player)
        x, y = player.position
        needs = sorted(
            [("water", player.water / max(player.max_water, 1),
              vision.closest_water, vision.second_closest_water),
             ("food", player.food / max(player.max_food, 1),
              vision.closest_food, vision.second_closest_food)],
            key=lambda need: need[1],
        )
        for name, fraction, closest, second in needs:
            if fraction >= threshold:
                continue
            for find in (closest, second):
                step = self._first_step(player, find(x, y))
                if step is not None:
                    self.last_reason = f"low on {name}, heading to {name}"
                    return step
        return None

    def _head_east(self, player: Player) -> Optional[Move]:
        """Step along the cheapest visible path east, if affordable."""
        step = self._first_step(player, self._vision(player).easiest_path_east(player.position))
        if step is not None:
            self.last_reason = "heading east"
        return step

    def _go_around(self, player: Player) -> Optional[Move]:
        """Take any affordable move, preferring east and avoiding west."""
        for move in FALLBACK_MOVES:
            if player.can_afford(move):
                self.last_reason = "going around"
                return move
        return None

    def _rest(self, reason: str) -> TurnAction:
        self.last_reason = reason
        return "rest"

    @staticmethod
    def _first_step(player: Player, path: Optional[Path]) -> Optional[Move]:
        """Return the first move of a path if the player can afford it."""
        if path is None or not path.moves:
            return None
        move = path.moves[0]
        return move if player.can_afford(move) else None

    @staticmethod
    def _resting_helps(player: Player) -> bool:
        """True if some east-ish move is blocked only by strength, and the
        player can afford to rest and still pay that move's water and food."""
        if player.strength >= player.max_strength:
            return False
        rest_water, rest_food = player.rest_costs()
        x, y = player.position
        for move in (Move.EAST, Move.NORTH_EAST, Move.SOUTH_EAST):
            square = player.game_map.get_square(x + move.dx, y + move.dy)
            if square is None:
                continue
            terrain = square.terrain
            if (player.strength < terrain.movement_cost
                    and player.water - rest_water >= terrain.water_cost
                    and player.food - rest_food >= terrain.food_cost):
                return True
        return False

    # ------------------------------------------------------------------
    # Trading
    # ------------------------------------------------------------------

    def trade(self, player: Player, trader: Trader, turn: int) -> None:
        """Try to buy the player's lowest resource from the trader."""
        offer = self._opening_offer(player)
        if offer is None:
            return

        for _ in range(self.max_trade_rounds):
            decision, counter = trader.trade(player, offer, turn)
            if decision != TradeDecision.COUNTER or counter is None:
                return
            # Take the counteroffer only if we can actually pay it.
            if not counter.can_afford(player):
                trader.end_negotiation()
                return
            offer = counter
        trader.end_negotiation()

    def _opening_offer(self, player: Player) -> Optional[Offer]:
        """Build a starting offer, or None if nothing is worth trading for."""
        water_need = player.max_water - player.water
        food_need = player.max_food - player.food
        water_low = player.water < player.max_water * self.low_fraction
        food_low = player.food < player.max_food * self.low_fraction
        if not (water_low or food_low):
            return None

        want_water = water_low and (water_need >= food_need or not food_low)
        need = water_need if want_water else food_need
        request = {"request_water": need} if want_water else {"request_food": need}

        # Pay with gold first (gold is worth 2 of anything). Start a little low;
        # the trader will counter if it wants more.
        if player.gold > 0:
            return Offer(give_gold=max(1, min(player.gold, need // 2)), **request)

        # No gold: pay with the other resource if we have plenty of it.
        if want_water and player.food > player.max_food * 0.7:
            return Offer(give_food=max(1, player.food // 2), **request)
        if not want_water and player.water > player.max_water * 0.7:
            return Offer(give_water=max(1, player.water // 2), **request)
        return None


class SurvivalBrain(Brain):
    """Plays it safe.

    1. If food or water is below half, head for the closest visible source.
    2. Otherwise, take the cheapest visible path east.
    3. If strength is the only thing stopping an east move, rest.
    4. If east is blocked, step around it.
    5. If nothing else works, rest.
    """

    low_fraction = 0.5

    def make_move(self, player: Player) -> TurnAction:
        move = self._seek_supplies(player, self.low_fraction) or self._head_east(player)
        if move is not None:
            return move
        if self._resting_helps(player):
            return self._rest("resting to regain strength")
        return self._go_around(player) or self._rest("no affordable move, resting")


class AggressiveBrain(Brain):
    """Races east.

    1. Only detours for supplies when food or water is below a quarter.
    2. Otherwise, take the cheapest visible path east.
    3. If east is blocked, step around it right away instead of resting.
    4. Rest only when no move at all is affordable.
    """

    low_fraction = 0.25
    max_trade_rounds = 2

    def make_move(self, player: Player) -> TurnAction:
        move = (self._seek_supplies(player, self.low_fraction)
                or self._head_east(player)
                or self._go_around(player))
        return move if move is not None else self._rest("no affordable move, resting")


# Used by main.py to build menus.
BRAIN_TYPES: list[type[Brain]] = [SurvivalBrain, AggressiveBrain]
