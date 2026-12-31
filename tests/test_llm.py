"""No network: requests.post is replaced by scripted replies."""
import json

import pytest

import llm

SCHEMA = {"type": "object", "properties": {"n": {"type": "integer"}},
          "required": ["n"], "additionalProperties": False}
LIMITS = {"requests_per_minute": 10, "requests_per_day": 100, "tokens_per_minute": 8000,
          "tokens_per_day": 200_000, "tokens_per_request": 8000}
MESSAGES = [{"role": "user", "content": "hi"}]


class Reply:
    def __init__(self, status=200, content='{"n": 1}', headers=None):
        self.status_code, self.headers, self.text = status, headers or {}, "error text"
        self.content = content

    def json(self):
        return {"model": "m", "choices": [{"message": {"content": self.content}}],
                "usage": {"prompt_tokens": 1000, "completion_tokens": 100}}


@pytest.fixture
def setup(tmp_path, monkeypatch):
    """Returns make(replies, budget, **limits) -> (client, calls, sleeps)."""
    monkeypatch.setattr(llm, "LLM_DIR", tmp_path / "llm")
    monkeypatch.setattr(llm, "USAGE_LOG", tmp_path / "usage.jsonl")
    monkeypatch.setattr(llm, "get_key", lambda name: "test-key")
    calls, sleeps = [], []
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)

    def make(replies, budget=100_000, **limits):
        replies = iter(replies)
        monkeypatch.setattr(llm.requests, "post", lambda *a, **k: (calls.append(k["json"]), next(replies))[1])
        config = {"llm": {
            "json_retries": 2, "http_retries": 3, "max_wait_seconds": 90,
            "providers": {"p": {"base_url": "http://x", "key_name": "K", "limits": {**LIMITS, **limits}}},
            "puzzle_token_budget": {"m": budget},
            "roles": {"player": {"provider": "p", "model": "m", "max_completion_tokens": 100}}}}
        return llm.LLM("run", config), calls, sleeps
    return make


def test_cache_and_repeat_number(setup):
    client, calls, _ = setup([Reply(), Reply(content='{"n": 2}')])
    assert client.ask_json("player", MESSAGES, SCHEMA)["data"] == {"n": 1}
    again = client.ask_json("player", MESSAGES, SCHEMA)
    assert again["from_cache"] and len(calls) == 1
    assert client.ask_json("player", MESSAGES, SCHEMA, repeat=1)["data"] == {"n": 2}


def test_invalid_json_is_retried_then_fails(setup):
    client, calls, _ = setup([Reply(content="not json"), Reply(content='{"n": "x"}'), Reply()])
    assert client.ask_json("player", MESSAGES, SCHEMA)["data"] == {"n": 1}
    assert len(calls) == 3
    client, _, _ = setup([Reply(content="bad")] * 3)
    with pytest.raises(RuntimeError, match="no valid JSON after 3 tries"):
        client.ask_json("player", MESSAGES, SCHEMA, repeat=9)


class Rejected(Reply):
    """Groq's answer when the model's JSON misses a required field."""
    def __init__(self):
        super().__init__(400)
        self.text = '{"error": {"message": "Generated JSON does not match the expected schema."}}'


def test_groq_schema_error_is_retried_like_bad_json_and_counted_at_worst_case(setup):
    client, calls, _ = setup([Rejected(), Reply()])
    assert client.ask_json("player", MESSAGES, SCHEMA)["data"] == {"n": 1}
    assert len(calls) == 2 and "seed" not in calls[0] and calls[1]["seed"] == 1
    assert client.tokens_used("m") == sum(llm.worst_case(calls[0])) + 1100
    assert [row["failed"] for row in client.log] == [True, False]


def test_groq_schema_error_stops_after_two_retries(setup):
    client, calls, _ = setup([Rejected()] * 5)
    with pytest.raises(RuntimeError, match="no valid JSON after 3 tries"):
        client.ask_json("player", MESSAGES, SCHEMA)
    assert len(calls) == 3


def test_other_bad_requests_are_not_retried(setup):
    client, calls, _ = setup([Reply(400), Reply()])
    with pytest.raises(RuntimeError, match="HTTP 400"):
        client.ask_json("player", MESSAGES, SCHEMA)
    assert len(calls) == 1


def test_429_waits_for_the_header_time(setup):
    client, _, sleeps = setup([Reply(429, headers={"retry-after": "7"}), Reply()])
    client.ask_json("player", MESSAGES, SCHEMA)
    assert sleeps == [7.5]


def test_429_with_a_very_long_wait_pauses_the_run(setup):
    client, _, sleeps = setup([Reply(429, headers={"retry-after": "4000"})])
    with pytest.raises(llm.Paused, match="Run the same command later"):
        client.ask_json("player", MESSAGES, SCHEMA)
    assert sleeps == []


def test_wait_needed():
    now = 100_000
    assert llm.wait_needed([], now, 5000, LIMITS) == 0
    assert llm.wait_needed([(now - 50, 1000)] * 10, now, 100, LIMITS) == 10          # 10 a minute
    assert llm.wait_needed([(now - 50, 3000), (now - 20, 3000)], now, 4000, LIMITS) == 10  # one expires
    assert llm.wait_needed([(now - 50, 3000), (now - 20, 3000)], now, 7000, LIMITS) == 40  # both must
    assert llm.wait_needed([(now - 80_000, 10)] * 100, now, 100, LIMITS) == 6400     # 100 a day
    assert llm.wait_needed([(now - 80_000, 199_000)], now, 5000, LIMITS) == 6400     # 200K a day


def test_minute_limit_waits_and_day_limit_pauses(setup):
    client, calls, sleeps = setup([Reply(), Reply()], requests_per_minute=1)
    client.ask_json("player", MESSAGES, SCHEMA)
    client.ask_json("player", MESSAGES, SCHEMA, repeat=1)
    assert len(calls) == 2 and 59 < sleeps[0] <= 60.5
    client, calls, _ = setup([Reply()], requests_per_day=2)  # a new client, so usage survived
    with pytest.raises(llm.Paused):
        client.ask_json("player", MESSAGES, SCHEMA, repeat=2)
    assert len(calls) == 2
    assert client.ask_json("player", MESSAGES, SCHEMA)["from_cache"]  # finished work still loads


def test_oversized_request_is_refused_before_sending(setup):
    client, calls, _ = setup([Reply()])
    with pytest.raises(ValueError, match="shorten the prompt"):
        client.ask_json("player", [{"role": "user", "content": "x" * 32_000}], SCHEMA)
    assert calls == []


def test_puzzle_budget_counts_earlier_calls(setup):
    client, calls, _ = setup([Reply()], budget=1200)
    client.ask_json("player", MESSAGES, SCHEMA)  # uses 1100
    with pytest.raises(llm.BudgetReached):
        client.ask_json("player", MESSAGES, SCHEMA, repeat=1)
    assert len(calls) == 1


def test_stops_if_the_account_is_not_on_the_free_plan(setup):
    client, _, _ = setup([Reply(headers={"x-ratelimit-limit-requests": "1000"})])
    with pytest.raises(RuntimeError, match="may be billed"):
        client.ask_json("player", MESSAGES, SCHEMA)


@pytest.mark.parametrize("text,value", [("7.66s", 7.66), ("2m59.5s", 179.5), ("120ms", 0.12), ("3", 3)])
def test_header_durations(text, value):
    assert llm.seconds(text) == pytest.approx(value)
