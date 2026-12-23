# Lab 3: Short-term memory, the conversation log

**Time:** plan on 2 to 3 hours.

**Goal:** give the agent a conversation history that survives restarts, by storing it as **events** in AgentCore Memory.
Every turn is written as an event filed under an **actor** (who it's about, usually a user ID) and a **session**
(which conversation). Nothing is summarized or extracted yet; that's Lab 4.

This lab runs on your laptop with the SDK so you can see each API call. No deployment.

| File | What it is |
|------|------------|
| `settings.py` | Region, memory name, actor ID, `AGENT_ARN` (filled in by Lab 1's `get_runtime_info.py`; Lab 3 talks to Memory directly and doesn't need it yet) and `MEMORY_ID` / `MEMORY_ARN` (filled in by `stm_create.py` the moment the memory exists; it also records the ID in `lab-cleanup/settings.py` for the cleanup) |
| `stm_create.py` | Creates the memory `AgentCoreLabShortTermMemory` (no strategies = short-term only). If a memory with that name already exists it **reuses it** instead of failing. Safe to run twice; saves the memory's details to `output/memory.json` |
| `stm_basics.py` | Writes events by hand (and logs the event ID), then reads the last turns back |
| `stm_agent.py` | A Strands agent that stores and reloads its conversation automatically |
| `lab_log.py` | Small helper the scripts share: writes everything they print to a log file in `output/` |

## Steps

```bash
python lab3/stm_create.py            # once. Takes a minute or two
python lab3/stm_basics.py            # events in, recent turns out
python lab3/stm_agent.py chat-a      # chat; press Enter on an empty line to quit
python lab3/stm_agent.py chat-a      # run it AGAIN with the same name: it reloads the earlier messages
```

**See the stored messages being used.** Memory only proves itself when a *new process* uses what an earlier one stored.

1. In the **first** run of `chat-a`, tell the agent a few things it can refer back to, for example:
   - `My name is Alex and I'm comparing two loan servicers.`
   - `The first one is called Northwind and charges a 0.5% fee. The second is called Contoso and charges 0.3%.`
   - `I care most about low fees.`

   Then press Enter on an empty line to quit. (The `with` block flushes the messages to memory as it closes.)
2. Run `python lab3/stm_agent.py chat-a` again. The log line says **"agent started with N earlier message(s) loaded from
   memory"**: those are the messages you stored. The process is new and its own memory is empty, so everything the agent
   knows now came from AgentCore Memory. Ask questions that only make sense with the earlier context:
   - `What is my name?`
   - `Which of the two servicers is cheaper?`
   - `Which one should I pick, given what I told you I care about?`
   - `Summarize everything I've told you so far in two sentences.`
3. **Compare with a new session name:** run `python lab3/stm_agent.py chat-b` and ask `What is my name?`. It starts with 0
   messages and doesn't know. The session name is the thread of memory you pick up, so `chat-a` and `chat-b` are
   separate conversations of the same user.
4. Then go back to `chat-a`: the earlier conversation is still there, now including what you said in the second run.

Each run of `stm_agent.py` is a new Python process with no memory of its own. A correct answer to "What is my name?" can
only come from the stored messages. This is the same short-term memory you'll later plug into the deployed agent.

`stm_basics.py` is the lowest level: two calls (`create_event`, `get_last_k_turns`) are enough to build chat history
for any framework. `stm_agent.py` lets Strands' session manager do it. The `with` block matters: if you set
`batch_size` above 1, messages are buffered and anything still in the buffer is lost unless the block exits.

## Output folder

The scripts create `lab3/output/` and write to it:

| File | What's in it |
|------|--------------|
| `memory.json` | The memory `stm_create.py` made: **ID**, **ARN**, name, status and region. The other scripts read the ID from here. lab-cleanup uses it to know what to delete, so keep it until the end |
| `stm_create.log` | The creation: memory ID, ARN, status |
| `stm_basics.log` | The memory, actor and session used, the **event ID** written, and the turns read back |
| `stm_agent.log` | Each chat: the memory, actor and session, how many earlier messages were loaded from memory, **your questions** and the agent's answers |

Seeing "N earlier message(s) loaded from memory" in `stm_agent.log` is the proof that memory works: it's 0 for a new session
and grows for a session you come back to.

Logs are **added to**, not overwritten: each run starts with a header line such as
`===== 2026-12-22 20:10:05 | python stm_agent.py =====`, so you keep the history. Errors are written to the log too. The files
contain your AWS account number and resource IDs: they aren't secrets, but don't post them publicly. `lab*/output/`
is in `.gitignore`, so they won't be committed.

## Break it

1. `python lab3/stm_agent.py chat-a`, tell it your favourite golf club, quit. Run `chat-a` again and ask what your favourite club is. It remembers.
2. Run `python lab3/stm_agent.py chat-b` and ask the same question. It doesn't know: short-term memory is scoped to one session.
3. Run `stm_basics.py`'s `get_last_k_turns` against `chat-a` (change the session ID). You'll see exactly what the session manager stored.
4. Have a 40-turn conversation. Every reload sends the whole history to the model. What does that do to cost and latency? Lab 4 fixes this.

## Checkpoint

- [ ] You can explain the actor / session / event model
- [ ] Restarting the process no longer loses the conversation
- [ ] You've seen a new session start blank, and you know why
