
from app.agents.routing_graph import routing_graph

USER_ID = 1
THREAD_ID = "persistence-restart-test-001"

config = {
    "configurable": {
        "thread_id": f"user-{USER_ID}:{THREAD_ID}"
    }
}

state = routing_graph.get_state(config)
history = state.values.get("conversation_history", [])

print("Messages recovered:", len(history))

for item in history:
    print(f"{item['role']}: {item['content']}")

assert len(history) == 2
assert "lists and tuples" in history[0]["content"].lower()

print("\nSQLITE PERSISTENCE TEST PASSED")
