"""Step 2: let Strands store and reload the conversation. Usage: python lab3/stm_agent.py <session-name>"""
import sys
from strands import Agent
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
from settings import ACTOR_ID, REGION
from lab_log import load_json, log, log_only, start_logging

if len(sys.argv) < 2:
    sys.exit(__doc__)
session_id = sys.argv[1]                 # pass a session name on the command line
start_logging("stm_agent")
MEM_ID = load_json("memory.json", "Run python lab3/stm_create.py first.")["id"]
ACTOR = ACTOR_ID
log(f"memory {MEM_ID}   actor {ACTOR}   session {session_id}")
log("an existing session? then the agent reloads its earlier messages from memory")

config = AgentCoreMemoryConfig(memory_id=MEM_ID, actor_id=ACTOR, session_id=session_id)

# The `with` block matters: it flushes buffered messages when you quit.
with AgentCoreMemorySessionManager(config, region_name=REGION) as sm:
    agent = Agent(system_prompt="You are a concise assistant.", session_manager=sm,
                  callback_handler=None)
    log(f"agent started with {len(agent.messages)} earlier message(s) loaded from memory")
    while (q := input("\nQ: ").strip()):
        log_only(f"Q: {q}")
        print(agent(q))
log("session closed: pending messages were flushed to memory")
