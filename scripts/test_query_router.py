
from app.services.query_router import classify_query


test_questions = [
    "How many paid leaves do employees receive?",
    "Explain Python programming.",
    "asdf xyz qwerty",
]

for question in test_questions:
    route = classify_query(question)

    print("\nQuestion:", question)
    print("Route:", route)

    assert route in {
        "document_search",
        "general_query",
        "unsupported",
    }

print("\nALL ROUTER TESTS PASSED")
