# Learn AWS AgentCore by doing: Runtime, Memory and Code Interpreter (Only Three Services for now)

Lab 0 plus seven labs that turn a Strands RAG agent into a deployed AWS service that remembers users
and can write and run Python.

**How to use this course:** finish **Start here** below once, then work through the labs in order. Every lab folder is
self-sufficient: it has its own code, its own `settings.py` (where needed) and a README with the exact commands.

---

## Start here: prerequisites and one-time setup

Do this once. Plan on about an hour (30 minutes of setup, 30 minutes of reading). Every lab assumes it's done.

### 1. Create a personal AWS account

Use your **own personal AWS account**, not one from work, so you can't affect anyone else's resources and the
bill is yours to control.

1. [Sign up for AWS](https://docs.aws.amazon.com/accounts/latest/reference/manage-acct-creating.html). You need an email address, a phone number and a payment card. See [aws.amazon.com/free](https://aws.amazon.com/free/) for what's free.
2. **Don't do the labs as the root user.** Follow [Setting up your AWS account](https://docs.aws.amazon.com/IAM/latest/UserGuide/getting-started_create-admin-group.html) to create an administrator user (you'll create its access key below). (For a throwaway learning account, an administrator user is the simplest; never do this in a shared or work account.) AWS also doesn't let the root user create a Bedrock knowledge base (Lab 0).
3. **Set a budget alert** before you build anything: [Creating a budget](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/budgets-create.html). A $10 or $20 monthly budget with an email alert is plenty.
4. **Let your terminal sign in as that user** (the next section shows how).

#### Sign in from your terminal (the easy path)

This stores your AWS credentials in `~/.aws/` so the CLI and every script in these labs can use them. It works with any
AWS CLI version.

1. In the console, open **IAM → Users**, then your administrator user.
2. Choose **Security credentials → Create access key**. Pick **Command Line Interface (CLI)**, accept the warning,
   and copy the **access key ID** and the **secret access key**. AWS shows the secret only once.
3. In your terminal, run `aws configure` and enter:
   ```
   AWS Access Key ID [None]:      <paste the access key ID>
   AWS Secret Access Key [None]:  <paste the secret access key>
   Default region name [None]:    us-east-1
   Default output format [None]:  json
   ```
   This creates `~/.aws/credentials` (your keys) and `~/.aws/config` (region and format).
4. Check it:
   ```bash
   aws sts get-caller-identity
   ```
   The `Arn` should end in `:user/<your-user-name>`. If it ends in `:root`, you created the key for the root user: delete it and create one for the administrator user from item 2 above.

Treat the secret access key like a password. Never commit it, paste it into a chat or put it in a file in this project. If it
leaks, delete the key in the console and create a new one. **When the course is over, delete the access key** (IAM → your
user → Security credentials).

Other ways to sign in, if you prefer: [`aws login`](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html)
(browser sign-in with temporary credentials; needs AWS CLI 2.32 or later) or
[IAM Identity Center](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html) (`aws configure sso`). See
[Configuration and credential files](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-files.html) for how `~/.aws/` works.

