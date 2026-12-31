"""Loads config.toml and the API keys. Key values are never printed or logged."""
import os
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
KEY_NAMES = ("GROQ_API_KEY", "GUARDIAN_API_KEY")


def load_config():
    return tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))


def load_env(path=ROOT / ".env"):
    """Read NAME=value lines from .env. Variables already set in the shell win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip().removeprefix("export ")
        if line and not line.startswith("#") and "=" in line:
            name, value = line.split("=", 1)
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


def get_key(name):
    load_env()
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is missing. Copy .env.example to .env and fill it in.")
    return value


def key_status():
    load_env()
    return {name: "present" if os.environ.get(name) else "missing" for name in KEY_NAMES}
