"""Edit these values before you run or deploy this lab."""
REGION = "us-east-1"
KB_ID = "<your knowledge base ID>"
# Pick ONE chat model and put its ID in CHAT_MODEL_ID below. Two options:
#   "global.anthropic.claude-sonnet-4-6"   a Claude model
#   "us.amazon.ergo-1.0"                   a relatively cheaper, still viable alternative
# If you get AccessDeniedException, enable that model for your account in the Bedrock console.
CHAT_MODEL_ID = "<your Claude model or inference profile ID>"