**You don't need a Bedrock API key.** Everything in these labs signs in with your normal AWS credentials (the user from
step 1): your laptop scripts use them directly, and the deployed agent uses its own IAM role. Bedrock API keys only cover
Bedrock model calls; AWS says they [can't be used](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys-use.html)
with the knowledge base Retrieve call the agent makes, and the labs also call AgentCore, so IAM credentials are needed anyway.

These labs create billable resources (a knowledge base, a Runtime, memories, sandboxes). The **[lab-cleanup](lab-cleanup/README.md)**
folder deletes everything and checks nothing is left; don't skip it.

### 2. Read the background (about 30 minutes)

You'll use three AgentCore services. Skim these pages first so the lab steps make sense. You don't need to memorize
anything: the labs revisit each idea by doing it.

| Service | In one sentence | Read |
|---------|-----------------|------|
| **AgentCore Runtime** | Serverless hosting for your agent: each conversation runs in its own isolated microVM, so one agent can serve many users safely | [Host agent or tools with AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agents-tools-runtime.html) and [Use isolated sessions](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-sessions.html) |
| **AgentCore Memory** | Lets an agent remember: *short-term* memory keeps the conversation, *long-term* memory keeps facts, preferences and summaries extracted from it | [Add memory to your agent](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory.html) and [Memory types](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory-types.html) |
| **AgentCore Code Interpreter** | A managed sandbox where code the model writes runs safely, away from your own machine and servers | [Execute code with Code Interpreter](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/code-interpreter-tool.html) |

Start with the [AgentCore overview](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
for the big picture, and see the [AgentCore pricing page](https://aws.amazon.com/bedrock/agentcore/pricing/) so you know
what the labs cost.

Check yourself. You're ready for Lab 1 if you can answer:
- What problem does each of the three services solve for an agent that only runs on your laptop?
- What is the difference between a Runtime session, a Memory session and a Code Interpreter session?
- Why does a deployed agent need its own IAM role?

### 3. What you need

| Need | Check |
|------|-------|
| Python 3.10 or later | `python --version` |
| Node.js 20.12 or later (the AgentCore CLI is an npm package) | `node --version` |
| Your personal AWS account (step 1), with credentials that can call AgentCore and deploy with CDK | `aws sts get-caller-identity` |
| The AWS CLI, version 2 (any recent version works for the labs) | `aws --version` |

You don't need your own knowledge base yet: [Lab 0](lab0/) creates one from the file in `data/`.

### 4. Install, and create the RagAgent project

Keep the course files (`lab0` to `lab7`, `lab-cleanup`, `common`, `data` and this `README.md`) together in one folder called
**`agentcore-labs`**. You then create the **RagAgent** project *inside* it with the AgentCore CLI. The CLI generates the
folders that get deployed (`agentcore/` and `app/agent/`); the labs copy their code into it.

```bash
cd agentcore-labs

# AgentCore CLI
npm install -g @aws/agentcore
agentcore --version

# Region used by every lab
export AWS_REGION=us-east-1

# Python environment and packages
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt     # see requirements.txt for what each package is for

# Create the project (this makes the RagAgent folder)
agentcore create --name RagAgent --template agent-python-strands
```

Your folders should now look like this:

```
agentcore-labs/               the course folder
├── .venv/                    your Python environment
├── README.md, requirements.txt, .streamlit/   (.streamlit is Lab 7's chat theme)
├── common/                   code shared by the labs: run_cli.py (runs `agentcore` and saves its log)
├── data/                     the document the knowledge base indexes (the Servicing Guide PDF)
├── lab0/ ... lab7/           the labs (code and instructions); lab0 also has setup_check.py
├── lab-cleanup/              run when you finish: deletes what the labs created
└── RagAgent/                 created by `agentcore create`
    ├── agentcore/            config and CDK code
    └── app/agent/            the code that gets deployed
```

**Where to run commands.**
- **From `agentcore-labs/`:** every `python ...` script, and every `cp` that copies lab code into the project.
- **`agentcore ...` commands** (`build`, `deploy`, `status`, `invoke`, `logs`, `traces`): the labs run them **from
  `agentcore-labs/`** through `python common/run_cli.py <lab> <command>`, for example `python common/run_cli.py lab1 deploy`. The helper runs
  the command inside `RagAgent/` for you and **saves everything it prints** to `<lab>/output/<command>.log` (a plain
  `agentcore deploy > file` would save nothing: the CLI prints its progress to stderr). Only `agentcore dev` (interactive) and
  `agentcore create` are run directly, from inside `RagAgent/` and from `agentcore-labs/` respectively.

If `agentcore --version` prints an error, an older pip package is shadowing the new CLI:
`pip uninstall bedrock-agentcore-starter-toolkit`, then open a new terminal.

Whenever you open a new terminal: `cd agentcore-labs && source .venv/bin/activate && export AWS_REGION=us-east-1`.

### 5. Check your setup

```bash
python lab0/setup_check.py
```

It checks Python, Node, the CLI, the packages, your AWS identity and your region, and tells you what to fix.

### You're ready when

- [ ] `python lab0/setup_check.py` ends with **All set**
- [ ] `agentcore --version` prints a version number
- [ ] `aws sts get-caller-identity` shows your account
- [ ] You have a personal AWS account, a non-root user, and a budget alert
- [ ] You've read the three background pages above
- [ ] You can see `data/` containing the Servicing Guide PDF

---

## The labs

| Lab | Topic | Time | Runs | You end with |
|-----|-------|------|------|--------------|
| [lab0](lab0/) | Create the knowledge base from `data/` | ~30 min | AWS console + local check | a knowledge base ID your agent can search |
| [lab1](lab1/) | Deploy your RAG agent to Runtime | 2 to 3 hours | local, then **deployed** | agent answering with citations from a deployed endpoint |
| [lab2](lab2/) | How Runtime works inside | 2 to 3 hours | **deployed** | proof of the session model, streaming answers |
| [lab3](lab3/) | Short-term memory | 2 to 3 hours | local (SDK) | conversation history that survives restarts |
| [lab4](lab4/) | Long-term memory with strategies | 2 to 3 hours | local (SDK) | an agent that remembers facts and preferences across sessions |
| [lab5](lab5/) | Code Interpreter | 2 to 3 hours | local (SDK) | an agent that calculates by running Python in a sandbox |
| [lab6](lab6/) | Everything in one agent | 2 to 3 hours | **deployed** | one deployed agent with memory and a code tool |
| [lab7](lab7/) | Observe, control cost, chat UI | 2 to 3 hours | **deployed** | logs, traces, cost drivers, and a Streamlit chat window for your agent |
| [lab-cleanup](lab-cleanup/) | Clean up | 30 to 45 min | local | everything deleted and checked, nothing left billing |

Plan on about 15 to 20 hours for the whole course, so spread it over a few weeks. Labs 3 to 5 run on your laptop so you can see every API call. Lab 6 combines them and deploys.

Stuck? The troubleshooting table at the end of [Lab 7](lab7/README.md#troubleshooting) covers the most common problems.

### How labs are deployed

The AgentCore CLI deploys whatever is in **`RagAgent/app/agent/`** (see `codeLocation` in
`RagAgent/agentcore/agentcore.json`). A lab that deploys has a `main.py` and a `settings.py`. To deploy it, copy those
two files there and deploy, from the `agentcore-labs` folder:

```bash
cp lab1/main.py lab1/settings.py RagAgent/app/agent/
python common/run_cli.py lab1 deploy       # runs `agentcore deploy` inside RagAgent and saves the output to lab1/output/deploy.log
```

(Replace `lab1` with the lab you are on.) Check the lab's `settings.py` first: you set the chat model in Lab 1, and the rest
is filled in for you by earlier labs (next section).

### `settings.py`: filled in for you by earlier labs

Each lab that needs values has a `settings.py`. You set **one thing by hand** (`CHAT_MODEL_ID` in `lab1/settings.py`); the
scripts write everything else into the later labs' files, so you never copy an ID. Each change is printed
(`[UPDATED] lab6/settings.py:10  AGENT_ARN: "<set by ...>" -> "arn:..."`) and added to the `file_updates.log` of the lab that made it.
An unfilled value looks like `"<set by lab1/get_runtime_info.py>"`: it tells you which script to run.

| Value | Filled in by | Written into |
|-------|--------------|--------------|
| `KB_ID` | `python lab0/create_kb.py` | labs 1, 2, 6, 7 |
| `CHAT_MODEL_ID` | you, in `lab1/settings.py`; then `python lab1/get_runtime_info.py` copies it | labs 2, 5, 6, 7 |
| `AGENT_ARN` | `python lab1/get_runtime_info.py` (after the Lab 1 deploy) | labs 2, 3, 4, 6, 7 |
| `AGENT_MEMORY_ID` (the memory `agentcore` made for the agent) | `python lab1/get_runtime_info.py` | labs 6, 7 |
| `MEMORY_ID`, `MEMORY_ARN` | `python lab3/stm_create.py` / `python lab4/ltm_create.py` | labs 3 / 4 |
| `SHORT_TERM_MEMORY_ID`, `LONG_TERM_MEMORY_ID` | `stm_create.py` / `ltm_create.py` | lab-cleanup |

If you change your mind (a different model, a new knowledge base), edit `lab1/settings.py` or re-run the script that fills the
value in, and run `python lab1/get_runtime_info.py` again. `lab-cleanup/cleanup_memories.py` puts the memory placeholders back
when it deletes the memories.

### Output folders: logs and saved details

Every lab keeps what its scripts did in an **`output/`** folder inside the lab (`lab0/output/`, `lab1/output/`, and so on).
Scripts print to your terminal *and* write the same text to a log file there, and they save useful details as JSON:
resource IDs, **ARNs**, session IDs, trace IDs, memory records. When something goes wrong, or you need an ID again later,
look there first.

| Lab | What it saves in `output/` |
|-----|----------------------------|
| [lab0](lab0/README.md#the-output-folder-saved-resources-and-logs) | `kb_resources.json` (knowledge base, data source, bucket and role IDs and ARNs), a log per script, and `file_updates.log` (every edit it makes to other labs' files) |
| [lab1](lab1/README.md#output-folder) | `runtime.json`: your deployed agent's **ARN**, version, execution role and log group. Labs 2 and 6 read the ARN from here |
| [lab2](lab2/README.md#output-folder) | a log of each call with its session and **trace ID**, and `calls.jsonl` |
| [lab3](lab3/README.md#output-folder) | `memory.json` (short-term memory ID and ARN) and chat logs |
| [lab4](lab4/README.md#output-folder) | `memory.json` (long-term memory with its strategies), `records.json` (what was extracted) and chat logs |
| [lab5](lab5/README.md#output-folder) | the **sandbox session ID**, every piece of code that ran, and the code the model wrote |
| [lab6](lab6/README.md#output-folder) | `e2e_test.log`, `e2e_result.json` and the session and trace IDs of the end-to-end test |
| [lab7](lab7/README.md#output-folder) | `chat_app.log` and `chat_calls.jsonl` (what the chat app did, and every message with its session and trace IDs) and the logs of the `agentcore logs`, `traces` and `deploy` commands (saved by `common/run_cli.py`) |
| [lab-cleanup](lab-cleanup/README.md#output-folder) | `leftovers.json`: everything still in your account from the labs, to check before and after cleanup, plus the cleanup logs |

Logs are **added to** on every run, so you keep the history. The `agentcore` commands themselves aren't logged
automatically; to keep their output run them through `python common/run_cli.py <lab> <command>`, for example `python common/run_cli.py lab1 deploy` (a plain `agentcore deploy > file` saves nothing: the CLI prints progress to the error stream). The files contain your account number and resource IDs,
so don't post them publicly. They're not committed: `lab*/output/` is in `.gitignore`.

### Choosing a chat model

Each deploying lab's `settings.py` has a `CHAT_MODEL_ID`. Use a Claude model such as
`global.anthropic.claude-sonnet-4-6`, or `us.amazon.ergo-1.0`, a relatively cheaper but still viable alternative for
these labs. Model tokens are usually the biggest cost (see Lab 7), so the cheaper model is a good default while you
experiment. Check current prices on the [Amazon Bedrock pricing page](https://aws.amazon.com/bedrock/pricing/), and if you
get `AccessDeniedException`, enable the model for your account in the Bedrock console first.

### "Session" means three things

A **Runtime** session is a microVM, a **Memory** session is a conversation thread, and a
**Code Interpreter** session is a sandbox. Lab 6 ties all three to one ID.
