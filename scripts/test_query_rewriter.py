
from app.services.query_rewriter import rewrite_query


test_questions = [
    "How many leaves do I get?",
    "Can employees work remotely?",
    "What about holidays?",
    "Who must approve employee leave requests?",
    "How many days can employees work from home?",
]

print("\nQUERY REWRITING TEST")
print("=" * 60)

for question in test_questions:
    print(f"\nOriginal:  {question}")

    try:
        rewritten = rewrite_query(question)
        print(f"Rewritten: {rewritten}")

        if rewritten.strip():
            print("Status: PASSED")
        else:
            print("Status: FAILED")

    except Exception as exc:
        print(f"Status: FAILED - {exc}")

print("\n" + "=" * 60)
