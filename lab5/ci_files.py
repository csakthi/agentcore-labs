"""Step 2: push a file into the sandbox, run code over it, pull the result out."""
import time
from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
from settings import REGION
from lab_log import log, start_logging

start_logging("ci_files")
ci = CodeInterpreter(REGION)
session_id = ci.start()
log(f"sandbox session {session_id}   (interpreter: {ci.identifier})")


def run(code):
    resp = ci.invoke("executeCode", {"language": "python", "code": code})
    for event in resp["stream"]:
        for item in event["result"].get("content", []):
            if item["type"] == "text":
                print(item["text"])


def show(label, resp):
    log(label)
    for event in resp["stream"]:
        print("   ", event["result"])


try:
    log("writing rents.csv into the sandbox")
    ci.invoke("writeFiles", {"content": [{"path": "rents.csv",
        "text": "month,rent,expenses\nJan,2400,610\nFeb,2400,455\nMar,2450,1290\n"}]})
    log("running pandas over it")
    run("""
import pandas as pd
df = pd.read_csv('rents.csv')
df['net'] = df.rent - df.expenses
print(df)
print('total net:', df.net.sum())
df.to_csv('net.csv', index=False)
""")
    show("files now in the sandbox:", ci.invoke("listFiles", {"directoryPath": ""}))
    show("contents of net.csv:", ci.invoke("readFiles", {"paths": ["net.csv"]}))
    show("installed packages (first 40):", ci.invoke("executeCommand", {"command": "pip list | head -40"}))
finally:
    ci.stop()
    log(f"sandbox session {session_id} stopped")
