"""Step 1b: write events by hand, then read the last turns back. Needs stm_create.py first."""
from bedrock_agentcore.memory import MemoryClient
from settings import ACTOR_ID, MEMORY_NAME, REGION
from lab_log import load_json, log, start_logging

start_logging("stm_basics")
client = MemoryClient(region_name=REGION)
MEM_ID = load_json("memory.json", "Run python lab3/stm_create.py first.")["id"]
ACTOR, SESSION = ACTOR_ID, "loan-questions-1"
log(f"memory {MEM_ID}   actor {ACTOR}   session {SESSION}")

event = client.create_event(
    memory_id=MEM_ID, actor_id=ACTOR, session_id=SESSION,
    messages=[("What is a notice of error?", "USER"),
              ("It's a written complaint that a servicer made a mistake...", "ASSISTANT")],
)
log(f"wrote 1 event with 2 messages. Event ID: {event.get('eventId')}")

turns = client.get_last_k_turns(memory_id=MEM_ID, actor_id=ACTOR, session_id=SESSION, k=5)
log(f"read back {len(turns)} turn(s) (every run adds another event, so this grows):")
for turn in turns:
    for msg in turn:
        print(" ", msg["role"], "->", msg["content"]["text"][:60])
