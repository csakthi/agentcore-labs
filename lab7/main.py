import json, os, time
import boto3
from botocore.exceptions import ClientError
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig, RetrievalConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
from strands import Agent, tool
from strands.models import BedrockModel
from settings import REGION, KB_ID, CHAT_MODEL_ID

app = BedrockAgentCoreApp()
kb = boto3.client("bedrock-agent-runtime", region_name=REGION)

# AgentCore sets this on the Runtime from the memory in agentcore.json. See memory/session.py for the name.
MEMORY_ID = os.environ["MEMORY_AGENTMEMORY_ID"]
SANDBOXES = {}      # session id -> (Code Interpreter, last time it was used)
IDLE_SECONDS = 300  # stop a sandbox after 5 minutes without use


def sandbox_for(session_id):
    reap_idle_sandboxes()
    entry = SANDBOXES.get(session_id)
    if entry is None:
        ci = CodeInterpreter(REGION)
        ci.start()
    else:
        ci = entry[0]
    SANDBOXES[session_id] = (ci, time.time())
    return ci


def reap_idle_sandboxes():
    """Stop sandboxes nobody has used lately, so they stop costing money before the idle timeout."""
    now = time.time()
    for sid, (ci, last_used) in list(SANDBOXES.items()):
        if now - last_used > IDLE_SECONDS:
            try:
                ci.stop()
            finally:
                del SANDBOXES[sid]


# Knowledge bases come in two kinds. A standard one takes "vectorSearchConfiguration",
# a managed one takes "managedSearchConfiguration". We try one, and remember what worked.
_search_key = "vectorSearchConfiguration"


def _retrieve(query: str) -> dict:
    global _search_key
    keys = [_search_key] + [k for k in ("vectorSearchConfiguration", "managedSearchConfiguration")
                            if k != _search_key]
    for i, key in enumerate(keys):
        try:
            resp = kb.retrieve(
                knowledgeBaseId=KB_ID,
                retrievalQuery={"text": query},
                retrievalConfiguration={key: {"numberOfResults": 5}},
            )
            _search_key = key
            return resp
        except ClientError as e:
            # Wrong config type for this kind of knowledge base: try the other one.
            if e.response["Error"]["Code"] != "ValidationException" or i == len(keys) - 1:
                raise


@tool
def search_documents(query: str) -> str:
    """Search the document library and return the 5 most relevant passages,
    each tagged with its source. Reword the query and search again if needed."""
    resp = _retrieve(query)
    out = []
    for r in resp["retrievalResults"]:
        src = r.get("location", {}).get("s3Location", {}).get("uri", "unknown")
        out.append(f"[{src.rsplit('/', 1)[-1]}]\n{r['content']['text']}")
    return "\n\n".join(out) or "No results."


SYSTEM = ("Answer only from the document library. Always search first. Cite sources "
          "in brackets. If the search doesn't turn up the answer, say you don't know.")


@app.entrypoint
def invoke(payload, context):
    sid = context.session_id                      # Runtime session = Memory session = sandbox
    user = payload.get("user_id", "anonymous")    # the Memory actor

    @tool
    def execute_python(code: str) -> str:
        """Run Python in a sandbox. Variables and files persist for this conversation.
        Always print() results."""
        resp = sandbox_for(sid).invoke("executeCode", {"language": "python", "code": code})
        return json.dumps([e["result"] for e in resp["stream"]])

    config = AgentCoreMemoryConfig(
        memory_id=MEMORY_ID, actor_id=user, session_id=sid,
        retrieval_config={
            "/preferences/{actorId}/": RetrievalConfig(top_k=5, relevance_score=0.6),
            "/facts/{actorId}/": RetrievalConfig(top_k=8, relevance_score=0.3),
        },
    )
    with AgentCoreMemorySessionManager(config, region_name=REGION) as sm:
        agent = Agent(
            model=BedrockModel(model_id=CHAT_MODEL_ID, region_name=REGION),
            tools=[search_documents, execute_python],
            system_prompt=SYSTEM + " Use execute_python for any calculation.",
            session_manager=sm,
            callback_handler=None,
        )
        result = agent(payload.get("prompt", ""))
    return {"answer": str(result), "session_id": sid}


if __name__ == "__main__":
    app.run()
