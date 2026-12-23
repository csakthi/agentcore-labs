import boto3
from botocore.exceptions import ClientError
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent, tool
from strands.models import BedrockModel
from settings import REGION, KB_ID, CHAT_MODEL_ID

app = BedrockAgentCoreApp()
kb = boto3.client("bedrock-agent-runtime", region_name=REGION)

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


CALLS = 0  # module-level: lives as long as this session's microVM


@app.entrypoint
def invoke(payload, context):
    global CALLS
    CALLS += 1
    agent = Agent(
        model=BedrockModel(model_id=CHAT_MODEL_ID, region_name=REGION),
        tools=[search_documents],
        system_prompt=SYSTEM,
        callback_handler=None,
    )
    result = agent(payload.get("prompt", ""))
    return {"answer": str(result), "session_id": context.session_id,
            "calls_in_this_vm": CALLS}


if __name__ == "__main__":
    app.run()
