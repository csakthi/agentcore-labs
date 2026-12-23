"""Step 3: give a Strands agent the sandbox as a tool, then ask it questions in a loop. Enter on an empty line quits."""
import json, time
from strands import Agent, tool
from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
from strands.models import BedrockModel
from settings import CHAT_MODEL_ID, REGION
from lab_log import log, save_json, start_logging

start_logging("ci_agent_tool")
if CHAT_MODEL_ID.startswith("<"):
    raise SystemExit("Set CHAT_MODEL_ID in lab5/settings.py (or run python lab1/get_runtime_info.py after Lab 1 to fill it in).")
ci = CodeInterpreter(REGION)
session_id = ci.start()
log(f"sandbox session {session_id}   (interpreter: {ci.identifier})")
tool_calls = []


@tool
def execute_python(code: str) -> str:
    """Run Python in a sandbox and return stdout and stderr. Variables and files
    persist between calls. pandas is available. Always print() the results you need."""
    started = time.time()
    log("the model wrote this code and asked the sandbox to run it:")
    print("    " + code.strip().replace("\n", "\n    "))
    resp = ci.invoke("executeCode", {"language": "python", "code": code})
    results = [e["result"] for e in resp["stream"]]
    out = json.dumps(results)
    log(f"sandbox answered in {time.time() - started:.1f}s (error flag: {any(r.get('isError') for r in results)}): {out[:300]}")
    tool_calls.append({"code": code, "results": results})
    return out


try:
    agent = Agent(model=BedrockModel(model_id=CHAT_MODEL_ID, region_name=REGION),
                  tools=[execute_python], callback_handler=None,
                  system_prompt="For any calculation, write and run Python. Never do arithmetic in your head.")
    log("ask a question that needs calculation. Press Enter on an empty line to quit.")
    log("the same agent and the same sandbox session are used for every question, so follow-ups can build on earlier answers")
    while (question := input("\nQ: ").strip()):
        log(f"question: {question}")
        calls_before = len(tool_calls)
        answer = agent(question)
        print(f"\nA: {answer}")
        log(f"the agent used the sandbox {len(tool_calls) - calls_before} time(s) for this question "
            f"({len(tool_calls)} in this session)")
finally:
    ci.stop()                                # always release the session
    log(f"sandbox session {session_id} stopped")
    save_json("ci_agent_tool_calls.json", {"session_id": session_id, "tool_calls": tool_calls})
