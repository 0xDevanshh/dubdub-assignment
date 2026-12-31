"""TEST FIXTURES ONLY. Invented words, clues and plays. Nothing here is news or a result."""

TEST_WORDS = """
WICKET MEDAL TRAILER ALBUM ACTOR SINGER BUDGET MERGER GOAL PENALTY STADIUM REFEREE CAPTAIN
OLYMPICS SPRINT TROPHY COACH TENNIS RUGBY LEAGUE CINEMA DIRECTOR SEQUEL OSCAR GUITAR CONCERT
DRAMA COMEDY FESTIVAL SCRIPT SENATE TREATY TARIFF ELECTION MINISTER INFLATION BANK STRIKE
COURT VOTE SATELLITE ROBOT CHIP LAWSUIT PROTEST BORDER ENERGY CLIMATE HARBOUR ISLAND BRIDGE
MUSEUM PALACE STORM FLOOD RESCUE PILOT ENGINE TUNNEL CARGO
""".split()


def test_puzzle(layout):
    """Wrap a layout in dummy clues and plays, so the assignment's real check() can run on it."""
    words = [{**w, "clue": "???", "topic": "other",
              "source": {"title": "Test", "url": "https://example.com", "published_date": "2000-01-01"}}
             for w in layout.words]
    plays = [{"persona": persona, "attempts": [], "gave_up": False, "words_solved": 0}
             for persona in ("sports_fan", "entertainment_fan", "current_affairs_fan")]
    return {"puzzle_id": "test-fixture", "news_date": "2000-01-01",
            "grid": list(layout.grid), "words": words, "plays": plays}


test_puzzle.__test__ = False  # a helper, not a test
