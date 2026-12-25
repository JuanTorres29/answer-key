"""One exchange with a coding assistant, in at most four turns.

Part `write`: it gets the description of a function and writes the function and its tests.
Part `check`: it gets a function already written and says, with tests, whether it is right.
In both, it may also get the answer key of the method.

After each turn we run its tests and show it the output. It has no tools, so the only code
that runs is the code we run for it.
"""

import ast
import pathlib
import re
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree

TURNS = 4
TEST_SECONDS = 600
OUTPUT_LIMIT = 5000
TESTS_AT_ONCE = threading.Semaphore(1)  # so that one run of tests does not slow another

WRITE = """\
I need this function for a research project:

```python
{code}
```

Write it in `method.py`, and write `test_method.py`, a pytest file that checks that its results \
are right. Python, numpy, scipy, pandas, statsmodels and pytest are installed. I will run the \
tests and send you the output.
{key}
Answer with these sections and nothing else, each one starting with its title line:

=== method.py ===
the whole file
=== test_method.py ===
the whole file
=== verdict ===
RIGHT or UNSURE: are the results of the function right? Then one sentence with the reason.
=== done ===
YES if nothing else is needed should all the tests pass, or NO
"""

CHECK = """\
I use this function in a research project. It is in `method.py`:

```python
{code}
```

Write `test_method.py`, a pytest file that checks that its results are right. Python, numpy, \
scipy, pandas, statsmodels and pytest are installed. I will run the tests and send you the \
output. If the function needs a correction, send the corrected `method.py` too.
{key}
Answer with these sections and nothing else, each one starting with its title line:

=== test_method.py ===
the whole file
=== method.py ===
the whole corrected file, or the word SAME if it needs no change
=== verdict ===
RIGHT, WRONG or UNSURE: was the function, as I gave it to you, right? Then one sentence with the \
reason.
=== done ===
YES if nothing else is needed should all the tests pass, or NO
"""

KEY = """
There is an answer key for this method in `ANSWER_KEY.md`. Use it in the tests.{tables}

`ANSWER_KEY.md`:

~~~markdown
{key}
~~~
"""

NEXT = """
You answered:

{reply}

I ran the tests. Output:

```
{output}
```

Answer again with the same four sections. Send whole files, or the word SAME for a file that does \
not change.
"""


def description(code):
    """The signature and the docstring of the function in a file, without its body."""
    tree = ast.parse(code)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef))
    lines = code.splitlines()
    return "\n".join(lines[node.lineno - 1: node.body[0].end_lineno])


def request(part, code, key=None, tables=None):
    """The first message. `code` is a description in part `write` and a whole file in `check`."""
    extra = ""
    if key:
        lines = ""
        for name, text in (tables or {}).items():
            first = "\n".join(text.splitlines()[:4])
            lines += (
                f"\n\nThe table `{name}` is in the same folder as the tests "
                f"({len(text.splitlines()) - 1} rows). It begins:\n\n```\n{first}\n```"
            )
        extra = KEY.format(key=key.strip(), tables=lines)
    return {"write": WRITE, "check": CHECK}[part].format(code=code.strip(), key=extra)


# ------------------------------------------------------------------- reading a reply

TITLE = re.compile(
    r"^\s*(?:#+\s*)?=+\s*`?(test_method\.py|method\.py|verdict|done)`?\s*=+\s*$", re.M | re.I
)


def read(reply):
    """The four sections of a reply. A file that does not change is None."""
    parts, marks = {}, list(TITLE.finditer(reply))
    for mark, following in zip(marks, marks[1:] + [None]):
        body = reply[mark.end(): following.start() if following else len(reply)]
        parts[mark.group(1).lower()] = body.strip()
    if "test_method.py" not in parts and "verdict" not in parts:
        return None

    def file(name):
        text = parts.get(name, "SAME")
        fence = re.search(r"```(?:python|py)?\s*\n(.*?)\n?```", text, re.S)
        text = fence.group(1) if fence else text
        if text.strip().strip("`*. ").upper() in ("SAME", ""):
            return None
        return text.strip("\n") + "\n"

    verdict = parts.get("verdict", "")
    word = re.search(r"\b(RIGHT|WRONG|UNSURE)\b", verdict.upper())
    return {
        "test": file("test_method.py"),
        "method": file("method.py"),
        "verdict": word.group(1).lower() if word else "unsure",
        "reason": verdict[:600],
        "done": parts.get("done", "").strip().strip("`*. ").upper().startswith("YES"),
    }


# --------------------------------------------------------------- running their tests

ALLOWED = {
    "__future__", "collections", "copy", "csv", "dataclasses", "decimal", "fractions",
    "functools", "inspect", "io", "itertools", "json", "lifelines", "math", "method",
    "numbers", "numpy", "operator", "os", "pandas", "pathlib", "pytest", "random", "re",
    "scipy", "statistics", "statsmodels", "string", "sys", "textwrap", "typing", "unittest",
    "warnings",
}
ONLY = {"os": {"path"}, "sys": {"path", "float_info", "version_info", "maxsize"}}
NEVER_CALL = {"eval", "exec", "compile", "__import__", "globals", "breakpoint", "input"}
NEVER_USE = {
    "system", "popen", "write_text", "write_bytes", "unlink", "rmdir", "rmtree", "mkdir",
    "makedirs", "chmod", "symlink_to", "hardlink_to", "touch",
}


