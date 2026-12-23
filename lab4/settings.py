"""Edit these values before you run this lab."""
REGION = "us-east-1"
# Your deployed agent's ARN from Lab 1. Filled in for you by `python lab1/get_runtime_info.py`.
# Lab 4 talks to Memory directly, so it only needs this if you later want to invoke the deployed agent.
AGENT_ARN = "<set by lab1/get_runtime_info.py>"
# The memory's name. AWS adds a random suffix to make its ID (AgentCoreLabLongTermMemory-AbC123xyz), which ltm_create.py
# saves to lab4/output/memory.json. If a memory with this name already exists, ltm_create.py reuses it instead of creating another.
MEMORY_NAME = "AgentCoreLabLongTermMemory"
# Who the memories belong to. Long-term records are stored per actor (e.g. /preferences/student/), so keep it the same in every script.
ACTOR_ID = "student"
# Filled in for you by ltm_create.py once the memory exists (also saved, with more detail, in lab4/output/memory.json).
MEMORY_ID = "<set by lab4/ltm_create.py>"
MEMORY_ARN = "<set by lab4/ltm_create.py>"
