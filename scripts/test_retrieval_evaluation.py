
from app.services.vector_store import search_hybrid_chunks

DEPARTMENT_ID = 2
IS_ADMIN = False

test_cases = [
    {
        "question": "Employee annual paid leave entitlement",
        "should_find": False,
    },
    {
        "question": "Weekly work from home allowance for employees",
        "should_find": False,
    },
    {
        "question": "Company annual revenue",
        "should_find": False,
    },
]

passed = 0
total = len(test_cases)

print("Starting Department-Secure Retrieval Evaluation...\n")

for index, test in enumerate(test_cases, start=1):
    question = test["question"]

    print(f"\nTest {index}: {question}")

    results = search_hybrid_chunks(
        query=question,
        limit=5,
        department_id=DEPARTMENT_ID,
        is_admin=IS_ADMIN,
    )

    success = len(results) == 0

    if success:
        passed += 1
        print("Result: PASSED")
    else:
        print("Result: FAILED")
        print("Unexpected retrieved chunks:", len(results))

    print("-" * 60)

accuracy = (passed / total) * 100

print("\n========== EVALUATION SUMMARY ==========")
print("Total Tests:", total)
print("Passed:", passed)
print("Failed:", total - passed)
print(f"Security Evaluation: {accuracy:.2f}%")

assert passed == total, "Department retrieval security evaluation failed."

print("\nDEPARTMENT RETRIEVAL SECURITY EVALUATION PASSED")
