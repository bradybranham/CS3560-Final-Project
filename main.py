from wss.brain.brain import Brain
from wss.game import Game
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


def prompt_difficulty() -> Difficulty:
    """Ask the user to choose a difficulty from a numbered menu."""
    options = list(Difficulty)
    print("Choose a difficulty:")
    for number, difficulty in enumerate(options, start=1):
        print(f"  {number}. {difficulty.value.capitalize()}")
    choice = prompt_int("Difficulty", 1, len(options))
    return options[choice - 1]


def prompt_mode() -> bool:
    """Ask who plays. Return True for the AI player."""
    print("Who is playing?")
    print("  1. Me (keyboard)")
    print("  2. AI (Brain + Vision)")
    return prompt_int("Player", 1, 2) == 2


def prompt_vision():
    """Ask which Vision type the AI player uses."""
    print("Choose the AI's vision:")
    for number, vision_class in enumerate(VISION_TYPES, start=1):
        print(f"  {number}. {vision_class.__name__}")
    return VISION_TYPES[prompt_int("Vision", 1, len(VISION_TYPES)) - 1]


def main() -> None:
    """Ask for map settings, play the game, and show the outcome."""
    print("=== Wilderness Survival System ===\n")
    width = prompt_int("Map width", MIN_WIDTH, MAX_WIDTH)
    height = prompt_int("Map height", MIN_HEIGHT, MAX_HEIGHT)
    difficulty = prompt_difficulty()
    ai_player = prompt_mode()

    game = Game(narrate=slow_print)
    game.setup(width, height, difficulty)

    if ai_player:
        vision_class = prompt_vision()
        brain = Brain(vision_class(game.game_map))
        game.choose_action = brain.make_move
        game.trade_with = brain.trade

        def show_turn(player, action):
            name = action if action == "rest" else action.name.lower()
            print(f"Turn {player.turn:>3}: {name:<5} -> {player.position}  "
                  f"Str {player.strength:>2} Wat {player.water:>2} "
                  f"Food {player.food:>2} Gold {player.gold:>2}  ({brain.last_reason})")

        game.on_turn = show_turn
        print(f"\n{vision_class.__name__} AI starting at {game.start_position}:")
        print(game.game_map.render(player_position=game.start_position))
        print()

    print(f"\nCross the {width} x {height} map to reach the east edge.")
    try:
        game.start(max_turns=AI_MAX_TURNS if ai_player else None)
    except (EOFError, KeyboardInterrupt):
        print("\nGame ended by the player.")
        return

    player = game.player
    print(game.game_map.render(player_position=player.position))
    if player.has_crossed():
        print(f"You crossed the map in {game.turn_number} turns!")
    elif not game.is_finished():
        print(f"Stopped after {game.turn_number} turns without crossing (turn limit).")
    else:
        print(f"Stranded after {game.turn_number} turns. No move is affordable, even after resting.")


if __name__ == "__main__":
    main()
