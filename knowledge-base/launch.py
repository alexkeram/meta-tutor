"""Entry point of the tutor: the MCP server, setup and the knowledge-base commands.

Uses only the standard library, so it runs before anything is installed:

    uv run --no-project --quiet --python 3.12 <path>/knowledge-base/launch.py [command]

Commands:
    (none)        the MCP server. Claude Code starts MCP servers with the session, before the
                  tutor is set up, and `uv run` on the real server would first install torch
                  (gigabytes) and time out. So: environment ready - run server.py with its
                  Python; not ready - serve a stub whose one tool, setup_status, says what to do.
                  When `setup` finishes, the stub starts server.py itself, relays messages to it
                  and tells the client that the tool list changed: no reconnect is needed.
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
import threading
import time
from pathlib import Path

KB = Path(__file__).resolve().parent
PROJECT = Path(os.environ.get("METATUTOR_PROJECT") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
PLUGIN = PROJECT != KB.parent
DATA = Path(os.environ.get("METATUTOR_DATA") or (PROJECT / ".metatutor" if PLUGIN else KB))
VENV = Path(os.environ.get("UV_PROJECT_ENVIRONMENT") or (DATA if PLUGIN else KB) / ".venv")
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
BOOKS = DATA / "books"
# Written by `setup` after uv sync succeeds. The stub waits for it, so it never starts the server
# from a half-installed environment.
READY_MARK = VENV / ".metatutor-ready"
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
5. Check one search.
When setup finishes, this server switches to the full tool set by itself within a few seconds (search, pages, the plan tools and others); the user does not need to reconnect it. Only if the tools do not appear, ask the user to reconnect the metatutor server with /mcp.
Then the rules of the full server apply: assign book pages only after reading them with `pages`; at the start of a study session call get_plan; read the plan only with get_plan, update_plan, write_plan; before giving code for a file in day_NN/, read it with read_code."""


def environment_ready():
    if not PYTHON.exists():
        return False
    # stdin is not inherited: the stub reads it in another thread, and on Windows a child that
    # shares that pipe fails and takes the stub down with it.
    check = subprocess.run([str(PYTHON), "-c", CHECK], capture_output=True, stdin=subprocess.DEVNULL)
    return check.returncode == 0


def child_env():
    env = dict(os.environ, METATUTOR_PROJECT=str(PROJECT), METATUTOR_DATA=str(DATA))
    env["UV_PROJECT_ENVIRONMENT"] = str(VENV)
    env.pop("VIRTUAL_ENV", None)  # an inherited venv would make uv warn about a mismatch
    return env


def write_line(message):
    """One JSON-RPC message to the client. The caller holds the output lock."""
    sys.stdout.buffer.write(json.dumps(message, ensure_ascii=False).encode("utf-8") + b"\n")
    sys.stdout.buffer.flush()


def reply(message_id, result=None, error=None):
    message = {"jsonrpc": "2.0", "id": message_id}
    if error is not None:
        message["error"] = error
    else:
        message["result"] = result
    write_line(message)


class Stub:
    """A minimal MCP server over stdio (one JSON-RPC message per line) with one tool.

    When the environment becomes ready, it starts server.py, repeats the client's initialize to
    it and from then on only relays messages both ways; the client gets tools/list_changed and
    asks for the new tool list.
    """

    TOOL = {
        "name": "setup_status",
        "description": "Tutor status. It is not set up yet: call this to learn what to do.",
        "inputSchema": {"type": "object", "properties": {}},
    }
    SWITCH_ID = "metatutor-switch"

    def __init__(self):
        self.lock = threading.Lock()  # one writer at a time on stdout and on the child's stdin
        self.init_params = None
        self.child = None

    def run(self):
        threading.Thread(target=self.watch, daemon=True).start()
        for line in sys.stdin.buffer:
            with self.lock:
                if self.child:
                    self.child.stdin.write(line)
                    self.child.stdin.flush()
                    continue
                self.handle(line)
        with self.lock:
            child = self.child
        if child:
            child.stdin.close()
            sys.exit(child.wait())

    def handle(self, line):
        try:
            message = json.loads(line.decode("utf-8"))
        except ValueError:
            return
        method, message_id = message.get("method"), message.get("id")
        if message_id is None:
            return  # a notification needs no answer
        if method == "initialize":
            self.init_params = message.get("params", {})
            reply(message_id, {
                "protocolVersion": self.init_params.get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {"listChanged": True}},
                "serverInfo": {"name": "metatutor", "version": "setup-needed"},
                "instructions": NOT_READY,
            })
        elif method == "tools/list":
            reply(message_id, {"tools": [self.TOOL]})
        elif method == "tools/call":
            reply(message_id, {"content": [{"type": "text", "text": NOT_READY}]})
        elif method == "ping":
            reply(message_id, {})
        else:
            reply(message_id, error={"code": -32601, "message": f"method not found: {method}"})

    def watch(self):
        """Wait for setup to finish, then switch to the real server once."""
        while True:
            time.sleep(3)
            if self.init_params is None or not READY_MARK.exists() or not environment_ready():
                continue
            with self.lock:
                self.switch()
            return

    def switch(self):
        child = subprocess.Popen(
            [str(PYTHON), str(KB / "server.py")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=child_env(),
        )

        def send(message):
            child.stdin.write(json.dumps(message, ensure_ascii=False).encode("utf-8") + b"\n")
            child.stdin.flush()

        try:
            send({"jsonrpc": "2.0", "id": self.SWITCH_ID, "method": "initialize", "params": self.init_params})
            for line in child.stdout:
                try:
                    if json.loads(line.decode("utf-8")).get("id") == self.SWITCH_ID:
                        break
                except ValueError:
                    continue
            else:
                raise OSError("server.py exited during initialize")
            send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except OSError as error:
            child.kill()
            print(f"metatutor: could not start the full server, staying in setup mode: {error}", file=sys.stderr)
            return
        self.child = child
        threading.Thread(target=self.relay, daemon=True).start()
        write_line({"jsonrpc": "2.0", "method": "notifications/tools/list_changed"})

    def relay(self):
        for line in self.child.stdout:
            with self.lock:
                sys.stdout.buffer.write(line)
                sys.stdout.buffer.flush()
        # The server is gone: end this process too, so the client sees it and can reconnect.
        os._exit(self.child.wait())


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
    READY_MARK.unlink(missing_ok=True)
    uv = os.environ.get("UV") or "uv"  # `uv run` sets UV to its own executable
    code = subprocess.run([uv, "sync", "--project", str(KB), "--frozen"], env=child_env()).returncode
    if code != 0:
        sys.exit(f"uv sync failed with exit code {code}")
    READY_MARK.write_text("", encoding="utf-8")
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
        Stub().run()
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
