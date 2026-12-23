"""Create the knowledge base for the labs, end to end. Usage: python lab0/create_kb.py

It does what the console steps in the README do:
  1. creates an S3 bucket and uploads the files in data/
  2. creates an IAM role that lets the knowledge base read that bucket
  3. creates a managed knowledge base and an S3 data source
  4. syncs (indexes) the files
  5. saves what it made to output/kb_resources.json (and a log of this run to output/create_kb.log), and writes the
     knowledge base ID into the settings.py of labs 1, 2, 6 and 7, reporting each edit (also in output/file_updates.log)

It is safe to run again: anything that already exists is reused. Every step prints the IDs and ARNs it works with."""
import json, sys, time
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

from lab_log import STATE_FILE, UPDATES_LOG, start_logging, update_setting

REGION = "us-east-1"
HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parent / "data"                     # the shared data/ folder at the course root
PREFIX = "data"                                   # S3 folder the files go in, and the data source's inclusion prefix
KB_NAME = "agentcore-lab-kb"
ROLE_NAME = "AgentCoreLabKnowledgeBaseRole"
DS_NAME = "lab-documents"
SETTINGS_FILES = [HERE.parent / lab / "settings.py" for lab in ("lab1", "lab2", "lab6", "lab7")]

START = time.time()


def log(msg="", indent=0):
    """Print a message with the time since the script started, e.g. [ 42s]."""
    print(f"[{time.time() - START:4.0f}s] {'  ' * indent}{msg}" if msg else "", flush=True)


def step(msg):
    print(f"\n==> {msg}", flush=True)


def trust_policy(account):
    return {"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Principal": {"Service": "bedrock.amazonaws.com"}, "Action": "sts:AssumeRole",
        "Condition": {"StringEquals": {"aws:SourceAccount": account},
                      "ArnLike": {"aws:SourceArn": f"arn:aws:bedrock:{REGION}:{account}:knowledge-base/*"}}}]}


def s3_read_policy(bucket, account):
    return {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": ["s3:ListBucket"], "Resource": f"arn:aws:s3:::{bucket}",
         "Condition": {"StringEquals": {"aws:ResourceAccount": account}}},
        {"Effect": "Allow", "Action": ["s3:GetObject"], "Resource": f"arn:aws:s3:::{bucket}/{PREFIX}/*",
         "Condition": {"StringEquals": {"aws:ResourceAccount": account}}}]}


def kb_request(role_arn):
    return dict(name=KB_NAME, description="Knowledge base for the AgentCore labs", roleArn=role_arn,
                knowledgeBaseConfiguration={"type": "MANAGED",
                                            "managedKnowledgeBaseConfiguration": {"embeddingModelType": "MANAGED"}})


def data_source_request(kb_id, bucket, account):
    return dict(knowledgeBaseId=kb_id, name=DS_NAME,
                dataSourceConfiguration={
                    "type": "MANAGED_KNOWLEDGE_BASE_CONNECTOR",
                    "managedKnowledgeBaseConnectorConfiguration": {"connectorParameters": {
                        "type": "S3", "version": "1",
                        "connectionConfiguration": {"bucketName": bucket, "bucketOwnerAccountId": account},
                        "filterConfiguration": {"inclusionPrefixes": [PREFIX], "maxFileSizeInMegaBytes": "50"}}}})


