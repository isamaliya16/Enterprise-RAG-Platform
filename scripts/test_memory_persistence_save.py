
from app.agents.routing_graph import run_routing_graph, routing_graph

USER_ID = 1
DEPARTMENT_ID = 2
THREAD_ID = "secure-persistence-test-001"

SECURE_THREAD_ID = f"user-{USER_ID}:{THREAD_ID}"

result = run_routing_graph(
    "Explain Python functions.",
    user_id=USER_ID,
    department_id=DEPARTMENT_ID,
    is_admin=False,
    thread_id=THREAD_ID,
)

print("\nAnswer:")
print(result.get("general_result") or result.get("rag_result", {}).get("answer"))

config = {
    "configurable": {
        "thread_id": SECURE_THREAD_ID
    }
}

state = routing_graph.get_state(config)
history = state.values.get("conversation_history", [])

assert len(history) == 2
assert "Explain Python functions." in history[0]["content"]

print("\nConversation saved and verified in SQLite.")
print("User ID:", USER_ID)
print("Secure Thread ID:", SECURE_THREAD_ID)
print("History messages:", len(history))

print("\nSECURE MEMORY PERSISTENCE TEST PASSED")
