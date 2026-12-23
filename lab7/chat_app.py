"""A chat window for your deployed agent.   Run:  streamlit run lab7/chat_app.py

It runs on your laptop and calls your deployed Runtime (the Lab 7 agent) with your own AWS credentials. Every answer
shows the details you looked at in the earlier labs: the session ID, the trace ID and how long the call took."""
import json
import logging
import time
import traceback
import uuid
from pathlib import Path

import boto3
import streamlit as st
from botocore.exceptions import ClientError

from settings import AGENT_ARN, REGION

OUTPUT = Path(__file__).resolve().parent / "output"
LOG = OUTPUT / "chat_calls.jsonl"            # one JSON line per message: the data
APP_LOG = OUTPUT / "chat_app.log"            # what the app did, step by step: the story
STARTERS = [
    ("📄", "Search the documents", "What triggers a notice of error?"),
    ("🧮", "Run a calculation", "My loan is $318,400 at 6.1% with 312 payments left. How much interest would I save by paying an extra $500 a month?"),
    ("🧠", "Teach it a preference", "I prefer answers as short checklists."),
    ("🔎", "Test its memory", "What do you remember about me?"),
]

st.set_page_config(page_title="AgentCore chat", page_icon="🤖", layout="centered")
st.markdown("""
<style>
  .block-container {padding-top: 1.5rem; max-width: 820px;}
  .hero {padding: 1.1rem 1.4rem; border-radius: 16px; margin-bottom: 1rem;
         background: linear-gradient(135deg, #1d3557 0%, #264a7a 55%, #FF9900 160%);}
  .hero h1 {margin: 0; font-size: 1.7rem;}
  .hero p {margin: .3rem 0 0 0; opacity: .85;}
  .chip {display: inline-block; padding: 2px 10px; margin: 6px 6px 0 0; border-radius: 999px;
         background: rgba(255,255,255,.12); font-size: .78rem;}
  [data-testid="stChatMessage"] {border-radius: 14px; padding: .8rem 1rem;}
  div.stButton > button {border-radius: 12px; text-align: left; height: 100%;}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_logger():
    """One logger for the whole app. Streamlit re-runs this script after every click, so it's cached: no duplicate lines."""
    OUTPUT.mkdir(exist_ok=True)
    logger = logging.getLogger("chat_app")
    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(APP_LOG, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", "%Y-%m-%d %H:%M:%S"))
    logger.addHandler(handler)
    logger.info("===== chat app started | region %s | log %s =====", REGION, APP_LOG.name)
    return logger


logger = get_logger()


@st.cache_resource
def runtime_client():
    return boto3.client("bedrock-agentcore", region_name=REGION)


def new_conversation():
    st.session_state.session_id = str(uuid.uuid4())     # a new Runtime session = a new microVM and a new memory thread
    st.session_state.messages = []
    st.session_state.pending = None
    logger.info("new conversation | session %s", st.session_state.session_id)


if "session_id" not in st.session_state:
    new_conversation()

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### ⚙️ Connection")
    arn = st.text_input("Agent ARN", value=AGENT_ARN,
                        help="Filled in by `python lab1/get_runtime_info.py`. Paste another ARN to talk to a different agent.")
    user_id = st.text_input("👤 User ID (memory actor)", value="student",
                            help="Long-term memories are stored per user. Change it to act as a different person.")
    st.markdown("### 💬 Conversation")
    st.caption("Session ID: same session = same microVM, sandbox and short-term memory")
    st.code(st.session_state.session_id, language=None)
    if st.button("✨ New conversation", use_container_width=True):
        new_conversation()
        st.rerun()

    answers = [m for m in st.session_state.messages if m["role"] == "assistant" and m.get("details")]
    c1, c2 = st.columns(2)
    c1.metric("Turns", len(answers))
    c2.metric("Avg time", f"{sum(m['details']['seconds'] for m in answers) / len(answers):.1f}s" if answers else "–")

    if st.session_state.messages:
        transcript = "\n\n".join(f"{m['role'].upper()}: {m['content']}" for m in st.session_state.messages)
        st.download_button("⬇️ Download transcript", transcript, file_name="conversation.txt", use_container_width=True)
    with st.expander("📜 App log"):
        lines = APP_LOG.read_text(encoding="utf-8").splitlines()[-40:] if APP_LOG.exists() else []
        st.code("\n".join(lines) or "(empty)", language=None)
        if APP_LOG.exists():
            st.download_button("⬇️ Download chat_app.log", APP_LOG.read_text(encoding="utf-8"), file_name="chat_app.log",
                               use_container_width=True)
    st.caption(f"Region {REGION} · logs in lab7/output/: chat_app.log, chat_calls.jsonl")

# ---------------------------------------------------------------- header
st.markdown(f"""
<div class="hero">
  <h1>🤖 Ask the document agent</h1>
  <p>Knowledge base search · Python sandbox · short- and long-term memory, running on AgentCore</p>
  <span class="chip">👤 {user_id or 'anonymous'}</span><span class="chip">🧵 session {st.session_state.session_id[:8]}…</span>
</div>
""", unsafe_allow_html=True)

if not arn.startswith("arn:"):
    st.warning("No agent ARN yet. Deploy the agent, then run `python lab1/get_runtime_info.py` (it fills in `lab7/settings.py`), "
               "or paste the ARN in the sidebar.")
    st.stop()


def ask(prompt):
    """Call the deployed agent. Returns (answer, details)."""
    started = time.time()
    logger.info("call start | user %s | session %s | runtime %s | prompt: %s", user_id, st.session_state.session_id,
                arn.rsplit("/", 1)[-1], prompt[:200])
    resp = runtime_client().invoke_agent_runtime(
        agentRuntimeArn=arn,
        runtimeSessionId=st.session_state.session_id,          # must be 33+ characters: a UUID is fine
        payload=json.dumps({"prompt": prompt, "user_id": user_id}).encode(),
    )
    result = json.loads(resp["response"].read())
    details = {"trace_id": resp.get("traceId"), "seconds": round(time.time() - started, 1)}
    answer = result.get("answer", json.dumps(result))
    logger.info("call done  | HTTP %s | %.1fs | trace %s | request %s | answer %d chars | %s", resp.get("statusCode"),
                details["seconds"], details["trace_id"], resp.get("ResponseMetadata", {}).get("RequestId"), len(answer),
                answer[:150].replace("\n", " "))
    LOG.parent.mkdir(exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "user_id": user_id,
                            "session_id": st.session_state.session_id, **details,
                            "prompt": prompt, "result": result}, default=str) + "\n")
    return answer, details


