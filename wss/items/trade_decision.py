"""Possible responses to a trade offer."""

from enum import Enum


class TradeDecision(Enum):
    """The trader's response during a negotiation."""

    ACCEPT = "accept"
    COUNTER = "counter"
    REJECT = "reject"
    QUIT = "quit"