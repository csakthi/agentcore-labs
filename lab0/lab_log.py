"""Shared by the lab0 scripts: copies everything a script prints into a log file in lab0/output/.

Each script calls start_logging("<name>") once, and its output (and any error message) goes to both your terminal and
output/<name>.log. Logs are appended, so you keep the history of every run, each starting with a header line."""
import re
import sys
import time
from pathlib import Path

OUTPUT_DIR = Path(__file__).resolve().parent / "output"       # logs and kb_resources.json live here
STATE_FILE = OUTPUT_DIR / "kb_resources.json"                 # what create_kb.py made (the other scripts read it)
UPDATES_LOG = OUTPUT_DIR / "file_updates.log"                 # every edit made to ANOTHER lab's files
COURSE_DIR = Path(__file__).resolve().parent.parent           # the agentcore-labs folder


class _Tee:
    """Writes to the terminal and to the log file."""

    def __init__(self, stream, log_file):
        self._stream, self._log = stream, log_file

    def write(self, text):
        self._stream.write(text)
        self._log.write(text)
        self._log.flush()
        return len(text)

    def flush(self):
        self._stream.flush()
        self._log.flush()

    def __getattr__(self, name):                 # isatty(), encoding, ... come from the real stream
        return getattr(self._stream, name)


def start_logging(name):
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"{name}.log"
    log_file = open(path, "a", encoding="utf-8")
    log_file.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} | python {Path(sys.argv[0]).name} "
                   f"{' '.join(sys.argv[1:])}".rstrip() + " =====\n")
    sys.stdout = _Tee(sys.stdout, log_file)
    sys.stderr = _Tee(sys.stderr, log_file)
    return path


def update_setting(path, name, new_value, changed_by):
    """Set `NAME = "value"` in a file that belongs to another lab (for example lab1/settings.py) and report exactly
    what happened: the file, the line, the old value and the new value. Every call is also added to
    output/file_updates.log, so there is one place that lists everything Lab 0 changed outside its own folder.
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
