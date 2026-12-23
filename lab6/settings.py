"""Edit these values before you run or deploy this lab."""
REGION = "us-east-1"
KB_ID = "<your knowledge base ID>"
# Chat model. Filled in for you by `python lab1/get_runtime_info.py` (copied from lab1/settings.py), or pick ONE yourself. Two options:
#   "global.anthropic.claude-sonnet-4-6"   a Claude model
#   "us.amazon.ergo-1.0"                   a relatively cheaper, still viable alternative
# If you get AccessDeniedException, enable that model for your account in the Bedrock console.
CHAT_MODEL_ID = "<set by lab1/get_runtime_info.py>"
# Your deployed agent. Filled in for you by `python lab1/get_runtime_info.py`.
AGENT_ARN = "<set by lab1/get_runtime_info.py>"
AGENT_MEMORY_ID = "<set by lab1/get_runtime_info.py>"     # the memory `agentcore` created for the agent (env var MEMORY_AGENTMEMORY_ID)
