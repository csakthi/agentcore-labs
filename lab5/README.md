# Lab 5: Code Interpreter, a sandbox for model-written code

**Time:** plan on 2 to 3 hours.

**Goal:** run code the model writes somewhere it can't hurt you. LLMs are poor at arithmetic and good at writing
Python, so let the model write code and a **sandbox** run it. You never `exec()` model output on your own servers.
A Code Interpreter session is a managed, isolated environment with its own filesystem and Python state: you
`start()` it, call operations, then `stop()` it. Runs locally, no deployment.

| File | What it is |
|------|------------|
| `settings.py` | Region and `CHAT_MODEL_ID` for `ci_agent_tool.py`. Lab 1's `get_runtime_info.py` copies your chat model in from `lab1/settings.py`; if you haven't run it, set it by hand |
| `ci_basics.py` | Hello sandbox: state persists between calls |
| `ci_files.py` | Push a CSV in, run pandas over it, pull results out, run shell commands |
| `ci_agent_tool.py` | A Strands agent that uses the sandbox as a tool. It asks you a question in a loop, so you can try your own calculations |
| `lab_log.py` | Small helper the scripts share: writes everything they print to a log file in `output/` |

## Steps

```bash
python lab5/ci_basics.py      # 3 numbered calls, each showing the code sent and what the sandbox printed, then a Result line
python lab5/ci_files.py
python lab5/ci_agent_tool.py     # asks "Q:" in a loop; press Enter on an empty line to quit
```

### Try these questions with `ci_agent_tool.py`

Start with the sample question, then ask follow-ups. The agent and the sandbox session stay the same for the whole run,
so a follow-up can reuse earlier results. Copy one at a time at the `Q:` prompt:

```text
I paid $412,000 for a house, put 20% down, and have a 6.25% 30-year loan. What's the monthly principal and interest, and the total interest paid?

What if the rate were 5.5% instead? How much less interest would I pay in total?

Show me the balance left after 5 years of payments on the original 6.25% loan.

What is 17.5% of 2,384, rounded to the nearest dollar?

What is the capital of France?
```

- Question 2 should make the agent **recompute** in the sandbox, not guess.
- Question 4 is a simple one: does the agent still use the sandbox?
- Question 5 needs no calculation, so the agent should answer without the sandbox.

After each answer the log says how many times the agent used the sandbox: **1 or more** for the calculations and **0** for the
France question. For the calculations, read the code the model wrote and check its numbers against the answer.

Operations: `executeCode`, `executeCommand`, `readFiles`, `writeFiles`, `listFiles`, `removeFiles`; and
`startCommandExecution`, `getTask`, `stopTask` for long-running jobs. Responses are streams. Every script uses
`try/finally` so the session is always stopped.

The `strands-agents-tools` package also ships a ready-made `AgentCoreCodeInterpreter` tool. Build your own first so
you know what it does for you, then switch.

## Output folder

The scripts create `lab5/output/` and write to it:

| File | What's in it |
|------|--------------|
| `ci_basics.log`, `ci_files.log`, `ci_agent_tool.log` | Each run: the **sandbox session ID** and interpreter, every piece of code that ran and how long it took, and when the session was stopped. In `ci_agent_tool.log` you also see **the code the model wrote** for each tool call and what the sandbox answered |
| `ci_basics_runs.json` | Every `executeCode` call in `ci_basics.py`: why it was made, the code, what the sandbox printed, the error flag and the time (good for the "Break it" experiments) |
| `ci_agent_tool_calls.json` | Every tool call the agent made: the code and the sandbox's full result |

Read `ci_agent_tool.log` once: it shows the model writing code instead of doing arithmetic itself, which is the whole idea of the lab.

Logs are **added to**, not overwritten: each run starts with a header line such as
`===== 2026-12-22 20:10:05 | python ci_agent_tool.py =====`, so you keep the history. Errors are written to the log too. The files
contain your AWS account number and resource IDs: they aren't secrets, but don't post them publicly. `lab*/output/`
is in `.gitignore`, so they won't be committed.

## Break it

1. Ask the agent to fetch a web page from inside the sandbox. What happens? Find out which network mode the default sandbox uses, and when you'd create a custom code interpreter with another.
2. Ask it to run `while True: pass`. How does the call fail, and how should your tool report that to the model?
3. Make the model err on purpose (read a missing file). Does your tool return stderr, so the model can fix its code next turn?
4. Remove the `finally: ci.stop()` and look at the console. Idle sessions count against your limits until they time out.

## Checkpoint

- [ ] You can explain why model-written code goes to a sandbox and not `exec()`
- [ ] Your tool returns errors to the model instead of crashing the agent
- [ ] You know the session lifecycle: start, invoke many times, stop
