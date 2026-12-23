# Lab 7: Observe, control cost, and a chat UI

**Time:** plan on 2 to 3 hours.

**Goal:** run the agent like a production service: find where time and money go. When you're done with the course, [clean up](../lab-cleanup/README.md) so nothing keeps billing.

| File | What it is |
|------|------------|
| `main.py` | Lab 6's agent plus a fix: idle Code Interpreter sandboxes are stopped after 5 minutes |
| `chat_app.py` | A Streamlit chat window for your deployed agent (see Step 3). Runs on your laptop; not deployed |
| `settings.py` | Region, knowledge base ID, model ID, `AGENT_ARN` and `AGENT_MEMORY_ID`. Filled in for you by Labs 0 and 1; check them before you deploy |

## Step 1: logs and traces

```bash
# from the agentcore-labs folder. Each run is also saved to lab7/output/logs.log or traces.log
python common/run_cli.py lab7 logs runtime --since 1h
python common/run_cli.py lab7 logs runtime --since 1h --level error
python common/run_cli.py lab7 logs runtime --since 1h --query "timeout"
python common/run_cli.py lab7 traces runtime list --since 30m
python common/run_cli.py lab7 traces runtime get <trace-id>

# a live tail never ends, so run that one directly, inside the project:
(cd RagAgent && agentcore logs runtime)
```

Pick the slowest trace from your Lab 6 test and break it down: model calls, knowledge base retrieve, memory
retrieval, code runs. Which part dominates? Is it the one you'd have guessed?

