"""The Brain class: decides what the player does each turn.

The Brain asks its Vision what it can see, then picks one action:

    1. If food or water is running low, head for the closest visible
       food or water bonus.
    2. Otherwise, take the cheapest path toward a visible square to the east.
    3. If the east step costs more strength than the player has, rest.
    4. If east is blocked, step north or south to get around it.
    5. If nothing else works, rest.

When the player stands on a trader, Brain.trade() negotiates for whatever
resource is lowest, paying with gold first.
"""

from __future__ import annotations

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


class Brain:
    """A simple survival strategy built on top of a Vision.

    Attributes:
        vision: What the player can see.
        low_fraction: A resource below this share of its maximum counts as low.
        max_trade_rounds: How many offers the brain makes before giving up.
    """

    def __init__(self, vision: Vision, low_fraction: float = 0.5,
                 max_trade_rounds: int = 5) -> None:
        self.vision = vision
        self.low_fraction = low_fraction
        self.max_trade_rounds = max_trade_rounds
        self.last_reason = ""  # Short explanation of the last decision, for display

    # ------------------------------------------------------------------
    # Moving
    # ------------------------------------------------------------------

    def make_move(self, player: Player) -> TurnAction:
        """Choose this turn's action. Matches Game's choose_action signature."""
        x, y = player.position

        # 1. Go get food or water when it is low (lowest resource first).
        needs = sorted(
            [("water", player.water / max(player.max_water, 1), self.vision.closest_water),
             ("food", player.food / max(player.max_food, 1), self.vision.closest_food)],
            key=lambda need: need[1],
        )
        for name, fraction, find in needs:
            if fraction < self.low_fraction:
                step = self._first_step(player, find(x, y))
                if step is not None:
                    return self._decide(step, f"low on {name}, heading to {name}")

        # 2. Head east along the cheapest visible path.
        east_path = self.vision.easiest_path_east(player.position)
        step = self._first_step(player, east_path)
        if step is not None:
            return self._decide(step, "heading east")

        # 3. Rest if strength is the only thing stopping an east move.
        if self._strength_is_the_problem(player, Move.EAST):
            return self._decide("rest", "resting to regain strength")

        # 4. Go around: try north/south, then any move (west last).
        for move in (Move.EAST, Move.NORTH, Move.SOUTH, Move.WEST):
            if player.can_afford(move):
                return self._decide(move, "going around")

        # 5. Nothing is affordable.
        return self._decide("rest", "no affordable move, resting")

    # Lets a Brain be passed straight to Game(choose_action=brain).
    __call__ = make_move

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

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _decide(self, action: TurnAction, reason: str) -> TurnAction:
        self.last_reason = reason
        return action

    @staticmethod
    def _first_step(player: Player, path: Optional[Path]) -> Optional[Move]:
        """Return the first move of a path if the player can afford it."""
        if path is None or not path.moves:
            return None
        move = path.moves[0]
        return move if player.can_afford(move) else None

    @staticmethod
    def _strength_is_the_problem(player: Player, move: Move) -> bool:
        """True if the move is on the map, water and food cover it, but
        strength does not (and resting can still raise strength)."""
        x, y = player.position
        square = player.game_map.get_square(x + move.dx, y + move.dy)
        if square is None or player.strength >= player.max_strength:
            return False
        terrain = square.terrain
        return (player.strength < terrain.movement_cost
                and player.water // 2 >= terrain.water_cost
                and player.food // 2 >= terrain.food_cost)
