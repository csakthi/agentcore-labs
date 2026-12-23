"""Check that your knowledge base answers questions.
Usage: python lab0/check_kb.py                              uses the knowledge base create_kb.py made
       python lab0/check_kb.py "your question"
       python lab0/check_kb.py <knowledge-base-id> ["your question"]    for one you made in the console"""
import json, re, sys
from pathlib import Path
from urllib.parse import unquote
import boto3
from botocore.exceptions import ClientError

from lab_log import STATE_FILE, start_logging

start_logging("check_kb")
REGION = "us-east-1"
args = sys.argv[1:]
if args and re.fullmatch(r"[A-Z0-9]{10}", args[0]):      # a knowledge base ID: 10 capital letters and digits
    kb_id, args = args[0], args[1:]
else:                                                    # otherwise use the one create_kb.py saved
    state = STATE_FILE
    if not state.exists():
        raise SystemExit("No knowledge base ID given and no output/kb_resources.json found.\n" + __doc__)
    kb_id = json.loads(state.read_text())["knowledge_base_id"]
question = args[0] if args else "What is a notice of error?"
kb = boto3.client("bedrock-agent-runtime", region_name=REGION)
agent = boto3.client("bedrock-agent", region_name=REGION)

ident = boto3.client("sts", region_name=REGION).get_caller_identity()
print(f"signed in as     {ident['Arn']}")
print(f"region           {REGION}")
print(f"knowledge base   {kb_id}")

# Show what the knowledge base looks like. (Skipped quietly if your user can't read this, retrieval can still work.)
try:
    info = agent.get_knowledge_base(knowledgeBaseId=kb_id)["knowledgeBase"]
    print(f"  name           {info['name']}")
    print(f"  ARN            {info['knowledgeBaseArn']}")
    print(f"  status         {info['status']}   type {info['knowledgeBaseConfiguration']['type']}")
    for ds in agent.list_data_sources(knowledgeBaseId=kb_id)["dataSourceSummaries"]:
        print(f"  data source    {ds['dataSourceId']}  {ds['name']}  ({ds['status']})")
        jobs = agent.list_ingestion_jobs(knowledgeBaseId=kb_id, dataSourceId=ds["dataSourceId"],
                                         sortBy={"attribute": "STARTED_AT", "order": "DESCENDING"},
                                         maxResults=1)["ingestionJobSummaries"]
        if jobs:
            st = jobs[0].get("statistics", {})
            print(f"    last sync    {jobs[0]['ingestionJobId']}  {jobs[0]['status']}  "
                  f"scanned={st.get('numberOfDocumentsScanned', '?')} indexed={st.get('numberOfNewDocumentsIndexed', '?')} "
                  f"failed={st.get('numberOfDocumentsFailed', '?')}")
        else:
            print("    last sync    none yet. Run: python lab0/sync_kb.py", kb_id)
except ClientError as e:
    print(f"  (could not read knowledge base details: {e.response['Error']['Code']})")

print(f"\nquestion         {question!r}")
# A managed knowledge base takes "managedSearchConfiguration"; a custom one takes "vectorSearchConfiguration".
for key in ("managedSearchConfiguration", "vectorSearchConfiguration"):
    try:
        resp = kb.retrieve(knowledgeBaseId=kb_id, retrievalQuery={"text": question},
                           retrievalConfiguration={key: {"numberOfResults": 3}})
        print(f"OK, Retrieve worked using {key}")
        break
    except ClientError as e:
        print(f"  {key}: {e.response['Error']['Code']}")
        if e.response["Error"]["Code"] != "ValidationException":
            raise
else:
    raise SystemExit("Retrieve failed with both search configurations.")

results = resp["retrievalResults"]
print(f"results          {len(results)}\n")
if not results:
    raise SystemExit("No results. Did the sync finish, and is the file in the data source's S3 prefix?")
for i, r in enumerate(results, 1):
    uri = unquote(r.get("location", {}).get("s3Location", {}).get("uri", "unknown"))
    score = r.get("score")
    print(f"[{i}] {uri.rsplit('/', 1)[-1]}" + (f"   score {score:.3f}" if score is not None else ""))
    print(f"    source  {uri}")
    print(f"    text    {r['content']['text'][:200].strip()!r}\n")