> **Before you deploy anything in this lab:** the Lab 7 agent is Lab 6's agent, so its Runtime role needs the same three grants
> (knowledge base, memory, Code Interpreter) in `RagAgent/agentcore/cdk/lib/cdk-stack.ts`. See
> [Lab 6, Step 3](../lab6/README.md#step-3-permissions-the-real-lesson). Without them the chat app answers "I don't know", and the
> memory and sandbox failures are silent: you only see them in the logs.

## Step 2: where the cost comes from

Write down each cost driver for one Lab 6 question, then check current prices on each service's pricing page:

- **Model tokens:** usually the largest. Memory records and tool results all add input tokens.
- **Runtime:** billed on the resources an active session uses; a long tool chain costs more than a quick reply.
- **Memory:** events stored, long-term records extracted, retrievals made.
- **Code Interpreter:** sandbox session time. A forgotten `stop()` costs you until the idle timeout.
- **Knowledge base:** the vector store; some options bill by the hour even when idle.

Lab 6's `SANDBOXES` never stopped a sandbox. `lab7/main.py` fixes that: each use records a timestamp, and
`reap_idle_sandboxes()` stops any sandbox unused for `IDLE_SECONDS`. Deploy it and compare:

```bash
cp lab7/main.py lab7/settings.py RagAgent/app/agent/ && python common/run_cli.py lab7 deploy   # logs to lab7/output/deploy.log
```

## Step 3: chat with your agent in a web page

So far you called the agent from scripts. `chat_app.py` is a small [Streamlit](https://streamlit.io/) app that gives it a chat window,
the way a real user would meet it. Deploy the Lab 7 agent first (Step 2), then, from the `agentcore-labs` folder:

```bash
pip install -r requirements.txt       # once (streamlit is listed there)
streamlit run lab7/chat_app.py        # opens http://localhost:8501 in your browser; stop it with Ctrl+C
```

The page runs on your laptop with your AWS credentials and calls the deployed Runtime through
`invoke_agent_runtime`: the same call `lab6/invoke.py` makes. The agent's ARN comes from `AGENT_ARN` in `lab7/settings.py`
(filled in by `python lab1/get_runtime_info.py`); you can also paste another ARN in the sidebar.

The page has a dark AWS-style theme (set in `.streamlit/config.toml` in the course folder, which Streamlit reads from the
folder you run it in), starter buttons for the four things worth trying first, a live turn counter and average response time,
a **Download transcript** button, and an **App log** panel that shows the last log lines while you chat.

What to look at:
- **The sidebar shows the session ID.** Every message in one conversation uses it, so it's one microVM, one sandbox and one
  short-term memory thread (Labs 2, 3 and 6). **New conversation** makes a new UUID: a fresh session.
- **Each answer shows how long it took and its trace ID.** Take one into `python common/run_cli.py lab7 traces runtime get <trace-id>`
  and find the same call you're looking at (Step 1).
- **The user ID is the memory actor.** Tell the agent "I prefer answers as short checklists", click **New conversation**,
  and ask something new. The preference should carry over: that's long-term memory (Lab 4). Change the user ID to
  `someone-else` and it shouldn't know you.
- **Ask for a calculation** and a sandbox runs behind the scenes (Lab 5); check `traces` to see it.
- Wait 6 minutes, then ask again in the same conversation: the agent from Step 2 has stopped the idle sandbox and starts a new one.

If you see `AccessDeniedException`, your own credentials can't invoke the agent (they need `bedrock-agentcore:InvokeAgentRuntime`;
an administrator user has it). If the *answer* says it can't search or use a tool, that's the deployed agent's role: go back to the
permission step in Lab 1 or Lab 6.

## Step 4: clean up

When you've finished the course, go to [lab-cleanup](../lab-cleanup/README.md). It lists everything the labs created, deletes it,
and checks that nothing is left.

## Output folder

The chat app writes two files: `output/chat_app.log` tells the story (app started, new conversation, each call's start and
finish with the HTTP status, seconds, trace ID, **request ID** and the start of the answer, and every error with its details),
and `output/chat_calls.jsonl` has one line per message with the time, user ID, session ID, trace ID, seconds, your prompt and
the full response. The log is also shown in the app (sidebar → **App log**). The folder also holds what the `agentcore` commands printed, saved by
`common/run_cli.py`: `logs.log`, `traces.log` and `deploy.log`, each run with a timestamp and exit code. They contain your account
number and resource IDs, so don't post them publicly (`lab*/output/` is in `.gitignore`).

## Capstone (pick at least three; write a prediction for each before you build it)

- OAuth inbound auth, so a web front end calls the Runtime with a user's token, which becomes the Memory actor
- Separate `dev` and `prod` endpoints, with prod pinned to a tested version
- A memory viewer page that lists a user's records and lets them delete one
- Charts: have the agent save a PNG in the sandbox, read it back with `readFiles`, return it to the UI
- Re-run your RAG eval golden set against the deployed endpoint
- Expose knowledge base search through AgentCore Gateway as an MCP tool

You've finished when you can draw the request path for one question from memory and name the IAM permission each step needs.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `agentcore --version` errors | old pip starter toolkit's `agentcore` first on PATH | `pip uninstall bedrock-agentcore-starter-toolkit`, new terminal |
| Works in `agentcore dev`, fails after deploy | local runs use your credentials; deployed runs use the Runtime role | grant the missing action to the execution role |
| The agent answers "I don't know" or forgets everything | the Runtime role lacks a permission (knowledge base, memory or Code Interpreter) | `python common/run_cli.py lab7 logs runtime --since 10m --query AccessDenied`, then grant the action it names (Lab 6, Step 3) |
| `Input should be a valid string` for the `query` argument in the logs | the model sent a nested object as the tool argument; Strands rejects it and the model usually retries | harmless if the retry works; a stronger chat model avoids it |
| Port already in use | another local Runtime is running | `agentcore dev --port 8081` |
| Deploy fails | CDK bootstrap or validation error | `python common/run_cli.py lab7 build --debug`, then `python common/run_cli.py lab7 deploy --debug` |
| `ValidationException` on session ID | ID too short | use a UUID (36 characters) |
| Long-term records empty | extraction unfinished, or namespace mismatch | wait a minute; match the namespace exactly, slashes included |
| Agent forgets turns within a session | batched messages never flushed | use the session manager in a `with` block |
| Code tool returns nothing | the code didn't print | tell the model in the tool docstring to `print()` |
