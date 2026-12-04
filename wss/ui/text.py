"""Typewriter-style printing for story text."""

import random
import sys
import time

# Seconds to wait after each letter, picked at random from this range.
# Set both to 0 to print instantly.
LETTER_DELAY = (0.015, 0.06)
# Extra pause after punctuation, so sentences "breathe".
PUNCTUATION_PAUSE = {".": 0.35, "!": 0.35, "?": 0.35, ",": 0.15, ";": 0.15}


def slow_print(text: str, speed: float = 1.0) -> None:
    """Print text one letter at a time with a small random delay.

    Args:
        text: What to print. A newline is added at the end.
        speed: Multiplier on the delays. 2.0 is twice as fast; 0 is instant.
    """
    if speed <= 0:
        print(text)
        return
    low, high = LETTER_DELAY
    for letter in text:
        sys.stdout.write(letter)
        sys.stdout.flush()  # Show the letter now instead of waiting for the line
        delay = random.uniform(low, high) + PUNCTUATION_PAUSE.get(letter, 0)
        time.sleep(delay / speed)
    sys.stdout.write("\n")
    sys.stdout.flush()
