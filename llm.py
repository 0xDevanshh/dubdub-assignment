"""One function, ask_json(), for every LLM call: cached, validated, kept inside free limits.

python llm.py test creator quality     one tiny call per role, then the same call again
"""
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone

import jsonschema
import requests

from settings import CACHE, get_key, key_status, load_config

LLM_DIR = CACHE / "llm"
USAGE_LOG = CACHE / "llm_usage.jsonl"


class Paused(RuntimeError):
    """A free limit is used up. Nothing is lost: run the same command later and it resumes."""


class BadReply(RuntimeError):
    """The provider itself rejected the model's reply because it was not the JSON we asked for."""


class CheckFailed(RuntimeError):
    """The reply is valid JSON but breaks a rule the caller checks."""


class BudgetReached(RuntimeError):
    """One puzzle used all the tokens it is allowed on a model."""


def request_key(base_url, body, repeat):
    text = json.dumps([base_url, body, repeat], sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def worst_case(body):
    """(input, output) tokens a request could use. Measured requests hold at least 4.28 characters
    per input token, so counting 4 overestimates."""
    return len(json.dumps(body, ensure_ascii=False)) // 4, body["max_completion_tokens"]


def seconds(text):
    """Parse '7.66s', '2m59.56s', '120ms' or a plain number of seconds."""
    units = {"h": 3600, "m": 60, "s": 1, "ms": 0.001}
    parts = re.findall(r"([\d.]+)(ms|h|m|s)", text)
    return sum(float(n) * units[u] for n, u in parts) if parts else float(text)


def wait_needed(calls, now, tokens, limits):
    """Seconds until a call of this size fits inside every limit.

    calls is a list of (time, tokens) already made to this model, oldest first.
    """
    wait = 0.0
    for window, name in ((60, "minute"), (86400, "day")):
        recent = [(t, n) for t, n in calls if t > now - window]
        requests_left = limits[f"requests_per_{name}"] - len(recent)
        tokens_left = limits[f"tokens_per_{name}"] - sum(n for _, n in recent)
        for t, n in recent:  # let the oldest calls expire until the new one fits
            if requests_left >= 1 and tokens_left >= tokens:
                break
            wait = max(wait, t + window - now)
            requests_left, tokens_left = requests_left + 1, tokens_left + n
    return wait


class LLM:
    """run_id names one puzzle's run. Resuming with the same run_id keeps its earlier usage."""

    def __init__(self, run_id, config=None):
        self.cfg = (config or load_config())["llm"]
        self.run_id = run_id
        self.log = []
        if USAGE_LOG.exists():
            self.log = [json.loads(x) for x in USAGE_LOG.read_text(encoding="utf-8").splitlines()]

    def ask_json(self, role, messages, schema, repeat=0, check=None):
        """Return JSON matching schema. check(data) may raise CheckFailed for extra rules.

        repeat gives a separate cache slot to an otherwise identical request.
        """
        settings = dict(self.cfg["roles"][role])
        provider = self.cfg["providers"][settings.pop("provider")]
        body = {**settings, "messages": messages,
                "response_format": {"type": "json_schema",
                                    "json_schema": {"name": "reply", "strict": True, "schema": schema}}}
        path = LLM_DIR / f"{request_key(provider['base_url'], body, repeat)}.json"
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            return {**saved, "from_cache": True, "headers": {}}

        problem = None
        for attempt in range(self.cfg["json_retries"] + 1):
            # A changed seed on a retry, because at temperature 0 the same request gives the same bad reply.
            try:
                reply, headers = self._post(role, provider, {**body, "seed": attempt} if attempt else body)
                data = json.loads(reply["choices"][0]["message"]["content"] or "")
                jsonschema.validate(data, schema)
                if check:
                    check(data)  # raises CheckFailed
            except (BadReply, json.JSONDecodeError, CheckFailed, jsonschema.ValidationError) as err:
                problem = str(err).splitlines()[0]
                continue
            result = {"data": data, "model": reply["model"], "usage": reply["usage"]}
            LLM_DIR.mkdir(parents=True, exist_ok=True)
            partial = path.with_suffix(".tmp")
            partial.write_text(json.dumps({**result, "request": body, "repeat": repeat}), encoding="utf-8")
            partial.replace(path)  # atomic, so a crash never leaves half a cache file
            return {**result, "from_cache": False, "headers": headers}
        raise RuntimeError(f"{role}: no valid JSON after {self.cfg['json_retries'] + 1} tries ({problem})")

    # ---------- network ----------

    def _post(self, role, provider, body):
        headers = {}
        if "key_name" in provider:
            headers["Authorization"] = f"Bearer {get_key(provider['key_name'])}"
        for attempt in range(self.cfg["http_retries"] + 1):
            self._stay_inside_limits(provider, body)
            try:
                r = requests.post(provider["base_url"] + "/chat/completions",
                                  json=body, headers=headers, timeout=300)
            except (requests.ConnectionError, requests.Timeout) as err:
                self._sleep(2 ** attempt, type(err).__name__)
                problem = type(err).__name__
                continue
            if r.status_code == 200:
                reply = r.json()
                self._record(role, body["model"], reply["usage"])
                self._check_still_free(provider, r.headers)
                return reply, dict(r.headers)
            problem = f"HTTP {r.status_code}: {r.text[:300]}"
            if r.status_code == 429:
                self._sleep(seconds(r.headers.get("retry-after")
                                    or r.headers.get("x-ratelimit-reset-tokens") or "10") + 0.5, "HTTP 429")
                continue
            # A failed reply does not say how many tokens it used, so count the most it could have.
            tokens_in, tokens_out = worst_case(body)
            self._record(role, body["model"], {"prompt_tokens": tokens_in, "completion_tokens": tokens_out}, failed=True)
            if r.status_code == 400 and ("json_validate_failed" in r.text or "Generated JSON" in r.text):
                raise BadReply(problem)  # bad JSON: ask_json retries it like any other bad JSON
            if r.status_code < 500:
                break  # a bad request will not fix itself
            self._sleep(2 ** attempt, f"HTTP {r.status_code}")
        raise RuntimeError(f"LLM call failed: {problem}")

    def _sleep(self, wait, why):
        if wait > self.cfg["max_wait_seconds"]:
            raise Paused(f"{why}: the next call has to wait {wait / 60:.0f} minutes. "
                         "Run the same command later; finished calls come from the cache.")
        print(f"  [llm] {why}: waiting {wait:.1f}s", file=sys.stderr)
        time.sleep(wait)

    # ---------- limits ----------

    def _stay_inside_limits(self, provider, body):
        """Refuse, wait or stop before a request whose worst case does not fit."""
        model = body["model"]
        worst = sum(worst_case(body))
        budget = self.cfg["puzzle_token_budget"].get(model)
        used = self.tokens_used(model)
        if budget and used + worst > budget:
            raise BudgetReached(f"{self.run_id}: {used} tokens used on {model}, and the next call could "
                                f"need {worst}; the budget is {budget}")
        limits = provider.get("limits")
        if not limits:
            return
        if worst > limits["tokens_per_request"]:
            raise ValueError(f"request to {model} could use {worst} tokens, over the "
                             f"{limits['tokens_per_request']} limit; shorten the prompt")
        calls = [(x["at"], x["tokens_in"] + x["tokens_out"]) for x in self.log if x["model"] == model]
        wait = wait_needed(calls, time.time(), worst, limits)
        if wait > 0:
            self._sleep(wait + 0.5, f"free limit on {model}")

    def _check_still_free(self, provider, headers):
        """A higher daily limit than the free plan's means calls may be billed, so stop."""
        limit = headers.get("x-ratelimit-limit-requests")
        free = provider.get("limits", {}).get("requests_per_day")
        if limit and free and int(limit) > free:
            raise RuntimeError(f"Groq reports {limit} requests a day, but the free plan allows {free}. "
                               "Calls may be billed. Stopping.")

    def tokens_used(self, model):
        return sum(x["tokens_in"] + x["tokens_out"] for x in self.log
                   if x["run_id"] == self.run_id and x["model"] == model)

    def _record(self, role, model, usage, failed=False):
        row = {"at": time.time(), "run_id": self.run_id, "role": role, "model": model,
               "tokens_in": usage.get("prompt_tokens", 0), "tokens_out": usage.get("completion_tokens", 0),
               "failed": failed}
        self.log.append(row)
        USAGE_LOG.parent.mkdir(parents=True, exist_ok=True)
        with USAGE_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")


def self_test(roles):
    print("keys:", key_status())
    run_id = "llm-test-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    llm = LLM(run_id)
    schema = {"type": "object", "properties": {"word": {"type": "string"}, "length": {"type": "integer"}},
              "required": ["word", "length"], "additionalProperties": False}
    messages = [{"role": "user", "content": "Reply in JSON: the word CROSSWORD and how many letters it has. "
                                            f"(test {run_id})"}]
    for call in ("first call", "same call again"):
        print(f"\n--- {call}")
        for role in roles:
            start = time.time()
            r = llm.ask_json(role, messages, schema)
            print(f"{role}: {r['model']}  reply={r['data']}  from_cache={r['from_cache']}  "
                  f"{time.time() - start:.3f}s  tokens in={r['usage']['prompt_tokens']} "
                  f"out={r['usage']['completion_tokens']}")
            for name, value in sorted(r["headers"].items()):
                if name.lower().startswith("x-ratelimit"):
                    print(f"   {name}: {value}")
    print(f"\nnetwork calls logged for this run: {sum(x['run_id'] == run_id for x in llm.log)}")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] != "test":
        sys.exit("usage: python llm.py test ROLE [ROLE ...]")
    self_test(sys.argv[2:])
