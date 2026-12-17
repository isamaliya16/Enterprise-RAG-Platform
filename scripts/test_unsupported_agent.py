
from app.agents.routing_graph import run_routing_graph

USER_ID = 1
DEPARTMENT_ID = 2

question = "asdf xyz qwerty"

print("User Question:", question)

result = run_routing_graph(
    question,
    user_id=USER_ID,
    department_id=DEPARTMENT_ID,
    is_admin=False,
    thread_id="secure-unsupported-test",
)

print("\nSelected Route:", result["route"])
print("Message:", result["message"])

assert result["route"] == "unsupported"
assert result["message"]
assert result["rag_result"] is None

print("\nUNSUPPORTED QUERY AGENT SECURITY TEST PASSED")
