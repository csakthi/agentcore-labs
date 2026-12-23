"""Step 2b: wait for extraction, then print what the memory learned about the user.
Safe to run as many times as you like: it only reads."""
import time
from bedrock_agentcore.memory import MemoryClient
from settings import ACTOR_ID, REGION
from lab_log import COURSE_DIR, load_json, log, save_json, start_logging

start_logging("ltm_retrieve")
client = MemoryClient(region_name=REGION)
MEM_ID = load_json("memory.json", "Run python lab4/ltm_create.py first.")["id"]

NAMESPACES = [f"/preferences/{ACTOR_ID}/", f"/facts/{ACTOR_ID}/", f"/summaries/{ACTOR_ID}/s1/"]
QUERY = "what do I know about this user"
log(f"memory {MEM_ID}   query {QUERY!r}")


def fetch():
    return {ns: client.retrieve_memories(memory_id=MEM_ID, namespace=ns, query=QUERY)
            for ns in NAMESPACES}


# Extraction runs asynchronously, so poll every 10s (up to 5 minutes) until every namespace has records.
deadline = time.time() + 300
attempt = 0
while True:
    attempt += 1
    results = fetch()
    counts = {ns: len(recs) for ns, recs in results.items()}
    log(f"attempt {attempt}: records per namespace {counts}")
    missing = [ns for ns, recs in results.items() if not recs]
    if not missing or time.time() > deadline:
        break
    log(f"still empty: {missing}. Waiting 10s...")
    time.sleep(10)

saved = {}
for ns, recs in results.items():
    print("\n", ns, f"({len(recs)} record(s))")
    saved[ns] = []
    for rec in recs:
        score = rec.get("score")
        print(f"  - {rec['content']['text']}")
        print(f"      record {rec.get('memoryRecordId')}" + (f"   score {score:.2f}" if isinstance(score, (int, float)) else ""))
        saved[ns].append(rec)
path = save_json("records.json", saved)
log(f"saved the records to {path.relative_to(COURSE_DIR).as_posix()}")
