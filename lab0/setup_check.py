"""Run this after the one-time setup. It checks your machine and prints what (if anything) to fix.
Usage: python lab0/setup_check.py"""
import importlib.util, shutil, subprocess, sys

problems = []


def check(label, ok, detail="", fix=""):
    print(f"[{'ok' if ok else 'FIX'}] {label}" + (f": {detail}" if detail else ""))
    if not ok:
        problems.append(f"{label}: {fix}")


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return r.returncode == 0, (r.stdout or r.stderr).strip()
    except Exception as e:
        return False, str(e)


v = sys.version_info
check("Python 3.10+", v >= (3, 10), f"{v.major}.{v.minor}.{v.micro}", "install Python 3.10 or later")
check("running inside a virtual environment", sys.prefix != sys.base_prefix, "",
      "python -m venv .venv && source .venv/bin/activate")

ok, out = run(["node", "--version"]) if shutil.which("node") else (False, "")
check("Node.js 20.12+", ok and tuple(int(x) for x in out.lstrip("v").split(".")[:2]) >= (20, 12), out,
      "install Node.js 20.12 or later")

ok, out = run(["agentcore", "--version"]) if shutil.which("agentcore") else (False, "")
check("AgentCore CLI", ok, out.splitlines()[0] if out else "",
      "npm install -g @aws/agentcore (if it errors, pip uninstall bedrock-agentcore-starter-toolkit, then open a new terminal)")

for mod, pkg in [("bedrock_agentcore", "bedrock-agentcore"), ("strands", "strands-agents"),
                 ("strands_tools", "strands-agents-tools"), ("boto3", "boto3")]:
    check(f"package {pkg}", importlib.util.find_spec(mod) is not None, "", f"pip install {pkg}")

try:
    import boto3
    ident = boto3.client("sts").get_caller_identity()
    region = boto3.session.Session().region_name
    check("AWS credentials", True, ident["Arn"])
    check("AWS region is us-east-1", region == "us-east-1", str(region), "export AWS_REGION=us-east-1")
except Exception as e:
    check("AWS credentials", False, str(e).splitlines()[0][:100], "configure credentials, then run: aws sts get-caller-identity")

print()
if problems:
    print("Fix these, then run this script again:")
    for p in problems:
        print("  -", p)
    sys.exit(1)
print("All set. Continue with Lab 0.")
