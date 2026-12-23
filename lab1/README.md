# Lab 1: Deploy your RAG agent to Runtime

**Time:** plan on 2 to 3 hours.

**Goal:** turn a Strands agent into an HTTP service that AgentCore hosts: test it locally, deploy it, call it.
Runtime doesn't care what's inside your agent. It needs an entrypoint that takes a JSON payload and returns a response.

| File | What it is |
|------|------------|
| `main.py` | The agent. `@app.entrypoint` is the function Runtime calls. `search_documents` queries your knowledge base |
| `settings.py` | **Edit this first:** your region, knowledge base ID and chat model ID. (If you ran Lab 0's `create_kb.py`, the knowledge base ID is already filled in) |
| `get_runtime_info.py` | Run after deploying: finds your agent and saves its ARN, ID, version, execution role and log group, and **fills in the `settings.py` of the later labs** (ARN, memory ID, your chat model and knowledge base: see the table in the main README) |
| `lab_log.py` | Small helper the scripts share: writes everything they print to a log file in `output/` |

**Before you start:** complete [Lab 0](../lab0/README.md). You need your knowledge base ID for `settings.py`.

## What this agent does

It is a **RAG agent** (retrieval-augmented generation): it answers questions about *your documents* instead of from what
the model memorised. One question goes through four stages:

```
your question -> Runtime -> entrypoint -> Strands Agent (the chat model) ---- decides to call the tool
                                                  |                                    |
                                                  |                       search_documents(query)
                                                  |                                    |
                                                  |                  Bedrock Knowledge Base  (Retrieve API)
                                                  |                                    |
                                                  | <-------- the 5 best passages, each tagged with its file name
                                                  v
                          answer written only from those passages, with the source in [brackets]
```

**The tool: `search_documents`.** This is the part to study. A tool is a plain Python function with the `@tool` decorator.
Strands shows the model the function's **name, arguments and docstring**, and the model decides *by itself* whether to call
it and with what query. The docstring is therefore a prompt: "Reword the query and search again if needed" is why the agent
retries with different words when the first search is weak.

Inside the tool:
- It calls the Bedrock **`Retrieve`** API (`bedrock-agent-runtime`, `kb.retrieve(...)`) on your knowledge base `KB_ID`, asking for the
  `numberOfResults: 5` best passages. `Retrieve` only *searches*: it returns passages and a relevance score, and no
  model writes an answer. (Its sibling `RetrieveAndGenerate` does both, but then you lose control of the prompt.)
- Each result holds the passage text (`content.text`) and where it came from (`location.s3Location.uri`). The tool
  keeps just the file name and returns `[file name]` followed by the passage, so the model can cite it.
- `_retrieve` tries `vectorSearchConfiguration` (a standard knowledge base), and if Bedrock says that's the wrong type, tries
  `managedSearchConfiguration` (the managed kind that Lab 0 creates). It remembers which one worked.

**The system prompt** keeps the agent honest: *answer only from the document library, always search first, cite sources
in brackets, and say you don't know if the search doesn't turn up the answer.* Together with the tool, that is what makes
the "weather" question fail politely instead of inventing something.

**The Runtime parts.** `BedrockAgentCoreApp()` creates the HTTP service, and `@app.entrypoint` marks `invoke(payload, context)`
as the function Runtime calls for each request. `payload` is the JSON you send (`{"prompt": "..."}`), and `context.session_id`
is the session Runtime assigned. A new `Agent` is created per request, so this agent has **no memory between calls**.
Labs 3 and 4 fix that.

**Try this.** Open `main.py` and, while running locally (step 3), change the docstring of `search_documents` or
`numberOfResults`, then ask the same question again. Watch in the Inspector how the number of passages and the wording
of the tool call change the answer.

## Steps

1. **Make sure the project exists.** You created it in the README's "Start here". Skip this if the `RagAgent` folder is
   already inside `agentcore-labs`; otherwise, from `agentcore-labs`, run:
   ```bash
   agentcore create --name RagAgent --template agent-python-strands
   ```
   Spend 10 minutes reading `RagAgent/app/agent/main.py`, `model/load.py`, `memory/session.py` and
   `RagAgent/agentcore/agentcore.json` before changing anything.
2. **Edit `lab1/settings.py`** (set `CHAT_MODEL_ID`; `us.amazon.ergo-1.0` is a cheaper option that works), then copy
   the agent into the project (from `agentcore-labs`):
   ```bash
   cp lab1/main.py lab1/settings.py RagAgent/app/agent/
   ```
   Make sure `boto3` is in the dependencies in `RagAgent/app/agent/pyproject.toml`.
3. **Test locally** before you deploy anything:
   ```bash
   cd RagAgent
   agentcore dev --mode browser
   ```
   This runs your `main.py` on your own machine and opens the **Agent Inspector** in your browser **automatically**. If
   it doesn't open, copy the address the command prints into your browser. Leave the terminal running while you test; stop
   it with `Ctrl+C`, then `cd ..` to go back to `agentcore-labs`.

   - **Chat with the agent.** Type a prompt in the Inspector and check that the answer looks right and cites the file, in
     brackets. Ask at least three questions. If you don't have a golden set of your own, try these on the Servicing Guide:
     1. "What triggers a notice of error?"
     2. "What is the servicing defect remedies framework?"
     3. "How does Fannie Mae notify servicers of changes to servicing policies?"

     Then ask one the document can't answer, such as "What is the weather today?". The agent should say it doesn't know
     instead of making something up.
   - **Make a change and see it.** The local server reloads when you save a file, so you can edit the system prompt in
     `RagAgent/app/agent/main.py`, ask again, and see the new behaviour right away. (Remember to put your own version back,
     or copy the lab's `main.py` again.)
   - **Explore the Inspector (recommended).** Open the **timeline view**, the **traces** and anything else you find in it,
     and click through one of your questions. You'll see what happens under the hood: the model call, the agent deciding to
     use `search_documents`, the knowledge base lookup, and the final answer. Don't worry about understanding every detail
     now. This is just to get familiar with where to look; we'll come back to it in later labs (Lab 7 digs into logs and traces).
   - **If it doesn't work locally, fix it now.** An error here is much easier to debug than one in a deployed agent. Typical
     causes: a wrong `KB_ID` or `CHAT_MODEL_ID` in `settings.py`, or a model your account can't use yet (enable it in the
     Bedrock console). If the port is busy, another local agent is running; stop it or use `agentcore dev --port 8081`.
   - **Why it works here:** locally the agent runs with *your* AWS credentials. Once it's deployed (next step), it runs as its
     own IAM role, which is why the first deployed call is expected to fail.
4. **Deploy and call it:**
   Run these from the `agentcore-labs` folder, using `common/run_cli.py` (see the note below):
   ```bash
   python common/run_cli.py lab1 build
   python common/run_cli.py lab1 deploy      # first run bootstraps CDK and takes a few minutes
   python common/run_cli.py lab1 status      # note the Runtime ARN
   python lab1/get_runtime_info.py    # saves the ARN and other details to lab1/output/ (Labs 2 and 6 use them)
   python common/run_cli.py lab1 invoke --runtime agent --payload '{"prompt":"What triggers a notice of error?"}'
   ```
   (`--runtime` is the runtime `name` in `RagAgent/agentcore/agentcore.json`.)

   > **Why `common/run_cli.py` instead of typing `agentcore ...` directly?** It runs the very same `agentcore` command (inside
   > `RagAgent/` for you) and also keeps a copy of everything it prints in `lab1/output/<command>.log`
   > (`build.log`, `deploy.log`, ...), each run with a timestamp and exit code. A deploy prints a lot, then the window
   > scrolls away, and the log is what you look at when something fails or you want to compare two deploys.
   > You can't do this with a plain `agentcore deploy > deploy.log`: the CLI prints its progress to the *error* stream
   > (stderr), which `>` doesn't capture, so you'd get an **empty file**. `common/run_cli.py` captures both streams, in order,
   > and creates the `output/` folder if it's missing. Type `agentcore ...` directly whenever you don't need a log.

## Expected: the first call fails

You'll probably get `AccessDeniedException` on `bedrock:Retrieve`. That's the lesson: the deployed agent runs as its
own **IAM execution role**, not as you. Give that role the permission **in code**, so the next deploy keeps it. In
`RagAgent/agentcore/cdk/lib/cdk-stack.ts`, after the line that creates `this.application`:

```ts
this.application.runtime('agent').grant(
  ['bedrock:Retrieve'],
  [`arn:aws:bedrock:${this.region}:${this.account}:knowledge-base/<your knowledge base ID>`],
);
```

Then `python common/run_cli.py lab1 deploy` and invoke again.

To see the denial yourself first, filter the runtime log (it is long JSON, so search for the error):

```bash
python common/run_cli.py lab1 logs runtime --since 10m --query AccessDenied
```

It names the **role**, the **action** (`bedrock:Retrieve`) and the **resource** (your knowledge base). That is everything you
need to write the grant. In [Lab 6](../lab6/README.md#step-3-permissions-the-real-lesson) the agent also uses Memory and Code Interpreter,
and you will repeat this for their actions; the grants you add now stay in `cdk-stack.ts`.

> **Search config note:** a standard knowledge base uses `vectorSearchConfiguration`, a managed one uses
> `managedSearchConfiguration`. `main.py` tries one and falls back to the other, so it works with either.

## Output folder

`get_runtime_info.py` creates `lab1/output/` and puts these in it:

| File | What's in it |
|------|--------------|
| `runtime.json` | Your deployed agent's details: **ARN**, ID, status, version, **execution role ARN** (the IAM role you grant permissions to below), log group, endpoints and the names (never values) of its environment variables. **Labs 2 and 6 read the ARN from here**, so you never copy it by hand |
| `file_updates.log` | One line for every edit the script makes to another lab's file (every value it fills in the later labs' `settings.py` files: when, which file, old and new value): when, which file, the old and new value |
| `get_runtime_info.log` | What the script printed, run after run |

Run `get_runtime_info.py` again after every deploy: the version number changes whenever you deploy a new configuration.
If your account has several runtimes with similar names, it lists them and asks you to pass part of the name, for example
`python lab1/get_runtime_info.py RagAgent_default_agent`.

Logs are **added to**, not overwritten: each run starts with a header line such as
`===== 2026-12-22 20:10:05 | python get_runtime_info.py =====`, so you keep the history. Errors are written to the log too. The files
contain your AWS account number and resource IDs: they aren't secrets, but don't post them publicly. `lab*/output/`
is in `.gitignore`, so they won't be committed.

**Logs of the `agentcore` commands.** `python common/run_cli.py lab1 <command>` saves what the command printed to
`lab1/output/<command>.log` (`deploy.log`, `status.log`, `invoke.log`, ...), appended run after run with a timestamp, the
command and its exit code. We use it because the `agentcore` CLI doesn't log for you, and `agentcore deploy > file` leaves
the file **empty**: the CLI prints its progress to stderr, which `>` doesn't capture. `common/run_cli.py` captures both streams.

(Not for `agentcore dev`, which is interactive: run that one directly.)

## Break it

1. `python common/run_cli.py lab1 logs runtime --since 10m`: find the stack trace for the permission error.
2. Make the entrypoint raise an exception on purpose. What does the caller see? What shows up in the logs?
3. Change the system prompt, redeploy, confirm the new behaviour. Each config change creates a new immutable Runtime version.

## Checkpoint

- [ ] Your agent answers with citations from a deployed endpoint
- [ ] You can explain why the Runtime needed its own IAM permission even though *your* credentials already had it
- [ ] You've read the `payload` and `context` arguments and know where each comes from
