"""Call the deployed Runtime. Usage: python lab2/invoke.py [session-id]
Prints the answer and logs the details of the call (session, trace ID, timing) to lab2/output/."""
import boto3, json, sys, time, uuid
from lab_log import append_jsonl, log, log_only, resolve_arn, start_logging

REGION = "us-east-1"
client = boto3.client("bedrock-agentcore", region_name=REGION)


def call(prompt, session_id, arn):
    started = time.time()
    resp = client.invoke_agent_runtime(
        agentRuntimeArn=arn,
        runtimeSessionId=session_id,          # use a UUID: IDs must be long (33+ chars)
        payload=json.dumps({"prompt": prompt}).encode(),
    )
    result = json.loads(resp["response"].read())
    elapsed = time.time() - started
    log(f"HTTP status      {resp.get('statusCode')}")
    log(f"session          {resp.get('runtimeSessionId', session_id)}")
    log(f"trace ID         {resp.get('traceId')}")
    log(f"request ID       {resp['ResponseMetadata'].get('RequestId')}")
    log(f"took             {elapsed:.1f}s")
    append_jsonl("calls.jsonl", {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "session_id": session_id,
                                 "trace_id": resp.get("traceId"), "seconds": round(elapsed, 2),
                                 "prompt": prompt, "result": result})
    return result


if __name__ == "__main__":
    start_logging("invoke")
    arn, source = resolve_arn()
    sid = sys.argv[1] if len(sys.argv) > 1 else str(uuid.uuid4())
    log(f"runtime ARN      {arn}")
    log(f"  (from {source})")
    log(f"session          {sid}" + ("  (new)" if len(sys.argv) <= 1 else "  (reused)"))
    q = input("Q: ")
    log_only(f"Q: {q}")
    result = call(q, sid, arn)
    print()
    if "calls_in_this_vm" in result:
        log(f"calls_in_this_vm {result['calls_in_this_vm']}   <- 1 means a fresh microVM; higher means the same one was reused")
    print(result)
