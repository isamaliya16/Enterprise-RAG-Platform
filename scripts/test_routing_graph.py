
from app.agents.routing_graph import run_routing_graph

USER_ID = 1
DEPARTMENT_ID = 2

test_questions = [
    "How many paid leaves do employees receive?",
    "Explain Python programming.",
    "asdf xyz qwerty",
]

for index, question in enumerate(test_questions, start=1):
    print("\n" + "=" * 55)
    print(f"TEST {index}: {question}")

    result = run_routing_graph(
        question,
        user_id=USER_ID,
        department_id=DEPARTMENT_ID,
        is_admin=False,
        thread_id=f"secure-routing-test-{index}",
    )

    print("Selected Route:", result["route"])
    print("Message:", result["message"])

    assert result["route"] in {
        "document_search",
        "general_query",
        "unsupported",
    }

print("\nALL SECURE LANGGRAPH ROUTING TESTS PASSED")
