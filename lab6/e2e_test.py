"""Step 4: the end-to-end test. Session A teaches the agent, session B (a new session) must remember.
Everything is logged to lab6/output/ (e2e_test.log, calls.jsonl) and the answers are saved in e2e_result.json."""
import time, uuid
from invoke import call
from lab_log import COURSE_DIR, log, save_json, start_logging

start_logging("e2e_test")
USER = "student"
A, B = str(uuid.uuid4()), str(uuid.uuid4())
log(f"user {USER}   session A {A}   session B {B}")
answers = {}

log("--- Session A, turn 1: tell it things")
answers["A1"] = call("I prefer answers as short checklists. My loan balance is $318,400 at 6.1% "
                     "with 312 payments left.", A, USER)
print(answers["A1"]["answer"])

log("--- Session A, turn 2: needs Code Interpreter")
answers["A2"] = call("How much interest would I save by paying an extra $500 a month?", A, USER)
print(answers["A2"]["answer"])

log("waiting 90s for long-term extraction...")
time.sleep(90)

log("--- Session B (new session): must recall from long-term memory + search the knowledge base")
answers["B1"] = call("Remind me what my loan balance is, and what does the servicing guide say "
                     "about applying extra principal payments?", B, USER)
print(answers["B1"]["answer"])

path = save_json("e2e_result.json", {"user": USER, "session_a": A, "session_b": B, "answers": answers})
log(f"saved the answers to {path.relative_to(COURSE_DIR).as_posix()}")
log("now check the traces: (cd RagAgent && agentcore traces runtime list --since 30m)")
