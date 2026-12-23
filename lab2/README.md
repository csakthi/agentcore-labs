# Lab 2: How Runtime works inside

**Time:** plan on 2 to 3 hours.

**Goal:** see Runtime's session model for yourself. Every `runtimeSessionId` gets its own microVM (CPU, memory,
filesystem). A session ends after 15 minutes idle or 8 hours total; then the microVM is destroyed and the same ID
starts a fresh one. Session state is ephemeral, so anything that must last belongs in AgentCore Memory (Labs 3 to 6).

| File | What it is |
|------|------------|
| `main.py` | Lab 1's agent plus a module-level `CALLS` counter returned in every response |
| `main_streaming.py` | Same agent as an async generator that streams tokens |
| `settings.py` | **Edit first:** region, knowledge base ID, model ID. Lab 0 fills in `KB_ID`, and Lab 1's `get_runtime_info.py` fills in `AGENT_ARN` and `CHAT_MODEL_ID` (copied from `lab1/settings.py`), so you normally don't edit anything |
| `invoke.py` | Calls the deployed Runtime with a session ID you choose, and logs the details of each call |
| `invoke_stream.py` | Same, printing the answer as it streams |
| `lab_log.py` | Small helper the scripts share: writes everything they print to a log file in `output/` |

Before you start, finish Lab 1 (the Runtime role needs `bedrock:Retrieve`).

## Background: what is a microVM, and how does AWS manage sessions with it?

Read these first (about 15 minutes). They explain what you are about to observe:

- [Use isolated sessions for agents](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-sessions.html): the session model: one dedicated microVM per session, the idle and maximum lifetimes, what happens when a session ends.
- [How AgentCore Runtime works](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-how-it-works.html): requests, session routing and the lifecycle of a Runtime.
- [Runtime security best practices](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-security-best-practices.html): why per-session isolation matters, and what is still *your* job.
- [Firecracker](https://firecracker-microvm.github.io/): the open-source microVM technology AWS built for Lambda and Fargate. It's optional reading; it explains the term.

**What is a microVM?** A very small virtual machine. It has its own CPU share, memory and filesystem, like a full VM, but
it starts in a fraction of a second and uses little overhead, so AWS can afford to give *every conversation its own*.
A container shares the host's kernel with its neighbours; a microVM has a hardware-level boundary around it, which is
why two users' sessions can't see each other's data.

**How Runtime uses it:**

| Concept | What AWS does | What you will see in this lab |
|---------|---------------|-------------------------------|
| Session | Your `runtimeSessionId` identifies one session. The first call with a new ID starts a **dedicated microVM** running your code | A new ID gives `calls_in_this_vm: 1` |
| Routing | Requests with the same session ID are routed to the same microVM, so you must send the ID back on every call | Same ID gives `calls_in_this_vm: 2`, `3`... (the `CALLS` counter lives in that VM's memory) |
| State | Memory and files in `/tmp` live only as long as the session. Nothing is shared between sessions | A different ID starts the counter again at 1 |
| End of session | After the idle timeout (15 minutes) or the maximum lifetime (8 hours), the microVM is terminated and its memory is sanitized | Reusing an old ID after that gives a fresh VM and the counter resets |
| Your responsibility | AgentCore does **not** map sessions to users. Use a unique, hard-to-guess session ID per user and enforce limits in your own backend | Why `invoke.py` uses a random UUID when you don't pass an ID |
| Durable data | Anything that must survive a session belongs in AgentCore Memory | Labs 3 to 6 |

These limits are the ones documented today; check the first link if the numbers have changed.

## Step 1: call the Runtime with your own session IDs

The scripts find your agent's ARN by themselves, from `AGENT_ARN` in `lab2/settings.py` (or `lab1/output/runtime.json`), both written by `python lab1/get_runtime_info.py` in
Lab 1, and they print where they got it. To use a different agent, `export AGENT_ARN=<arn>` first: that takes priority.

## Step 2: prove the microVM persists within a session

```bash
cp lab2/main.py lab2/settings.py RagAgent/app/agent/ && python common/run_cli.py lab2 deploy   # logs to lab2/output/deploy.log
SID=$(python -c "import uuid; print(uuid.uuid4())")
python lab2/invoke.py $SID      # calls_in_this_vm: 1
python lab2/invoke.py $SID      # calls_in_this_vm: 2   (same microVM)
python lab2/invoke.py           # new session -> calls_in_this_vm: 1
```

The count climbs inside a session and resets in a new one. Two users can never see each other's globals, files or caches.

## Step 3: stream the answer

```bash
cp lab2/main_streaming.py RagAgent/app/agent/main.py && python common/run_cli.py lab2 deploy
python lab2/invoke_stream.py
```

## Step 4: versions, endpoints and auth (read, no code)

- **Versions:** each config change creates a new immutable version. The `DEFAULT` endpoint always points at the latest.
  For dev/test/prod, create named endpoints and move them between versions on purpose.
- **Inbound auth:** callers sign requests with IAM (SigV4) by default, as `invoke.py` does. For web or mobile, configure OAuth 2.0.
- **Outbound auth:** AgentCore Identity holds OAuth tokens and API keys for third-party calls, so they never sit in your code.

## Output folder

The scripts create `lab2/output/` and write to it:

| File | What's in it |
|------|--------------|
| `invoke.log`, `invoke_stream.log` | Everything the scripts printed: the ARN and where it came from, the session ID, HTTP status, **trace ID**, request ID, how long the call took, and `calls_in_this_vm` |
| `calls.jsonl` | One line per call: time, session ID, trace ID, seconds, your prompt and the full response. Handy for comparing calls in the same session with calls in different ones |

The **trace ID** is what you look for in `python common/run_cli.py lab2 traces runtime list` (and later in Lab 7) to find one specific call.

Logs are **added to**, not overwritten: each run starts with a header line such as
`===== 2026-12-22 20:10:05 | python invoke.py =====`, so you keep the history. Errors are written to the log too. The files
contain your AWS account number and resource IDs: they aren't secrets, but don't post them publicly. `lab*/output/`
is in `.gitignore`, so they won't be committed.

**Logs of the `agentcore` commands.** `python common/run_cli.py lab2 <command>` saves what the command printed to
`lab2/output/<command>.log` (`deploy.log`, `status.log`, `invoke.log`, ...), appended run after run with a timestamp, the
command and its exit code. We use it because the `agentcore` CLI doesn't log for you, and `agentcore deploy > file` leaves
the file **empty**: the CLI prints its progress to stderr, which `>` doesn't capture. `common/run_cli.py` captures both streams.

(Not for `agentcore dev`, which is interactive: run that one directly.)

## Break it

1. Wait 16 minutes, then reuse an old session ID. The counter resets: the idle timeout ended the microVM.
2. Write a file to `/tmp` in one call and read it in the next, within one session and across two.
3. Send a 10-question burst with 10 different session IDs and look at `python common/run_cli.py lab2 traces runtime list`. Each ran in its own microVM.

## Checkpoint

- [ ] You can say what survives between two calls in the same session, and what doesn't survive the end of a session
- [ ] Your agent streams tokens to the terminal
- [ ] You know which endpoint a production client should call, and why it isn't `DEFAULT`
