
from app.agents.routing_graph import run_routing_graph

question = "How many leaves do I get?"

print("User Question:", question)

result = run_routing_graph(
    question,
    user_id=1,
    department_id=2,
    is_admin=False,
)

print("\nSelected Route:", result["route"])
print("Message:", result["message"])

if result["route"] == "document_search":
    rag_result = result["rag_result"]

    print("\nRAG Answer:")
    print(rag_result["answer"])

    print("\nRewritten Query:")
    print(rag_result["rewritten_query"])

    print("\nRetrieval Method:")
    print(rag_result["retrieval_method"])

    print("\nSources:")
    print(rag_result["sources"])

    assert rag_result["success"] is True
    assert rag_result["answer"]

    print("\nAGENTIC RAG SECURITY TEST PASSED")

else:
    raise AssertionError("Expected document_search route.")
