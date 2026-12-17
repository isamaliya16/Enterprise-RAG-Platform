
from app.agents.routing_graph import run_routing_graph, routing_graph

USER_A_ID = 1
USER_B_ID = 2

# Both users intentionally use the SAME thread ID.
SHARED_THREAD = "security-shared-thread-test-001"


def ask(user_id, question):
    return run_routing_graph(
        question,
        user_id=user_id,
        department_id=2 if user_id == USER_A_ID else None,
        is_admin=False,
        thread_id=SHARED_THREAD,
    )


def get_history(user_id):
    secure_thread_id = f"user-{user_id}:{SHARED_THREAD}"

    config = {
        "configurable": {
            "thread_id": secure_thread_id
        }
    }

    state = routing_graph.get_state(config)
    return state.values.get("conversation_history", [])


print("\nTEST 1: User A")
ask(USER_A_ID, "Explain Python variables.")
history_a = get_history(USER_A_ID)

print("User A messages:", len(history_a))


print("\nTEST 2: User B uses the SAME thread ID")
ask(USER_B_ID, "Explain database indexing.")
history_b = get_history(USER_B_ID)

print("User B messages:", len(history_b))


print("\nTEST 3: Verify user isolation")

history_a_text = str(history_a).lower()
history_b_text = str(history_b).lower()

assert len(history_a) == 2
assert len(history_b) == 2

assert "python variables" in history_a_text
assert "database indexing" not in history_a_text

assert "database indexing" in history_b_text
assert "python variables" not in history_b_text

print("PASS: Same thread ID does not expose another user's history.")

print("\nSAME-THREAD USER ISOLATION TEST PASSED")
