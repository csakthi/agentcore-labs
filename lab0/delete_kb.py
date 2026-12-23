"""Delete everything create_kb.py made: the knowledge base, its S3 bucket and the IAM role.
This is permanent. It lists what it will delete and asks before it does anything.

Usage: python lab0/delete_kb.py              delete (after you confirm)
       python lab0/delete_kb.py --dry-run    only show what exists and what would be deleted"""
import json, sys, time
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

from lab_log import STATE_FILE, start_logging

start_logging("delete_kb")
HERE = Path(__file__).resolve().parent
DRY_RUN = "--dry-run" in sys.argv
START = time.time()


def log(msg):
    print(f"[{time.time() - START:4.0f}s] {msg}", flush=True)


if not STATE_FILE.exists():
    sys.exit("No output/kb_resources.json found, so there is nothing for this script to delete.\n"
             "If you created the knowledge base in the console, delete it there.")
state = json.loads(STATE_FILE.read_text())
region, kb_id, bucket, role = state["region"], state["knowledge_base_id"], state["bucket"], state["role_name"]

agent = boto3.client("bedrock-agent", region_name=region)
s3 = boto3.client("s3", region_name=region)
iam = boto3.client("iam")
ident = boto3.client("sts", region_name=region).get_caller_identity()

print(f"signed in as  {ident['Arn']}")
print(f"account       {ident['Account']}   region {region}\n")
if state.get("account") and state["account"] != ident["Account"]:
    sys.exit(f"output/kb_resources.json was made in account {state['account']}, but you are signed in to {ident['Account']}. Stopping.")


def kb_exists():
    try:
        return agent.get_knowledge_base(knowledgeBaseId=kb_id)["knowledgeBase"]
    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceNotFoundException":
            return None
        raise


# ---- look at what exists right now
print("Found in your account:")
kb = kb_exists()
sources = agent.list_data_sources(knowledgeBaseId=kb_id)["dataSourceSummaries"] if kb else []
if kb:
    print(f"  knowledge base  {kb_id}  ({kb['name']}, {kb['status']})")
    print(f"                  {kb['knowledgeBaseArn']}")
    for ds in sources:
        print(f"  data source     {ds['dataSourceId']}  ({ds['name']}, {ds['status']})")
else:
    print(f"  knowledge base  {kb_id}  already gone")
try:
    count = size = 0
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket):
        for o in page.get("Contents", []):
            count += 1
            size += o["Size"]
    print(f"  S3 bucket       {bucket}  ({count} objects, {size / 1024:,.0f} KB)")
    print(f"                  arn:aws:s3:::{bucket}")
    bucket_exists = True
except ClientError as e:
    print(f"  S3 bucket       {bucket}  not found ({e.response['Error']['Code']})")
    bucket_exists = False
try:
    role_arn = iam.get_role(RoleName=role)["Role"]["Arn"]
    print(f"  IAM role        {role}\n                  {role_arn}")
    role_exists = True
except ClientError as e:
    print(f"  IAM role        {role}  not found ({e.response['Error']['Code']})")
    role_exists = False

if DRY_RUN:
    sys.exit("\nDry run: nothing was deleted. Run without --dry-run to delete the items above.")
if not (kb or bucket_exists or role_exists):
    print("\nNothing left to delete.")
    STATE_FILE.unlink()
    sys.exit(0)
answer = input("\nThis permanently deletes everything listed above. Type 'yes' to confirm: ").strip().lower()
print(f"(you answered: {answer!r})")
if answer != "yes":
    sys.exit("Cancelled. Nothing was deleted.")
print()

# ---- 1. knowledge base (its data sources go first)
if kb:
    for ds in sources:
        log(f"deleting data source {ds['dataSourceId']}")
        agent.delete_data_source(knowledgeBaseId=kb_id, dataSourceId=ds["dataSourceId"])
    while agent.list_data_sources(knowledgeBaseId=kb_id)["dataSourceSummaries"]:
        log("  waiting for the data source(s) to finish deleting...")
        time.sleep(5)
    log(f"deleting knowledge base {kb_id}")
    agent.delete_knowledge_base(knowledgeBaseId=kb_id)
    while (current := kb_exists()) is not None:
        log(f"  knowledge base status: {current['status']}")
        time.sleep(10)
    log("knowledge base deleted")

# ---- 2. S3 bucket (it must be empty before it can be deleted)
if bucket_exists:
    log(f"emptying bucket {bucket}")
    deleted = 0
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket):
        objs = [{"Key": o["Key"]} for o in page.get("Contents", [])]
        if objs:
            s3.delete_objects(Bucket=bucket, Delete={"Objects": objs})
            deleted += len(objs)
    log(f"  deleted {deleted} objects")
    s3.delete_bucket(Bucket=bucket)
    log(f"deleted bucket {bucket}")

# ---- 3. IAM role (its inline policies go first)
if role_exists:
    for p in iam.list_role_policies(RoleName=role)["PolicyNames"]:
        iam.delete_role_policy(RoleName=role, PolicyName=p)
        log(f"deleted inline policy {p}")
    iam.delete_role(RoleName=role)
    log(f"deleted role {role}")

STATE_FILE.unlink()
log("removed output/kb_resources.json (this log stays in lab0/output/)")
print("\nDone. Everything create_kb.py made has been deleted.")
stale = [p.relative_to(HERE.parent).as_posix() + f":{n}" for p in sorted(HERE.parent.glob("lab*/settings.py"))
         for n, line in enumerate(p.read_text().splitlines(), 1) if line.startswith("KB_ID") and kb_id in line]
if stale:
    print(f"These files still point at the deleted knowledge base {kb_id}:")
    for where in stale:
        print(f"  {where}")
    print("This script does not edit other labs' files. Run create_kb.py again to set a new KB_ID, or change them by hand.")
