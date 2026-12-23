"""Like invoke.py, but prints the answer as it streams. Use after deploying main_streaming.py.
Usage: python lab2/invoke_stream.py [session-id]"""
import boto3, json, sys, time, uuid
from lab_log import append_jsonl, log, log_only, resolve_arn, start_logging

REGION = "us-east-1"
start_logging("invoke_stream")
client = boto3.client("bedrock-agentcore", region_name=REGION)
arn, source = resolve_arn()
sid = sys.argv[1] if len(sys.argv) > 1 else str(uuid.uuid4())
log(f"runtime ARN      {arn}")
log(f"  (from {source})")
log(f"session          {sid}")
q = input("Q: ")
log_only(f"Q: {q}")

started = time.time()
resp = client.invoke_agent_runtime(agentRuntimeArn=arn, runtimeSessionId=sid,
                                   payload=json.dumps({"prompt": q}).encode())
log(f"HTTP status      {resp.get('statusCode')}   trace ID {resp.get('traceId')}")
first, lines, chars = None, 0, 0
for line in resp["response"].iter_lines():
    if line:
        if first is None:
            first = time.time() - started
        lines += 1
        chars += len(line)
        print(line.decode(), flush=True)
total = time.time() - started
log(f"streamed {lines} lines ({chars} characters). First one after {first or 0:.1f}s, finished after {total:.1f}s")
append_jsonl("calls.jsonl", {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "session_id": sid, "trace_id": resp.get("traceId"),
                             "prompt": q, "streamed_lines": lines, "seconds_to_first_line": round(first or 0, 2),
                             "seconds_total": round(total, 2)})
