"""Call the deployed agent. Usage: python lab6/invoke.py [session-id] [user-id]
Logs the details of the call (session, user, trace ID, timing) to lab6/output/."""
import boto3, json, sys, time, uuid
from settings import REGION
from lab_log import append_jsonl, log, log_only, resolve_arn, start_logging

client = boto3.client("bedrock-agentcore", region_name=REGION)
_arn = None


def call(prompt, session_id, user_id="student"):
    global _arn
    if _arn is None:
        _arn, source = resolve_arn()
        log(f"runtime ARN  {_arn}")
        log(f"  (from {source})")
    started = time.time()
    resp = client.invoke_agent_runtime(
        agentRuntimeArn=_arn,
        runtimeSessionId=session_id,          # UUID: IDs must be 33+ chars
        payload=json.dumps({"prompt": prompt, "user_id": user_id}).encode(),
    )
    result = json.loads(resp["response"].read())
    elapsed = time.time() - started
    log(f"call: user={user_id} session={session_id} HTTP {resp.get('statusCode')} trace={resp.get('traceId')} took {elapsed:.1f}s")
    append_jsonl("calls.jsonl", {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "user_id": user_id, "session_id": session_id,
                                 "trace_id": resp.get("traceId"), "seconds": round(elapsed, 2),
                                 "prompt": prompt, "result": result})
    return result


if __name__ == "__main__":
    start_logging("invoke")
    sid = sys.argv[1] if len(sys.argv) > 1 else str(uuid.uuid4())
    user = sys.argv[2] if len(sys.argv) > 2 else "student"
    log(f"session {sid} | user {user}")
    q = input("Q: ")
    log_only(f"Q: {q}")
    print(call(q, sid, user))
