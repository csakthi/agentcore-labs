"""Shared helper for this lab's scripts: copies everything a script prints into a log file in output/, and saves details
(IDs, ARNs, results) there as JSON, so you can look them up later.

Each script calls start_logging("<name>") once. Its output (and any error message) then goes to both your terminal and
output/<name>.log. Logs are appended, so you keep the history of every run, each starting with a header line."""
import json
import os
import re
import sys
import time
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
COURSE_DIR = LAB_DIR.parent                      # the agentcore-labs folder
OUTPUT_DIR = LAB_DIR / "output"
UPDATES_LOG = OUTPUT_DIR / "file_updates.log"      # every edit made to a settings.py (this lab's or another lab's)
_log_file = None
_start = time.time()


class _Tee:
    """Writes to the terminal and to the log file."""

    def __init__(self, stream):
        self._stream = stream

    def write(self, text):
        self._stream.write(text)
        if _log_file:
            _log_file.write(text)
            _log_file.flush()
        return len(text)

    def flush(self):
        self._stream.flush()
        if _log_file:
            _log_file.flush()

    def __getattr__(self, name):                 # isatty(), encoding, ... come from the real stream
        return getattr(self._stream, name)


def start_logging(name):
    """Start copying everything printed into output/<name>.log. Returns the log file's path."""
    global _log_file, _start
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"{name}.log"
    _log_file = open(path, "a", encoding="utf-8")
    _start = time.time()
    _log_file.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} | python {Path(sys.argv[0]).name} "
                    f"{' '.join(sys.argv[1:])}".rstrip() + " =====\n")
    sys.stdout, sys.stderr = _Tee(sys.stdout), _Tee(sys.stderr)
    print(f"logging to {path.relative_to(COURSE_DIR).as_posix()}")
    return path


def log(message):
    """Print a line with the seconds since the script started, e.g. [  12s] ..."""
    print(f"[{time.time() - _start:4.0f}s] {message}", flush=True)


def log_only(text):
    """Write to the log file only (for example, what you typed, which the terminal already shows)."""
    if _log_file:
        _log_file.write(text.rstrip("\n") + "\n")
        _log_file.flush()


def save_json(filename, data):
    """Save details to output/<filename> and return the path."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / filename
    path.write_text(json.dumps(data, indent=2, default=str))
    return path


def load_json(filename, what=None):
    """Read output/<filename>. If it isn't there yet, say which script creates it."""
    path = OUTPUT_DIR / filename
    if not path.exists():
        sys.exit(f"{path.relative_to(COURSE_DIR).as_posix()} not found." + (f" {what}" if what else ""))
    return json.loads(path.read_text())


def append_jsonl(filename, record):
    """Add one JSON record (one line) to output/<filename>."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(OUTPUT_DIR / filename, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, default=str) + "\n")


def resolve_arn():
    """Find the deployed agent's ARN: the AGENT_ARN environment variable first, then settings.py, then the file Lab 1's
    get_runtime_info.py saved. Returns (arn, where_it_came_from)."""
    arn = os.environ.get("AGENT_ARN")
    if arn:
        return arn, "environment variable AGENT_ARN"
    try:
        from settings import AGENT_ARN
        if AGENT_ARN.startswith("arn:"):
            return AGENT_ARN, "AGENT_ARN in lab2/settings.py (written by lab1/get_runtime_info.py)"
    except ImportError:
        pass
    saved = COURSE_DIR / "lab1" / "output" / "runtime.json"
    if saved.exists():
        arn = json.loads(saved.read_text()).get("arn")
        if arn:
            return arn, "lab1/output/runtime.json (saved by lab1/get_runtime_info.py)"
    sys.exit("No runtime ARN found. Deploy the agent (Lab 1), then run: python lab1/get_runtime_info.py\n"
             "or set it yourself: export AGENT_ARN=<arn from: cd RagAgent && agentcore status>")


def update_setting(path, name, new_value, changed_by):
    """Set `NAME = "value"` in a file that belongs to another lab (for example lab3/settings.py) and report exactly
    what happened: the file, the line, the old value and the new value. Every call is also added to
    this lab's output/file_updates.log, so there is one place that lists every settings edit the scripts made for you.
    Returns "UPDATED", "UNCHANGED" or "SKIPPED"."""
    path = Path(path)
    try:
        shown = path.resolve().relative_to(COURSE_DIR).as_posix()
    except ValueError:
        shown = str(path)
    old, line_no, status, detail = None, None, "SKIPPED", ""
    if not path.exists():
        detail = "file not found, nothing changed"
    else:
        text = path.read_text()
        match = re.search(rf'^{re.escape(name)} = "([^"]*)"', text, re.M)
        if not match:
            detail = f"no line like {name} = \"...\" found, nothing changed. Set it by hand"
        else:
            old, line_no = match.group(1), text[:match.start()].count("\n") + 1
            if old == new_value:
                status, detail = "UNCHANGED", f'{name} = "{old}" (already correct)'
            else:
                path.write_text(text[:match.start()] + f'{name} = "{new_value}"' + text[match.end():])
                status, detail = "UPDATED", f'{name}: "{old}" -> "{new_value}"'
    where = f"{shown}:{line_no}" if line_no else shown
    print(f"  [{status:<9}] {where}  {detail}")
    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(UPDATES_LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} | {status} | {where} | {name} | {old!r} -> {new_value!r} | by {changed_by}\n")
    return status
