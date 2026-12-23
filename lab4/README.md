# Lab 4: Long-term memory with strategies

**Time:** plan on 2 to 3 hours.

**Goal:** remember what matters across sessions without replaying whole conversations. You attach **strategies** to a
memory. After events arrive, AgentCore extracts compact **memory records** in the background and files them in
**namespaces**. The agent then searches those records semantically: RAG over what it has learned about the user.

| Strategy | Extracts | Namespace used here |
|----------|----------|---------------------|
| `semanticMemoryStrategy` | facts stated in conversation | `/facts/{actorId}/` |
| `userPreferenceMemoryStrategy` | likes, dislikes, how the user wants things done | `/preferences/{actorId}/` |
| `summaryMemoryStrategy` | a running summary of each session | `/summaries/{actorId}/{sessionId}/` |

Namespaces must start and end with `/`. Facts and preferences are keyed by actor only, so they follow the user into
new sessions; summaries are keyed by session too. Runs locally, no deployment.

| File | What it is |
|------|------------|
| `ltm_create.py` | Creates the memory `AgentCoreLabLongTermMemory` with all three strategies. If one with that name already exists it **reuses it** instead of failing. Saves the memory's details to `output/memory.json` |
| `ltm_write.py` | Writes one conversation as an event (and logs the event ID) |
| `ltm_retrieve.py` | Polls until extraction finishes, then prints and saves the records. Read-only, safe to rerun |
| `ltm_agent.py` | An agent that retrieves matching records on every turn |
| `settings.py` | Region, memory name, actor ID, `AGENT_ARN` (filled in by Lab 1's `get_runtime_info.py`; Lab 4 talks to Memory directly and doesn't need it yet) and `MEMORY_ID` / `MEMORY_ARN` (filled in by `ltm_create.py` the moment the memory exists; it also records the ID in `lab-cleanup/settings.py` for the cleanup) |
| `lab_log.py` | Small helper the scripts share: writes everything they print to a log file in `output/` |

## Steps

```bash
python lab4/ltm_create.py            # once
python lab4/ltm_write.py             # once (running it again stores duplicate facts)
python lab4/ltm_retrieve.py          # waits for extraction, then prints, takes few mins
python lab4/ltm_agent.py brand-new-session
```

Read the records closely: they're the model's own rewording of what was said. That makes them compact, and it means
extraction can be wrong. Treat them like retrieved chunks, not ground truth.

In `ltm_agent.py`, `top_k` caps how many records come back (default 10) and `relevance_score` is the minimum similarity
to keep (default 0.2).

## Output folder

The scripts create `lab4/output/` and write to it:

| File | What's in it |
|------|--------------|
| `memory.json` | The memory `ltm_create.py` made: **ID**, **ARN**, status and its three strategies with their IDs and namespaces. The other scripts read the ID from here, and lab-cleanup uses it, so keep it until the end |
| `records.json` | What `ltm_retrieve.py` found: each memory record's text, **record ID**, score and namespace. Read it to see how the model reworded what you said, and whether extraction was right |
| `ltm_create.log`, `ltm_write.log` | The creation (ID, ARN, strategies) and the event written (**event ID**, the four messages) |
| `ltm_retrieve.log` | Every polling attempt (records per namespace, so you can see extraction finish) and the records found |
| `ltm_agent.log` | Each chat: memory, actor and session, **your questions**, the answers and the token usage per turn when available |

Logs are **added to**, not overwritten: each run starts with a header line such as
`===== 2026-12-22 20:10:05 | python ltm_retrieve.py =====`, so you keep the history. Errors are written to the log too. The files
contain your AWS account number and resource IDs: they aren't secrets, but don't post them publicly. `lab*/output/`
is in `.gitignore`, so they won't be committed.

## Break it

1. In a brand-new session ask "When should I start my renewal paperwork?" It should know about August without the old conversation being replayed.
2. Contradict an earlier fact ("Actually, renewals moved to June"), wait a minute, run `ltm_retrieve.py`. Does the old fact get updated, or do both remain?
3. Raise `relevance_score` for facts to 0.9. How many records still come back?
4. Compare input tokens for one turn here with Lab 3's 40-turn replay.

## Troubleshooting

Empty results usually mean extraction hasn't finished (wait a minute) or the namespace doesn't match the strategy's
template character for character, including the slashes.

## Checkpoint

- [ ] You can explain the difference between an event and a memory record
- [ ] You know why extraction is asynchronous, and what that means for a fact stated two seconds ago (short-term memory still covers it)
- [ ] You've decided which namespaces your own app needs
