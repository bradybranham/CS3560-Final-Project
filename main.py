"""Start WSS: ask for the map settings, build a player, and play.

Three ways to play:
    1. You control the player with the keyboard.
    2. Watch one AI player (your choice of player type, Vision, and Brain).
    3. Compare every AI combination on the same map and print a report.
"""

import random
from itertools import product

from wss.brain.brain import BRAIN_TYPES
from wss.game import Game
from wss.player.player import PLAYER_TYPES
from wss.ui.text import slow_print
from wss.vision.vision import VISION_TYPES
from wss.world.difficulty import Difficulty

# Limits on map size so the map stays playable and fits on screen.
MIN_WIDTH, MAX_WIDTH = 5, 50
MIN_HEIGHT, MAX_HEIGHT = 3, 30
# Safety limit so an AI player can't wander forever.
AI_MAX_TURNS = 500


def prompt_int(message: str, low: int, high: int) -> int:
    """Ask the user for a whole number between low and high, inclusive.

    Keeps asking until the user enters a valid number.
    """
    while True:
        answer = input(f"{message} ({low}-{high}): ").strip()
        if answer.isdigit() and low <= int(answer) <= high:
            return int(answer)
        print(f"  Please enter a whole number from {low} to {high}.")


def prompt_choice(title: str, options: list, label=lambda option: option.__name__):
    """Show a numbered menu and return the chosen option."""
    print(title)
    for number, option in enumerate(options, start=1):
        print(f"  {number}. {label(option)}")
    return options[prompt_int("Choice", 1, len(options)) - 1]


def player_label(player_type) -> str:
    strength, water, food = player_type.DEFAULT_MAXES
    return (f"{player_type.TYPE_NAME:<9} (strength {strength}, water {water}, "
            f"food {food}) {player_type.DESCRIPTION}")


def show_result(game: Game) -> None:
    """Print the final map and whether the player made it."""
    player = game.player
    print(game.game_map.render(player_position=player.position))
    if player.has_crossed():
        print(f"You crossed the map in {game.turn_number} turns!")
    elif not game.is_finished():
        print(f"Stopped after {game.turn_number} turns without crossing (turn limit).")
    else:
        print(f"Stranded after {game.turn_number} turns. "
              "No move is affordable, even after resting.")


def play_keyboard(width: int, height: int, difficulty: Difficulty) -> None:
    player_type = prompt_choice("Choose your player type:", PLAYER_TYPES, player_label)
    game = Game(narrate=slow_print)
    game.setup(width, height, difficulty, player_type)
    print(f"\nCross the {width} x {height} map to reach the east edge.")
    game.start()
    show_result(game)


def watch_ai(width: int, height: int, difficulty: Difficulty) -> None:
    player_type = prompt_choice("Choose the player type:", PLAYER_TYPES, player_label)
    vision_type = prompt_choice("Choose the AI's vision:", VISION_TYPES)
    brain_type = prompt_choice("Choose the AI's brain:", BRAIN_TYPES)

    def show_turn(player, action):
        name = action if action == "rest" else action.abbreviation.upper()
        print(f"Turn {player.turn:>3}: {name:<4} -> {player.position}  "
              f"Str {player.strength:>2} Wat {player.water:>2} "
              f"Food {player.food:>2} Gold {player.gold:>2}  ({player.brain.last_reason})")

    game = Game(narrate=slow_print, on_turn=show_turn)
    game.setup(width, height, difficulty, player_type, vision_type, brain_type)
    print(f"\n{player_type.TYPE_NAME} with {vision_type.__name__} vision and "
          f"{brain_type.__name__}, starting at {game.start_position}:")
    print(game.game_map.render(player_position=game.start_position))
    print()
    game.start(max_turns=AI_MAX_TURNS)
    show_result(game)


def compare_all(width: int, height: int, difficulty: Difficulty) -> None:
    """Send every player/vision/brain combination through the same map.

    Each run rebuilds the map from the same seed, so items and traders are
    reset for every player.
    """
    seed = random.randrange(1_000_000)
    print(f"\nRunning every combination on map #{seed}...\n")
    print(f"{'Player':<10}{'Vision':<12}{'Brain':<17}{'Result':<10}{'Turns':>5}")
    print("-" * 54)
    crossed = 0
    combos = list(product(PLAYER_TYPES, VISION_TYPES, BRAIN_TYPES))
    for player_type, vision_type, brain_type in combos:
        game = Game(random.Random(seed))
        game.setup(width, height, difficulty, player_type, vision_type, brain_type)
        game.start(max_turns=AI_MAX_TURNS)
        made_it = game.player.has_crossed()
        crossed += made_it
        result = "crossed" if made_it else "stranded"
        print(f"{player_type.TYPE_NAME:<10}{vision_type.__name__:<12}"
              f"{brain_type.__name__:<17}{result:<10}{game.turn_number:>5}")
    print(f"\n{crossed} of {len(combos)} combinations made it across.")
    print("\nThe map:")
    print(game.game_map.render(player_position=game.start_position))


def main() -> None:
    """Ask for map settings, then play in the chosen mode."""
    print("=== Wilderness Survival System ===\n")
    width = prompt_int("Map width", MIN_WIDTH, MAX_WIDTH)
    height = prompt_int("Map height", MIN_HEIGHT, MAX_HEIGHT)
    difficulty = prompt_choice("Choose a difficulty:", list(Difficulty),
                               lambda difficulty: difficulty.value.capitalize())
    modes = [("Play it myself (keyboard)", play_keyboard),
             ("Watch an AI player", watch_ai),
             ("Compare every AI combination on one map", compare_all)]
    _, run = prompt_choice("How do you want to play?", modes, lambda mode: mode[0])
    try:
        run(width, height, difficulty)
    except (EOFError, KeyboardInterrupt):
        print("\nGame ended by the player.")


if __name__ == "__main__":
    main()
