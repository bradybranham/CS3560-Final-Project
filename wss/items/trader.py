"""Traders the player can barter with.

Traders evaluate offers, suggest counteroffers, and exchange resources
when a trade is accepted.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from wss.items.item import Item
from wss.items.offer import Offer
from wss.items.trade_decision import TradeDecision

if TYPE_CHECKING:
    from wss.player.player import Player


class Trader(Item):
    """A person in a square who trades gold, water, and food.

    Traders always repeat, so the player can trade with them every turn.
    """

    # Required payment as a percentage of the requested resource value.
    PAYMENT_PERCENT = 110

    def __init__(self) -> None:
        super().__init__(repeating=True)
        self._turn: int | None = None
        self._player: Player | None = None
        self._closed = False
        self._counter_offers = 0

    def interact(self, player: Player, turn: int) -> bool:
        """Allow automatic item collection without starting a trade.

        Brain submits an offer separately through trade().
        False means no resources were collected or exchanged.
        """
        return False

    def trade(
        self, player: Player, offer: Offer, turn: int
    ) -> tuple[TradeDecision, Offer | None]:
        """Evaluate an offer and apply it only when accepted.

        Return the decision and an optional counteroffer.
        A rejected offer or a quit decision ends this turn's negotiation.
        """
        if type(turn) is not int or turn < 0:
            raise ValueError("Turn must be a nonnegative whole number.")

        # The player must be on the square containing this trader.
        square = player.game_map.get_square(*player.position)
        if square is None or self not in square.items:
            return TradeDecision.REJECT, None

        if self._turn is not None and turn < self._turn:
            return TradeDecision.QUIT, None

        # Begin a new negotiation when the turn changes.
        if self._turn != turn:
            self._turn = turn
            self._player = player
            self._closed = False
            self._counter_offers = 0
            self.last_collected_turn = turn

        if self._closed or self._player is not player:
            return TradeDecision.QUIT, None

        # Validate the exchange before changing any resources.
        if not offer.can_afford(player) or not self._fits_capacity(player, offer):
            self._closed = True
            return TradeDecision.REJECT, None

        decision = self.evaluate_offer(offer)

        if decision == TradeDecision.ACCEPT:
            player.add_gold(offer.request_gold - offer.give_gold)
            player.add_water(offer.request_water - offer.give_water)
            player.add_food(offer.request_food - offer.give_food)
            self._closed = True

        elif decision == TradeDecision.COUNTER:
            self._counter_offers += 1
            return decision, self.counter_offer(offer)

        else:
            self._closed = True

        return decision, None

    def evaluate_offer(self, offer: Offer) -> TradeDecision:
        """Accept sufficient payment; otherwise suggest a counteroffer."""
        if self._given_value(offer) >= self._required_payment(offer):
            return TradeDecision.ACCEPT

        return TradeDecision.COUNTER

    def counter_offer(self, offer: Offer) -> Offer:
        """Keep the player's request but increase the required payment.

        The player may accept the counteroffer, submit a different offer,
        or end the negotiation.
        """
        shortfall = self._required_payment(offer) - self._given_value(offer)

        if shortfall <= 0:
            return offer

        # Increase a resource the player already offered.
        if offer.give_gold > 0:
            return replace(
                offer,
                give_gold=offer.give_gold + (shortfall + 1) // 2,
            )

        if offer.give_water > 0:
            return replace(
                offer,
                give_water=offer.give_water + shortfall,
            )

        return replace(
            offer,
            give_food=offer.give_food + shortfall,
        )

    def end_negotiation(self) -> None:
        """End the negotiation without exchanging resources."""
        self._closed = True

    @staticmethod
    def _given_value(offer: Offer) -> int:
        """Use the same resource values for every trader."""
        return 2 * offer.give_gold + offer.give_water + offer.give_food

    def _required_payment(self, offer: Offer) -> int:
        """Calculate the requested value plus this trader's markup."""
        requested_value = (
            2 * offer.request_gold
            + offer.request_water
            + offer.request_food
        )

        # Round upward so even small trades include the required markup.
        return (requested_value * self.PAYMENT_PERCENT + 99) // 100

    @staticmethod
    def _fits_capacity(player: Player, offer: Offer) -> bool:
        """Check that the resulting food and water fit the player's limits."""
        return (
            player.water - offer.give_water + offer.request_water
            <= player.max_water
            and player.food - offer.give_food + offer.request_food
            <= player.max_food
        )


class PatientTrader(Trader):
    """Keeps negotiating low offers and requires a 10% markup."""

    PAYMENT_PERCENT = 110


class ImpatientTrader(Trader):
    """Requires a 25% markup and limits unsuccessful negotiations."""

    PAYMENT_PERCENT = 125
    MAX_COUNTER_OFFERS = 3

    def evaluate_offer(self, offer: Offer) -> TradeDecision:
        """Accept fair payment or quit after giving three counteroffers."""
        decision = super().evaluate_offer(offer)

        if decision == TradeDecision.ACCEPT:
            return decision

        if self._counter_offers >= self.MAX_COUNTER_OFFERS:
            return TradeDecision.QUIT

        return TradeDecision.COUNTER


class GreedyTrader(Trader):
    """Demands a 50% markup when evaluating offers and making counters."""

    PAYMENT_PERCENT = 150


# The generator picks one of these at random for each trader it places.
TRADER_TYPES: list[type[Trader]] = [PatientTrader, ImpatientTrader, GreedyTrader]