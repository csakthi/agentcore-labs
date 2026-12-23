"""Step 2a: write one conversation into the memory. Extraction then runs in the background."""
from bedrock_agentcore.memory import MemoryClient
from settings import ACTOR_ID, REGION
from lab_log import load_json, log, start_logging

start_logging("ltm_write")
client = MemoryClient(region_name=REGION)
MEM_ID = load_json("memory.json", "Run python lab4/ltm_create.py first.")["id"]
ACTOR, SESSION = ACTOR_ID, "s1"
log(f"memory {MEM_ID}   actor {ACTOR}   session {SESSION}")

messages = [("I manage a rental in Northern Virginia and I prefer answers as short checklists.", "USER"),
            ("Got it. I'll keep answers to short checklists.", "ASSISTANT"),
            ("My lease renewals are due every August.", "USER"),
            ("Noted: renewals in August.", "ASSISTANT")]
event = client.create_event(memory_id=MEM_ID, actor_id=ACTOR, session_id=SESSION, messages=messages)
log(f"wrote 1 event with {len(messages)} messages. Event ID: {event.get('eventId')}")
for text, role in messages:
    print(f"    {role:<9} {text}")
log("extraction now runs in the background (usually a minute or two). Next: python lab4/ltm_retrieve.py")