def main():
    log_path = start_logging("create_kb")
    print(f"logging to {log_path.relative_to(HERE.parent)}")
    files = [f for f in DATA_DIR.iterdir() if f.is_file() and not f.name.startswith(".")] if DATA_DIR.exists() else []
    if not files:
        sys.exit(f"No files found in {DATA_DIR}. Put the documents to index there first.")

    ident = boto3.client("sts", region_name=REGION).get_caller_identity()
    account = ident["Account"]
    s3 = boto3.client("s3", region_name=REGION)
    iam = boto3.client("iam")
    agent = boto3.client("bedrock-agent", region_name=REGION)
    bucket = f"agentcore-lab-kb-{account}-{REGION}"
    bucket_arn = f"arn:aws:s3:::{bucket}"

    step("0/5 Who and where")
    log(f"signed in as   {ident['Arn']}")
    log(f"AWS account    {account}")
    log(f"region         {REGION}")
    log(f"files to index {len(files)} from {DATA_DIR}")

    step(f"1/5 S3 bucket {bucket}")
    try:
        s3.head_bucket(Bucket=bucket)
        log("bucket already exists, reusing it")
    except ClientError as e:
        log(f"bucket not found ({e.response['Error']['Code']}), creating it")
        s3.create_bucket(Bucket=bucket)           # us-east-1 needs no LocationConstraint
        s3.put_public_access_block(Bucket=bucket, PublicAccessBlockConfiguration={
            "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": True, "RestrictPublicBuckets": True})
        log("bucket created, public access blocked")
    log(f"bucket ARN     {bucket_arn}")
    for f in files:
        key = f"{PREFIX}/{f.name}"
        s3.upload_file(str(f), bucket, key)
        log(f"uploaded       s3://{bucket}/{key}  ({f.stat().st_size / 1024:,.0f} KB)")

    step(f"2/5 IAM role {ROLE_NAME}")
    try:
        role_arn = iam.create_role(RoleName=ROLE_NAME, AssumeRolePolicyDocument=json.dumps(trust_policy(account)),
                                   Description="Lets the AgentCore labs knowledge base read its S3 bucket")["Role"]["Arn"]
        log("role created")
        new_role = True
    except iam.exceptions.EntityAlreadyExistsException:
        role_arn = iam.get_role(RoleName=ROLE_NAME)["Role"]["Arn"]
        log("role already exists, reusing it")
        new_role = False
    log(f"role ARN       {role_arn}")
    log(f"trust          bedrock.amazonaws.com, only for knowledge bases in account {account}")
    iam.put_role_policy(RoleName=ROLE_NAME, PolicyName="ReadLabBucket", PolicyDocument=json.dumps(s3_read_policy(bucket, account)))
    log(f"permissions    inline policy ReadLabBucket: s3:ListBucket on {bucket_arn}, s3:GetObject on {bucket_arn}/{PREFIX}/*")
    if new_role:
        log("waiting 15s for the new role to become usable...")
        time.sleep(15)

    step(f"3/5 Knowledge base {KB_NAME} and data source {DS_NAME}")
    kb_id = next((k["knowledgeBaseId"] for k in agent.list_knowledge_bases()["knowledgeBaseSummaries"] if k["name"] == KB_NAME), None)
    if kb_id:
        log(f"knowledge base already exists, reusing it: {kb_id}")
    else:
        for attempt in range(6):                  # a brand-new role can take a moment to propagate
            try:
                kb_id = agent.create_knowledge_base(**kb_request(role_arn))["knowledgeBase"]["knowledgeBaseId"]
                break
            except ClientError as e:
                if attempt == 5 or e.response["Error"]["Code"] not in ("ValidationException", "AccessDeniedException"):
                    raise
                log(f"role not ready yet ({e.response['Error']['Code']}), retrying in 10s... (attempt {attempt + 1}/6)")
                time.sleep(10)
        log(f"knowledge base created: {kb_id}")
    last = None
    while True:
        kb = agent.get_knowledge_base(knowledgeBaseId=kb_id)["knowledgeBase"]
        if kb["status"] != last:
            log(f"knowledge base status: {kb['status']}")
            last = kb["status"]
        if kb["status"] == "ACTIVE":
            break
        if kb["status"] in ("FAILED", "DELETE_UNSUCCESSFUL"):
            sys.exit(f"Knowledge base status is {kb['status']}: {kb.get('failureReasons', 'check the console for details')}")
        time.sleep(10)
    kb_arn = kb["knowledgeBaseArn"]
    log(f"knowledge base ID   {kb_id}")
    log(f"knowledge base ARN  {kb_arn}")
    log(f"embedding           {kb['knowledgeBaseConfiguration']['managedKnowledgeBaseConfiguration']['embeddingModelType']}")
    log(f"service role        {kb['roleArn']}")

    sources = agent.list_data_sources(knowledgeBaseId=kb_id)["dataSourceSummaries"]
    if sources:
        ds_id = sources[0]["dataSourceId"]
        log(f"data source already exists, reusing it: {ds_id}")
    else:
        ds_id = agent.create_data_source(**data_source_request(kb_id, bucket, account))["dataSource"]["dataSourceId"]
        log(f"data source created: {ds_id}")
    last = None
    while True:
        ds = agent.get_data_source(knowledgeBaseId=kb_id, dataSourceId=ds_id)["dataSource"]
        if ds["status"] != last:
            log(f"data source status: {ds['status']}")
            last = ds["status"]
        if ds["status"] == "AVAILABLE":
            break
        if ds["status"] == "FAILED":
            sys.exit(f"The data source failed to create: {ds.get('failureReasons', 'check the console for details')}")
        time.sleep(10)
    log(f"data source ID      {ds_id}")
    log(f"reads from          s3://{bucket}/{PREFIX}/")

    STATE_FILE.parent.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps({
        "knowledge_base_id": kb_id, "knowledge_base_arn": kb_arn, "data_source_id": ds_id,
        "bucket": bucket, "bucket_arn": bucket_arn, "role_name": ROLE_NAME, "role_arn": role_arn,
        "account": account, "region": REGION}, indent=2))
    log(f"saved resource list to {STATE_FILE.relative_to(HERE.parent)}")

    step("4/5 Syncing (indexing) your files. This can take a few minutes")
    job = agent.start_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id)["ingestionJob"]
    log(f"ingestion job ID: {job['ingestionJobId']}")
    last = None
    while job["status"] in ("STARTING", "IN_PROGRESS"):
        if job["status"] != last:
            log(f"sync status: {job['status']}")
            last = job["status"]
        time.sleep(10)
        job = agent.get_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id,
                                      ingestionJobId=job["ingestionJobId"])["ingestionJob"]
    log(f"sync status: {job['status']}")
    stats = job.get("statistics", {})
    log("documents: scanned={numberOfDocumentsScanned} new={numberOfNewDocumentsIndexed} modified={numberOfModifiedDocumentsIndexed} "
        "deleted={numberOfDocumentsDeleted} failed={numberOfDocumentsFailed}".format(
            **{k: stats.get(k, 0) for k in ("numberOfDocumentsScanned", "numberOfNewDocumentsIndexed",
                                            "numberOfModifiedDocumentsIndexed", "numberOfDocumentsDeleted", "numberOfDocumentsFailed")}))
    if job["status"] != "COMPLETE":
        sys.exit(f"Sync ended with status {job['status']}: {job.get('failureReasons', '')}")

    step("5/5 Writing your knowledge base ID into the later labs' settings.py files")
    log("these files belong to other labs; this script edits only the KB_ID line in each:")
    results = [update_setting(path, "KB_ID", kb_id, "create_kb.py") for path in SETTINGS_FILES]
    log(f"{results.count('UPDATED')} updated, {results.count('UNCHANGED')} already correct, {results.count('SKIPPED')} skipped")
    log(f"every change is also listed in {UPDATES_LOG.relative_to(HERE.parent)}")
    if "SKIPPED" in results:
        log("WARNING: some files were skipped. Set KB_ID by hand in those files (see the lines above).")

    print("\n" + "=" * 70)
    print("Done. What exists in your account now:")
    print(f"  knowledge base  {kb_id}\n                  {kb_arn}")
    print(f"  data source     {ds_id}  (reads s3://{bucket}/{PREFIX}/)")
    print(f"  S3 bucket       {bucket}\n                  {bucket_arn}")
    print(f"  IAM role        {role_arn}")
    print("=" * 70)
    print("Test it:   python lab0/check_kb.py")
    print("Remember to delete it when you finish the course: python lab0/delete_kb.py")


if __name__ == "__main__":
    main()
