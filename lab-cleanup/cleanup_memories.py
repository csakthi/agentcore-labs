"""Delete the memories you created in Labs 3 and 4. This is permanent. It asks before it deletes anything.
The memory IDs come from lab-cleanup/settings.py (filled in by stm_create.py and ltm_create.py), or from labN/output/memory.json."""
import json
from bedrock_agentcore.memory import MemoryClient
from settings import LONG_TERM_MEMORY_ID, REGION, SHORT_TERM_MEMORY_ID
from lab_log import COURSE_DIR, log, start_logging, update_setting

start_logging("cleanup_memories")
client = MemoryClient(region_name=REGION)

found = {}          # lab -> (memory id, settings name in lab-cleanup, where the ID came from)
for lab, from_settings, name in (("lab3", SHORT_TERM_MEMORY_ID, "SHORT_TERM_MEMORY_ID"),
                                 ("lab4", LONG_TERM_MEMORY_ID, "LONG_TERM_MEMORY_ID")):
    f = COURSE_DIR / lab / "output" / "memory.json"
    if not from_settings.startswith("<"):
        found[lab] = (from_settings, name, f"lab-cleanup/settings.py {name}")
    elif f.exists():
        found[lab] = (json.loads(f.read_text())["id"], name, f"{lab}/output/memory.json")
    else:
        log(f"{lab}: no memory recorded in lab-cleanup/settings.py or {lab}/output/memory.json, so there is no memory to delete here")

if not found:
    raise SystemExit("Nothing to delete.")

log("memories found:")
for lab, (mem_id, _, source) in found.items():
    print(f"    {lab}: {mem_id}   (from {source})")
answer = input("Delete these memories? Type 'yes' to confirm: ").strip().lower()
log(f"you answered: {answer!r}")
if answer != "yes":
    raise SystemExit("Cancelled. Nothing was deleted.")

for lab, (mem_id, name, _) in found.items():
    log(f"deleting {mem_id} ...")
    client.delete_memory(memory_id=mem_id)
    log(f"deleted {mem_id}")
    f = COURSE_DIR / lab / "output" / "memory.json"
    if f.exists():
        f.unlink()
        log(f"removed {f.relative_to(COURSE_DIR).as_posix()}")
    # put the placeholders back, so no settings.py points at a memory that no longer exists
    script = "stm_create.py" if lab == "lab3" else "ltm_create.py"
    update_setting(COURSE_DIR / "lab-cleanup" / "settings.py", name, f"<set by {lab}/{script}>", "lab-cleanup/cleanup_memories.py")
    update_setting(COURSE_DIR / lab / "settings.py", "MEMORY_ID", f"<set by {lab}/{script}>", "lab-cleanup/cleanup_memories.py")
    update_setting(COURSE_DIR / lab / "settings.py", "MEMORY_ARN", f"<set by {lab}/{script}>", "lab-cleanup/cleanup_memories.py")
log("done. Run python lab-cleanup/check_cleanup.py to see whether anything else is left.")
