
from app.agents.routing_graph import run_routing_graph

USER_ID = 1
DEPARTMENT_ID = 2

question = "Explain Python programming."

print("User Question:", question)

result = run_routing_graph(
    question,
    user_id=USER_ID,
    department_id=DEPARTMENT_ID,
    is_admin=False,
    thread_id="secure-general-agent-test",
)

print("\nSelected Route:", result["route"])
print("Message:", result["message"])

print("\nGeneral AI Answer:")
print(result["general_result"])

assert result["route"] == "general_query"
assert result["general_result"]
assert result["message"] == "General query completed."

print("\nGENERAL QUERY AGENT SECURITY TEST PASSED")
