"""Run an `agentcore` command and keep a log of everything it prints.
Usage: python common/run_cli.py <lab> <agentcore arguments...>

  python common/run_cli.py lab1 deploy                         ->  lab1/output/deploy.log
  python common/run_cli.py lab1 status                         ->  lab1/output/status.log
  python common/run_cli.py lab6 logs runtime --since 1h        ->  lab6/output/logs.log

It runs the command inside the RagAgent folder (wherever you start it from), shows the output as usual, and also appends
it to <lab>/output/<command>.log with a header, the exit code and how long it took.

Why not just `agentcore deploy > file`? The agentcore CLI prints its progress to the *error* stream, and `>` only captures
the normal stream, so the file stays empty. This script captures both.
Don't use it for `agentcore dev` (it keeps running and is interactive): just run that one directly."""
import subprocess
import sys
import time
from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent      # the agentcore-labs folder (this file lives in common/)
PROJECT = COURSE / "RagAgent"

if len(sys.argv) < 3 or not (COURSE / sys.argv[1]).is_dir():
    sys.exit(__doc__)
lab, args = sys.argv[1], sys.argv[2:]
if not (PROJECT / "agentcore").is_dir():
    sys.exit(f"{PROJECT} is not an AgentCore project yet. Create it first (README: 'Start here', step 4).")

out_dir = COURSE / lab / "output"
out_dir.mkdir(exist_ok=True)
log_path = out_dir / f"{args[0]}.log"
started = time.time()

with open(log_path, "a", encoding="utf-8") as log:
    def emit(text):
        sys.stdout.write(text)
        sys.stdout.flush()
        log.write(text)
        log.flush()

    emit(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} | agentcore {' '.join(args)}   (in RagAgent/) =====\n"
         if log.tell() else f"===== {time.strftime('%Y-%m-%d %H:%M:%S')} | agentcore {' '.join(args)}   (in RagAgent/) =====\n")
    try:
        proc = subprocess.Popen(["agentcore", *args], cwd=PROJECT, text=True, bufsize=1,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)   # both streams, in order
    except FileNotFoundError:
        sys.exit("The `agentcore` command was not found. Install it: npm install -g @aws/agentcore")
    try:
        for line in proc.stdout:
            emit(line)
        code = proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        code = proc.wait()
        emit("\n(interrupted)\n")
    emit(f"===== exit code {code} | took {time.time() - started:.0f}s | log: {log_path.relative_to(COURSE).as_posix()} =====\n")
sys.exit(code)
