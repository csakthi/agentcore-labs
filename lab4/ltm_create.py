"""Step 1: create a memory with all three long-term strategies. Run this ONCE (takes a few minutes)."""
from bedrock_agentcore.memory import MemoryClient
from settings import MEMORY_NAME, REGION
from lab_log import COURSE_DIR, log, save_json, start_logging, update_setting

start_logging("ltm_create")
client = MemoryClient(region_name=REGION)

# Memory IDs look like <name>-<random suffix>, so a memory with our name already exists if one has an ID starting with it.
existing = [m for m in client.list_memories() if m["id"].startswith(f"{MEMORY_NAME}-")]
if existing:
    mem = existing[0]
    log(f"a memory named '{MEMORY_NAME}' already exists ({mem['id']}, {mem.get('status')}): not creating another, reusing it")
    if len(existing) > 1:
        log(f"  note: {len(existing)} memories match this name; using the first. Delete the extras in Lab 7")
else:
    log(f"creating memory '{MEMORY_NAME}' with three strategies. This takes a few minutes...")
    mem = client.create_memory_and_wait(
        name=MEMORY_NAME,
        description="Lab 4 long-term memory",
        strategies=[
            {"summaryMemoryStrategy": {"name": "SessionSummarizer",
                "namespaceTemplates": ["/summaries/{actorId}/{sessionId}/"]}},
            {"userPreferenceMemoryStrategy": {"name": "PreferenceLearner",
                "namespaceTemplates": ["/preferences/{actorId}/"]}},
            {"semanticMemoryStrategy": {"name": "FactExtractor",
                "namespaceTemplates": ["/facts/{actorId}/"]}},
        ],
    )
strategies = mem.get("strategies") or client.get_memory_strategies(mem["id"])
save_json("memory.json", {**mem, "strategies": strategies})     # the other scripts read the ID from here
log(f"memory ID     {mem['id']}")
log(f"memory ARN    {mem.get('arn')}")
log(f"status        {mem.get('status')}")
for s in strategies:
    log(f"strategy      {s.get('name')}  type {s.get('type') or s.get('memoryStrategyType')}  "
        f"id {s.get('strategyId') or s.get('memoryStrategyId')}  namespaces {s.get('namespaces') or s.get('namespaceTemplates')}")
log(f"saved to {(COURSE_DIR / 'lab4' / 'output' / 'memory.json').relative_to(COURSE_DIR).as_posix()}")
log("recording the memory in settings.py (the other scripts and Lab 7's cleanup use it):")
update_setting(COURSE_DIR / "lab4" / "settings.py", "MEMORY_ID", mem["id"], "lab4/ltm_create.py")
update_setting(COURSE_DIR / "lab4" / "settings.py", "MEMORY_ARN", mem.get("arn") or "", "lab4/ltm_create.py")
update_setting(COURSE_DIR / "lab-cleanup" / "settings.py", "LONG_TERM_MEMORY_ID", mem["id"], "lab4/ltm_create.py")
