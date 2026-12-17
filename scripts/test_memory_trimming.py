
from app.agents.routing_graph import run_routing_graph, routing_graph

USER_ID = 1
DEPARTMENT_ID = 2
IS_ADMIN = False

THREAD_ID = "secure-memory-trimming-001"
SECURE_THREAD_ID = f"user-{USER_ID}:{THREAD_ID}"


# Generate 6 conversation turns = 12 messages.
for i in range(1, 7):
    print(f"\nConversation turn {i}")

    result = run_routing_graph(
        f"Explain Python programming concept number {i}.",
        user_id=USER_ID,
        department_id=DEPARTMENT_ID,
        is_admin=IS_ADMIN,
        thread_id=THREAD_ID,
    )

    print("Route:", result["route"])


# Read saved history using the secure thread ID.
config = {
    "configurable": {
        "thread_id": SECURE_THREAD_ID
    }
}

state = routing_graph.get_state(config)
history = state.values.get("conversation_history", [])

print("\nFinal history message count:", len(history))

for message in history:
    print(message["role"], ":", message["content"][:100])


# Verify only the latest 10 messages remain.
assert len(history) == 10, (
    f"Expected 10 messages, found {len(history)}"
)

history_text = str(history).lower()

# First turn should have been removed.
assert "concept number 1" not in history_text

# Second through sixth turns should remain.
for i in range(2, 7):
    assert f"concept number {i}" in history_text

print("\nSECURE MEMORY TRIMMING TEST PASSED")
