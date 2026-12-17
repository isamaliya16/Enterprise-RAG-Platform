
from app.services.relevance_evaluator import (
    evaluate_chunk_relevance,
)


test_cases = [
    {
        "question": "How many paid leaves do employees receive?",
        "document": """
        Enterprise Leave Policy

        Employees receive 20 paid leaves every year.
        """,
        "expected": True,
    },
    {
        "question": "What is the company annual revenue?",
        "document": """
        Enterprise Leave Policy

        Employees receive 20 paid leaves every year.
        """,
        "expected": False,
    },
]

passed = 0

print("Starting Document Relevance Evaluation...\n")

for index, test in enumerate(test_cases, start=1):

    print(f"Test {index}: {test['question']}")

    result = evaluate_chunk_relevance(
        question=test["question"],
        chunk_text=test["document"],
    )

    print("Evaluator result:", result)

    if result["relevant"] == test["expected"]:
        print("Result: PASSED")
        passed += 1
    else:
        print("Result: FAILED")

    print("-" * 60)

print("\n========== EVALUATION SUMMARY ==========")
print(f"Total Tests: {len(test_cases)}")
print(f"Passed: {passed}")
print(f"Failed: {len(test_cases) - passed}")

if passed == len(test_cases):
    print("\nRELEVANCE EVALUATOR TEST PASSED")
else:
    print("\nRELEVANCE EVALUATOR NEEDS IMPROVEMENT")
