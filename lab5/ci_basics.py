"""Step 1: hello sandbox. State persists between calls inside one Code Interpreter session."""
import time
from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
from settings import REGION
from lab_log import log, save_json, start_logging

start_logging("ci_basics")
ci = CodeInterpreter(REGION)
session_id = ci.start()                      # creates a sandbox session
log(f"sandbox session {session_id}   (interpreter: {ci.identifier})")
runs = []


def indent(text, prefix="      "):
    return "\n".join(prefix + line for line in text.rstrip("\n").split("\n"))


def run(code, why):
    """Send one piece of code to the sandbox and show what went in and what came out."""
    n = len(runs) + 1
    started = time.time()
    print(f"\n--- call {n}: {why}")
    print("    code sent to the sandbox:")
    print(indent(code))
    resp = ci.invoke("executeCode", {"language": "python", "code": code})
    output, is_error = [], False
    for event in resp["stream"]:
        # Tip: print(json.dumps(event["result"], indent=2)) once to see the full shape (error flag, stderr...)
        result = event["result"]
        is_error = is_error or bool(result.get("isError"))
        output += [item["text"] for item in result.get("content", []) if item["type"] == "text"]
    text = "\n".join(output)
    print("    sandbox printed:" if text.strip() else "    sandbox printed: (nothing: the code didn't print anything)")
    if text.strip():
        print(indent(text))
    seconds = time.time() - started
    log(f"    call {n} {'FAILED' if is_error else 'ok'} in {seconds:.1f}s")
    runs.append({"call": n, "why": why, "code": code, "output": text, "is_error": is_error, "seconds": round(seconds, 2)})
    return text


try:
    run("x = 41", "create a variable. Nothing is printed, but the sandbox remembers it")
    answer = run("print(x + 1)", "use that variable in a NEW call. If state persists, this prints 42")
    run("import sys, platform; print(sys.version); print(platform.platform())",
        "look at the machine the code runs on: a managed microVM, not your laptop")

    print("\n=== Result ===")
    print(f"state persisted between calls: {'YES' if answer.strip() == '42' else 'NO (expected 42, got ' + repr(answer.strip()) + ')'}")
    print(f"calls: {len(runs)}   failed: {sum(r['is_error'] for r in runs)}   "
          f"total sandbox time: {sum(r['seconds'] for r in runs):.1f}s")
finally:
    ci.stop()                                # always release the session
    log(f"sandbox session {session_id} stopped")
    save_json("ci_basics_runs.json", {"session_id": session_id, "runs": runs})
