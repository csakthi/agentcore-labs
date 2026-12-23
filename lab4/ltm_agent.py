"""Step 3: an agent that retrieves long-term records every turn. Usage: python lab4/ltm_agent.py <session-name>
Try a brand-new session name: the agent still knows your preferences and facts."""
import sys
from strands import Agent
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig, RetrievalConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
from settings import ACTOR_ID, REGION
from lab_log import load_json, log, log_only, start_logging

if len(sys.argv) < 2:
    sys.exit(__doc__)
session_id = sys.argv[1]
start_logging("ltm_agent")
MEM_ID = load_json("memory.json", "Run python lab4/ltm_create.py first.")["id"]
ACTOR = ACTOR_ID
log(f"memory {MEM_ID}   actor {ACTOR}   session {session_id}")
log("each turn the agent retrieves: /preferences/ (top 5, score >= 0.7) and /facts/ (top 10, score >= 0.3)")

config = AgentCoreMemoryConfig(
    memory_id=MEM_ID, actor_id=ACTOR, session_id=session_id,
    retrieval_config={
        "/preferences/{actorId}/": RetrievalConfig(top_k=5, relevance_score=0.7),
        "/facts/{actorId}/": RetrievalConfig(top_k=10, relevance_score=0.3),
    },
)

with AgentCoreMemorySessionManager(config, region_name=REGION) as sm:
    agent = Agent(system_prompt="You are a concise assistant.", session_manager=sm,
                  callback_handler=None)
    log(f"agent started with {len(agent.messages)} earlier message(s) loaded from memory")
    while (q := input("\nQ: ").strip()):
        log_only(f"Q: {q}")
        result = agent(q)
        print(result)
        usage = getattr(result.metrics, "accumulated_usage", None) if hasattr(result, "metrics") else None
        if usage:
            log(f"tokens this turn: {usage}")
log("session closed")
