from app.agents.basic_graph import run_basic_agent


result = run_basic_agent(
    "How many paid leaves do employees receive?"
)

print("\nFinal Result:")
print(result)

assert result["status"] == "completed"
assert "paid leaves" in result["response"]

print("\nTEST PASSED")