def show_details(details):
    trace = details.get("trace_id")
    st.caption(f"⏱ {details['seconds']}s · " + (f"🔗 trace `{trace}`" if trace else "no trace ID returned"))


# ---------------------------------------------------------------- history, or a welcome screen
if not st.session_state.messages:
    st.markdown("**Try one of these, or type your own question below:**")
    cols = st.columns(2)
    for i, (icon, title, prompt) in enumerate(STARTERS):
        if cols[i % 2].button(f"{icon} **{title}**\n\n{prompt[:70]}{'…' if len(prompt) > 70 else ''}",
                              key=f"starter{i}", use_container_width=True):
            st.session_state.pending = prompt
            st.rerun()

for m in st.session_state.messages:
    with st.chat_message(m["role"], avatar="🧑‍💻" if m["role"] == "user" else "🤖"):
        st.markdown(m["content"])
        if m.get("details"):
            show_details(m["details"])

prompt = st.chat_input("Ask about your documents, or give the agent a calculation") or st.session_state.pending
st.session_state.pending = None
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(prompt)
    with st.chat_message("assistant", avatar="🤖"):
        try:
            with st.status("The agent is working…", expanded=False) as status:
                st.write("Sending your question to the Runtime session")
                answer, details = ask(prompt)
                status.update(label=f"Done in {details['seconds']}s", state="complete")
            st.markdown(answer)
            show_details(details)
            st.session_state.messages.append({"role": "assistant", "content": answer, "details": details})
            st.rerun()                                # refresh the sidebar numbers
        except ClientError as e:
            code = e.response["Error"]["Code"]
            logger.error("call FAILED | %s | %s | session %s", code, e.response["Error"].get("Message", ""),
                         st.session_state.session_id)
            hint = {"AccessDeniedException": "Your own credentials can't call this agent (bedrock-agentcore:InvokeAgentRuntime).",
                    "ResourceNotFoundException": "No agent with that ARN. Is it deployed? Run `python lab1/get_runtime_info.py`.",
                    "ValidationException": "The ARN or session ID isn't valid."}.get(code, "")
            st.error(f"{code}: {e.response['Error'].get('Message', '')}  \n{hint}")
        except Exception as e:                      # e.g. the agent raised an error: look in `agentcore logs runtime`
            logger.error("call FAILED | %s\n%s", e, traceback.format_exc())
            st.error(f"The call failed: {e}  \nLook in the agent's logs: `python run_cli.py lab7 logs runtime --since 10m`")
