
from app.agents.corrective_rag_graph import run_corrective_rag

# Authenticated IT employee test context
DEPARTMENT_ID = 2
IS_ADMIN = False

test_cases = [
    {
        "question": "How many paid leaves do employees receive?",
        "expected_status": "no_relevant_documents",
    },
    {
        "question": "What is the company annual revenue?",
        "expected_status": "no_relevant_documents",
    },
]

passed = 0

print("Starting Department-Secure Corrective RAG Evaluation...\n")

for index, test in enumerate(test_cases, start=1):
    print("\n" + "=" * 60)
    print(f"TEST {index}: {test['question']}")
    print("=" * 60)

    result = run_corrective_rag(
        question=test["question"],
        department_id=DEPARTMENT_ID,
        is_admin=IS_ADMIN,
    )

    print("\nFinal Result:")
    print(result)

    success = (
        result["status"] == test["expected_status"]
        and result["relevant_chunks"] == 0
        and result["retrieval_attempts"] <= 2
    )

    if success:
        print("Result: PASSED")
        passed += 1
    else:
        print("Result: FAILED")

print("\n========== EVALUATION SUMMARY ==========")
print(f"Total Tests: {len(test_cases)}")
print(f"Passed: {passed}")
print(f"Failed: {len(test_cases) - passed}")

assert passed == len(test_cases), "Corrective RAG security tests failed."

print("\nCORRECTIVE RAG DEPARTMENT SECURITY TEST PASSED")
