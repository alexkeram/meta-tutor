"""Entry point of the tutor: the MCP server, setup and the knowledge-base commands.

Uses only the standard library, so it runs before anything is installed:

    uv run --no-project --quiet --python 3.12 <path>/knowledge-base/launch.py [command]

Commands:
    (none)        the MCP server. Claude Code starts MCP servers with the session, before the
                  tutor is set up, and `uv run` on the real server would first install torch
                  (gigabytes) and time out. So: environment ready - run server.py with its
                  Python; not ready - serve a stub whose one tool, setup_status, says what to do.
    setup         create the books folder and install the Python environment (uv sync).
    kb ARGS       run kb.py with the environment's Python, e.g. `kb scan --add`, `kb toc ID`.
    index ARGS    run build_index.py, e.g. `index` or `index --rebuild ID`.

Two layouts, chosen by where this file is:
    repo          the tutor's code is inside the open project (the cloned template): data and the
                  environment in knowledge-base/, the plan and day_NN/ in the repo root.
    plugin        the code is elsewhere (installed as a Claude Code plugin): the project is
                  CLAUDE_PROJECT_DIR or the working dir; data and the environment in
                  <project>/.metatutor/, the plan and day_NN/ in the project root.
METATUTOR_PROJECT, METATUTOR_DATA and UV_PROJECT_ENVIRONMENT override the defaults. Commands pass
METATUTOR_PROJECT and METATUTOR_DATA on to server.py, kb.py and build_index.py.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

KB = Path(__file__).resolve().parent
PROJECT = Path(os.environ.get("METATUTOR_PROJECT") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
PLUGIN = PROJECT != KB.parent
DATA = Path(os.environ.get("METATUTOR_DATA") or (PROJECT / ".metatutor" if PLUGIN else KB))
VENV = Path(os.environ.get("UV_PROJECT_ENVIRONMENT") or (DATA if PLUGIN else KB) / ".venv")
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
BOOKS = DATA / "books"
LAUNCH = f'uv run --no-project --quiet --python 3.12 "{(KB / "launch.py").as_posix()}"'
# Modules the server needs. find_spec only looks them up, so the check takes a fraction of a second.
REQUIRED = ("mcp", "pymupdf", "chromadb", "torch", "sentence_transformers")
CHECK = (
    "import importlib.util as u, sys; "
    f"sys.exit(0 if all(u.find_spec(m) for m in {REQUIRED!r}) else 1)"
)

NOT_READY = f"""The tutor is not set up in this project yet: there is no Python environment with the libraries ({VENV}).
Set it up by the setup guide of the metatutor skill (references/setup.md), talking to the user in their language. In short:
1. Run `{LAUNCH} setup` in the background (several minutes: it installs PyTorch). It creates the books folder {BOOKS}.
2. Meanwhile ask the user to copy their PDF and EPUB books into {BOOKS} and say when done.
3. `{LAUNCH} kb scan --add`, then fill in the catalog {DATA / "catalog.json"} and agree with the user which books to keep.
4. `{LAUNCH} index` in the background (the first run downloads the embedding model, about 2 GB).
5. Ask the user to reconnect the metatutor server with /mcp, then check one search.
Until then book search and the plan tools are unavailable."""


def environment_ready():
    if not PYTHON.exists():
        return False
    return subprocess.run([str(PYTHON), "-c", CHECK], capture_output=True).returncode == 0


def child_env():
    env = dict(os.environ, METATUTOR_PROJECT=str(PROJECT), METATUTOR_DATA=str(DATA))
    env["UV_PROJECT_ENVIRONMENT"] = str(VENV)
    env.pop("VIRTUAL_ENV", None)  # an inherited venv would make uv warn about a mismatch
    return env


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
    tool = {
        "name": "setup_status",
        "description": "Tutor status. It is not set up yet: call this to learn what to do.",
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
                "instructions": NOT_READY,
            })
        elif method == "tools/list":
            reply(message_id, {"tools": [tool]})
        elif method == "tools/call":
            reply(message_id, {"content": [{"type": "text", "text": NOT_READY}]})
        elif method == "ping":
            reply(message_id, {})
        else:
            reply(message_id, error={"code": -32601, "message": f"method not found: {method}"})


def ignore_data_folder():
    """Add .metatutor/ to the project's .gitignore: books, index and environment are not code."""
    gitignore = PROJECT / ".gitignore"
    text = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    if any(line.strip() in (".metatutor", ".metatutor/", "/.metatutor/") for line in text.splitlines()):
        return
    with gitignore.open("a", encoding="utf-8") as f:
        f.write(("\n" if text and not text.endswith("\n") else "") + "# MetaTutor: books, index, environment\n.metatutor/\n")
    print(f"added .metatutor/ to {gitignore}")


def setup():
    BOOKS.mkdir(parents=True, exist_ok=True)
    if PLUGIN and DATA.parent == PROJECT:
        ignore_data_folder()
    print(f"books folder: {BOOKS}")
    print(f"installing the Python environment into {VENV} (several minutes on the first run, mostly PyTorch)", flush=True)
    uv = os.environ.get("UV") or "uv"  # `uv run` sets UV to its own executable
    code = subprocess.run([uv, "sync", "--project", str(KB), "--frozen"], env=child_env()).returncode
    if code != 0:
        sys.exit(f"uv sync failed with exit code {code}")
    print(f"environment ready. Next: put books into {BOOKS}, then run `{LAUNCH} kb scan --add`")


def run_script(script, args):
    if not environment_ready():
        sys.exit(f"the environment is not installed ({VENV}): run `{LAUNCH} setup` first")
    sys.exit(subprocess.run([str(PYTHON), str(KB / script), *args], env=child_env()).returncode)


def main():
    command, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else (None, [])
    if command is None:
        if environment_ready():
            # stdin and stdout are inherited: the client talks to server.py directly.
            sys.exit(subprocess.run([str(PYTHON), str(KB / "server.py")], env=child_env()).returncode)
        serve_stub()
    elif command == "setup":
        setup()
    elif command == "kb":
        run_script("kb.py", args)
    elif command == "index":
        run_script("build_index.py", args)
    else:
        sys.exit(f"unknown command '{command}'. Commands: setup, kb ARGS, index ARGS (none: the MCP server)")


if __name__ == "__main__":
    main()
