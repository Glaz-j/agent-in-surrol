"""Run a repository module with the local WSL proxy credentials kept out of argv.

Example (inside the configured Linux venv):
  python scripts/run_with_local_proxy.py repro.code_as_action.play_suite ...

Explicit endpoint and credentials must be supplied together. Only the default
loopback endpoint may use ~/.config/pyrua-surrol/bridge-token. Never prints secrets.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys


LOCAL_BASE_URL = "http://127.0.0.1:18317/v1"


def _option(arguments: list[str], name: str) -> str | None:
    value = None
    for index, argument in enumerate(arguments):
        if argument == name:
            if index + 1 == len(arguments):
                raise ValueError(f"missing value for {name}")
            value = arguments[index + 1]
        elif argument.startswith(name + "="):
            value = argument.split("=", 1)[1]
    return value


def proxy_environment(arguments: list[str], environment: dict[str, str], token_file: Path) -> dict[str, str]:
    """Resolve the *effective* CLI endpoint before attaching any credential."""
    endpoint = _option(arguments, "--base-url") or environment.get("OPENAI_BASE_URL")
    key_name = _option(arguments, "--api-key-env") or "OPENAI_API_KEY"
    key = environment.get(key_name)
    if key:
        if not endpoint:
            raise ValueError("an existing API key requires an explicit --base-url or OPENAI_BASE_URL")
        return {"OPENAI_BASE_URL": endpoint}
    if key_name != "OPENAI_API_KEY":
        raise ValueError("the selected API key environment variable is empty")
    endpoint = endpoint or LOCAL_BASE_URL
    if endpoint.rstrip("/") != LOCAL_BASE_URL:
        raise ValueError("an external endpoint requires its own API key; refusing to send the local bridge token")
    token = token_file.read_text(encoding="utf-8").strip()
    if not token:
        raise ValueError("the local bridge token file is empty")
    return {"OPENAI_API_KEY": token, "OPENAI_BASE_URL": endpoint}


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: run_with_local_proxy.py MODULE [arguments ...]")
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    os.environ["PYTHONPATH"] = os.pathsep.join(
        [str(root), str(root / "resources/external/PyRUA-Lean-main/src")]
    )
    token_file = Path(os.environ.get("PYRUA_PROXY_TOKEN_FILE",
                                    str(Path.home() / ".config/pyrua-surrol/bridge-token")))
    try:
        os.environ.update(proxy_environment(sys.argv[2:], dict(os.environ), token_file))
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from exc
    os.environ.setdefault("PYRUALEAN_OPENAI_RETRIES", "2")
    os.environ["NO_PROXY"] = ",".join(filter(None, [os.environ.get("NO_PROXY"), "127.0.0.1", "localhost"]))
    os.execv(sys.executable, [sys.executable, "-u", "-m", *sys.argv[1:]])


if __name__ == "__main__":
    main()
