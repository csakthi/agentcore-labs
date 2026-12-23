"""Sync your knowledge base's data sources, so new or changed files in S3 become searchable.
Usage: python lab0/sync_kb.py                      uses the knowledge base create_kb.py made
       python lab0/sync_kb.py <knowledge-base-id>  for one you made in the console
(This does what the console's Sync button does. Run it again whenever you change the files in S3.)"""
import json, sys, time
import boto3

from lab_log import STATE_FILE, start_logging

start_logging("sync_kb")
REGION = "us-east-1"
if len(sys.argv) > 1:
    kb_id = sys.argv[1]
else:
    state = STATE_FILE
    if not state.exists():
        raise SystemExit("No knowledge base ID given and no output/kb_resources.json found.\n" + __doc__)
    kb_id = json.loads(state.read_text())["knowledge_base_id"]
client = boto3.client("bedrock-agent", region_name=REGION)
START = time.time()


def log(msg):
    print(f"[{time.time() - START:4.0f}s] {msg}", flush=True)


kb = client.get_knowledge_base(knowledgeBaseId=kb_id)["knowledgeBase"]
log(f"knowledge base  {kb_id}  ({kb['name']}, {kb['status']})")
log(f"                {kb['knowledgeBaseArn']}")
sources = client.list_data_sources(knowledgeBaseId=kb_id)["dataSourceSummaries"]
if not sources:
    raise SystemExit("No data sources found. Create one in the knowledge base first (Lab 0, step 2).")
log(f"data sources    {len(sources)}")

for ds in sources:
    ds_id = ds["dataSourceId"]
    log(f"data source {ds_id}  ({ds.get('name', '')}, {ds['status']})")
    job = client.start_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id)["ingestionJob"]
    log(f"  ingestion job {job['ingestionJobId']} started")
    last = None
    while job["status"] in ("STARTING", "IN_PROGRESS"):
        if job["status"] != last:
            log(f"  status: {job['status']}")
            last = job["status"]
        time.sleep(10)
        job = client.get_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id,
                                       ingestionJobId=job["ingestionJobId"])["ingestionJob"]
    log(f"  status: {job['status']}")
    log(f"  statistics: {job.get('statistics', {})}")
    if job["status"] != "COMPLETE":
        raise SystemExit(f"Sync ended with status {job['status']}: {job.get('failureReasons', '')}")
log(f"All data sources synced. Now run: python lab0/check_kb.py")
