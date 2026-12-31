"""The player was frozen at tag player-v1. This fails if its code, prompt, settings or model change."""
from player import player_hash
from settings import load_config

MODEL_DIGEST = "56671c2ab9385f9cfcb404638e32cd62d88e3501d44822208363c010179a3c90"
FROZEN_HASH = "b884149c2239433c816af70b94a940902b6c2b0d201a2993db5c32d95f04de2e"


def test_player_is_unchanged_since_player_v1():
    assert player_hash(load_config()["player"], MODEL_DIGEST) == FROZEN_HASH
