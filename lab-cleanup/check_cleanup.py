"""Read-only: list what is still in your AWS account from these labs, so nothing keeps billing by accident.
Usage: python lab-cleanup/check_cleanup.py     (it changes nothing)

Anything it lists that you recognise as part of this course can be deleted (see the README, step 3). Anything that
belongs to something else of yours, leave alone."""
import boto3
from lab_log import COURSE_DIR, log, save_json, start_logging

REGION = "us-east-1"
start_logging("check_cleanup")
ident = boto3.client("sts", region_name=REGION).get_caller_identity()
log(f"signed in as {ident['Arn']}  (account {ident['Account']}, region {REGION})")
ctl = boto3.client("bedrock-agentcore-control", region_name=REGION)
found = {}


def paged(fn, key, **kw):
    out, token = [], None
    while True:
        r = fn(**kw, **({"nextToken": token} if token else {}))
        out += r.get(key, [])
        token = r.get("nextToken")
        if not token:
            return out


def section(title, items):
    found[title] = items
    print(f"\n{title}: {len(items)}")
    for line in items:
        print("   ", line)


section("AgentCore runtimes (Labs 1, 2, 6, 7)", [
    f"{r['agentRuntimeName']}  {r['status']}  {r['agentRuntimeArn']}" for r in paged(ctl.list_agent_runtimes, "agentRuntimes")])
section("AgentCore memories (Labs 3, 4 and the project's own)", [
    f"{m.get('id')}  {m.get('status')}  {m.get('arn')}" for m in paged(ctl.list_memories, "memories")])
section("Custom Code Interpreters (Lab 5 uses the built-in one, so this is normally empty)", [
    f"{c.get('name')}  {c.get('status')}  {c.get('codeInterpreterArn')}" for c in paged(ctl.list_code_interpreters, "codeInterpreterSummaries")])

agent = boto3.client("bedrock-agent", region_name=REGION)
section("Knowledge bases (Lab 0)", [
    f"{k['name']}  {k['status']}  {k['knowledgeBaseId']}" for k in paged(agent.list_knowledge_bases, "knowledgeBaseSummaries")])

s3 = boto3.client("s3", region_name=REGION)
section("S3 buckets made by Lab 0 (names start with agentcore-lab-kb-)", [
    f"{b['Name']}  arn:aws:s3:::{b['Name']}" for b in s3.list_buckets()["Buckets"] if b["Name"].startswith("agentcore-lab-kb-")])

iam = boto3.client("iam")
roles = [r for page in iam.get_paginator("list_roles").paginate() for r in page["Roles"]
         if r["RoleName"].startswith(("AgentCore", "AmazonBedrockExecutionRoleForKnowledgeBase"))]
section("IAM roles from the labs (names start with AgentCore...)", [f"{r['RoleName']}  {r['Arn']}" for r in roles])

cfn = boto3.client("cloudformation", region_name=REGION)
stacks = [s for page in cfn.get_paginator("list_stacks").paginate() for s in page["StackSummaries"]
          if s["StackName"].startswith("AgentCore-") and s["StackStatus"] != "DELETE_COMPLETE"]
section("CloudFormation stacks made by `agentcore deploy`", [f"{s['StackName']}  {s['StackStatus']}" for s in stacks])

total = sum(len(v) for v in found.values())
path = save_json("leftovers.json", found)
print()
log(f"{total} item(s) found. Saved to {path.relative_to(COURSE_DIR).as_posix()}")
if total:
    log("Delete what you no longer need: python run_cli.py lab-cleanup remove all --yes, then python run_cli.py lab-cleanup deploy --yes, "
        "python lab-cleanup/cleanup_memories.py, python lab0/delete_kb.py.")
else:
    log("Nothing left from the labs. Nothing here keeps billing.")
