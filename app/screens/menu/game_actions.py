"""Map-node action → game screen. Scroll bookkeeping stays on the map."""

# explore receives the menu button; the others load a game JSON.
ACTION_SCREENS = {
    "match": "match_game",
    "game": "match_game",
    "drag_feed": "drag_feed",
    "pair_review": "pair_review",
    "explore": "explore",
}


def screen_name_for_action(action: str) -> str | None:
    return ACTION_SCREENS.get(action)


def loads_game_config(action: str) -> bool:
    """True when start_with_config wants the game JSON, not the menu button."""
    return action in ACTION_SCREENS and action != "explore"
