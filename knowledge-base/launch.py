"""Start the MCP server without installing anything.

Claude Code starts MCP servers with the session, before the tutor is set up. `uv run` on the
real server would first install torch (gigabytes), and Claude Code would give up waiting.
This launcher uses only the standard library:

- the environment is ready: run server.py with the environment's Python;
- it is not: serve a stub that tells the agent to run the setup first.

Run it with any Python 3.10+, for example:

    uv run --no-project --quiet --python 3.12 knowledge-base/launch.py

UV_PROJECT_ENVIRONMENT points to the environment, as for uv; by default it is knowledge-base/.venv.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

KB = Path(__file__).resolve().parent
VENV = Path(os.environ.get("UV_PROJECT_ENVIRONMENT") or KB / ".venv")
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
# Modules the server needs. find_spec only looks them up, so the check takes a fraction of a second.
REQUIRED = ("mcp", "pymupdf", "chromadb", "torch", "sentence_transformers")
CHECK = (
    "import importlib.util as u, sys; "
    f"sys.exit(0 if all(u.find_spec(m) for m in {REQUIRED!r}) else 1)"
)

NOT_READY = (
    "Тьютор ещё не настроен: нет окружения Python с библиотеками ({venv}). "
    "Запусти настройку тьютора (сценарий «запусти тьютора»), затем переподключи сервер "
    "metatutor через /mcp. До этого поиск по книгам и план недоступны."
)


def environment_ready():
    if not PYTHON.exists():
        return False
    return subprocess.run([str(PYTHON), "-c", CHECK], capture_output=True).returncode == 0


def reply(message_id, result=None, error=None):
    message = {"jsonrpc": "2.0", "id": message_id}
    if error is not None:
        message["error"] = error
    else:
        message["result"] = result
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def serve_stub():
    """A minimal MCP server over stdio (one JSON-RPC message per line) with one tool."""
    text = NOT_READY.format(venv=VENV)
    tool = {
        "name": "setup_status",
        "description": "Состояние тьютора. Сейчас он не настроен: вызови, чтобы узнать, что делать.",
        "inputSchema": {"type": "object", "properties": {}},
    }
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin.buffer:
        try:
            message = json.loads(line.decode("utf-8"))
        except ValueError:
            continue
        method, message_id = message.get("method"), message.get("id")
        if message_id is None:
            continue  # a notification needs no answer
        if method == "initialize":
            reply(message_id, {
                "protocolVersion": message.get("params", {}).get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "metatutor", "version": "setup-needed"},
                "instructions": text,
            })
        elif method == "tools/list":
            reply(message_id, {"tools": [tool]})
        elif method == "tools/call":
            reply(message_id, {"content": [{"type": "text", "text": text}]})
        elif method == "ping":
            reply(message_id, {})
        else:
            reply(message_id, error={"code": -32601, "message": f"method not found: {method}"})


def main():
    if environment_ready():
        # stdin and stdout are inherited: the client talks to server.py directly.
        sys.exit(subprocess.run([str(PYTHON), str(KB / "server.py")]).returncode)
    serve_stub()


if __name__ == "__main__":
    main()
