
from app.agents.routing_graph import run_routing_graph, routing_graph

# Two existing test-user IDs
USER_A_ID = 1
USER_B_ID = 2

THREAD_A = "employee-A-session"
THREAD_B = "employee-B-session"


def ask(user_id, thread_id, question):
    return run_routing_graph(
        question,
        user_id=user_id,
        department_id=2 if user_id == USER_A_ID else None,
        is_admin=False,
        thread_id=thread_id,
    )


def get_history(user_id, thread_id):
    secure_thread_id = f"user-{user_id}:{thread_id}"

    config = {
        "configurable": {
            "thread_id": secure_thread_id
        }
    }

    state = routing_graph.get_state(config)
    return state.values.get("conversation_history", [])


print("\nTEST 1: User A conversation")

result_a = ask(
    USER_A_ID,
    THREAD_A,
    "Explain Python variables.",
)

history_a = get_history(USER_A_ID, THREAD_A)

print("User A route:", result_a["route"])
print("User A history messages:", len(history_a))


print("\nTEST 2: User B conversation")

result_b = ask(
    USER_B_ID,
    THREAD_B,
    "Explain database indexing.",
)

history_b = get_history(USER_B_ID, THREAD_B)

print("User B route:", result_b["route"])
print("User B history messages:", len(history_b))


print("\nTEST 3: Verify isolation")

history_a_text = str(history_a).lower()
history_b_text = str(history_b).lower()

assert len(history_a) == 2
assert len(history_b) == 2

assert "python variables" in history_a_text
assert "database indexing" not in history_a_text

assert "database indexing" in history_b_text
assert "python variables" not in history_b_text

print("User A and User B histories are isolated.")

print("\nUSER-SCOPED MEMORY ISOLATION TEST PASSED")
