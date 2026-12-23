# Lab 6: One deployed agent with memory and a code tool

**Time:** plan on 2 to 3 hours.

**Goal:** combine everything. **One Runtime session ID drives all three "sessions"**: the microVM, the Memory
conversation and the Code Interpreter sandbox. The caller sends a `user_id`, which becomes the Memory actor.

| File | What it is |
|------|------------|
| `main.py` | The combined agent: knowledge base search + `execute_python` sandbox tool + short- and long-term memory |
| `settings.py` | Region, knowledge base ID, model ID, and your deployed agent's `AGENT_ARN` and `AGENT_MEMORY_ID`. All are filled in for you by Labs 0 and 1 (`get_runtime_info.py`), so you normally don't edit anything; check them before you deploy |
| `invoke.py` | Calls the deployed agent, sending `prompt` and `user_id`, and logs the details of each call |
| `e2e_test.py` | The end-to-end test from Step 4 |
| `lab_log.py` | Small helper the scripts share: writes everything they print to a log file in `output/` |

## Step 1: give the project's memory the Lab 4 strategies

`main.py` retrieves from `/preferences/{actorId}/` and `/facts/{actorId}/`, so the memory your Runtime uses must have
those strategies. The project's memory is the `memories` entry in `RagAgent/agentcore/agentcore.json` (open
`RagAgent/app/agent/memory/session.py` to see how its ID reaches the Runtime: the environment variable
`MEMORY_AGENTMEMORY_ID`). Replace its `strategies` with:

```json
"strategies": [
  { "type": "SEMANTIC",        "namespaceTemplates": ["/facts/{actorId}/"] },
  { "type": "USER_PREFERENCE", "namespaceTemplates": ["/preferences/{actorId}/"] },
  { "type": "SUMMARIZATION",   "namespaceTemplates": ["/summaries/{actorId}/{sessionId}/"] }
]
```

If `agentcore deploy` complains that it can't change the existing memory's strategies, run `agentcore add memory` (from inside `RagAgent`, it may ask questions, so run it directly) to create a new memory with them instead. Don't skip this: with mismatched namespaces nothing
fails, the agent just never finds a long-term record.

## Step 2: deploy

```bash
cp lab6/main.py lab6/settings.py RagAgent/app/agent/
python common/run_cli.py lab6 deploy       # from the agentcore-labs folder; the output is also saved to lab6/output/deploy.log
```

> **Why `common/run_cli.py` and not `agentcore deploy` directly?** It runs the same command inside `RagAgent/` and keeps a copy of
> everything it prints in `lab6/output/<command>.log`, with a timestamp and the exit code. A plain `agentcore deploy > file`
> would save **nothing**: the CLI prints its progress to stderr, which `>` doesn't capture. `common/run_cli.py` captures both.
> Use it for every `agentcore` command in this lab (except `agentcore dev`, which is interactive).

## Step 3: permissions (the real lesson)

The Runtime role is a new identity, and it has none of the permissions this agent needs. Expect **three** denials, one
for each service the agent calls:

| What failed | The denied action | Lab |
|-------------|-------------------|-----|
| Searching the documents | `bedrock:Retrieve` on your knowledge base | 1 |
| Reading the agent's memory | `bedrock-agentcore:RetrieveMemoryRecords` (and the event actions that go with it) on the memory | 6 |
| Starting the sandbox | `bedrock-agentcore:StartCodeInterpreterSession` on `aws.codeinterpreter.v1` | 6 |

Call the agent and find the denials. The log is long JSON, so filter it:

```bash
python common/run_cli.py lab6 logs runtime --since 10m --query AccessDenied
```

Read each `AccessDeniedException`: it names the **role**, the **action** and often the **resource**. Grant exactly that, in
`RagAgent/agentcore/cdk/lib/cdk-stack.ts` using `this.application.runtime('<name>').grant([...actions], [...resources])`,
deploy, and call the agent again. Repeat until it works. Reading the denial, then granting the least needed, is the habit to build.

