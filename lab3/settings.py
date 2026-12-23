"""Edit these values before you run this lab."""
REGION = "us-east-1"
# Your deployed agent's ARN from Lab 1. Filled in for you by `python lab1/get_runtime_info.py`.
# Lab 3 talks to Memory directly, so it only needs this if you later want to invoke the deployed agent.
AGENT_ARN = "<set by lab1/get_runtime_info.py>"
# The memory's name. AWS adds a random suffix to make its ID (AgentCoreLabShortTermMemory-AbC123xyz), which stm_create.py
# saves to lab3/output/memory.json. If a memory with this name already exists, stm_create.py reuses it instead of creating another.
MEMORY_NAME = "AgentCoreLabShortTermMemory"
ACTOR_ID = "student"
# Filled in for you by stm_create.py once the memory exists (also saved, with more detail, in lab3/output/memory.json).
MEMORY_ID = "<set by lab3/stm_create.py>"
MEMORY_ARN = "<set by lab3/stm_create.py>"
