"""One function, ask_json(), for every LLM call: cached, validated, rate-limited, cost-capped.

python llm.py test      one tiny call to each configured model, then the same call again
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


class CostCapReached(RuntimeError):
    pass


def request_key(base_url, body, repeat):
    text = json.dumps([base_url, body, repeat], sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def seconds(text):
    """Parse '7.66s', '2m59.56s', '120ms' or a plain number of seconds."""
    units = {"h": 3600, "m": 60, "s": 1, "ms": 0.001}
    parts = re.findall(r"([\d.]+)(ms|h|m|s)", text)
    return sum(float(n) * units[u] for n, u in parts) if parts else float(text)


class LLM:
    """run_id groups calls for the cost cap. Resuming with the same run_id keeps earlier spend."""

    def __init__(self, run_id, config=None):
        self.cfg = (config or load_config())["llm"]
        self.run_id = run_id
        self.cost = self._previous_cost()

    def _previous_cost(self):
        if not USAGE_LOG.exists():
            return 0.0
        rows = map(json.loads, USAGE_LOG.read_text(encoding="utf-8").splitlines())
        return sum(row["cost_usd"] for row in rows if row["run_id"] == self.run_id)

    def ask_json(self, role, messages, schema, repeat=0, check=None):
        """Return JSON matching schema. check(data) may raise ValueError for extra rules.

        repeat gives a separate cache slot to an otherwise identical request.
        """
        role_cfg = self.cfg["roles"][role]
        body = {
            "model": role_cfg["model"],
            "messages": messages,
            "temperature": role_cfg["temperature"],
            "reasoning_effort": role_cfg["reasoning_effort"],
            "max_completion_tokens": role_cfg["max_completion_tokens"],
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "reply", "strict": True, "schema": schema}},
        }
        path = LLM_DIR / f"{request_key(self.cfg['base_url'], body, repeat)}.json"
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            return {**saved, "from_cache": True, "headers": {}}

        problem = None
        for _ in range(self.cfg["json_retries"] + 1):
            reply, headers = self._post(body)
            usage = reply["usage"]
            self._record(role, body["model"], usage)
            try:
                data = json.loads(reply["choices"][0]["message"]["content"] or "")
                jsonschema.validate(data, schema)
                if check:
                    check(data)
            except (ValueError, jsonschema.ValidationError) as err:
                problem = str(err).splitlines()[0]
                continue
            result = {"data": data, "model": reply["model"], "usage": usage}
            LLM_DIR.mkdir(parents=True, exist_ok=True)
            partial = path.with_suffix(".tmp")
            partial.write_text(json.dumps({**result, "request": body, "repeat": repeat}), encoding="utf-8")
            partial.replace(path)  # atomic, so a crash never leaves half a cache file
            return {**result, "from_cache": False, "headers": headers}
        raise RuntimeError(f"{role}: no valid JSON after {self.cfg['json_retries'] + 1} tries ({problem})")

    # ---------- network ----------

    def _post(self, body):
        self._check_cap(body)
        headers = {"Authorization": f"Bearer {get_key('GROQ_API_KEY')}"}
        for attempt in range(self.cfg["http_retries"] + 1):
            try:
                r = requests.post(self.cfg["base_url"] + "/chat/completions",
                                  json=body, headers=headers, timeout=180)
            except (requests.ConnectionError, requests.Timeout) as err:
                problem, wait = type(err).__name__, 2 ** attempt
            else:
                if r.status_code == 200:
                    return r.json(), dict(r.headers)
                problem = f"HTTP {r.status_code}: {r.text[:300]}"
                if r.status_code == 429:
                    wait = seconds(r.headers.get("retry-after")
                                   or r.headers.get("x-ratelimit-reset-tokens") or "10") + 0.5
                elif r.status_code >= 500:
                    wait = 2 ** attempt
                else:
                    break  # a bad request will not fix itself
            if wait > self.cfg["max_wait_seconds"]:
                problem += f" (would need to wait {wait:.0f}s)"
                break
            print(f"  [llm] {problem[:80]} - waiting {wait:.1f}s", file=sys.stderr)
            time.sleep(wait)
        raise RuntimeError(f"LLM call failed: {problem}")

    # ---------- cost ----------

    def price(self, model, tokens_in, tokens_out, tokens_cached=0):
        p = self.cfg["prices"][model]
        return ((tokens_in - tokens_cached) * p["input"] + tokens_cached * p["cached_input"]
                + tokens_out * p["output"]) / 1_000_000

    def _check_cap(self, body):
        """Stop BEFORE a call whose worst case would pass the cap (about 3 characters per token)."""
        worst = self.price(body["model"], len(json.dumps(body)) / 3, body["max_completion_tokens"])
        if self.cost + worst > self.cfg["cost_cap_usd"]:
            raise CostCapReached(f"run {self.run_id}: spent ${self.cost:.4f}, and the next call could "
                                 f"pass the ${self.cfg['cost_cap_usd']} cap")

    def _record(self, role, model, usage):
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        cost = self.price(model, usage["prompt_tokens"], usage["completion_tokens"], cached)
        self.cost += cost
        USAGE_LOG.parent.mkdir(parents=True, exist_ok=True)
        with USAGE_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({
                "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "run_id": self.run_id, "role": role, "model": model,
                "tokens_in": usage["prompt_tokens"], "tokens_cached": cached,
                "tokens_out": usage["completion_tokens"], "cost_usd": cost}) + "\n")


def self_test():
    print("keys:", key_status())
    run_id = "llm-test-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    llm = LLM(run_id)
    schema = {"type": "object", "properties": {"word": {"type": "string"}, "length": {"type": "integer"}},
              "required": ["word", "length"], "additionalProperties": False}
    messages = [{"role": "user", "content": "Reply in JSON: the word CROSSWORD and how many letters it has. "
                                            f"(test {run_id})"}]
    for call in ("first call", "same call again"):
        print(f"\n--- {call}")
        for role in llm.cfg["roles"]:
            before, start = llm.cost, time.time()
            r = llm.ask_json(role, messages, schema)
            print(f"{role}: {r['model']}  reply={r['data']}  from_cache={r['from_cache']}  "
                  f"{time.time() - start:.3f}s  new cost=${llm.cost - before:.6f}")
            print(f"   tokens: in={r['usage']['prompt_tokens']} out={r['usage']['completion_tokens']}")
            for name, value in sorted(r["headers"].items()):
                if name.lower().startswith("x-ratelimit") or name.lower() == "retry-after":
                    print(f"   {name}: {value}")
    rows = [json.loads(x) for x in USAGE_LOG.read_text(encoding="utf-8").splitlines()]
    print(f"\nnetwork calls logged for this run: {sum(x['run_id'] == run_id for x in rows)}")


if __name__ == "__main__":
    if sys.argv[1:] != ["test"]:
        sys.exit("usage: python llm.py test")
    self_test()
