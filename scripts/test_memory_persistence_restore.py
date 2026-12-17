
from app.agents.routing_graph import routing_graph

THREAD_ID = "persistence-test-001"

config = {
    "configurable": {
        "thread_id": THREAD_ID
    }
}

state = routing_graph.get_state(config)

history = state.values.get("conversation_history", [])

print("Restored history messages:", len(history))

for item in history:
    print(item["role"], ":", item["content"])

assert len(history) == 2
assert "paid leaves" in history[0]["content"].lower()

print("\nMEMORY PERSISTENCE TEST PASSED")
