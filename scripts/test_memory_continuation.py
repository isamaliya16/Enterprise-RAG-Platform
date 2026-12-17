
from app.agents.routing_graph import run_routing_graph, routing_graph

USER_ID = 1
THREAD_ID = "same-user-continuation-test-001"


def ask(question):
    return run_routing_graph(
        question,
        user_id=USER_ID,
        department_id=2,
        is_admin=False,
        thread_id=THREAD_ID,
    )


def get_history():
    config = {
        "configurable": {
            "thread_id": f"user-{USER_ID}:{THREAD_ID}"
        }
    }
    state = routing_graph.get_state(config)
    return state.values.get("conversation_history", [])


print("\nTEST 1: First question")

result1 = ask("Explain Python variables.")

history1 = get_history()
assert len(history1) == 2

print("History after first question:", len(history1))


print("\nTEST 2: Follow-up question")

result2 = ask("Give me a simple example of them.")

history2 = get_history()

print("Original follow-up:", result2["question"])
print("Rewritten follow-up:", result2["standalone_question"])
print("History after follow-up:", len(history2))


print("\nTEST 3: Verify continuation")

assert len(history2) == 4
assert history2[0]["content"] == "Explain Python variables."
assert history2[2]["content"] == "Give me a simple example of them."

assert result2["standalone_question"].strip()

print("PASS: Same user continued the conversation.")
print("\nSAME-USER CONTINUATION TEST PASSED")
