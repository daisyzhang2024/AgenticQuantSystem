"""Verify all libraries required for the end-to-end pipeline are installed."""

import importlib
import os
import sys
from importlib import metadata

from dotenv import load_dotenv

REQUIRED_ENV = ["ANTHROPIC_API_KEY", "GITHUB_TOKEN"]

REQUIRED = [
    ("claude_agent_sdk", "claude-agent-sdk"),
    ("dotenv", "python-dotenv"),
    ("vectorbtpro", "vectorbtpro"),
    ("ib_insync", "ib_insync"),
    ("black", "black"),
    ("isort", "isort"),
    ("autoflake", "autoflake"),
]


def check(import_name: str, dist_name: str) -> tuple[bool, str]:
    try:
        importlib.import_module(import_name)
    except ImportError as exc:
        return False, f"import failed: {exc}"
    try:
        return True, metadata.version(dist_name)
    except metadata.PackageNotFoundError:
        return True, "version unknown"


def mask(value: str) -> str:
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}{'*' * (len(value) - 8)}{value[-4:]}"


def main() -> int:
    load_dotenv()

    if sys.version_info < (3, 12):
        print(f"FAIL  python >=3.12 required, got {sys.version.split()[0]}")
        return 1
    print(f"OK    python {sys.version.split()[0]}")

    missing = []
    for import_name, dist_name in REQUIRED:
        ok, info = check(import_name, dist_name)
        status = "OK  " if ok else "FAIL"
        print(f"{status}  {dist_name:<22} {info}")
        if not ok:
            missing.append(dist_name)

    print()
    missing_env = []
    for name in REQUIRED_ENV:
        value = os.environ.get(name)
        if value:
            print(f"OK    {name:<22} {mask(value)}")
        else:
            print(f"FAIL  {name:<22} not set")
            missing_env.append(name)

    print()
    if missing or missing_env:
        if missing:
            print(f"{len(missing)} package(s) missing — run: uv sync")
        if missing_env:
            print(f"{len(missing_env)} env var(s) missing — set in .env: {', '.join(missing_env)}")
        return 1
    print("All dependencies and env vars present.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
