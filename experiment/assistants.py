"""The coding assistants under study: text in, text out, no tools and no memory.

`claude-*` runs through the Claude Code command line, with the login of whoever runs it.
`ollama/*` runs on this computer. Neither sees anything but the text it is given.
"""

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
import urllib.request

SYSTEM = "You are a coding assistant working with a researcher."

ASSISTANTS = {
    "sonnet": "claude-sonnet-5-5",
    "haiku": "claude-haiku-5-5",
    "opus": "claude-opus-5-5",                    # after the pilot, only in part A
    "qwen": "ollama/qwen3.5:9b",
}

EFFORT = "medium"                                 # reasoning effort of the Claude models
SECONDS = 900                                     # longest wait for one reply
CONTEXT = 12288                                   # tokens the local model may read and write
SHARE = {"five_hour": 0.75, "seven_day": 0.60}    # of the usage limits, what we may take

_pause = {"until": 0.0}
used = {}                                         # share of each window used, last seen


class NoReply(Exception):
    """The assistant could not answer; the exchange is not counted and may be repeated."""


def ask(assistant, text, system=SYSTEM):
    """One reply. Returns the text and what it took: tokens written and seconds."""
    model = ASSISTANTS.get(assistant, assistant)
    start = time.time()
    if model.startswith("ollama/"):
        reply, tokens = _ollama(model.removeprefix("ollama/"), text, system)
    else:
        reply, tokens = _claude(model, text, system)
    return reply, {"tokens": tokens, "seconds": round(time.time() - start, 1)}


def _claude(model, text, system):
    while time.time() < _pause["until"]:
        time.sleep(30)
    command = [
        shutil.which("claude") or str(pathlib.Path.home() / ".local/bin/claude.exe"),
        "-p", "--model", model, "--effort", EFFORT, "--safe-mode", "--strict-mcp-config",
        "--no-session-persistence", "--tools", "", "--system-prompt", system,
        "--output-format", "stream-json", "--verbose", "--max-budget-usd", "1.5",
    ]
    # with a key in the environment the command would be billed by use
    environment = {
        k: v for k, v in os.environ.items()
        if not k.upper().endswith(("_API_KEY", "_AUTH_TOKEN", "_TOKEN", "_SECRET"))
    }
    folder = tempfile.mkdtemp(prefix="assistant-")
    try:
        done = subprocess.run(
            command, input=text, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=SECONDS, cwd=folder, env=environment,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired:
        raise NoReply(f"no reply in {SECONDS} seconds") from None
    finally:
        shutil.rmtree(folder, ignore_errors=True)

    final = None
    for line in done.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "result":
            final = event
        elif event.get("type") == "rate_limit_event":
            _mind_the_limits((event.get("rate_limit_info") or {}).get("unifiedWindows") or {})
    if final is None or final.get("is_error"):
        raise NoReply(str((final or {}).get("result") or done.stderr or done.stdout)[:300])
    return final["result"], final["usage"]["output_tokens"]


def _mind_the_limits(windows):
    """Waits for the window to renew once we have used our share of it."""
    for name, share in SHARE.items():
        window = windows.get(name) or {}
        used[name] = window.get("utilization") or used.get(name)
        if (window.get("utilization") or 0) >= share:
            _pause["until"] = max(_pause["until"], float(window["resetsAt"]) + 60)


def _ollama(model, text, system):
    body = {
        "model": model, "stream": False, "keep_alive": "20m", "think": False,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}],
        "options": {"num_ctx": CONTEXT, "num_predict": 5000},
    }
    request = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat", json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=SECONDS) as answer:
            got = json.load(answer)
    except OSError as error:
        raise NoReply(str(error)) from None
    return got["message"]["content"], got.get("eval_count", 0)
