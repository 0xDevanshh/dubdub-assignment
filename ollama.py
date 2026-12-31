"""Talks to the local model through Ollama's native chat API. Free, offline, repeatable.

The native API is used because it lets us set the context size (num_ctx) in every request.
"""
import hashlib
import json

import jsonschema
import requests

from settings import CACHE

REPLY_DIR = CACHE / "player"


def digest(cfg):
    """The fingerprint of the exact model file."""
    models = requests.get(cfg["base_url"] + "/api/tags", timeout=10).json()["models"]
    for m in models:
        if m["name"] == cfg["model"]:
            return m["digest"]
    raise RuntimeError(f"{cfg['model']} is not downloaded; run: ollama pull {cfg['model']}")


def chat_json(cfg, model_digest, messages, schema, seed):
    """One reply as JSON, plus token counts and timing. Cached by the full request."""
    body = {
        "model": cfg["model"], "messages": messages, "stream": False, "think": cfg["think"],
        "format": schema, "keep_alive": "30m",
        "options": {"temperature": cfg["temperature"], "seed": seed,
                    "num_ctx": cfg["num_ctx"], "num_predict": cfg["num_predict"]},
    }
    key = hashlib.sha256(json.dumps([model_digest, body], sort_keys=True).encode()).hexdigest()
    path = REPLY_DIR / f"{key}.json"
    if path.exists():
        return {**json.loads(path.read_text(encoding="utf-8")), "from_cache": True}

    r = requests.post(cfg["base_url"] + "/api/chat", json=body, timeout=600)
    if r.status_code != 200:
        raise RuntimeError(f"Ollama returned HTTP {r.status_code}: {r.text[:300]}")
    raw = r.json()
    if raw["prompt_eval_count"] + cfg["num_predict"] > cfg["num_ctx"]:
        raise RuntimeError(f"prompt of {raw['prompt_eval_count']} tokens leaves no room in a context of "
                           f"{cfg['num_ctx']}; it may have been cut off")
    if raw["done_reason"] != "stop":
        raise RuntimeError(f"reply was cut off ({raw['done_reason']}) after {raw['eval_count']} tokens")
    data = json.loads(raw["message"]["content"])
    jsonschema.validate(data, schema)
    result = {"data": data, "tokens_in": raw["prompt_eval_count"], "tokens_out": raw["eval_count"],
              "seconds": round(raw["total_duration"] / 1e9, 2)}
    REPLY_DIR.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".tmp")
    partial.write_text(json.dumps(result), encoding="utf-8")
    partial.replace(path)
    return {**result, "from_cache": False}