Some denials come after a first success: a memory denial is silent (the agent just doesn't remember anything), and the
sandbox is only started when the model decides to run code. Ask a question that needs each service.

<details>
<summary>Stuck? The grants that fix all three (try it yourself first)</summary>

```ts
this.application.runtime('agent').grant(
  ['bedrock:Retrieve'],
  [`arn:aws:bedrock:${this.region}:${this.account}:knowledge-base/<your knowledge base ID>`],
);

this.application.runtime('agent').grant(
  ['bedrock-agentcore:CreateEvent', 'bedrock-agentcore:GetEvent', 'bedrock-agentcore:ListEvents',
   'bedrock-agentcore:ListSessions', 'bedrock-agentcore:ListActors', 'bedrock-agentcore:RetrieveMemoryRecords',
   'bedrock-agentcore:ListMemoryRecords', 'bedrock-agentcore:GetMemoryRecord'],
  [`arn:aws:bedrock-agentcore:${this.region}:${this.account}:memory/RagAgent_default_agentMemory-*`],
);

this.application.runtime('agent').grant(
  ['bedrock-agentcore:StartCodeInterpreterSession', 'bedrock-agentcore:InvokeCodeInterpreter',
   'bedrock-agentcore:GetCodeInterpreterSession', 'bedrock-agentcore:StopCodeInterpreterSession'],
  [`arn:aws:bedrock-agentcore:${this.region}:aws:code-interpreter/aws.codeinterpreter.v1`],
);
```

The memory ARN ends in `-*` because AWS adds a random suffix to the memory ID. Replace the name before the suffix if yours
differs (see `AGENT_MEMORY_ID` in `lab6/settings.py`).
</details>

## Step 4: the end-to-end test

```bash
python lab1/get_runtime_info.py     # saves the ARN to lab1/output/runtime.json (rerun after redeploying)
python lab6/e2e_test.py
```

1. Session A: "I prefer answers as short checklists. My loan balance is $318,400 at 6.1% with 312 payments left."
2. Session A: "How much interest would I save by paying an extra $500 a month?" Should run Python and answer as a checklist.
3. After a wait, session B (a new UUID): "Remind me what my loan balance is, and what does the servicing guide say about applying extra principal payments?" It should recall the balance from long-term memory, search the knowledge base, and still answer as a checklist.

**Why a sandbox per session:** the Runtime microVM already belongs to one session, so keeping the sandbox in a
module-level dict means it lasts exactly as long as the conversation. Variables defined in turn 1 are still there in turn 3.

## Output folder

`invoke.py` and `e2e_test.py` create `lab6/output/` and write to it. They find the agent's ARN from
`lab1/output/runtime.json` (or from `AGENT_ARN` if you set it) and log where it came from.

| File | What's in it |
|------|--------------|
| `e2e_test.log` | The whole test: the user, **session A and session B IDs**, and for each of the three calls the HTTP status, **trace ID**, how long it took and the answer |
| `e2e_result.json` | The three answers saved in one place, with both session IDs, so you can compare session B's answer with what session A taught it |
| `calls.jsonl` | One line per call: time, user, session, trace ID, seconds, prompt and full response |
| `invoke.log` | Single calls made with `invoke.py` |

The **trace IDs** are what you use to find each call in `python common/run_cli.py lab6 traces runtime list`. The checkpoint asks you to confirm
that turn 2 used Code Interpreter; start with that call's trace ID.

Logs are **added to**, not overwritten: each run starts with a header line such as
`===== 2026-12-22 20:10:05 | python e2e_test.py =====`, so you keep the history. Errors are written to the log too. The files
contain your AWS account number and resource IDs: they aren't secrets, but don't post them publicly. `lab*/output/`
is in `.gitignore`, so they won't be committed.

**Logs of the `agentcore` commands.** `python common/run_cli.py lab6 <command>` saves what the command printed to
`lab6/output/<command>.log` (`deploy.log`, `logs.log`, `traces.log`, ...), appended run after run with a timestamp, the command
and its exit code. See the note in Step 2 for why a plain `>` doesn't work.

(Not for `agentcore dev`, which is interactive: run that one directly.)

## Checkpoint

- [ ] Turn 2 used Code Interpreter (confirm in `python common/run_cli.py lab6 traces runtime list`)
- [ ] Session B knew facts from session A without replaying session A
- [ ] You can trace one request through all three services in the logs
