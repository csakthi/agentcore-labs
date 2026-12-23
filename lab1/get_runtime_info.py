"""After `agentcore deploy`: find your deployed agent and save its details (ARN, ID, version, role, log group...).
Usage: python lab1/get_runtime_info.py              finds the runtime whose name starts with "RagAgent"
       python lab1/get_runtime_info.py <name-part>  use a different name, or pick one of several matches

The ARN is saved to lab1/output/runtime.json. Labs 2 and 6 read it from there. It also fills in the settings.py of the later labs: AGENT_ARN (labs 2, 3, 4, 6, 7), AGENT_MEMORY_ID (6, 7), and
your CHAT_MODEL_ID and KB_ID from lab1/settings.py (2, 5, 6, 7)
(each change is printed and added to lab1/output/file_updates.log), so you don't have to copy it by hand."""
import re
import sys
import boto3
from lab_log import COURSE_DIR, log, save_json, start_logging, update_setting

REGION = "us-east-1"
name_part = sys.argv[1] if len(sys.argv) > 1 else "RagAgent"
start_logging("get_runtime_info")

ident = boto3.client("sts", region_name=REGION).get_caller_identity()
log(f"signed in as {ident['Arn']}  (account {ident['Account']}, region {REGION})")
ctl = boto3.client("bedrock-agentcore-control", region_name=REGION)

runtimes = []
for page in ctl.get_paginator("list_agent_runtimes").paginate():
    runtimes += page["agentRuntimes"]
log(f"{len(runtimes)} agent runtime(s) in this account and region:")
for r in runtimes:
    print(f"    {r['agentRuntimeName']:<40} {r['status']:<10} {r['agentRuntimeId']}")

matches = [r for r in runtimes if name_part.lower() in r["agentRuntimeName"].lower()]
if not matches:
    sys.exit(f"\nNo runtime name contains {name_part!r}. Did `agentcore deploy` finish? "
             f"Try: python lab1/get_runtime_info.py <part of the name above>")
if len(matches) > 1:
    sys.exit(f"\n{len(matches)} runtimes match {name_part!r}. Run again with a more specific part of the name.")

rt = ctl.get_agent_runtime(agentRuntimeId=matches[0]["agentRuntimeId"])
endpoints = ctl.list_agent_runtime_endpoints(agentRuntimeId=rt["agentRuntimeId"]).get("runtimeEndpoints", [])
info = {
    "name": rt["agentRuntimeName"], "id": rt["agentRuntimeId"], "arn": rt["agentRuntimeArn"],
    "status": rt["status"], "version": rt.get("agentRuntimeVersion"),
    "execution_role_arn": rt.get("roleArn"), "protocol": rt.get("protocolConfiguration"),
    "network_mode": rt.get("networkConfiguration", {}).get("networkMode"),
    "environment_variable_names": sorted(rt.get("environmentVariables", {})),   # names only, never values
    "memory_id": rt.get("environmentVariables", {}).get("MEMORY_AGENTMEMORY_ID"),       # an ID, not a secret
    "created_at": rt.get("createdAt"), "last_updated_at": rt.get("lastUpdatedAt"),
    "log_group": f"/aws/bedrock-agentcore/runtimes/{rt['agentRuntimeId']}-DEFAULT",
    "endpoints": [{"name": e.get("name"), "arn": e.get("agentRuntimeEndpointArn"), "status": e.get("status"),
                   "live_version": e.get("liveVersion")} for e in endpoints],
    "region": REGION, "account": ident["Account"],
}
print()
log(f"runtime        {info['name']}  ({info['status']})")
log(f"  ID           {info['id']}")
log(f"  ARN          {info['arn']}")
log(f"  version      {info['version']}")
log(f"  exec. role   {info['execution_role_arn']}   <- the IAM role whose permissions the deployed agent has")
log(f"  log group    {info['log_group']}")
log(f"  env vars     {', '.join(info['environment_variable_names']) or '(none)'}   (names only)")
for e in info["endpoints"]:
    log(f"  endpoint     {e['name']}  ({e['status']}, version {e['live_version']})  {e['arn']}")
path = save_json("runtime.json", info)
log(f"saved to {path.relative_to(COURSE_DIR).as_posix()}. Labs 2 and 6 will find the ARN there.")
print()
log("filling in the settings.py of the later labs with what this lab knows (each change is also added to lab1/output/file_updates.log):")
me = "lab1/get_runtime_info.py"
memory_id = rt.get("environmentVariables", {}).get("MEMORY_AGENTMEMORY_ID")      # the memory `agentcore` made for the agent
for lab in ("lab2", "lab3", "lab4", "lab6", "lab7"):
    update_setting(COURSE_DIR / lab / "settings.py", "AGENT_ARN", info["arn"], me)
if memory_id:
    for lab in ("lab6", "lab7"):
        update_setting(COURSE_DIR / lab / "settings.py", "AGENT_MEMORY_ID", memory_id, me)
else:
    log("  this runtime has no MEMORY_AGENTMEMORY_ID environment variable, so AGENT_MEMORY_ID was not set")
# What you chose in lab1/settings.py (chat model, knowledge base) is passed on, unless it is still a placeholder.
mine = (COURSE_DIR / "lab1" / "settings.py").read_text()
for name, labs in (("CHAT_MODEL_ID", ("lab2", "lab5", "lab6", "lab7")), ("KB_ID", ("lab2", "lab6", "lab7"))):
    m = re.search(rf'^{name} = "([^"]*)"', mine, re.M)
    if not m or m.group(1).startswith("<"):
        log(f"  {name} in lab1/settings.py is still a placeholder, so it was not copied to the other labs")
        continue
    for lab in labs:
        update_setting(COURSE_DIR / lab / "settings.py", name, m.group(1), me)
print(f"\nOr set it yourself:  export AGENT_ARN={info['arn']}")
