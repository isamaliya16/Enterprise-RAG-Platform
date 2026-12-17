
from app.agents.routing_graph import run_routing_graph

USER_ID = 1
THREAD_ID = "persistence-restart-test-001"

result = run_routing_graph(
    "Explain the difference between Python lists and tuples.",
    user_id=USER_ID,
    department_id=2,
    is_admin=False,
    thread_id=THREAD_ID,
)

print("\nRoute:", result["route"])
print("Saved conversation thread:", f"user-{USER_ID}:{THREAD_ID}")
print("PERSISTENCE WRITE COMPLETED")
