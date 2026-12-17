
from uuid import uuid4

from app.agents.routing_graph import run_routing_graph, routing_graph

USER_ID = 1
DEPARTMENT_ID = 2
IS_ADMIN = False

# Unique thread ID for this test
THREAD_ID = f"secure-memory-test-{uuid4().hex}"

# Checkpointer uses user-scoped thread IDs
SECURE_THREAD_ID = f"user-{USER_ID}:{THREAD_ID}"


def ask(question):
    return run_routing_graph(
        question,
        user_id=USER_ID,
        department_id=DEPARTMENT_ID,
        is_admin=IS_ADMIN,
        thread_id=THREAD_ID,
    )


print("\nTEST 1: Initial question")

result1 = ask("How many paid leaves do I get?")
print("Route:", result1["route"])
print("Answer:", result1.get("rag_result", {}).get("answer"))


print("\nTEST 2: Follow-up question")

result2 = ask("Who approves it?")
print("Route:", result2["route"])
print("Answer:", result2.get("rag_result", {}).get("answer"))


print("\nTEST 3: Verify saved conversation")

config = {
    "configurable": {
        "thread_id": SECURE_THREAD_ID
    }
}

state = routing_graph.get_state(config)
history = state.values.get("conversation_history", [])

print("History messages:", len(history))

for item in history:
    print(item["role"], ":", item["content"])

assert len(history) == 4, (
    f"Expected 4 history messages, found {len(history)}"
)

assert history[-2]["role"] == "user"
assert history[-2]["content"] == "Who approves it?"

print("\nSECURE CONVERSATION MEMORY TEST PASSED")
