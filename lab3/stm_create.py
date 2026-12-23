"""Step 1a: create a short-term memory (no strategies). Run this ONCE."""
from bedrock_agentcore.memory import MemoryClient
from settings import MEMORY_NAME, REGION
from lab_log import COURSE_DIR, log, save_json, start_logging, update_setting

start_logging("stm_create")
client = MemoryClient(region_name=REGION)

# Memory IDs look like <name>-<random suffix>, so a memory with our name already exists if one has an ID starting with it.
existing = [m for m in client.list_memories() if m["id"].startswith(f"{MEMORY_NAME}-")]
if existing:
    mem = existing[0]
    log(f"a memory named '{MEMORY_NAME}' already exists ({mem['id']}, {mem.get('status')}): not creating another, reusing it")
    if len(existing) > 1:
        log(f"  note: {len(existing)} memories match this name; using the first. Delete the extras in Lab 7")
else:
    log(f"creating memory '{MEMORY_NAME}' (no strategies = short-term only). This takes a minute or two...")
    mem = client.create_memory_and_wait(
        name=MEMORY_NAME,
        description="Lab 3 conversation log",
        strategies=[],
    )
path = save_json("memory.json", mem)       # the other scripts read the ID from here
log(f"memory ID     {mem['id']}")
log(f"memory ARN    {mem.get('arn')}")
log(f"status        {mem.get('status')}")
log(f"strategies    {len(mem.get('strategies', []))}  (none: this memory only stores the conversation)")
log(f"saved to {path.relative_to(COURSE_DIR).as_posix()}")
log("recording the memory in settings.py (the other scripts and Lab 7's cleanup use it):")
update_setting(COURSE_DIR / "lab3" / "settings.py", "MEMORY_ID", mem["id"], "lab3/stm_create.py")
update_setting(COURSE_DIR / "lab3" / "settings.py", "MEMORY_ARN", mem.get("arn") or "", "lab3/stm_create.py")
update_setting(COURSE_DIR / "lab-cleanup" / "settings.py", "SHORT_TERM_MEMORY_ID", mem["id"], "lab3/stm_create.py")
