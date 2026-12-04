"""Balance tester: plays many AI games and prints how often the AI crosses.

Edit the settings at the top, then run this file (Run 'tune' in PyCharm).
It does not change the real game; it only tries the numbers you put here.
"""

import random

from wss.brain.brain import BRAIN_TYPES
from wss.game import Game
from wss.player.player import Player
from wss.vision.vision import VISION_TYPES
from wss.world.difficulty import Difficulty

# ---------------- Settings to try ----------------
MAX_RESOURCES = [10, 20]       # Player max strength / water / food to test
MAP_WIDTHS = [5, 10, 20]       # Map widths to test
MAP_HEIGHT = 10
GAMES_PER_SETTING = 100        # More games = steadier numbers, but slower
MAX_TURNS = 1000               # Stop an AI that wanders forever
# --------------------------------------------------


def crossing_rate(max_res: int, width: int, difficulty: Difficulty,
                  vision_type, brain_type) -> float:
    """Return the percent of games where the AI reaches the east edge."""
    crossed = 0
    for seed in range(GAMES_PER_SETTING):
        game = Game(random.Random(seed))
        game.setup(width, MAP_HEIGHT, difficulty)
        game.player = Player(game.game_map, game.start_position,
                             max_res, max_res, max_res,
                             vision=vision_type(game.game_map), brain=brain_type())
        game.start(max_turns=MAX_TURNS)
        crossed += game.player.has_crossed()
    return 100 * crossed / GAMES_PER_SETTING


def main() -> None:
    for brain_type in BRAIN_TYPES:
        for vision_type in VISION_TYPES:
            print(f"\n=== {brain_type.__name__}, {vision_type.__name__} vision: "
                  "% of games crossed ===")
            print(f"{'max':>4} {'width':>6} " + " ".join(f"{d.value:>7}" for d in Difficulty))
            for max_res in MAX_RESOURCES:
                for width in MAP_WIDTHS:
                    rates = [crossing_rate(max_res, width, d, vision_type, brain_type)
                             for d in Difficulty]
                    print(f"{max_res:>4} {width:>6} "
                          + " ".join(f"{r:>6.1f}%" for r in rates))


if __name__ == "__main__":
    main()
