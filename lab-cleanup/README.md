# Lab cleanup: leave nothing billing

**Time:** plan on 30 to 45 minutes. Do it when you finish the course (after [Lab 7](../lab7/README.md)).

**Goal:** delete everything the labs created in your AWS account, and prove nothing is left.

| File | What it is |
|------|------------|
| `check_cleanup.py` | **Read-only.** Lists what is still in your AWS account from the labs: runtimes, memories, knowledge bases, buckets, roles and stacks, with their IDs and ARNs |
| `cleanup_memories.py` | Deletes the memories you created in Labs 3 and 4 (asks first). It takes their IDs from `SHORT_TERM_MEMORY_ID` / `LONG_TERM_MEMORY_ID` in `lab-cleanup/settings.py` (or `lab3` / `lab4` `output/memory.json`), and afterwards puts the placeholders back in the settings files |
| `settings.py` | Region and the two memory IDs. `stm_create.py` (Lab 3) and `ltm_create.py` (Lab 4) filled the IDs in for you |
| `lab_log.py` | Small helper the scripts share: writes everything they print to a log file in `output/` |

Some resources bill while they exist (the knowledge base's vector store, for one), and a forgotten Runtime, memory or
sandbox keeps costing you. Don't skip this.

## Steps

Run these from the `agentcore-labs` folder, in this order:

```bash
python lab-cleanup/check_cleanup.py       # 1. read-only: what exists now? (the "before" picture)
python common/run_cli.py lab-cleanup remove all --yes
python common/run_cli.py lab-cleanup deploy --yes   # 2. deploying the empty project tears down the stack
python lab-cleanup/cleanup_memories.py    # 3. deletes the Lab 3 and Lab 4 memories (asks first)
python lab0/delete_kb.py                  # 4. deletes the knowledge base, its bucket and its role (asks first)
python lab-cleanup/check_cleanup.py       # 5. read-only: lists anything still left (the "after" picture)
```

- `check_cleanup.py` lists everything that matches, including things that predate the course or that you want to keep.
  Don't delete anything you don't recognise as part of the labs.
- `delete_kb.py` works if you made the knowledge base with `create_kb.py`. If you made it in the console (Lab 0, Option B),
  delete the knowledge base and its bucket there.
- The "after" run of `check_cleanup.py` should find nothing from the labs. Also check the AgentCore console for anything left over.
- When you're completely finished with the course, also delete the access key you created in the README's "Start here"
  (IAM → your user → Security credentials).

## Output folder

The scripts create `lab-cleanup/output/` and write to it:

| File | What's in it |
|------|--------------|
| `check_cleanup.log` | The inventory: every AgentCore runtime, memory and custom Code Interpreter, knowledge base, `agentcore-lab-kb-` bucket, `AgentCore...` IAM role and `AgentCore-` CloudFormation stack in your account, each with its status and ID or ARN, and a total |
| `leftovers.json` | The same inventory as data. Run `check_cleanup.py` before and after cleaning up and compare |
| `cleanup_memories.log` | Which memories it found (ID and ARN), your `yes` or `no` answer and each deletion |
| `file_updates.log` | The settings it reset after deleting the memories |
| `remove.log`, `deploy.log` | What the `agentcore` teardown commands printed (saved by `common/run_cli.py`) |

Logs are **added to**, not overwritten: each run starts with a header line such as
`===== 2026-12-22 20:10:05 | python check_cleanup.py =====`, so you keep the history. Errors are written to the log too. The files
contain your AWS account number and resource IDs: they aren't secrets, but don't post them publicly. `lab*/output/`
is in `.gitignore`, so they won't be committed.

## Checkpoint

- [ ] The "after" run of `check_cleanup.py` lists nothing from the labs
- [ ] The knowledge base, its bucket and role, the memories and the `RagAgent` stack are gone
- [ ] You deleted your IAM access key