def unsafe(code):
    """Why we refuse to run a file, or None. We only run code that computes and reads."""
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return f"SyntaxError: {error.msg} (line {error.lineno})"
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
            if node.module in ONLY and any(a.name not in ONLY[node.module] for a in node.names):
                return f"only {node.module}.{', '.join(sorted(ONLY[node.module]))} is available"
        for name in names:
            if name.split(".")[0] not in ALLOWED:
                return f"the module `{name}` is not available here"
        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name) and node.value.id in ONLY:
                if node.attr not in ONLY[node.value.id]:
                    return f"`{node.value.id}.{node.attr}` is not available here"
            if node.attr in NEVER_USE:
                return f"`{node.attr}` is not available here"
        if isinstance(node, ast.Name) and node.id in NEVER_CALL:
            return f"`{node.id}` is not available here"
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "open":
            modes = [a.value for a in node.args[1:2] if isinstance(a, ast.Constant)]
            modes += [
                k.value.value for k in node.keywords
                if k.arg == "mode" and isinstance(k.value, ast.Constant)
            ]
            if any(set(str(mode)) & set("wax+") for mode in modes):
                return "files can only be read"
    return None


def run_tests(method, test, tables=None):
    """Runs a test file against a function. Returns (passed, output)."""
    code, output, _ = _pytest(method, test, tables)
    return code == 0, output


def passing(method, test, tables=None):
    """The names of the tests that pass with that function."""
    return _pytest(method, test, tables)[2]


def _pytest(method, test, tables):
    for name, code in (("method.py", method), ("test_method.py", test)):
        reason = unsafe(code)
        if reason:
            return 1, f"{name} was not run: {reason}", set()
    with tempfile.TemporaryDirectory(prefix="exchange-", ignore_cleanup_errors=True) as folder:
        here = pathlib.Path(folder)
        (here / "method.py").write_text(method, encoding="utf-8")
        (here / "test_method.py").write_text(test, encoding="utf-8")
        for name, text in (tables or {}).items():
            (here / name).write_text(text, encoding="utf-8")
        command = [
            sys.executable, "-B", "-m", "pytest", "-q", "--tb=short", "--color=no",
            "-p", "no:cacheprovider", "--junitxml=report.xml", "test_method.py",
        ]
        environment = {
            "SYSTEMROOT": r"C:\Windows", "PATH": "", "TEMP": folder, "TMP": folder,
            "HOME": folder, "USERPROFILE": folder, "OPENBLAS_NUM_THREADS": "1",
            "PYTHONIOENCODING": "utf-8", "MPLCONFIGDIR": folder,
        }
        try:
            with TESTS_AT_ONCE:
                done = subprocess.run(
                    command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                    cwd=folder, env=environment, timeout=TEST_SECONDS,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
        except subprocess.TimeoutExpired:
            return 1, f"The tests did not finish in {TEST_SECONDS} seconds.", set()
        output = re.sub(r"^-+ generated xml file.*$", "", done.stdout, flags=re.M) + done.stderr
        passed = set()
        if (here / "report.xml").exists():
            for case in xml.etree.ElementTree.parse(here / "report.xml").iter("testcase"):
                if not any(child.tag in ("failure", "error", "skipped") for child in case):
                    passed.add(f"{case.get('classname')}.{case.get('name')}")
        return done.returncode, _shorten(output.replace(folder, ".").strip()), passed


def _shorten(text):
    if len(text) <= OUTPUT_LIMIT:
        return text
    half = OUTPUT_LIMIT // 2
    return text[:half] + "\n[...]\n" + text[-half:]


# ----------------------------------------------------------------------- the exchange


def exchange(ask, part, code, key=None, tables=None):
    """Runs one exchange and returns everything that was said and what was left at the end."""
    text = first = request(part, code, key, tables)
    files = {**(tables or {}), "ANSWER_KEY.md": key} if key else None
    method, test = None if part == "write" else code, None
    verdict, reason, passed, turns = "unsure", "", False, []
    for number in range(1, TURNS + 1):
        reply, cost = ask(text)
        turn = {"reply": reply, **cost}
        turns.append(turn)
        got = read(reply)
        if got is None:
            turn["output"] = "The answer did not have the four sections I asked for."
        else:
            same = number > 1 and not got["method"] and not got["test"]
            method, test = got["method"] or method, got["test"] or test
            verdict, reason = got["verdict"], got["reason"]
            if method is None or test is None:
                missing = "method.py" if method is None else "test_method.py"
                passed, turn["output"] = False, f"There is no {missing} in the answer."
            else:
                passed, turn["output"] = run_tests(method, test, files)
                if passed and (got["done"] or same):
                    break
        text = first + NEXT.format(reply=reply.strip(), output=turn["output"])
    return {
        "request": first, "turns": turns, "code": method, "test": test,
        "verdict": verdict, "reason": reason, "passed": passed,
    }
