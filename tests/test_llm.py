"""No network: requests.post is replaced by scripted replies."""
import json

import pytest

import llm

SCHEMA = {"type": "object", "properties": {"n": {"type": "integer"}},
          "required": ["n"], "additionalProperties": False}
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
    """Returns make(replies, cap) -> (client, calls, sleeps)."""
    monkeypatch.setattr(llm, "LLM_DIR", tmp_path / "llm")
    monkeypatch.setattr(llm, "USAGE_LOG", tmp_path / "usage.jsonl")
    monkeypatch.setattr(llm, "get_key", lambda name: "test-key")
    calls, sleeps = [], []
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)

    def make(replies, cap=3.0):
        replies = iter(replies)
        monkeypatch.setattr(llm.requests, "post", lambda *a, **k: (calls.append(k["json"]), next(replies))[1])
        config = {"llm": {
            "base_url": "http://x", "json_retries": 2, "http_retries": 3, "max_wait_seconds": 60,
            "cost_cap_usd": cap,
            "roles": {"player": {"model": "m", "temperature": 0, "reasoning_effort": "low",
                                 "max_completion_tokens": 100}},
            "prices": {"m": {"input": 1.0, "cached_input": 0.5, "output": 2.0}}}}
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


def test_429_waits_for_the_header_time(setup):
    client, _, sleeps = setup([Reply(429, headers={"retry-after": "7"}), Reply()])
    client.ask_json("player", MESSAGES, SCHEMA)
    assert sleeps == [7.5]


def test_429_with_a_very_long_wait_fails_loudly(setup):
    client, _, sleeps = setup([Reply(429, headers={"retry-after": "4000"})])
    with pytest.raises(RuntimeError, match="would need to wait"):
        client.ask_json("player", MESSAGES, SCHEMA)
    assert sleeps == []


def test_cost_is_logged_and_survives_a_restart(setup):
    client, _, _ = setup([Reply()])
    client.ask_json("player", MESSAGES, SCHEMA)
    assert client.cost == pytest.approx(0.0012)  # 1000 x $1/M + 100 x $2/M
    assert setup([])[0].cost == pytest.approx(0.0012)


def test_cost_cap_stops_before_the_call(setup):
    client, calls, _ = setup([Reply()], cap=0.0001)
    with pytest.raises(llm.CostCapReached):
        client.ask_json("player", MESSAGES, SCHEMA)
    assert calls == []


@pytest.mark.parametrize("text,value", [("7.66s", 7.66), ("2m59.5s", 179.5), ("120ms", 0.12), ("3", 3)])
def test_header_durations(text, value):
    assert llm.seconds(text) == pytest.approx(value)
